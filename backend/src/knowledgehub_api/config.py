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

    @property
    def sync_database_url(self) -> str:
        """psycopg-compatible URL for Alembic (sync driver)."""
        return str(self.database_url).replace("+asyncpg", "")


settings = Settings()
