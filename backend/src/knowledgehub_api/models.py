"""Import all SQLAlchemy models here so Alembic autogenerate sees them."""

from knowledgehub_api.db import Base


__all__ = ["Base"]
