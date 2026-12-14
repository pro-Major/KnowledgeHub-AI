"""
RAG Step 5 — Retrieval.

Turn a user question into the top-k most relevant chunks from Chroma.
The vector store knows how to embed the query (same embedder as on insert).
"""

from dataclasses import dataclass
from typing import Any

from knowledgehub_api.rag.vectorstore import get_vectorstore


@dataclass
class RetrievedChunk:
    text: str
    metadata: dict[str, Any]
    score: float  # lower = closer (Chroma returns distance)


def retrieve(query: str, k: int = 4) -> list[RetrievedChunk]:
    """
    Nearest-neighbor search over all stored chunks.
    Returns the top-k chunks ordered by similarity (closest first).
    """
    hits = get_vectorstore().similarity_search_with_score(query, k=k)
    return [
        RetrievedChunk(text=doc.page_content, metadata=doc.metadata, score=score)
        for doc, score in hits
    ]
