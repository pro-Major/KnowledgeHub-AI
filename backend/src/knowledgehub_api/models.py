"""SQLAlchemy models. Import here so Alembic autogenerate sees them."""

import uuid
from datetime import datetime

from sqlalchemy import BigInteger, DateTime, Integer, String, Text, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from knowledgehub_api.db import Base


# Status machine — stored as a plain string so we can evolve without
# fighting Postgres enum migrations.
class DocStatus:
    PENDING = "pending"        # row created, bytes on disk, job not started yet
    PROCESSING = "processing"  # background worker is running load/split/embed/store
    READY = "ready"            # chunks stored, searchable
    FAILED = "failed"          # ingestion errored — see `error` column


class Document(Base):
    __tablename__ = "documents"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    filename: Mapped[str] = mapped_column(String(512), nullable=False)
    content_type: Mapped[str] = mapped_column(String(128), nullable=False)
    size_bytes: Mapped[int] = mapped_column(BigInteger, nullable=False)
    storage_path: Mapped[str] = mapped_column(String(1024), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    # Ingestion state
    status: Mapped[str] = mapped_column(
        String(32), nullable=False, default=DocStatus.PENDING, server_default=DocStatus.PENDING
    )
    num_chunks: Mapped[int | None] = mapped_column(Integer, nullable=True)
    error: Mapped[str | None] = mapped_column(Text, nullable=True)
    ingested_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )


__all__ = ["Base", "Document", "DocStatus"]
