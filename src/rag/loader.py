from typing import List, Dict
import ujson as json
from langchain.docstore.document import Document

def load_disease_json(json_path: str) -> List[Document]:
    """Load your KB JSON into Documents with rich metadata."""
    with open(json_path, "r", encoding="utf-8") as f:
        items: List[Dict] = json.load(f)

    docs: List[Document] = []
    for rec in items:
        disease = rec.get("disease", "Unknown")
        symptoms_list = rec.get("symptoms", [])
        symptoms = ", ".join(symptoms_list)
        prev = rec.get("preventive_guidance", "")
        escalate = rec.get("when_to_escalate", "")
        source = rec.get("source", "")

        # Text used for retrieval
        content = (
            f"Disease: {disease}\n"
            f"Symptoms: {symptoms}\n"
            f"Prevention: {prev}\n"
            f"When to escalate: {escalate}\n"
            f"Source: {source}\n"
        )

        # Store structured fields for formatting in answers
        meta = {
            "disease": disease,
            "symptoms": symptoms_list,
            "preventive_guidance": prev,
            "when_to_escalate": escalate,
            "source": source,
        }
        docs.append(Document(page_content=content, metadata=meta))
    return docs
