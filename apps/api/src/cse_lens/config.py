"""Settings read from the environment (see .env.example at the repo root)."""

from functools import lru_cache
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    environment: Literal["local", "test", "preview", "staging", "production"] = "local"

    database_url: str = "postgresql+psycopg://cselens:cselens@localhost:5432/cselens"
    redis_url: str = "redis://localhost:6379/0"

    # Comma-separated list of origins allowed to call the API from a browser.
    cors_origins: str = "http://localhost:3000"

    # Data source (docs/decisions.md #6)
    data_source: Literal["cse_web"] = "cse_web"
    cse_base_url: str = "https://www.cse.lk/api/"
    cse_cdn_url: str = "https://cdn.cse.lk/"
    cse_min_interval_s: float = Field(default=1.5, ge=0)
    cse_timeout_s: float = 20.0
    cse_max_retries: int = 3
    cse_user_agent: str = "CSE-Lens/0.1 (research app; polite polling)"

    # Object storage for filing PDFs: "local" for development, "s3" for Supabase Storage or R2.
    storage_backend: Literal["local", "s3"] = "local"
    storage_local_dir: str = "./var/storage"
    s3_endpoint_url: str | None = None
    s3_bucket: str = "filings"
    s3_access_key_id: str | None = None
    s3_secret_access_key: str | None = None
    s3_region: str = "ap-south-1"

    # Product decisions (docs/decisions.md #1, #2, #4)
    invite_only: bool = True
    signal_label_style: Literal["action", "score"] = "action"
    free_analyses_per_month: int = 10
    free_chat_messages_per_month: int = 20
    plus_price_lkr: int = 1490
    plus_analyses_per_month: int = 200
    plus_chat_messages_per_month: int = 500

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
