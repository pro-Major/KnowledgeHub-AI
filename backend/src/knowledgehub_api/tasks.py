"""
Celery tasks.

Celery tasks are sync. Our ingestion pipeline is async (SQLAlchemy async
session), so each task wraps `asyncio.run(...)` around the async worker.
That's fine: one task = one short-lived event loop in the worker process.
"""

import asyncio
import uuid

from knowledgehub_api.celery_app import celery_app
from knowledgehub_api.logging_setup import get_logger
from knowledgehub_api.rag.ingest import ingest_document


log = get_logger("tasks")


@celery_app.task(name="knowledgehub.ingest_document")
def ingest_document_task(doc_id: str) -> None:
    log.info(f"[CELERY] ingest task received document_id={doc_id}")
    asyncio.run(ingest_document(uuid.UUID(doc_id)))
