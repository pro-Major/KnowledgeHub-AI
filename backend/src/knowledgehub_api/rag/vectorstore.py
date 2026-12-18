"""
RAG Step 4 — Vector storage with Chroma.

Chroma is an in-process, persistent vector DB. One directory on disk, no server.

Mental model:
- A "collection" is a bucket of chunks (think: a table).
- Each row stores (id, text, metadata, vector).
- At insert: Chroma asks our embedder to turn text -> vector.
- At search: Chroma asks our embedder to turn the query -> vector,
  then returns the k rows whose vectors are closest.

The same embedder MUST be used on insert and on search — otherwise the
vectors live in different spaces and nothing will match.
"""

from functools import lru_cache
from pathlib import Path

from langchain_chroma import Chroma
from langchain_core.documents import Document

from knowledgehub_api.config import settings
from knowledgehub_api.logging_setup import get_logger, timed
from knowledgehub_api.rag.embedder import get_embedder


log = get_logger("rag.vectorstore")


@lru_cache(maxsize=1)
def get_vectorstore() -> Chroma:
    persist_dir = Path(settings.chroma_dir).resolve()
    persist_dir.mkdir(parents=True, exist_ok=True)
    log.info(
        f"[RAG:STORE] opening Chroma collection='{settings.chroma_collection}' "
        f"dir='{persist_dir}'"
    )
    return Chroma(
        collection_name=settings.chroma_collection,
        embedding_function=get_embedder(),
        persist_directory=str(persist_dir),
    )


def add_chunks(document_id: str, chunks: list[Document]) -> list[str]:
    """
    Insert chunks for a document. Returns the IDs we assigned.
    IDs are '{document_id}:{chunk_index}' so we can delete by prefix later.
    """
    if not chunks:
        log.info(f"[RAG:STORE] no chunks to add for document_id={document_id}")
        return []
    ids = [f"{document_id}:{c.metadata.get('chunk_index', i)}" for i, c in enumerate(chunks)]

    # Stamp document_id into metadata so we can filter by it at query time.
    for c in chunks:
        c.metadata["document_id"] = document_id

    log.info(
        f"[RAG:STORE] adding {len(chunks)} chunk(s) to Chroma "
        f"(document_id={document_id}) — this will embed each chunk"
    )
    with timed(log, "[RAG:STORE]", "Chroma.add_documents (embed + persist)"):
        returned = get_vectorstore().add_documents(documents=chunks, ids=ids)
    log.info(f"[RAG:STORE] stored {len(returned)} chunk(s)")
    # Lazy import — avoids an import cycle with retriever at module load.
    from knowledgehub_api.rag.retriever import invalidate_bm25_cache
    invalidate_bm25_cache()
    return returned


def delete_by_document(document_id: str) -> None:
    """Remove every chunk that belongs to a document."""
    log.info(f"[RAG:STORE] delete chunks where document_id={document_id}")
    get_vectorstore().delete(where={"document_id": document_id})
    from knowledgehub_api.rag.retriever import invalidate_bm25_cache
    invalidate_bm25_cache()


def count_chunks(document_id: str | None = None) -> int:
    """Count chunks, optionally scoped to one document."""
    store = get_vectorstore()
    if document_id is None:
        return store._collection.count()  # chroma exposes count() on raw collection
    got = store._collection.get(where={"document_id": document_id}, include=[])
    return len(got.get("ids", []))


def list_chunks(document_id: str) -> list[dict]:
    """Return the stored rows for one document (no vectors, for readability)."""
    got = get_vectorstore()._collection.get(
        where={"document_id": document_id},
        include=["documents", "metadatas"],
    )
    rows = []
    for i, cid in enumerate(got.get("ids", [])):
        rows.append(
            {
                "id": cid,
                "text": got["documents"][i],
                "metadata": got["metadatas"][i],
            }
        )
    rows.sort(key=lambda r: r["metadata"].get("chunk_index", 0))
    return rows
