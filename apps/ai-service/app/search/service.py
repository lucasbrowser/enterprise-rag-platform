import time
from uuid import UUID

from app.search.embedding import QueryEmbeddingService
from app.search.models import SearchResponse
from app.search.repository import VectorSearchRepository


class SemanticSearchService:
    def __init__(
        self,
        embedding_service: QueryEmbeddingService | None = None,
        repository: VectorSearchRepository | None = None,
    ) -> None:
        self.embedding_service = embedding_service or QueryEmbeddingService()
        self.repository = repository or VectorSearchRepository()

    def search(
        self,
        tenant_id: UUID,
        query: str,
        document_ids: list[UUID] | None,
        content_types: list[str] | None,
        top_k: int,
        threshold: float,
    ) -> SearchResponse:
        started = time.perf_counter()
        embedding_started = time.perf_counter()
        vector = self.embedding_service.embed(query)
        embedding_elapsed = (time.perf_counter() - embedding_started) * 1000
        database_started = time.perf_counter()
        results = self.repository.search(
            tenant_id, vector, document_ids, content_types, top_k, threshold
        )
        database_elapsed = (time.perf_counter() - database_started) * 1000
        return SearchResponse(
            results=results,
            elapsed_ms=(time.perf_counter() - started) * 1000,
            embedding_elapsed_ms=embedding_elapsed,
            database_elapsed_ms=database_elapsed,
        )
