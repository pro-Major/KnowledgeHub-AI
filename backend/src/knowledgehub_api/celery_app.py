"""
Celery application.

Workers run in a SEPARATE process from uvicorn. They don't share memory,
don't share DB sessions, don't share the Chroma client — each worker
process builds its own on first use (via our existing factory functions).

Start the worker with:
    uv run celery -A knowledgehub_api.celery_app worker --loglevel=info
"""

from celery import Celery

from knowledgehub_api.config import settings


celery_app = Celery(
    "knowledgehub",
    broker=settings.celery_broker_url,
    backend=settings.celery_result_backend,
    include=["knowledgehub_api.tasks"],
)

celery_app.conf.update(
    task_acks_late=True,
    task_reject_on_worker_lost=True,
    worker_prefetch_multiplier=1,
    task_track_started=True,
    result_expires=3600,
)
