
from __future__ import annotations
from langdetect import detect
import re
from src.llm import make_chat_model
from functools import lru_cache

SYSTEM_TRANSLATE = (
    "You are a professional medical translator for health information. "
    "Requirements: 1) Output ONLY the translated text (no quotes). 2) Preserve medical terms. 3) Be concise. 4) Do not explain what you did."
)

_LANG_NAME_MAP = {
    "en": "English",
    "hi": "Hindi",
    "te": "Telugu",
    "ta": "Tamil",
    "kn": "Kannada",
    "or": "Odia",
}

def _looks_like_lang(text: str, target_code: str) -> bool:
    """Heuristic: if target is a non-English Indian language, ensure presence of non-Latin script.
    Telugu, Tamil, Kannada, Odia have distinct Unicode blocks.
    """
    if target_code == "en":
        return True
    # Unicode ranges rough check
    ranges = {
        "te": (0x0C00, 0x0C7F),  # Telugu
        "ta": (0x0B80, 0x0BFF),  # Tamil
        "kn": (0x0C80, 0x0CFF),  # Kannada
        "or": (0x0B00, 0x0B7F),  # Odia
        "hi": (0x0900, 0x097F),  # Devanagari
    }
    r = ranges.get(target_code)
    if not r:
        return True
    start, end = r
    return any(start <= ord(ch) <= end for ch in text)

def detect_lang(text: str, default: str = "en") -> str:
    try:
        return detect(text) if text else default
    except Exception:
        return default

@lru_cache(maxsize=512)
def _translate_cached(text: str, target_lang: str) -> str:
    """Translate arbitrary text to target_lang using the OpenAI chat model."""
    if not text or not target_lang:
        return text
    # Short-circuit when already English target and text appears mostly ASCII/English
    if target_lang.lower() in ("en", "english"):
        ascii_ratio = sum(ch.isascii() for ch in text) / max(1, len(text))
        # crude heuristic: if high ASCII and langdetect would likely say en, skip model
        if ascii_ratio > 0.9:
            return text
    llm = make_chat_model()
    lang_name = _LANG_NAME_MAP.get(target_lang.lower(), target_lang)
    attempt = 0
    translated = text
    while attempt < 2:
        msgs = [
            ("system", SYSTEM_TRANSLATE),
            ("human", (
                f"Target language: {lang_name} (code {target_lang}).\n"
                f"If the input already appears to be {lang_name}, return it unchanged.\n"
                f"Text:\n{text}")),
        ]
        translated = llm.invoke(msgs).content.strip()
        # If expecting non-English but result still looks English ASCII only, retry once with stronger instruction.
        if target_lang != "en" and not _looks_like_lang(translated, target_lang):
            attempt += 1
            if attempt == 1:
                text_for_retry = text
                msgs = [
                    ("system", SYSTEM_TRANSLATE + " You MUST translate; do NOT leave in original language."),
                    ("human", f"Translate strictly into {lang_name} (code {target_lang}). Text:\n{text_for_retry}"),
                ]
                translated = llm.invoke(msgs).content.strip()
                # stop loop after retry regardless
                break
            else:
                break
        else:
            break
    return translated


def translate(text: str, target_lang: str) -> str:
    # Wrapper so callers don't bypass cache if they pass identical strings
    return _translate_cached(text, target_lang)
