"""
RAG Step 1 — Document loading.
"""

from pathlib import Path

from langchain_community.document_loaders import PyPDFLoader, TextLoader
from langchain_core.documents import Document

from knowledgehub_api.logging_setup import get_logger, timed


log = get_logger("rag.loader")


def load_document(path: str | Path, *, source_name: str | None = None) -> list[Document]:
    p = Path(path)
    suffix = p.suffix.lower()
    display_name = source_name or p.name

    log.info(f"[RAG:LOAD] file='{display_name}' type='{suffix}' size={p.stat().st_size}B")

    if suffix == ".pdf":
        loader = PyPDFLoader(str(p))
    elif suffix in {".txt", ".md", ".json", ".csv"}:
        loader = TextLoader(str(p), encoding="utf-8")
    else:
        raise ValueError(f"Unsupported file type: {suffix}")

    with timed(log, "[RAG:LOAD]", f"extracting text from '{display_name}'"):
        docs = loader.load()

    for d in docs:
        d.metadata["source"] = display_name

    total_chars = sum(len(d.page_content) for d in docs)
    log.info(
        f"[RAG:LOAD] produced {len(docs)} Document(s), {total_chars} chars total"
    )
    return docs
