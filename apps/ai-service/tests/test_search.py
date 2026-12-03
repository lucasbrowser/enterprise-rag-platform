from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from psycopg import OperationalError

from app.api import search as search_api
from app.core import security
from app.core.config import Settings
from app.ingestion.embeddings import provider as embedding_provider
from app.ingestion.embeddings.provider import EmbeddingUnavailable
from app.main import app
from app.search import evaluation
from app.search.embedding import QueryEmbeddingService
from app.search.models import SearchResponse
from app.search.repository import VectorSearchRepository


class FixedQueryProvider:
    def embed_query(self, text: str) -> list[float]:
        assert text == "meaning query"
        return [0.2] + [0.0] * 1535

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return [[0.2] + [0.0] * 1535 for _ in texts]


def test_query_embedding_reuses_dimension_checked_provider(monkeypatch) -> None:
    monkeypatch.setattr(embedding_provider, "get_settings", lambda: Settings())
    vector = QueryEmbeddingService(FixedQueryProvider()).embed("meaning query")
    assert len(vector) == 1536


def test_query_embedding_rejects_incompatible_dimensions(monkeypatch) -> None:
    monkeypatch.setattr(embedding_provider, "get_settings", lambda: Settings())
    with pytest.raises(ValueError, match="invalid dimensions or values"):
        QueryEmbeddingService(type("Bad", (), {"embed_query": lambda self, text: [0.1]})()).embed(
            "q"
        )


def test_search_api_requires_internal_service_authentication(monkeypatch) -> None:
    monkeypatch.setattr(security, "get_settings", lambda: Settings(internal_service_token="secret"))
    client = TestClient(app)
    response = client.post("/internal/v1/search", json={"tenantId": str(uuid4()), "query": "q"})
    assert response.status_code == 401


def test_search_api_uses_internal_contract_and_returns_results(monkeypatch) -> None:
    tenant_id = uuid4()
    monkeypatch.setattr(security, "get_settings", lambda: Settings(internal_service_token="secret"))

    class FakeService:
        def search(self, tenant, query, document_ids, content_types, top_k, threshold):
            assert (tenant, query, top_k, threshold) == (tenant_id, "meaning", 3, 0.25)
            assert document_ids is None and content_types is None
            return SearchResponse(
                results=[], elapsed_ms=1.5, embedding_elapsed_ms=1.0, database_elapsed_ms=0.5
            )

    monkeypatch.setattr(search_api, "SemanticSearchService", FakeService)
    response = TestClient(app).post(
        "/internal/v1/search",
        headers={"Authorization": "Bearer secret"},
        json={"tenantId": str(tenant_id), "query": "meaning", "topK": 3, "threshold": 0.25},
    )
    assert response.status_code == 200
    assert response.json() == {
        "results": [],
        "elapsedMs": 1.5,
        "embeddingElapsedMs": 1.0,
        "databaseElapsedMs": 0.5,
    }


@pytest.mark.parametrize("failure_type", ["provider", "database"])
def test_search_api_returns_retryable_error_when_dependencies_fail(
    monkeypatch, failure_type: str
) -> None:
    tenant_id = uuid4()
    monkeypatch.setattr(security, "get_settings", lambda: Settings(internal_service_token="secret"))

    class FailedService:
        def search(self, *_args):
            if failure_type == "provider":
                raise EmbeddingUnavailable("provider down")
            raise OperationalError("database down")

    monkeypatch.setattr(search_api, "SemanticSearchService", FailedService)
    response = TestClient(app).post(
        "/internal/v1/search",
        headers={"Authorization": "Bearer secret"},
        json={"tenantId": str(tenant_id), "query": "meaning"},
    )
    assert response.status_code == 503
    assert response.headers["retry-after"] == "2"


def test_vector_query_uses_mandatory_scope_and_visibility_filters(monkeypatch) -> None:
    tenant_id = uuid4()

    class FakeConnection:
        def __init__(self):
            self.sql = ""
            self.params = ()

        def __enter__(self):
            return self

        def __exit__(self, *_args):
            return False

        def transaction(self):
            return self

        def execute(self, sql, params=()):
            self.sql, self.params = sql, params
            return self

        def fetchall(self):
            return []

    connection = FakeConnection()
    monkeypatch.setattr("app.search.repository.connect", lambda: connection)
    assert VectorSearchRepository().search(tenant_id, [0.0] * 1536, None, None, 5, 0.1) == []
    assert "c.tenant_id = %s" in connection.sql
    assert "d.deleted_at IS NULL" in connection.sql
    assert "newer.version_number > c.version_number" in connection.sql
    assert "j.status = 'COMPLETED'" in connection.sql
    assert connection.params[1] == tenant_id
    assert connection.params[2:6] == (None, None, None, None)


def test_retrieval_metrics_cover_precision_recall_mrr_and_hit_rate() -> None:
    ranked = ["chunk-b", "chunk-a", "chunk-c"]
    expected = {"chunk-a", "chunk-c"}
    assert evaluation.precision_at_k(ranked, expected, 2) == 0.5
    assert evaluation.recall_at_k(ranked, expected, 2) == 0.5
    assert evaluation.reciprocal_rank(ranked, expected) == 0.5
    assert evaluation.hit_rate_at_k(ranked, expected, 1) == 0.0
    assert evaluation.hit_rate_at_k(ranked, expected, 2) == 1.0
