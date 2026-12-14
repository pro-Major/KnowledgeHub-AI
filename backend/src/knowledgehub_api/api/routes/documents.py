import uuid
from datetime import datetime
from typing import Any

from fastapi import (
    APIRouter,
    BackgroundTasks,
    Depends,
    HTTPException,
    UploadFile,
    status,
)
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from knowledgehub_api.config import settings
from knowledgehub_api.db import get_session
from knowledgehub_api.logging_setup import get_logger
from knowledgehub_api.models import DocStatus, Document
from knowledgehub_api.rag.embedder import embed_texts
from knowledgehub_api.rag.ingest import ingest_document
from knowledgehub_api.rag.loader import load_document
from knowledgehub_api.rag.splitter import split_documents
from knowledgehub_api.rag.vectorstore import (
    delete_by_document,
    list_chunks,
)
from knowledgehub_api.storage import delete_file, save_bytes


log = get_logger("api.documents")

router = APIRouter(prefix="/documents", tags=["documents"])

ALLOWED_TYPES = {
    "application/pdf",
    "text/plain",
    "text/markdown",
    "application/json",
    "text/csv",
}


class DocumentOut(BaseModel):
    id: uuid.UUID
    filename: str
    content_type: str
    size_bytes: int
    created_at: datetime
    status: str
    num_chunks: int | None = None
    error: str | None = None
    ingested_at: datetime | None = None

    model_config = {"from_attributes": True}


class StoredChunk(BaseModel):
    id: str
    text: str
    metadata: dict[str, Any]


class StoredChunksOut(BaseModel):
    document_id: uuid.UUID
    num_chunks: int
    chunks: list[StoredChunk]


class LoadedChunk(BaseModel):
    page_content: str
    metadata: dict[str, Any]


class LoadedDocument(BaseModel):
    document_id: uuid.UUID
    filename: str
    num_documents: int
    total_chars: int
    documents: list[LoadedChunk]


class ChunkedDocument(BaseModel):
    document_id: uuid.UUID
    filename: str
    num_chunks: int
    chunk_size: int
    chunk_overlap: int
    chunks: list[LoadedChunk]


class EmbeddedChunkPreview(BaseModel):
    chunk_index: int
    source: str | None
    page: int | None
    text_preview: str
    vector_dims: int
    vector_head: list[float]


class EmbeddedDocument(BaseModel):
    document_id: uuid.UUID
    filename: str
    num_chunks: int
    embedding_model: str
    vector_dims: int
    chunks: list[EmbeddedChunkPreview]


@router.get("", response_model=list[DocumentOut])
async def list_documents(
    session: AsyncSession = Depends(get_session),
) -> list[Document]:
    result = await session.execute(
        select(Document).order_by(Document.created_at.desc())
    )
    return list(result.scalars().all())


@router.get("/{doc_id}", response_model=DocumentOut)
async def get_document(
    doc_id: uuid.UUID,
    session: AsyncSession = Depends(get_session),
) -> Document:
    """Fetch one document — useful for polling status while ingestion runs."""
    doc = await session.get(Document, doc_id)
    if doc is None:
        raise HTTPException(status_code=404, detail="Not found")
    return doc


@router.post(
    "", response_model=DocumentOut, status_code=status.HTTP_202_ACCEPTED
)
async def upload_document(
    file: UploadFile,
    background_tasks: BackgroundTasks,
    session: AsyncSession = Depends(get_session),
) -> Document:
    """
    Fast path — returns as soon as the file is on disk and the row is created.
    Actual load/split/embed/store happens in a background task.
    Poll GET /api/documents/{id} to watch `status` move pending -> processing -> ready.
    """
    if file.content_type not in ALLOWED_TYPES:
        raise HTTPException(
            status_code=415,
            detail=f"Unsupported file type: {file.content_type}",
        )

    data = await file.read()
    if len(data) == 0:
        raise HTTPException(status_code=400, detail="Empty file")
    if len(data) > settings.max_upload_bytes:
        raise HTTPException(
            status_code=413,
            detail=f"File exceeds {settings.max_upload_bytes} bytes",
        )

    log.info(
        f"[API] POST /api/documents filename='{file.filename}' "
        f"type='{file.content_type}' size={len(data)}B"
    )
    path, doc_id = save_bytes(file.filename or "document", data)
    log.info(f"[API] saved to disk: {path}  (document_id={doc_id})")

    doc = Document(
        id=doc_id,
        filename=file.filename or "document",
        content_type=file.content_type,
        size_bytes=len(data),
        storage_path=str(path),
        status=DocStatus.PENDING,
    )
    session.add(doc)
    await session.commit()
    await session.refresh(doc)

    # Schedule the heavy work. Runs after the response is sent.
    background_tasks.add_task(ingest_document, doc.id)
    log.info(f"[API] queued background ingest for document_id={doc.id}")

    return doc


@router.post("/{doc_id}/reingest", response_model=DocumentOut)
async def reingest_document(
    doc_id: uuid.UUID,
    background_tasks: BackgroundTasks,
    session: AsyncSession = Depends(get_session),
) -> Document:
    """Re-run the pipeline for an existing document (retry a FAILED one, or bust cache)."""
    doc = await session.get(Document, doc_id)
    if doc is None:
        raise HTTPException(status_code=404, detail="Not found")
    doc.status = DocStatus.PENDING
    doc.error = None
    await session.commit()
    await session.refresh(doc)
    background_tasks.add_task(ingest_document, doc.id)
    log.info(f"[API] queued background re-ingest for document_id={doc.id}")
    return doc


@router.get("/{doc_id}/loaded", response_model=LoadedDocument)
async def preview_loaded_document(
    doc_id: uuid.UUID,
    preview_chars: int = 400,
    session: AsyncSession = Depends(get_session),
) -> LoadedDocument:
    doc = await session.get(Document, doc_id)
    if doc is None:
        raise HTTPException(status_code=404, detail="Not found")
    loaded = load_document(doc.storage_path, source_name=doc.filename)
    total_chars = sum(len(d.page_content) for d in loaded)
    return LoadedDocument(
        document_id=doc.id,
        filename=doc.filename,
        num_documents=len(loaded),
        total_chars=total_chars,
        documents=[
            LoadedChunk(page_content=d.page_content[:preview_chars], metadata=d.metadata)
            for d in loaded
        ],
    )


@router.get("/{doc_id}/chunks", response_model=ChunkedDocument)
async def preview_chunks(
    doc_id: uuid.UUID,
    chunk_size: int = 800,
    chunk_overlap: int = 120,
    preview_chars: int = 300,
    session: AsyncSession = Depends(get_session),
) -> ChunkedDocument:
    doc = await session.get(Document, doc_id)
    if doc is None:
        raise HTTPException(status_code=404, detail="Not found")
    loaded = load_document(doc.storage_path, source_name=doc.filename)
    chunks = split_documents(loaded, chunk_size=chunk_size, chunk_overlap=chunk_overlap)
    return ChunkedDocument(
        document_id=doc.id,
        filename=doc.filename,
        num_chunks=len(chunks),
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        chunks=[
            LoadedChunk(page_content=c.page_content[:preview_chars], metadata=c.metadata)
            for c in chunks
        ],
    )


@router.get("/{doc_id}/embeddings", response_model=EmbeddedDocument)
async def preview_embeddings(
    doc_id: uuid.UUID,
    chunk_size: int = 800,
    chunk_overlap: int = 120,
    limit: int = 3,
    session: AsyncSession = Depends(get_session),
) -> EmbeddedDocument:
    doc = await session.get(Document, doc_id)
    if doc is None:
        raise HTTPException(status_code=404, detail="Not found")
    loaded = load_document(doc.storage_path, source_name=doc.filename)
    chunks = split_documents(loaded, chunk_size=chunk_size, chunk_overlap=chunk_overlap)
    to_embed = chunks[:limit]
    try:
        vectors = embed_texts([c.page_content for c in to_embed])
    except Exception as e:
        raise HTTPException(
            status_code=503,
            detail=f"Embedding failed (is Ollama running?): {e}",
        )
    dims = len(vectors[0]) if vectors else 0
    return EmbeddedDocument(
        document_id=doc.id,
        filename=doc.filename,
        num_chunks=len(chunks),
        embedding_model=settings.embedding_model,
        vector_dims=dims,
        chunks=[
            EmbeddedChunkPreview(
                chunk_index=c.metadata.get("chunk_index"),
                source=c.metadata.get("source"),
                page=c.metadata.get("page"),
                text_preview=c.page_content[:200],
                vector_dims=len(v),
                vector_head=v[:8],
            )
            for c, v in zip(to_embed, vectors)
        ],
    )


@router.get("/{doc_id}/stored", response_model=StoredChunksOut)
async def list_stored_chunks(
    doc_id: uuid.UUID,
    session: AsyncSession = Depends(get_session),
) -> StoredChunksOut:
    doc = await session.get(Document, doc_id)
    if doc is None:
        raise HTTPException(status_code=404, detail="Not found")
    rows = list_chunks(str(doc.id))
    return StoredChunksOut(
        document_id=doc.id,
        num_chunks=len(rows),
        chunks=[StoredChunk(**r) for r in rows],
    )


@router.delete("/{doc_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_document(
    doc_id: uuid.UUID,
    session: AsyncSession = Depends(get_session),
) -> None:
    doc = await session.get(Document, doc_id)
    if doc is None:
        raise HTTPException(status_code=404, detail="Not found")
    delete_by_document(str(doc.id))
    delete_file(doc.storage_path)
    await session.delete(doc)
    await session.commit()
