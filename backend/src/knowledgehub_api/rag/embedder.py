"""
RAG Step 3 — Embeddings (local via Ollama).
"""

from functools import lru_cache

from langchain_core.embeddings import Embeddings
from langchain_ollama import OllamaEmbeddings

from knowledgehub_api.config import settings
from knowledgehub_api.logging_setup import get_logger, timed


log = get_logger("rag.embedder")


@lru_cache(maxsize=1)
def get_embedder() -> Embeddings:
    log.info(
        f"[RAG:EMBED] init model='{settings.embedding_model}' "
        f"base_url='{settings.ollama_base_url}'"
    )
    return OllamaEmbeddings(
        model=settings.embedding_model,
        base_url=settings.ollama_base_url,
    )


def embed_texts(texts: list[str]) -> list[list[float]]:
    log.info(f"[RAG:EMBED] batch embed_documents n={len(texts)}")
    with timed(log, "[RAG:EMBED]", f"calling Ollama for {len(texts)} text(s)"):
        vectors = get_embedder().embed_documents(texts)
    dims = len(vectors[0]) if vectors else 0
    log.info(f"[RAG:EMBED] produced {len(vectors)} vector(s) dims={dims}")
    return vectors


def embed_query(text: str) -> list[float]:
    log.info(f"[RAG:EMBED] embed_query len={len(text)}")
    with timed(log, "[RAG:EMBED]", "calling Ollama for query"):
        vector = get_embedder().embed_query(text)
    log.info(f"[RAG:EMBED] query vector dims={len(vector)}")
    return vector
