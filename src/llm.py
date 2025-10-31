# src/llm.py
from __future__ import annotations


# src/llm.py
import logging
import os
from langchain_community.embeddings import HuggingFaceEmbeddings  # retained only if later needed (can remove)
from typing import Any
from langchain_core.messages import SystemMessage, HumanMessage, AIMessage
from src.config import settings

_EMBEDDINGS_CACHE = None
_CHAT_MODEL_CACHE: dict[str, Any] = {}

def _load_openai_classes():
    global ChatOpenAICls, OpenAIEmbeddingsCls
    if 'ChatOpenAICls' in globals() and ChatOpenAICls is not None:
        return
    try:
        from langchain_openai import ChatOpenAI as _ChatOpenAI, OpenAIEmbeddings as _OpenAIEmbeddings  # type: ignore
        globals()['ChatOpenAICls'] = _ChatOpenAI
        globals()['OpenAIEmbeddingsCls'] = _OpenAIEmbeddings
    except Exception as e:  # pragma: no cover
        logging.getLogger("medibot.llm").warning("Failed to import langchain_openai classes (%s); will attempt fallback embedding wrapper.", e)
        globals()['ChatOpenAICls'] = None
        globals()['OpenAIEmbeddingsCls'] = None

def make_embeddings():
    """Return embedding model depending on provider.
    If RAG disabled, return a dummy object with embed_query returning [] so callers can proceed safely.
    If OpenAI key present, always use OpenAI embedding API.
    Never use HuggingFaceEmbeddings if OpenAI is available.
    """
    global _EMBEDDINGS_CACHE
    if not settings.enable_rag:
        class _Dummy:
            def embed_query(self, _q: str): return []
            def embed_documents(self, docs): return [[] for _ in docs]
        return _Dummy()
    if _EMBEDDINGS_CACHE is not None:
        return _EMBEDDINGS_CACHE
    if not settings.use_openai:
        raise RuntimeError("OPENAI_API_KEY not set but OpenAI-only embedding mode requested (embeddings_model_name removed). Set the key or revert removal.")
    _load_openai_classes()
    OpenAIEmbCls = globals().get('OpenAIEmbeddingsCls')
    if OpenAIEmbCls is not None:
        _EMBEDDINGS_CACHE = OpenAIEmbCls(model=settings.openai_embed_model, openai_api_key=settings.openai_api_key)
        return _EMBEDDINGS_CACHE
    # Fallback: direct API wrapper
    class SimpleOpenAIEmbeddings:
        def __init__(self, model: str, api_key: str):
            from openai import OpenAI  # type: ignore
            self.client = OpenAI(api_key=api_key)
            self.model = model
            self._logger = logging.getLogger("medibot.llm")
            self._logger.warning("Using SimpleOpenAIEmbeddings fallback for model %s", model)
        def embed_query(self, text: str):
            try:
                resp = self.client.embeddings.create(model=self.model, input=text)
                return resp.data[0].embedding
            except Exception as e:  # pragma: no cover
                self._logger.error("OpenAI embed_query failed: %s", e)
                return []
        def embed_documents(self, docs: list[str]):
            return [self.embed_query(d) for d in docs]
    _EMBEDDINGS_CACHE = SimpleOpenAIEmbeddings(settings.openai_embed_model, settings.openai_api_key)  # type: ignore[arg-type]
    return _EMBEDDINGS_CACHE

def _convert_messages(pairs: list[tuple[str, str]]):
    lc_msgs = []
    for role, content in pairs:
        if role == 'system':
            lc_msgs.append(SystemMessage(content=content))
        elif role in ('human', 'user'):
            lc_msgs.append(HumanMessage(content=content))
        elif role in ('ai', 'assistant'):
            lc_msgs.append(AIMessage(content=content))
        else:
            lc_msgs.append(HumanMessage(content=content))
    return lc_msgs

class _ChatAdapter:
    """Thin adapter around LangChain chat model adding optional LangSmith metadata.

    We don't wrap every LC feature – only what's used (invoke with message tuples).
    If LangSmith tracing is active (environment vars set in main.py), we can pass
    extra run metadata for observability (route, rag_used, etc.). These values
    are injected by callers placing a dict at pairs meta sentinel.
    """
    def __init__(self, inner):
        self.inner = inner
        self._logger = logging.getLogger("medibot.llm")

    def invoke(self, pairs: list[tuple[str, str]]):
        """Invoke underlying model.

        pairs: list of (role, content) OR a trailing special tuple ("_meta", json_str)
        We strip the meta sentinel before sending to model, but if LANGCHAIN_TRACING_V2
        is enabled we forward it as run metadata (if backend supports it).
        """
        run_metadata = None
        if pairs and pairs[-1][0] == "_meta":
            # detach meta sentinel
            import json
            try:
                run_metadata = json.loads(pairs[-1][1])
            except Exception:
                run_metadata = None
            pairs = pairs[:-1]
        lc_msgs = _convert_messages(pairs)
        # Newer LC models accept optional metadata via .invoke(..., config={})
        # We attempt; if it fails we fallback silently.
        if run_metadata and os.getenv("LANGCHAIN_TRACING_V2", "false").lower() == "true":
            try:
                resp = self.inner.invoke(lc_msgs, config={"metadata": run_metadata})
            except Exception:
                resp = self.inner.invoke(lc_msgs)
        else:
            resp = self.inner.invoke(lc_msgs)
        class _R:
            content = resp.content
        return _R()

def get_active_model_info() -> str | None:
    if not _CHAT_MODEL_CACHE:
        return None
    for key, adapter in _CHAT_MODEL_CACHE.items():
        inner = getattr(adapter, 'inner', None)
        model_name = None
        if inner is not None:
            model_name = getattr(inner, 'model_name', getattr(inner, 'model', None))
        if model_name:
            return f"openai:{model_name}"
        return f"openai:{key}"
    return None

def maybe_tag_with_model(text: str) -> str:
    from src.config import settings as _s
    if not _s.show_model_name:
        return text
    info = get_active_model_info()
    if not info:
        return text
    if text.rstrip().endswith(f"[{info}]"):
        return text
    return f"{text}\n\n_[model: {info}]_"

def make_chat_model():
    _load_openai_classes()
    if globals().get('ChatOpenAICls') is not None:
        cache_key = f"openai:{settings.openai_chat_model}"
        if cache_key not in _CHAT_MODEL_CACHE:
            inner = globals()['ChatOpenAICls'](
                model=settings.openai_chat_model,
                temperature=0.2,
                top_p=1.0,
                openai_api_key=settings.openai_api_key,
            )
            _CHAT_MODEL_CACHE[cache_key] = _ChatAdapter(inner)
        return _CHAT_MODEL_CACHE[cache_key]
    raise RuntimeError("OpenAI chat model not available")
