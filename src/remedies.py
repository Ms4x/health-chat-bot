"""Safe, non-prescriptive home care guidance.

English-first; rely on translation layer later. Avoid drug names/doses.
"""
from __future__ import annotations
from typing import Dict, List

REMEDIES: Dict[str, dict] = {
    "cough": {
        "aliases": ["dry cough", "wet cough"],
        "lines": [
            "Sip warm clean water often.",
            "Honey (age >1 year) can soothe throat.",
            "Keep away from smoke / dust.",
            "Raise head slightly during sleep.",
            "Seek care if breathing trouble, high fever, blood, or >3 weeks.",
        ],
    },
    "cold": {
        "aliases": ["common cold", "runny nose"],
        "lines": [
            "Rest and drink warm fluids.",
            "Steam (clean water) can ease stuffy nose.",
            "Wash hands; cover cough/sneeze.",
            "Usually improves in a few days.",
            "Go to clinic if chest pain, fast breathing, or confusion.",
        ],
    },
    "sore throat": {
        "aliases": ["throat pain"],
        "lines": [
            "Gargle warm salt water 2–3 times/day.",
            "Sip warm fluids; avoid very spicy foods.",
            "Honey (age >1) or simple lozenge (age >5) may soothe.",
            "Seek care if fever >3 days, pus spots, or trouble swallowing.",
        ],
    },
    "diarrhea": {
        "aliases": ["loose stools"],
        "lines": [
            "Use ORS small sips often.",
            "Continue normal food; breastfeed more for infants.",
            "Use safe water (boil/filter if unsure).",
            "Urgent care if blood, very thirsty, no urine, child very sleepy.",
        ],
    },
    "vomiting": {
        "aliases": ["nausea"],
        "lines": [
            "Small sips clean water or ORS frequently.",
            "Eat light plain foods when able.",
            "Rest; slow breaths can settle stomach.",
            "Clinic if cannot keep fluids, green/bloody vomit, severe pain, dehydration signs.",
        ],
    },
    "fever": {
        "aliases": ["mild fever"],
        "lines": [
            "Drink plenty of clean water.",
            "Light clothing; keep room aired.",
            "Rest; avoid heavy work.",
            "Care if >3 days, very high, stiff neck, seizure, rash.",
        ],
    },
    "dehydration": {
        "aliases": [],
        "lines": [
            "Drink ORS or clean water small and frequent.",
            "Soups and fruits add fluid.",
            "Avoid alcohol / very sugary drinks.",
            "Seek care if no urine (child >6h, adult >8h), dizziness standing, confusion.",
        ],
    },
    "minor injury": {
        "aliases": ["small cut", "minor wound"],
        "lines": [
            "Rinse with clean running water + mild soap.",
            "Press with clean cloth 5–10 min if bleeding.",
            "Keep clean/dry; change dressing daily.",
            "Care if deep, dirty, animal bite, spreading redness.",
        ],
    },
    "allergy": {
        "aliases": ["seasonal allergy", "hay fever"],
        "lines": [
            "Rinse face/hands after dust/pollen.",
            "Close windows on dusty days if possible.",
            "Wash bedding weekly.",
            "Hospital immediately if lip/tongue swelling or breathing trouble.",
        ],
    },
}

def list_keys() -> str:
    return ", ".join(sorted(REMEDIES.keys()))

def find_remedy(name: str) -> List[str] | None:
    if not name:
        return None
    key = name.lower().strip()
    if key in REMEDIES:
        return REMEDIES[key]["lines"]
    for k, v in REMEDIES.items():
        if key in v.get("aliases", []):
            return v["lines"]
    return None
