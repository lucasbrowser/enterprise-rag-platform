from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


def to_camel(value: str) -> str:
    first, *rest = value.split("_")
    return first + "".join(part.capitalize() for part in rest)


class SearchRequest(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    tenant_id: UUID
    query: str = Field(min_length=1, max_length=2000)
    document_ids: list[UUID] | None = Field(default=None, max_length=100)
    content_types: list[Literal["application/pdf", "text/plain"]] | None = Field(
        default=None, max_length=2
    )
    top_k: int = Field(default=5, ge=1, le=50)
    threshold: float = Field(default=0.0, ge=-1.0, le=1.0)


class SearchResult(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    chunk_id: UUID
    document_id: UUID
    document_version_id: str
    document_name: str
    page_number: int | None
    chunk_index: int
    content: str
    similarity_score: float


class SearchResponse(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    results: list[SearchResult]
    elapsed_ms: float
    embedding_elapsed_ms: float
    database_elapsed_ms: float
