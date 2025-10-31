# src/rag/symptoms.py
from __future__ import annotations
from typing import Set, List, Tuple
import re
import ujson as json
from src.config import settings

_WORD_RE = re.compile(r"[a-zA-Z]+(?:'[a-z]+)?")

def _norm_tokens(text: str) -> List[str]:
    return [t.lower() for t in _WORD_RE.findall(text or "")]

def build_symptom_vocab() -> Set[str]:
    """Create a simple unigram symptom vocabulary from your KB."""
    with open(settings.kb_json_path, "r", encoding="utf-8") as f:
        items = json.load(f)

    vocab: Set[str] = set()
    for rec in items:
        for s in rec.get("symptoms", []) or []:
            for tok in _norm_tokens(s):
                if 2 <= len(tok) <= 24:
                    vocab.add(tok)
    # some common colloquial tokens users might type
    vocab.update({"sore", "throat", "runny", "stuffy", "tummy", "belly",
                  "vomit", "vomiting", "diarrhea", "nausea"})
    return vocab

SYMPTOM_VOCAB: Set[str] = build_symptom_vocab()

def extract_user_symptoms(user_text: str) -> Tuple[List[str], int]:
    """
    Return (matched_tokens, total_tokens_scanned) for basic routing.
    """
    # Simple misspelling / normalization map (extendable)
    CORRECTIONS = {
        "migrane": "migraine",
        "feaver": "fever",
        "diareah": "diarrhea",
        "nausia": "nausea",
    }
    # Replace whole word misspellings before tokenization by naive splitting
    lowered = user_text.lower()
    for wrong, right in CORRECTIONS.items():
        if wrong in lowered:
            lowered = lowered.replace(wrong, right)
    toks = _norm_tokens(lowered)
    STOP = {"and", "the", "have", "with", "for", "this", "that", "but", "you", "your", "nose"}
    matched = [t for t in toks if t in SYMPTOM_VOCAB and t not in STOP]
    return matched, len(toks)
