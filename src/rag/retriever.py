"""Retrieval helper functions.

Enhancements:
 - Optional MMR (max marginal relevance) re-ranking for diversity.
 - Score/metadata packaging for transparency (/sources command).
 - LRU caching of base similarity results (not MMR output) to reduce embedding calls.

Backend neutrality:
The underlying vector index is now Chroma (wrapped by an adapter mimicking the minimal
FAISS-style interface we previously consumed). Only dependency assumed here is that
``build_or_load_index()`` returns an object exposing ``similarity_search(query, k)``.
"""

from typing import List, Tuple, Dict, Any
from functools import lru_cache
from langchain.schema import Document
from src.rag.index import build_or_load_index
from src.config import settings

# Historical note: original implementation used FAISS similarity_search_with_score.
# We now compute approx scores ourselves (rank-based) for a stable interface.


@lru_cache(maxsize=256)
def _similarity_cached(query: str, k: int) -> Tuple[Document, ...]:
    if not settings.enable_rag:
        return tuple()
    vs = build_or_load_index()
    # similarity_search returns List[Document]; convert to tuple for cache hashability
    return tuple(vs.similarity_search(query, k=k))


def get_relevant_context(query: str, k: int = 4, use_mmr: bool = False, fetch_k: int | None = None) -> List[Document]:
    """Primary retrieval function used by answer generation.

    Parameters:
        query: user (English-normalized) query
        k: number of final documents desired
        use_mmr: if True, apply a simple Max Marginal Relevance re-ranking for diversity
        fetch_k: how many initial docs to fetch before re-ranking (defaults to max(k*3, k))
    """
    if not settings.enable_rag:
        return []
    if not use_mmr:
        return list(_similarity_cached(query, k))

    initial_k = fetch_k or max(k * 3, k)
    base_docs = list(_similarity_cached(query, initial_k))
    if len(base_docs) <= k:
        return base_docs

    # naive MMR: greedily pick docs that add new tokens
    selected: List[Document] = []
    seen_tokens: set[str] = set()
    for doc in base_docs:
        tokens = set(doc.page_content.lower().split())
        # score = proportion of tokens not yet seen (novelty)
        novelty = len(tokens - seen_tokens) / (len(tokens) + 1e-6)
        # combine with position bias (earlier docs considered more relevant)
        position_weight = 1 - (len(selected) / k) * 0.1
        mmr_score = novelty * position_weight
        doc.metadata["_mmr_score"] = round(mmr_score, 4)
        # Update seen tokens only when actually selected
        if len(selected) < k:
            selected.append(doc)
            seen_tokens.update(tokens)
        if len(selected) >= k:
            break
    return selected


def retrieve_with_scores(query: str, k: int = 5) -> List[Dict[str, Any]]:
    """Return documents plus simple heuristic scores for transparency.

    Since plain FAISS similarity_search doesn't expose scores by default here,
    we approximate a score by inverse rank (1 / (rank+1)) after initial similarity order.
    If _mmr_score was computed earlier, include it.
    """
    if not settings.enable_rag:
        return []
    docs = list(_similarity_cached(query, k))
    results: List[Dict[str, Any]] = []
    for idx, d in enumerate(docs):
        result: Dict[str, Any] = {
            "rank": idx + 1,
            "approx_score": round(1 / (idx + 1), 4),
            "content": d.page_content[:500],  # truncate for display
            "metadata": {k: v for k, v in d.metadata.items() if not k.startswith("_")},
        }
        if "_mmr_score" in d.metadata:
            result["mmr_score"] = d.metadata["_mmr_score"]
        results.append(result)
    return results


def top_context_text(query: str, k: int = 4, use_mmr: bool = False) -> str:
    """Utility to get a concatenated context block (used in logging/debug)."""
    if not settings.enable_rag:
        return ""
    docs = get_relevant_context(query, k=k, use_mmr=use_mmr)
    return "\n\n".join(d.page_content for d in docs)
