"""
Background ingestion worker.

Runs load -> split -> embed -> store for one document, updating the
`status` column on the Document row as it goes.

Important:
- This runs AFTER the HTTP response has been sent, so it must NOT reuse the
  request's DB session (that is already closed). It opens its own.
- Errors must be caught and recorded on the row, never raised — there is no
  caller to catch them, and uvicorn would only log them.
"""

import uuid
from datetime import datetime, timezone

from sqlalchemy import select

from knowledgehub_api.db import AsyncSessionLocal
from knowledgehub_api.logging_setup import get_logger
from knowledgehub_api.models import DocStatus, Document
from knowledgehub_api.rag.loader import load_document
from knowledgehub_api.rag.splitter import split_documents
from knowledgehub_api.rag.vectorstore import add_chunks, delete_by_document


log = get_logger("rag.ingest")


async def _set_status(
    doc_id: uuid.UUID,
    status: str,
    *,
    num_chunks: int | None = None,
    error: str | None = None,
) -> None:
    async with AsyncSessionLocal() as session:
        doc = await session.get(Document, doc_id)
        if doc is None:
            log.warning(f"[INGEST] row {doc_id} vanished during ingest")
            return
        doc.status = status
        if num_chunks is not None:
            doc.num_chunks = num_chunks
        if error is not None:
            doc.error = error
        if status == DocStatus.READY:
            doc.ingested_at = datetime.now(timezone.utc)
        await session.commit()


async def ingest_document(doc_id: uuid.UUID) -> None:
    """
    Full pipeline for one document. Called as a FastAPI BackgroundTask.
    Safe to call twice: our chunk IDs are deterministic, so re-ingest replaces
    the same rows in Chroma rather than duplicating them.
    """
    log.info(f"[INGEST] start document_id={doc_id}")

    async with AsyncSessionLocal() as session:
        doc = await session.get(Document, doc_id)
        if doc is None:
            log.warning(f"[INGEST] no such document_id={doc_id}, abort")
            return
        storage_path = doc.storage_path
        filename = doc.filename

    await _set_status(doc_id, DocStatus.PROCESSING)

    try:
        # If we're re-ingesting (retry), drop prior chunks first for safety.
        delete_by_document(str(doc_id))

        loaded = load_document(storage_path, source_name=filename)
        chunks = split_documents(loaded)
        add_chunks(str(doc_id), chunks)

        await _set_status(doc_id, DocStatus.READY, num_chunks=len(chunks))
        log.info(f"[INGEST] done document_id={doc_id} chunks={len(chunks)}")
    except Exception as e:
        log.exception(f"[INGEST] FAILED document_id={doc_id}: {e}")
        await _set_status(doc_id, DocStatus.FAILED, error=str(e))
