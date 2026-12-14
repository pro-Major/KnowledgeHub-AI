"""
RAG Step 5 — Retrieval.
"""

from dataclasses import dataclass
from typing import Any

from knowledgehub_api.logging_setup import get_logger, timed
from knowledgehub_api.rag.vectorstore import get_vectorstore


log = get_logger("rag.retriever")


@dataclass
class RetrievedChunk:
    text: str
    metadata: dict[str, Any]
    score: float


def retrieve(query: str, k: int = 4) -> list[RetrievedChunk]:
    log.info(f"[RAG:RETRIEVE] query='{query[:80]}' k={k}")
    with timed(log, "[RAG:RETRIEVE]", "embed query + similarity search"):
        hits = get_vectorstore().similarity_search_with_score(query, k=k)

    results = [
        RetrievedChunk(text=doc.page_content, metadata=doc.metadata, score=score)
        for doc, score in hits
    ]
    for i, r in enumerate(results):
        src = r.metadata.get("source", "?")
        page = r.metadata.get("page")
        ci = r.metadata.get("chunk_index")
        log.info(
            f"[RAG:RETRIEVE]   hit {i+1}: score={r.score:.4f} "
            f"source='{src}' page={page} chunk_index={ci}"
        )
    return results
