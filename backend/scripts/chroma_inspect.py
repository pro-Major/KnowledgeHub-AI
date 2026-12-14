"""
Quick inspector for the local Chroma store.

Usage (from backend/):
    uv run python scripts/chroma_inspect.py                 # list everything
    uv run python scripts/chroma_inspect.py <source.pdf>    # chunks for one file
"""

import sys
from pathlib import Path

import chromadb


def main() -> None:
    client = chromadb.PersistentClient(path=str(Path("storage/chroma").resolve()))
    col = client.get_or_create_collection("documents")

    if len(sys.argv) > 1:
        source = sys.argv[1]
        got = col.get(where={"source": source}, include=["documents", "metadatas"])
        print(f"source='{source}' chunks={len(got['ids'])}")
        for i, cid in enumerate(got["ids"]):
            meta = got["metadatas"][i]
            text = got["documents"][i][:120].replace("\n", " ")
            print(f"  {cid}  page={meta.get('page')} ci={meta.get('chunk_index')}")
            print(f"    {text}...")
        return

    print(f"collection='documents'  total_chunks={col.count()}")
    # Group by source for a readable overview.
    got = col.get(include=["metadatas"])
    by_source: dict[str, int] = {}
    for m in got["metadatas"]:
        by_source[m.get("source", "?")] = by_source.get(m.get("source", "?"), 0) + 1
    for src, n in sorted(by_source.items(), key=lambda x: -x[1]):
        print(f"  {n:>4}  {src}")


if __name__ == "__main__":
    main()
