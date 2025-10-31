"""Simple index builder using plain LangChain components.

Purpose: Provide an easy-to-read alternative to the custom adapter pipeline.
It will:
 1. Load the disease KB JSON using existing loader
 2. Split into chunks
 3. Embed using OpenAIEmbeddings if OPENAI_API_KEY set, else HuggingFaceEmbeddings
 4. Persist into Chroma (vectorstore/chroma_simple)
 5. Print embedding dimension + doc count

Usage:
  python scripts/simple_build_index.py --kb data/enriched_100_diseases.json --force

This does NOT affect the main app's index (which still uses vectorstore/chroma).
It's for learning / verification. You can point retrieval to this later if desired.
"""
from __future__ import annotations
import os, argparse, pathlib, sys, json

ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.config import settings  # type: ignore
from src.rag.loader import load_disease_json  # type: ignore
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_openai import OpenAIEmbeddings  # type: ignore
from langchain_community.vectorstores import Chroma


def parse_args():
    p = argparse.ArgumentParser()
    p.add_argument('--kb', default=settings.kb_json_path)
    p.add_argument('--force', action='store_true')
    return p.parse_args()


def main():
    args = parse_args()
    kb_path = args.kb
    out_dir = pathlib.Path(settings.vectorstore_dir) / 'chroma_simple'
    if args.force and out_dir.exists():
        import shutil
        shutil.rmtree(out_dir, ignore_errors=True)
        print(f"[force] removed {out_dir}")
    out_dir.mkdir(parents=True, exist_ok=True)

    docs = load_disease_json(kb_path)
    splitter = RecursiveCharacterTextSplitter(chunk_size=600, chunk_overlap=60)
    chunks = splitter.split_documents(docs)

    if not settings.openai_api_key:
        raise SystemExit("OPENAI_API_KEY not set; this simplified builder now requires OpenAI embeddings only.")
    emb = OpenAIEmbeddings(model=settings.openai_embed_model, openai_api_key=settings.openai_api_key)

    # Build from documents (auto-embeds)
    vs = Chroma.from_documents(chunks, emb, persist_directory=str(out_dir), collection_name='medibot_simple')
    vs.persist()

    # Determine dim by probing
    probe_vec = emb.embed_query('dimension probe')
    dim = len(probe_vec) if probe_vec else 'unknown'
    # Basic meta file
    meta_path = out_dir / 'meta_simple.json'
    with open(meta_path, 'w', encoding='utf-8') as f:
        json.dump({'kb': kb_path, 'count': len(chunks), 'dim': dim, 'model': settings.openai_embed_model}, f)

    print(f"Simple Chroma index ready: chunks={len(chunks)} dim={dim} model=openai:{settings.openai_embed_model} path={out_dir}")

if __name__ == '__main__':
    main()
