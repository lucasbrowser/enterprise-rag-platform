from enum import StrEnum
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.search.models import SearchResult


def to_camel(value: str) -> str:
    first, *rest = value.split("_")
    return first + "".join(part.capitalize() for part in rest)


class RagStatus(StrEnum):
    ANSWERED = "ANSWERED"
    INSUFFICIENT_EVIDENCE = "INSUFFICIENT_EVIDENCE"
    NO_RESULTS = "NO_RESULTS"
    PROVIDER_UNAVAILABLE = "PROVIDER_UNAVAILABLE"
    PROCESSING_ERROR = "PROCESSING_ERROR"


class RagNodeMetric(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    node: str
    status: Literal["COMPLETED", "SKIPPED", "FAILED"]
    duration_ms: float = Field(ge=0)


class RagRequest(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    tenant_id: UUID
    question: str = Field(min_length=1, max_length=2000)
    document_ids: list[UUID] | None = Field(default=None, max_length=100)
    content_types: list[Literal["application/pdf", "text/plain"]] | None = Field(
        default=None, max_length=2
    )
    top_k: int = Field(default=5, ge=1, le=50)
    threshold: float = Field(default=0.0, ge=-1.0, le=1.0)


class RagMetrics(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    retrieval_ms: float = 0.0
    context_build_ms: float = 0.0
    generation_ms: float = 0.0
    total_ms: float = 0.0
    retrieved_source_count: int = 0
    used_source_count: int = 0
    cited_source_count: int = 0
    model: str | None = None
    prompt_version: str
    input_tokens: int | None = None
    output_tokens: int | None = None
    node_metrics: list[RagNodeMetric] = Field(default_factory=list)
    transition_count: int = 0
    retrieval_attempt_count: int = 0
    llm_call_count: int = 0
    evidence_assessment: Literal["SUFFICIENT", "INSUFFICIENT", "NO_RESULTS"] | None = None
    citation_validation: Literal["VALID", "INVALID", "NOT_RUN"] = "NOT_RUN"
    final_status: RagStatus | None = None
    failure_stage: str | None = None


class RagCitation(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    source_id: str
    chunk_id: UUID
    document_id: UUID
    document_version_id: str
    document_name: str
    page_number: int | None
    chunk_index: int
    similarity_score: float


class RagResponse(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    execution_id: UUID
    answer: str
    status: RagStatus
    citations: list[RagCitation] = Field(default_factory=list)
    metrics: RagMetrics


class GenerationPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    status: Literal["ANSWERED", "INSUFFICIENT_EVIDENCE"]
    answer: str = Field(min_length=1, max_length=12000)
    cited_source_ids: list[str] = Field(default_factory=list, max_length=50)


class ContextSource(BaseModel):
    source_id: str
    result: SearchResult
    rendered: str
