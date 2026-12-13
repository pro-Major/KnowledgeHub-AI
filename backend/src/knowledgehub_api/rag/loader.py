"""
RAG Step 1 — Document loading.

Turns a file on disk into a list of LangChain `Document` objects:

    Document(page_content="...", metadata={"source": ..., "page": ...})

Every downstream step (splitting, embedding, retrieval) consumes this shape.
"""

from pathlib import Path

from langchain_community.document_loaders import PyPDFLoader, TextLoader
from langchain_core.documents import Document


def load_document(path: str | Path, *, source_name: str | None = None) -> list[Document]:
    """
    Load a file and return its content as LangChain Documents.

    - PDFs  -> one Document per page (via pypdf)
    - .txt / .md / .json / .csv -> one Document for the whole file
    """
    p = Path(path)
    suffix = p.suffix.lower()

    if suffix == ".pdf":
        loader = PyPDFLoader(str(p))
    elif suffix in {".txt", ".md", ".json", ".csv"}:
        loader = TextLoader(str(p), encoding="utf-8")
    else:
        raise ValueError(f"Unsupported file type: {suffix}")

    docs = loader.load()

    # Overwrite the loader's default "source" (full path on disk) with the
    # original filename, so metadata is user-friendly.
    display_name = source_name or p.name
    for d in docs:
        d.metadata["source"] = display_name

    return docs
