"""Application configuration loaded from environment / root .env file."""

from functools import lru_cache
from pathlib import Path
from typing import List

from pydantic_settings import BaseSettings, SettingsConfigDict

# Resolve repository root so backend picks up the root .env file automatically.
BACKEND_DIR = Path(__file__).resolve().parent.parent
REPO_ROOT = BACKEND_DIR.parent
DEFAULT_SQLITE_URL = f"sqlite:///{(BACKEND_DIR / 'modelpit.db').as_posix()}"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(REPO_ROOT / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # Database
    database_url: str = ""

    # AI Provider API Keys
    groq_api_key: str = ""
    openai_api_key: str = ""
    anthropic_api_key: str = ""
    google_api_key: str = ""
    coinbase_api_key: str = ""

    # Primary Day 3 model configuration (pinned identifier on Groq)
    modelpit_primary_model: str = "openai/gpt-oss-120b"
    modelpit_primary_provider: str = "groq"

    # Price feed
    coingecko_api_key: str = ""

    # Cron & scheduler
    cron_secret: str = ""
    enable_scheduler: bool = True
    snapshot_interval_hours: int = 4

    # CORS
    frontend_origins: str = "http://localhost:3000,http://127.0.0.1:3000"

    @property
    def effective_database_url(self) -> str:
        url = self.database_url.strip()
        if not url:
            return DEFAULT_SQLITE_URL
        # Render / Heroku style postgres:// URLs -> psycopg v3 driver
        if url.startswith("postgres://"):
            return url.replace("postgres://", "postgresql+psycopg://", 1)
        if url.startswith("postgresql://") and "+psycopg" not in url:
            return url.replace("postgresql://", "postgresql+psycopg://", 1)
        return url

    @property
    def cors_origins(self) -> List[str]:
        return [o.strip() for o in self.frontend_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
