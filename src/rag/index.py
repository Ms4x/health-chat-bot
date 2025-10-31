import os, json, logging
from typing import List
from langchain.text_splitter import RecursiveCharacterTextSplitter
from src.config import settings
from src.llm import make_embeddings
from src.rag.loader import load_disease_json

# Chroma replacement for FAISS. We implement a very small adapter that mimics
# the subset of the FAISS vectorstore interface used elsewhere (similarity_search).
try:  # pragma: no cover - import guard
    import chromadb  # type: ignore
    _HAS_CHROMA = True
except Exception:  # pragma: no cover
    _HAS_CHROMA = False

logger = logging.getLogger("medibot.rag.index")

_VS_CACHE = None  # simple module-level cache (adapter instance)

# --- helpers ---------------------------------------------------------------
def _sanitize_metadata(m: dict) -> dict:
    """Return a Chroma‑compatible metadata dict.

    Chroma currently only allows scalar types (str, int, float, bool, None) or
    SparseVector for each metadata value. Our disease JSON may include lists
    (e.g., symptoms). We collapse simple lists of scalars into a comma list
    (bounded length) and stringify any other complex objects.
    """
    out: dict = {}
    for k, v in (m or {}).items():
        if isinstance(v, (str, int, float, bool)) or v is None:
            out[k] = v
        elif isinstance(v, (list, tuple)):
            # If list of scalar-ish values, join; else fallback to repr slice
            if all(isinstance(x, (str, int, float, bool)) or x is None for x in v):
                joined = ", ".join(str(x) for x in v[:12])  # cap length & size
                if len(joined) > 400:
                    joined = joined[:397] + "..."
                out[k] = joined
            else:
                sv = str(v)
                out[k] = (sv[:397] + "...") if len(sv) > 400 else sv
        else:
            sv = str(v)
            out[k] = (sv[:397] + "...") if len(sv) > 400 else sv
    return out

class _ChromaAdapter:
    """Lightweight adapter exposing similarity_search(docs, k) like FAISS API.

    Underlying storage: Chroma persistent client with a single collection.
    We store each chunk with:
        id: stable incremental string
        document: chunk.page_content
        metadata: json-able dict (disease fields already present)
    We rely on external embedding model (make_embeddings) to ensure parity with previous FAISS vectors.
    """

    def __init__(self, collection, embed):
        self._col = collection
        self._embed = embed

    def similarity_search(self, query: str, k: int = 4):
        if not query.strip():
            return []
        # We embed manually to avoid any auto-embedding mismatch if collection has no embedding fn.
        try:
            q_vec = self._embed.embed_query(query)
        except Exception:
            # fallback: let Chroma embed if configured with function
            q_vec = None
        if q_vec is not None:
            res = self._col.query(query_embeddings=[q_vec], n_results=k)
        else:
            res = self._col.query(query_texts=[query], n_results=k)
        docs: List = []
        # Chroma returns lists per query. Extract first.
        metadatas = res.get("metadatas", [[]])[0]
        documents = res.get("documents", [[]])[0]
        # Distances optional; we ignore for now (rank-based scoring used elsewhere)
        for content, meta in zip(documents, metadatas):
            from langchain.schema import Document
            docs.append(Document(page_content=content, metadata=meta or {}))
        return docs

def _resolve_real_embeddings():
    """Return a real embeddings object ignoring enable_rag flag (used for diagnosis).
    Prefers OpenAI if configured, else falls back to HuggingFace local model.
    """
    from src.config import settings as _s
    from src.llm import _load_openai_classes  # type: ignore
    if not _s.use_openai:
        raise RuntimeError("OPENAI_API_KEY not set but system configured for OpenAI-only embeddings.")
    _load_openai_classes()
    OpenAIEmbeddingsCls = globals().get('OpenAIEmbeddingsCls')
    if OpenAIEmbeddingsCls is not None:
        return OpenAIEmbeddingsCls(model=_s.openai_embed_model, openai_api_key=_s.openai_api_key)
    # fallback to SimpleOpenAIEmbeddings from llm.make_embeddings path
    from src.llm import make_embeddings
    return make_embeddings()

def _embedding_dim(emb) -> int:
    try:
        vec = emb.embed_query("dimension test")
        return len(vec)
    except Exception:
        return -1

def build_or_load_index(force_real_embeddings: bool = False, kb_path: str | None = None):
    """Build or load a persistent Chroma collection and return an adapter.

    Parity goals with prior FAISS version:
      - Rebuild when embedding dim or model changes (tracked in meta.json)
      - Provide similarity_search(query, k) returning LangChain Document objects
      - Allow forced real embeddings for diagnosis path

    If RAG is disabled (and not force_real_embeddings) we return a dummy object.
    """
    global _VS_CACHE
    if _VS_CACHE is not None:
        return _VS_CACHE

    if not force_real_embeddings and not settings.enable_rag:
        class _Dummy:
            def similarity_search(self, *a, **k):
                return []
        return _Dummy()

    if not _HAS_CHROMA:
        raise RuntimeError("ChromaDB not installed. Add 'chromadb' to requirements.txt")

    os.makedirs(settings.vectorstore_dir, exist_ok=True)
    store_path = os.path.join(settings.vectorstore_dir, "chroma")
    meta_path = os.path.join(store_path, "meta.json")
    os.makedirs(store_path, exist_ok=True)

    emb = _resolve_real_embeddings() if force_real_embeddings else make_embeddings()
    current_dim = _embedding_dim(emb)
    current_model = getattr(settings, 'openai_embed_model')
    kb_source = kb_path or settings.kb_json_path

    client = chromadb.PersistentClient(path=store_path)
    collection_name = "medibot_kb"

    def _reset_and_build():
        # Delete existing collection if present (dimension/model drift)
        try:
            client.delete_collection(collection_name)
        except Exception:
            pass
        col = client.get_or_create_collection(collection_name)
        docs = load_disease_json(kb_source)
        splitter = RecursiveCharacterTextSplitter(chunk_size=600, chunk_overlap=60)
        chunks = splitter.split_documents(docs)
        ids = []
        texts = []
        metadatas = []
        for i, d in enumerate(chunks):
            ids.append(f"d{i}")
            texts.append(d.page_content)
            # Ensure metadata is JSON serializable
            m = d.metadata or {}
            metadatas.append(_sanitize_metadata(m))
        # Pre-compute embeddings for stability
        vectors = []
        for t in texts:
            try:
                vectors.append(emb.embed_query(t))
            except Exception:
                vectors.append(None)  # fallback; Chroma will embed if None (if default func supplied)
        # Separate list into with/without vectors because Chroma expects either all provided or none
        if all(v is not None for v in vectors):
            col.add(ids=ids, documents=texts, metadatas=metadatas, embeddings=vectors)  # type: ignore
        else:
            col.add(ids=ids, documents=texts, metadatas=metadatas)
        with open(meta_path, 'w', encoding='utf-8') as f:
            json.dump({"model": current_model, "dim": current_dim, "count": len(ids)}, f)
        return col

    rebuild_needed = False
    if os.path.exists(meta_path):
        try:
            with open(meta_path, 'r', encoding='utf-8') as f:
                meta = json.load(f)
        except Exception:
            meta = {}
        if meta.get('dim') != current_dim or meta.get('model') != current_model:
            logger.warning("Embedding model/dimension change detected; rebuilding Chroma collection")
            rebuild_needed = True
    else:
        rebuild_needed = True

    if rebuild_needed:
        col = _reset_and_build()
    else:
        # Try to fetch existing collection; if empty, rebuild
        col = client.get_or_create_collection(collection_name)
        if col.count() == 0:
            col = _reset_and_build()

    _VS_CACHE = _ChromaAdapter(col, emb)
    return _VS_CACHE
