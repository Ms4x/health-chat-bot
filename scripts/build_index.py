"""Utility script to (re)build the Chroma vector collection proactively.

Usage (PowerShell):
    $env:ENABLE_RAG_QA="true"  # ensure retrieval enabled if you want QA to use it
    python scripts/build_index.py --kb data/enriched_100_diseases.json

Flags:
    --kb <path>   Override KB JSON (defaults to settings.kb_json_path)
    --force       Delete existing Chroma collection & rebuild fresh

Result:
    Creates/updates persistent Chroma store under settings.vectorstore_dir / "chroma".
    Meta tracked in meta.json (model + embedding dimension) for auto rebuild on model change.
"""
from __future__ import annotations
import argparse, os, sys
import pathlib, sys

# Ensure project root is on sys.path when invoked as a script (python scripts/build_index.py ...)
ROOT_DIR = pathlib.Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from src.config import settings  # type: ignore
from src.rag.index import build_or_load_index  # type: ignore


def parse_args():
    p = argparse.ArgumentParser()
    p.add_argument("--kb", dest="kb", help="Path to KB JSON file (defaults to settings.kb_json_path)")
    p.add_argument("--force", action="store_true", help="Force rebuild even if index exists")
    return p.parse_args()

def main():
    args = parse_args()
    kb = args.kb or settings.kb_json_path
    # Force rebuild: remove chroma subfolder entirely so build function recreates
    chroma_path = os.path.join(settings.vectorstore_dir, "chroma")
    if args.force and os.path.isdir(chroma_path):
        import shutil
        try:
            shutil.rmtree(chroma_path)
            print(f"[force] Removed existing Chroma path: {chroma_path}")
        except Exception as e:
            print(f"Failed to remove existing Chroma directory: {e}")

    # Clear adapter cache
    from src.rag import index as idx_mod  # type: ignore
    idx_mod._VS_CACHE = None  # type: ignore

    vs = build_or_load_index(force_real_embeddings=True, kb_path=kb)
    # Adapter doesn't expose dimension directly; re-embed a probe
    try:
        probe_dim = len(vs._embed.embed_query("probe"))  # type: ignore[attr-defined]
    except Exception:
        probe_dim = 'unknown'
    print(f"Chroma collection ready. Embedding dim={probe_dim}. Path={chroma_path}. KB={kb}")

if __name__ == "__main__":
    main()
