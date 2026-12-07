from functools import lru_cache
from typing import Literal
from urllib.parse import quote

from pydantic import AliasChoices, Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env", env_prefix="AI_", extra="ignore", populate_by_name=True
    )

    database_url: str = ""
    database_host: str = "localhost"
    database_port: int = 5432
    database_name: str = "rag"
    database_user: str = ""
    database_password: str = ""
    redis_host: str = "localhost"
    redis_port: int = 6379
    redis_password: str = ""
    internal_service_token: str = Field(
        default="", validation_alias=AliasChoices("AI_INTERNAL_SERVICE_TOKEN", "AI_SERVICE_TOKEN")
    )
    minio_endpoint: str = Field(default="http://localhost:9000", validation_alias="MINIO_ENDPOINT")
    minio_access_key: str = Field(default="", validation_alias="MINIO_ACCESS_KEY")
    minio_secret_key: str = Field(default="", validation_alias="MINIO_SECRET_KEY")
    minio_bucket: str = Field(default="documents", validation_alias="MINIO_BUCKET")
    openai_api_key: str = Field(default="", validation_alias="OPENAI_API_KEY")
    embedding_model: str = "text-embedding-3-small"
    embedding_dimensions: Literal[1536] = 1536
    embedding_timeout_seconds: float = Field(default=10.0, gt=0)
    llm_model: str = ""
    llm_timeout_seconds: float = Field(default=30.0, gt=0)
    llm_max_retries: int = Field(default=1, ge=0, le=3)
    llm_max_output_tokens: int = Field(default=800, ge=1)
    llm_temperature: float = Field(default=0.0, ge=0, le=2)
    rag_max_context_tokens: int = Field(default=6000, ge=1)
    chunk_size_tokens: int = 800
    chunk_overlap_tokens: int = 120
    max_document_bytes: int = 10 * 1024 * 1024
    max_attempts: int = 4
    stale_job_seconds: int = 900
    dispatch_stale_seconds: int = 120
    pipeline_version: str = "1"

    @property
    def redis_url(self) -> str:
        password = quote(self.redis_password, safe="")
        auth = f":{password}@" if password else ""
        return f"redis://{auth}{self.redis_host}:{self.redis_port}/0"


@lru_cache
def get_settings() -> Settings:
    return Settings()
