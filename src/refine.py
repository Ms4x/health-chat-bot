"""Adaptive query rephrasing, myth detection, answer validation, brevity enforcement."""
from __future__ import annotations
from typing import Optional, Tuple
import json
import re

from src.llm import make_chat_model
import logging
from src.prompts import REPHRASE_PROMPT, VALIDATOR_PROMPT, MYTH_BUST_PROMPT, STANDARD_DISCLAIMER
from src.config import settings

_MYTH_KEYWORDS = [
    # NOTE: All lowercase. These are substrings; keep them reasonably specific to reduce false positives.
    # Vaccine safety / conspiracy
    "vaccine causes", "vaccine cause", "vaccines cause", "vaccine infertility", "infertility vaccine",
    "vaccine autism", "vaccines cause autism", "vaccine microchip", "microchip in vaccine",
    "vaccine dna change", "vaccine changes dna", "vaccine magnet", "vaccine magnetic",
    "vaccine 5g", "vaccine 5 g", "vaccine death", "vaccine kills", "vaccines kill",
    "after vaccine i got", "because of vaccine", "vaccine side effect", "skip vaccines", "no need vaccine",
    "natural immunity better than vaccine", "vaccine causes miscarriage",

    # Antibiotics misuse / viral misunderstandings
    "antibiotic for cold", "antibiotics for cold", "antibiotics for flu", "antibiotic for virus",
    "only antibiotics", "no need doctor",

    # Fever / disease attribution
    "fever is always malaria", "fever always malaria", "fever always typhoid",

    # Miracle / single-ingredient cures
    "garlic cures", "turmeric cures", "garlic cures cancer", "turmeric cures cancer",
    "herbal cure cancer", "herbal cure diabetes", "ginger cures covid", "vitamin c alone cures covid",
    "steam inhalation cures covid", "fasting cures covid",

    # Detox / cleansing myths
    "detox cleans liver", "detox drink cures", "detox cures everything",

    # Chronic disease misconceptions
    "sugar directly causes diabetes overnight", "sugar causes diabetes instantly",

    # Vector / transmission myths
    "mosquito bite always gives malaria",

    # Environmental / exposure myths
    "cold weather causes cold", "wet hair causes cold",

    # Reproductive / breastfeeding myths
    "breastfeeding while sick unsafe", "period blood dirty",

    # Medication misconceptions
    "paracetamol harmful in fever", "never give water during diarrhea", "no need ors",

    # Alternative / unsafe practices
    "urine therapy", "raw milk cures", "bleach cure", "bleach cures",

    # Mask / covid protective myths
    "black fungus from mask", "mask makes you sick", "oxygen drops from mask", "mask causes co2 poisoning",

    # Misc general myth cue
    "myth",
]

def detect_myth(user_text: str) -> bool:
    t = user_text.lower()
    return any(k in t for k in _MYTH_KEYWORDS)


_log = logging.getLogger("medibot.refine")

def _groq_rephrase(original: str) -> str | None:
    """Attempt rephrase with Groq if configured. Returns None on failure."""
    if not settings.use_groq_rephrase:
        return None
    try:
        from langchain_groq import ChatGroq  # type: ignore
    except Exception as e:
        _log.debug("Groq import failed: %s", e)
        return None
    try:
        groq_llm = ChatGroq(
            model=settings.groq_rephrase_model,
            groq_api_key=settings.groq_api_key,
            temperature=0.2,
        )
        msgs = [("system", REPHRASE_PROMPT), ("human", original)]
        # Reuse same adapter style minimal: ChatGroq already supports .invoke(list[BaseMessage])
        from langchain_core.messages import SystemMessage, HumanMessage
        lc_msgs = [SystemMessage(content=REPHRASE_PROMPT), HumanMessage(content=original)]
        resp = groq_llm.invoke(lc_msgs)
        new_q = resp.content.strip()
        if not new_q:
            return None
        if len(new_q) < 5 or len(new_q) > len(original) * 2:
            return None
        _log.info("Rephrase provider=groq original='%s' rephrased='%s'", original[:80], new_q[:80])
        return new_q
    except Exception as e:
        _log.debug("Groq rephrase failed: %s", e)
        return None

def rephrase_query(original: str) -> str:
    if not settings.enable_query_rephrase:
        return original
    # Try Groq first if enabled
    groq_q = _groq_rephrase(original)
    if groq_q:
        return groq_q
    try:
        llm = make_chat_model()
        msgs = [("system", REPHRASE_PROMPT), ("human", original)]
        new_q = llm.invoke(msgs).content.strip()
        if len(new_q) < 5 or len(new_q) > len(original) * 2:
            return original
        _log.info("Rephrase provider=openai original='%s' rephrased='%s'", original[:80], new_q[:80])
        return new_q
    except Exception as e:
        _log.debug("OpenAI rephrase failed: %s", e)
        return original


def validate_answer(question: str, answer: str) -> Tuple[bool, Optional[str]]:
    if not settings.enable_answer_validation:
        return True, None
    try:
        llm = make_chat_model()
        msgs = [
            ("system", VALIDATOR_PROMPT),
            ("human", f"Question: {question}\n\nAnswer to check:\n{answer}"),
        ]
        raw = llm.invoke(msgs).content.strip()
        # Extract JSON substring
        m = re.search(r"{.*}", raw, re.DOTALL)
        if not m:
            return True, None  # don't block if validator misbehaves
        data = json.loads(m.group(0))
        approved = bool(data.get("approved", False))
        if approved:
            return True, None
        reason = data.get("reason") or "; ".join(data.get("issues", []))
        return False, reason[:300] if reason else "validation_failed"
    except Exception:
        return True, None


def enforce_brevity(answer: str) -> str:
    # Remove extra blank lines
    lines = [l.rstrip() for l in answer.splitlines() if l.strip()]
    max_lines = max(2, settings.answer_max_lines)
    if len(lines) > max_lines:
        lines = lines[:max_lines-1] + [lines[-1]]  # keep last (likely disclaimer)
    short = "\n".join(lines)
    if len(short) > settings.answer_max_chars:
        short = short[: settings.answer_max_chars - 3] + "..."
    # Ensure disclaimer still present
    if STANDARD_DISCLAIMER.lower() not in short.lower():
        if len(short) + 2 + len(STANDARD_DISCLAIMER) <= settings.answer_max_chars:
            short += f"\n\n{STANDARD_DISCLAIMER}"
        else:
            # force replace last line with disclaimer
            parts = short.splitlines()
            if parts:
                parts[-1] = STANDARD_DISCLAIMER
                short = "\n".join(parts)
    return short


def build_myth_bust_answer(user_text: str) -> str:
    try:
        llm = make_chat_model()
        msgs = [("system", MYTH_BUST_PROMPT), ("human", user_text)]
        ans = llm.invoke(msgs).content.strip()
        return enforce_brevity(ans)
    except Exception:
        return f"That appears to be a myth. Correct information is not available now.\n\n{STANDARD_DISCLAIMER}"    
