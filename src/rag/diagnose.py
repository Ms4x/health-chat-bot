from typing import List, Dict
from collections import OrderedDict
import re
from langchain.schema import Document
from src.rag.index import build_or_load_index

def _norm_tokens(text: str) -> List[str]:
    # lowercase, split on non-letters, keep tokens length 2–20
    toks = re.split(r"[^a-zA-Z]+", text.lower())
    return [t for t in toks if 2 <= len(t) <= 20]

def _overlap_score(user_tokens: List[str], disease_symptoms: List[str]) -> float:
    if not disease_symptoms:
        return 0.0
    kb_tokens = set()
    for s in disease_symptoms:
        kb_tokens.update(_norm_tokens(s))
    user_set = set(user_tokens)
    inter = len(user_set & kb_tokens)
    # Jaccard-like score (bounded 0..1)
    denom = max(1, len(user_set | kb_tokens))
    return inter / denom

def diagnose_symptoms(symptom_text: str, k: int = 6, min_overlap: int = 0) -> List[Dict]:
    """
    Given free-text symptoms, return top unique diseases with details.
    - min_overlap: require at least this many overlapping tokens with the disease symptoms.
    Always uses real embeddings (never dummy), even if RAG is off for QA.
    """
    from src.rag.index import build_or_load_index
    vs = build_or_load_index(force_real_embeddings=True)
    query = f"Given these symptoms: {symptom_text}. What diseases match these symptoms?"
    # get more results than needed, we'll re-rank
    hits: List[Document] = vs.similarity_search(query, k=k * 4)

    user_tokens = _norm_tokens(symptom_text)

    # keep first doc per disease
    unique: "OrderedDict[str, Document]" = OrderedDict()
    for d in hits:
        name = (d.metadata or {}).get("disease") or "Unknown"
        if name not in unique:
            unique[name] = d

    # score by token overlap + a small boost for retrieval rank
    rescored: List[tuple[float, Document]] = []
    skipped_due_to_min = 0
    for rank, doc in enumerate(unique.values(), start=1):
        m = doc.metadata or {}
        s_list = m.get("symptoms", []) or []
        overlap = _overlap_score(user_tokens, s_list)
        # require at least N overlapping tokens, if configured
        if min_overlap > 0:
            kb_tokens = set()
            for s in s_list:
                kb_tokens.update(_norm_tokens(s))
            raw_overlap = len(set(user_tokens) & kb_tokens)
            if raw_overlap < min_overlap:
                skipped_due_to_min += 1
                continue
        score = 0.9 * overlap + 0.1 * (1.0 / rank)
        rescored.append((score, doc))

    # Fallback: if everything was filtered out (common with very short user input
    # and a non-zero MIN_OVERLAP), redo WITHOUT the min_overlap constraint so user
    # sees at least some candidate diseases instead of an empty response.
    if not rescored and unique:
        for rank, doc in enumerate(unique.values(), start=1):
            m = doc.metadata or {}
            s_list = m.get("symptoms", []) or []
            overlap = _overlap_score(user_tokens, s_list)
            score = 0.9 * overlap + 0.1 * (1.0 / rank)
            rescored.append((score, doc))
        # tag fallback by slightly penalizing identical scores (optional)
        # (Downstream we don't expose scores, so no further action needed.)
        try:
            import logging
            logging.getLogger("medibot.rag.diagnose").info(
                "diagnose_symptoms fallback used (min_overlap=%s filtered all; skipped=%s; user='%s')",
                min_overlap, skipped_due_to_min, symptom_text[:120]
            )
        except Exception:
            pass

    # sort high → low and take top-k
    rescored.sort(key=lambda x: x[0], reverse=True)
    top_docs = [d for _, d in rescored[:k]]

    results: List[Dict] = []
    for doc in top_docs:
        m = doc.metadata or {}
        results.append({
            "disease": m.get("disease", "Unknown"),
            "symptoms": m.get("symptoms", []),
            "prevention": m.get("preventive_guidance", ""),
            "when_to_escalate": m.get("when_to_escalate", ""),
            "source": m.get("source", ""),
        })
    return results
