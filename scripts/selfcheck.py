# scripts/selfcheck.py
import sys, os
sys.path.append(os.path.join(os.path.dirname(__file__), ".."))

import os
from src.config import settings
from src.rag.index import build_or_load_index
from src.rag.diagnose import diagnose_symptoms

print("KB_JSON_PATH:", settings.kb_json_path)
print("VECTORSTORE_DIR:", settings.vectorstore_dir)
print("MIN_OVERLAP:", settings.min_overlap)

# build or load index
vs = build_or_load_index()
print("Vector store ready ✅")

# quick diagnosis test (no LLM needed)
tests = [
    "fever, rash, joint pain",           # dengue/chikungunya likely
    "watery diarrhea, vomiting, thirst", # cholera likely
    "persistent cough, night sweats",    # TB likely
]
for t in tests:
    res = diagnose_symptoms(t, k=3, min_overlap=settings.min_overlap)
    print("\nSymptoms:", t)
    for r in res:
        print(" -", r["disease"])
