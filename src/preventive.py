"""Preventive health guidance: hygiene, sanitation, vaccination awareness, escalation signs.
English-first; translation can be added later.
"""
from __future__ import annotations
from typing import Dict, List

PREVENT_TOPICS: Dict[str, List[str]] = {
    "hygiene": [
        "Wash hands: before eating, after toilet, after animals.",
        "Keep nails short; avoid touching face.",
        "Cover cough/sneeze with elbow or cloth.",
        "Do not share towels or razors.",
    ],
    "sanitation": [
        "Use clean latrines; keep covered to reduce flies.",
        "Boil or treat unsafe water.",
        "Store water covered; use ladle not hands.",
        "Remove standing water (mosquito control).",
    ],
    "vaccination": [
        "Keep child immunization card updated.",
        "Adults: keep tetanus and other local program shots current.",
        "During outbreaks follow official clinic guidance.",
        "Report fever + rash clusters early to health worker.",
    ],
    "escalation": [
        "Danger: trouble breathing, chest pain, confusion, seizure, stiff neck, fast worsening.",
        "Infants: poor feeding, no urine, very sleepy, chest skin pulling in.",
        "Any danger sign: go to clinic/hospital now.",
    ],
}

def list_topics() -> str:
    return ", ".join(sorted(PREVENT_TOPICS.keys()))

def get_topic(name: str) -> List[str] | None:
    if not name:
        return None
    key = name.lower().strip()
    return PREVENT_TOPICS.get(key)
