import logging

from fastapi import APIRouter, Depends, HTTPException, status
from openai import APIError
from psycopg import Error as PostgresError

from app.core.security import require_internal_service
from app.ingestion.embeddings.provider import EmbeddingUnavailable
from app.search.models import SearchRequest, SearchResponse
from app.search.service import SemanticSearchService

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/internal/v1/search", tags=["internal-search"])


@router.post("", response_model=SearchResponse, response_model_by_alias=True)
def semantic_search(
    request: SearchRequest,
    _: None = Depends(require_internal_service),
) -> SearchResponse:
    try:
        return SemanticSearchService().search(
            request.tenant_id,
            request.query,
            request.document_ids,
            request.content_types,
            request.top_k,
            request.threshold,
        )
    except (EmbeddingUnavailable, APIError) as error:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Semantic search is temporarily unavailable.",
            headers={"Retry-After": "2"},
        ) from error
    except PostgresError as error:
        logger.error("Semantic search database failure error_type=%s", type(error).__name__)
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Semantic search is temporarily unavailable.",
            headers={"Retry-After": "2"},
        ) from error
