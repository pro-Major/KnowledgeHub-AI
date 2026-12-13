import uuid
from datetime import datetime
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, UploadFile, status
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from knowledgehub_api.config import settings
from knowledgehub_api.db import get_session
from knowledgehub_api.models import Document
from knowledgehub_api.rag.loader import load_document
from knowledgehub_api.storage import delete_file, save_bytes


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

    model_config = {"from_attributes": True}


class LoadedChunk(BaseModel):
    page_content: str
    metadata: dict[str, Any]


class LoadedDocument(BaseModel):
    document_id: uuid.UUID
    filename: str
    num_documents: int
    total_chars: int
    documents: list[LoadedChunk]


@router.get("", response_model=list[DocumentOut])
async def list_documents(
    session: AsyncSession = Depends(get_session),
) -> list[Document]:
    result = await session.execute(
        select(Document).order_by(Document.created_at.desc())
    )
    return list(result.scalars().all())


@router.post(
    "", response_model=DocumentOut, status_code=status.HTTP_201_CREATED
)
async def upload_document(
    file: UploadFile,
    session: AsyncSession = Depends(get_session),
) -> Document:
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

    path, doc_id = save_bytes(file.filename or "document", data)

    doc = Document(
        id=doc_id,
        filename=file.filename or "document",
        content_type=file.content_type,
        size_bytes=len(data),
        storage_path=str(path),
    )
    session.add(doc)
    await session.commit()
    await session.refresh(doc)
    return doc


@router.get("/{doc_id}/loaded", response_model=LoadedDocument)
async def preview_loaded_document(
    doc_id: uuid.UUID,
    preview_chars: int = 400,
    session: AsyncSession = Depends(get_session),
) -> LoadedDocument:
    """
    RAG Step 1 debug endpoint.
    Runs the document loader and returns what LangChain sees:
    one entry per Document (= per page, for PDFs).
    """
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
            LoadedChunk(
                page_content=d.page_content[:preview_chars],
                metadata=d.metadata,
            )
            for d in loaded
        ],
    )


@router.delete("/{doc_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_document(
    doc_id: uuid.UUID,
    session: AsyncSession = Depends(get_session),
) -> None:
    doc = await session.get(Document, doc_id)
    if doc is None:
        raise HTTPException(status_code=404, detail="Not found")
    delete_file(doc.storage_path)
    await session.delete(doc)
    await session.commit()
