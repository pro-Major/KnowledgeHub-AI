"""
RAG Step 2 — Chunking.

Turns big Documents into many small, overlapping Documents.
Each chunk inherits the parent's metadata (source, page, ...) and gains
a `chunk_index` so you can order/cite them later.
"""

from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter


# Defaults chosen for general prose. For code or tables, tune these.
DEFAULT_CHUNK_SIZE = 800
DEFAULT_CHUNK_OVERLAP = 120


def split_documents(
    docs: list[Document],
    *,
    chunk_size: int = DEFAULT_CHUNK_SIZE,
    chunk_overlap: int = DEFAULT_CHUNK_OVERLAP,
) -> list[Document]:
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        # The default list tried in order: paragraphs -> lines -> spaces -> chars.
        separators=["\n\n", "\n", " ", ""],
        length_function=len,  # measure in characters, not tokens, for simplicity
    )

    chunks = splitter.split_documents(docs)

    # Tag chunks with their order within the full document for easier debugging.
    for i, c in enumerate(chunks):
        c.metadata["chunk_index"] = i

    return chunks
