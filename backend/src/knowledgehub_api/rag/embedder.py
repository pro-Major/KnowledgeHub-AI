"""
RAG Step 3 — Embeddings (local via Ollama).

Model: nomic-embed-text (768 dims) running in a local Ollama daemon.
- No API key, no network egress, free.
- Ollama must be running (`ollama serve` — launchd starts it automatically
  after `brew install ollama`).

Note on nomic-embed-text: the model was trained with task prefixes
("search_document: " and "search_query: ") for best quality. LangChain's
OllamaEmbeddings doesn't add them by default. We skip them here to keep the
learning code simple — quality is still good without.
"""

from functools import lru_cache

from langchain_core.embeddings import Embeddings
from langchain_ollama import OllamaEmbeddings

from knowledgehub_api.config import settings


@lru_cache(maxsize=1)
def get_embedder() -> Embeddings:
    return OllamaEmbeddings(
        model=settings.embedding_model,
        base_url=settings.ollama_base_url,
    )


def embed_texts(texts: list[str]) -> list[list[float]]:
    """Batch-embed a list of strings. Returns one vector per input, same order."""
    return get_embedder().embed_documents(texts)


def embed_query(text: str) -> list[float]:
    """Embed a single query string."""
    return get_embedder().embed_query(text)
