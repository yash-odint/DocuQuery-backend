from functools import lru_cache
from typing import Literal

from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """All runtime configuration, loaded from environment variables / `.env`."""

    # --- App ---
    app_name: str = "DocuQuery"
    environment: Literal["development", "staging", "production"] = "development"

    # --- Logging ---
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = "INFO"
    log_format: Literal["text", "json"] = "text"

    # --- Uploads ---
    max_upload_bytes: int = Field(default=10 * 1024 * 1024, gt=0)

    # --- Chunking ---
    chunk_size: int = Field(default=800, gt=0)
    chunk_overlap: int = Field(default=150, ge=0)

    # --- Providers (selected by name; see app/providers/factory.py) ---
    embedder: Literal["hashing", "minilm"] = "hashing"
    embedding_dimension: int = Field(default=1024, gt=0)
    vector_store: Literal["memory"] = "memory"
    llm_provider: Literal["fake"] = "fake"

    # --- Retrieval ---
    top_k: int = Field(default=4, ge=1, le=50)
    min_similarity: float | None = Field(default=None, ge=0.0, le=1.0)

    # --- Sessions ---
    session_ttl_seconds: int = Field(default=60 * 60, gt=0)
    cleanup_interval_seconds: int = Field(default=5 * 60, gt=0)

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="forbid",
    )

    @model_validator(mode="after")
    def _overlap_smaller_than_chunk(self) -> "Settings":
        if self.chunk_overlap >= self.chunk_size:
            raise ValueError("chunk_overlap must be smaller than chunk_size")
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()
