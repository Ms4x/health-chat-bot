# scripts/llm_check.py
# Run with:  python -m scripts.llm_check

import os, sys, textwrap

# --- make 'src' importable when running as a module or file ---
this_dir = os.path.dirname(__file__)
root_dir = os.path.abspath(os.path.join(this_dir, ".."))
if root_dir not in sys.path:
    sys.path.insert(0, root_dir)

from src.config import settings
from src.rag.index import build_or_load_index
from src.rag.retriever import get_relevant_context
from src.rag.diagnose import diagnose_symptoms
from src.prompts import SYSTEM_PROMPT, QA_PROMPT
from src.llm import make_chat_model

def hr(title=""):
    print("\n" + "="*20 + f" {title} " + "="*20)

def show_docs(docs, max_chars=500):
    for i, d in enumerate(docs, 1):
        print(f"\n[{i}] METADATA: {d.metadata}")
        snippet = d.page_content.strip().replace("\n", " ")
        if len(snippet) > max_chars:
            snippet = snippet[:max_chars] + " ..."
        print(f"    CONTENT: {snippet}")

def main():
    hr("ENV SUMMARY")
    print("KB_JSON_PATH          :", settings.kb_json_path)
    print("VECTORSTORE_DIR       :", settings.vectorstore_dir)
    print("GROQ_MODEL            :", settings.groq_model)
    print("MIN_OVERLAP           :", getattr(settings, "min_overlap", 0))
    print("SYMPTOM_MIN_MATCH     :", getattr(settings, "symptom_min_match", 2))
    print("SYMPTOM_MAX_SCAN      :", getattr(settings, "symptom_max_scan", 100))
    if not settings.groq_api_key:
        raise RuntimeError("GROQ_API_KEY missing in .env")

    # 1) Build/load the vector store
    hr("BUILD/LOAD VECTOR INDEX")
    vs = build_or_load_index()
    print("Vector store ready ✅")

    # 2) Retrieval test (generic question)
    user_q1 = "What are the common signs of dengue and when should I escalate?"
    hr("RETRIEVAL TEST (generic Q&A)")
    docs1 = get_relevant_context(user_q1, k=4)
    show_docs(docs1)

    # 3) LLM test (generic Q&A)
    hr("LLM TEST (generic Q&A with retrieved context)")
    llm = make_chat_model()
    context_block = "\n\n".join(d.page_content for d in docs1)
    messages = [
        ("system", SYSTEM_PROMPT),
        ("human", QA_PROMPT.format(context=context_block, question=user_q1)),
    ]
    resp = llm.invoke(messages)
    print("\nLLM ANSWER:\n")
    print(textwrap.fill(resp.content, width=100))

    # 4) Symptom paragraph (your example)
    symptom_text = "I've had fever and joint pain for two days, and now I see a rash."
    hr("DIAGNOSIS TEST (symptom paragraph → top matches)")
    results = diagnose_symptoms(symptom_text, k=5, min_overlap=getattr(settings, "min_overlap", 0))
    if not results:
        print("No matches found. Try lowering MIN_OVERLAP in .env.")
    else:
        for i, r in enumerate(results, 1):
            print(f"\n{i}) {r['disease']}")
            print("   symptoms  :", ", ".join(r.get("symptoms", [])[:8]) or "—")
            print("   prevention:", r.get("prevention") or "—")
            print("   escalate  :", r.get("when_to_escalate") or "—")

    # 5) Retrieval test for the symptom paragraph (see what chunks were used)
    hr("RETRIEVAL TEST (from symptom paragraph)")
    docs2 = vs.similarity_search(f"Given these symptoms: {symptom_text}. What diseases match?", k=5)
    show_docs(docs2)

    print("\n✅ LLM + RAG check complete.")

if __name__ == "__main__":
    main()
