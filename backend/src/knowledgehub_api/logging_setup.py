"""
Structured logging for the RAG pipeline.

Every stage logs with a consistent tag so you can visually trace a request:

    [RAG:LOAD]     loader read the file
    [RAG:SPLIT]    splitter produced chunks
    [RAG:EMBED]    embedder created vectors
    [RAG:STORE]    vector store persisted chunks
    [RAG:RETRIEVE] retriever returned top-k hits
    [RAG:PROMPT]   chain built the grounding prompt
    [RAG:LLM]      LLM responded
"""

import logging
import sys
import time
from contextlib import contextmanager


LOG_FORMAT = "%(asctime)s | %(levelname)-5s | %(name)-30s | %(message)s"
DATE_FORMAT = "%H:%M:%S"


def configure_logging(level: int = logging.INFO) -> None:
    root = logging.getLogger()
    # Avoid duplicate handlers if reload re-imports this module.
    if any(getattr(h, "_khub", False) for h in root.handlers):
        return

    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(logging.Formatter(LOG_FORMAT, DATE_FORMAT))
    handler._khub = True  # type: ignore[attr-defined]
    root.addHandler(handler)
    root.setLevel(level)

    # Quiet the noisy libraries.
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("httpcore").setLevel(logging.WARNING)
    logging.getLogger("chromadb").setLevel(logging.WARNING)
    logging.getLogger("urllib3").setLevel(logging.WARNING)


def get_logger(name: str) -> logging.Logger:
    return logging.getLogger(name)


@contextmanager
def timed(logger: logging.Logger, tag: str, message: str):
    """Log 'start → done in Xms' for a block."""
    logger.info(f"{tag} {message}")
    t0 = time.perf_counter()
    try:
        yield
    finally:
        dt_ms = (time.perf_counter() - t0) * 1000
        logger.info(f"{tag} done in {dt_ms:.1f}ms")
