from pydantic import PostgresDsn
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "KnowledgeHub AI API"
    environment: str = "development"
    cors_origins: list[str] = [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ]

    database_url: PostgresDsn = PostgresDsn(
        "postgresql+asyncpg://knowledgehub:knowledgehub@localhost:5432/knowledgehub"
    )
    db_echo: bool = False

    anthropic_api_key: str | None = None
    openai_api_key: str | None = None
    gemini_api_key: str | None = None
    chat_model: str = "gemini-2.5-flash"
    chat_temperature: float = 0.2

    # Local embeddings via Ollama
    ollama_base_url: str = "http://127.0.0.1:11434"
    embedding_model: str = "nomic-embed-text"
    embedding_dims: int = 768

    storage_dir: str = "storage/documents"
    max_upload_bytes: int = 25 * 1024 * 1024  # 25 MB

    # Chroma vector store (local, persistent)
    chroma_dir: str = "storage/chroma"
    chroma_collection: str = "documents"

    # Celery / Redis
    celery_broker_url: str = "redis://127.0.0.1:6379/0"
    celery_result_backend: str = "redis://127.0.0.1:6379/1"

    # Retrieval: "vector" | "bm25" | "hybrid"
    retrieval_mode: str = "hybrid"
    rrf_k: int = 60  # RRF constant; 60 is the classical default

    @property
    def sync_database_url(self) -> str:
        """psycopg-compatible URL for Alembic (sync driver)."""
        return str(self.database_url).replace("+asyncpg", "")


settings = Settings()
