from datetime import UTC, datetime
from uuid import uuid4

from fastapi.testclient import TestClient

from app.core import security
from app.core.config import Settings
from app.main import app


def test_internal_api_requires_service_token(monkeypatch) -> None:
    monkeypatch.setattr(
        security, "get_settings", lambda: Settings(internal_service_token="expected")
    )
    client = TestClient(app)

    assert client.get(f"/internal/v1/ingestion/jobs/{uuid4()}").status_code == 401
    assert (
        client.get(
            f"/internal/v1/ingestion/jobs/{uuid4()}", headers={"Authorization": "Bearer wrong"}
        ).status_code
        == 401
    )


def test_internal_api_returns_tenant_scoped_job_metadata(monkeypatch) -> None:
    job_id = uuid4()
    tenant_id = uuid4()
    document_id = uuid4()
    monkeypatch.setattr(
        security, "get_settings", lambda: Settings(internal_service_token="expected")
    )
    monkeypatch.setattr(
        "app.api.ingestion.ingestion_jobs.get_job",
        lambda requested_id: {
            "id": job_id,
            "tenant_id": tenant_id,
            "document_id": document_id,
            "version_number": 1,
            "status": "PENDING",
            "attempts": 0,
            "created_at": datetime.now(UTC),
            "updated_at": datetime.now(UTC),
            "started_at": None,
            "finished_at": None,
            "duration_ms": None,
            "page_count": None,
            "chunk_count": None,
            "embedding_model": None,
            "last_error": None,
        },
    )
    client = TestClient(app)

    response = client.get(
        f"/internal/v1/ingestion/jobs/{job_id}", headers={"Authorization": "Bearer expected"}
    )

    assert response.status_code == 200
    assert response.json()["tenant_id"] == str(tenant_id)
    assert response.json()["document_id"] == str(document_id)
