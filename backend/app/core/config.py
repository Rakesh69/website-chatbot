from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parents[2]
SAMPLE_DIR = BACKEND_DIR / "sample-site"
INSECURE_JWT_SECRETS = frozenset(
    {
        "change-me",
        "change-me-in-production",
        "secret",
        "jwt-secret",
    }
)


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(BACKEND_DIR.parent / ".env", BACKEND_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "Website Chatbot API"
    environment: Literal["development", "test", "production"] = "development"
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR"] = "INFO"
    # The snippet is embedded on other sites. Auth is a bearer token, not a cookie.
    cors_origins: list[str] = ["*"]

    database_url: str = "postgresql+psycopg://postgres:postgres@localhost:5435/website_chatbot"

    jwt_secret: str = "change-me-in-production"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = Field(default=60 * 12, gt=0)
    allow_registration: bool = True

    llm_provider: Literal["openai", "demo"] = "demo"
    embedding_provider: Literal["openai", "demo"] = "demo"
    openai_api_key: str | None = None
    openai_chat_model: str = "gpt-4o-mini"
    openai_embedding_model: str = "text-embedding-3-small"
    # passages.embedding is vector(384). Changing this needs a migration.
    embedding_dimensions: int = Field(default=384, ge=8, le=2000)
    llm_timeout_seconds: float = Field(default=45.0, gt=0)

    chunk_size: int = Field(default=800, gt=0)
    chunk_overlap: int = Field(default=100, ge=0)
    retrieval_top_k: int = Field(default=4, ge=1, le=10)
    min_similarity: float = Field(default=0.18, ge=0.0, le=1.0)

    crawl_timeout_seconds: float = Field(default=12.0, gt=0)
    crawl_user_agent: str = "WebsiteChatbot/1.0"
    crawl_max_bytes: int = Field(default=1_500_000, gt=1000)
    crawl_allow_private: bool = False
    widget_rate_limit: int = Field(default=30, ge=1, le=300)
    # Sign-in and sign-up attempts allowed per address each minute.
    auth_rate_limit: int = Field(default=10, ge=1, le=300)

    @field_validator("database_url")
    @classmethod
    def _use_psycopg3_driver(cls, value: str) -> str:
        for prefix in ("postgresql://", "postgres://"):
            if value.startswith(prefix):
                return "postgresql+psycopg://" + value[len(prefix) :]
        return value

    @model_validator(mode="after")
    def _validate(self) -> Settings:
        if self.chunk_overlap >= self.chunk_size:
            raise ValueError("CHUNK_OVERLAP must be smaller than CHUNK_SIZE")
        if self.environment == "production" and self.jwt_secret.strip() in INSECURE_JWT_SECRETS:
            raise ValueError("JWT_SECRET must be a strong unique value in production")
        if self.environment == "production" and len(self.jwt_secret.strip()) < 32:
            raise ValueError("JWT_SECRET must be at least 32 characters in production")
        if self.embedding_provider == "openai" and self.embedding_dimensions != 384:
            raise ValueError("EMBEDDING_DIMENSIONS must stay 384 unless you add a migration")
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()
