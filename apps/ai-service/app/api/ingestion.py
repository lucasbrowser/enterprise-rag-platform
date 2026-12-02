from datetime import datetime
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel

from app.core.security import require_internal_service
from app.repositories import ingestion_jobs
from app.workers.tasks import enqueue_job

router = APIRouter(prefix="/internal/v1/ingestion/jobs", tags=["internal-ingestion"])


class IngestionJobResponse(BaseModel):
    id: UUID
    tenant_id: UUID
    document_id: UUID
    version_number: int
    status: Literal["PENDING", "PROCESSING", "COMPLETED", "FAILED"]
    attempts: int
    created_at: datetime
    updated_at: datetime
    started_at: datetime | None
    finished_at: datetime | None
    duration_ms: int | None
    page_count: int | None
    chunk_count: int | None
    embedding_model: str | None
    last_error: str | None


class DispatchResponse(BaseModel):
    job_id: UUID
    accepted: bool
    status: Literal["PENDING", "PROCESSING", "COMPLETED", "FAILED"]


@router.post(
    "/{job_id}/dispatch", response_model=DispatchResponse, status_code=status.HTTP_202_ACCEPTED
)
def dispatch_ingestion(
    job_id: UUID,
    _: None = Depends(require_internal_service),
) -> DispatchResponse:
    job = ingestion_jobs.get_job(job_id)
    if job is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Ingestion job not found."
        )
    if job["status"] == "PENDING":
        enqueue_job(job_id)
    return DispatchResponse(job_id=job_id, accepted=True, status=job["status"])


@router.get("/{job_id}", response_model=IngestionJobResponse)
def get_ingestion_job(
    job_id: UUID,
    _: None = Depends(require_internal_service),
) -> IngestionJobResponse:
    job = ingestion_jobs.get_job(job_id)
    if job is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Ingestion job not found."
        )
    return IngestionJobResponse.model_validate(job)
