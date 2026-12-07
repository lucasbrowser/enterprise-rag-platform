import logging
from uuid import uuid4

from fastapi import APIRouter, Depends, status
from fastapi.responses import JSONResponse
from openai import APIError
from psycopg import Error as PostgresError

from app.core.security import require_internal_service
from app.ingestion.embeddings.provider import EmbeddingUnavailable
from app.rag.models import RagMetrics, RagRequest, RagResponse, RagStatus
from app.rag.provider import RagProviderUnavailable
from app.rag.service import RagOrchestrator

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/internal/v1/rag/answers", tags=["internal-rag"])


def _failure(status_code: int, result_status: RagStatus, message: str) -> JSONResponse:
    response = RagResponse(
        execution_id=uuid4(),
        answer=message,
        status=result_status,
        metrics=RagMetrics(prompt_version="1"),
    )
    logger.warning(
        "RAG execution unavailable",
        extra={"rag_execution_id": str(response.execution_id), "rag_status": result_status.value},
    )
    return JSONResponse(
        status_code=status_code,
        content=response.model_dump(mode="json", by_alias=True),
        headers={"Retry-After": "2"} if status_code == status.HTTP_503_SERVICE_UNAVAILABLE else {},
    )


@router.post("", response_model=RagResponse, response_model_by_alias=True)
def answer_question(
    request: RagRequest,
    _: None = Depends(require_internal_service),
) -> RagResponse | JSONResponse:
    try:
        response = RagOrchestrator().answer(request)
        if response.metrics.failure_stage:
            logger.warning(
                "RAG workflow stage failed",
                extra={
                    "rag_execution_id": str(response.execution_id),
                    "rag_status": response.status.value,
                    "rag_failure_stage": response.metrics.failure_stage,
                },
            )
            return JSONResponse(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                content=response.model_dump(mode="json", by_alias=True),
                headers={"Retry-After": "2"},
            )
        return response
    except RagProviderUnavailable as error:
        logger.warning("RAG model provider unavailable error_type=%s", type(error).__name__)
        return _failure(
            status.HTTP_503_SERVICE_UNAVAILABLE,
            RagStatus.PROVIDER_UNAVAILABLE,
            "RAG provider is temporarily unavailable.",
        )
    except (EmbeddingUnavailable, APIError) as error:
        logger.warning("RAG retrieval provider unavailable error_type=%s", type(error).__name__)
        return _failure(
            status.HTTP_503_SERVICE_UNAVAILABLE,
            RagStatus.PROVIDER_UNAVAILABLE,
            "RAG retrieval is temporarily unavailable.",
        )
    except PostgresError as error:
        logger.error("RAG retrieval database failure error_type=%s", type(error).__name__)
        return _failure(
            status.HTTP_503_SERVICE_UNAVAILABLE,
            RagStatus.PROCESSING_ERROR,
            "RAG processing is temporarily unavailable.",
        )
