"""
RAG Step 2 — Chunking.
"""

from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter

from knowledgehub_api.logging_setup import get_logger, timed


log = get_logger("rag.splitter")


DEFAULT_CHUNK_SIZE = 800
DEFAULT_CHUNK_OVERLAP = 120


def split_documents(
    docs: list[Document],
    *,
    chunk_size: int = DEFAULT_CHUNK_SIZE,
    chunk_overlap: int = DEFAULT_CHUNK_OVERLAP,
) -> list[Document]:
    log.info(
        f"[RAG:SPLIT] input={len(docs)} Document(s) "
        f"chunk_size={chunk_size} overlap={chunk_overlap}"
    )
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        separators=["\n\n", "\n", " ", ""],
        length_function=len,
    )

    with timed(log, "[RAG:SPLIT]", "running RecursiveCharacterTextSplitter"):
        chunks = splitter.split_documents(docs)

    for i, c in enumerate(chunks):
        c.metadata["chunk_index"] = i

    avg = (sum(len(c.page_content) for c in chunks) / len(chunks)) if chunks else 0
    log.info(f"[RAG:SPLIT] produced {len(chunks)} chunk(s), avg len={avg:.0f} chars")
    return chunks
