import hashlib
import os
from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

import pytest
from redis import Redis

from app.core.config import get_settings
from app.core.database import connect
from app.ingestion.pipeline.processor import process_ingestion
from app.integrations.object_storage import create_s3_client
from app.workers.celery_app import celery_app

pytestmark = [
    pytest.mark.integration,
    pytest.mark.skipif(
        os.getenv("RUN_INGESTION_INTEGRATION_TESTS") != "1",
        reason="Set RUN_INGESTION_INTEGRATION_TESTS=1 with local Compose dependencies.",
    ),
]


class DeterministicEmbeddings:
    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return [[0.25] + [0.0] * 1535 for _ in texts]


def test_redis_broker_is_reachable() -> None:
    settings = get_settings()
    redis_client = Redis.from_url(settings.redis_url, socket_connect_timeout=3)
    try:
        assert redis_client.ping() is True
        with celery_app.connection_for_write() as connection:
            connection.ensure_connection(max_retries=0)
    finally:
        redis_client.close()


def test_complete_pipeline_persists_idempotent_tenant_scoped_chunks() -> None:
    settings = get_settings()
    tenant_id = uuid4()
    document_id = uuid4()
    object_key = f"integration/{tenant_id}/{document_id}/1.txt"
    job_id = uuid4()
    content = (Path(__file__).parent / "fixtures" / "sample.txt").read_bytes()
    checksum = hashlib.sha256(content).hexdigest()
    created_at = datetime.now(UTC)
    s3_client = create_s3_client()
    try:
        s3_client.put_object(
            Bucket=settings.minio_bucket, Key=object_key, Body=content, ContentType="text/plain"
        )
        with connect() as connection, connection.transaction():
            connection.execute(
                "INSERT INTO document_records (id, tenant_id, created_at) VALUES (%s, %s, %s)",
                (document_id, tenant_id, created_at),
            )
            connection.execute(
                """INSERT INTO document_versions
                   (document_id, tenant_id, version_number, file_name, content_type, size_bytes,
                    checksum_sha256, object_key, created_at, created_by)
                   VALUES (%s, %s, 1, 'sample.txt', 'text/plain', %s, %s, %s, %s,
                           'integration-test')""",
                (document_id, tenant_id, len(content), checksum, object_key, created_at),
            )
            connection.execute(
                """INSERT INTO ingestion_jobs
                   (id, tenant_id, document_id, version_number, checksum_sha256, status,
                    attempts, created_at, updated_at, next_attempt_at)
                   VALUES (%s, %s, %s, 1, %s, 'PENDING', 0, now(), now(), now())""",
                (job_id, tenant_id, document_id, checksum),
            )

        result = process_ingestion(job_id, DeterministicEmbeddings(), s3_client)
        assert result["status"] == "COMPLETED"
        assert int(result["chunk_count"]) >= 1
        rows = connect()
        try:
            job = rows.execute(
                "SELECT status, page_count, chunk_count, embedding_model "
                "FROM ingestion_jobs WHERE id = %s",
                (job_id,),
            ).fetchone()
            assert job["status"] == "COMPLETED"
            assert job["page_count"] == 1
            assert job["embedding_model"] == settings.embedding_model
            chunks = rows.execute(
                """SELECT tenant_id, document_id, version_number, chunk_index, page_number,
                          vector_dims(embedding) AS dimensions
                     FROM document_chunks WHERE document_id = %s AND tenant_id = %s""",
                (document_id, tenant_id),
            ).fetchall()
            assert chunks
            assert all(
                chunk["tenant_id"] == tenant_id and chunk["document_id"] == document_id
                for chunk in chunks
            )
            assert all(
                chunk["version_number"] == 1 and chunk["page_number"] == 1 for chunk in chunks
            )
            assert all(chunk["dimensions"] == 1536 for chunk in chunks)
            first_chunk_ids = rows.execute(
                "SELECT id FROM document_chunks WHERE document_id = %s ORDER BY chunk_index",
                (document_id,),
            ).fetchall()
        finally:
            rows.close()

        assert (
            process_ingestion(job_id, DeterministicEmbeddings(), s3_client)["status"] == "COMPLETED"
        )
        with connect() as connection:
            second_chunk_ids = connection.execute(
                "SELECT id FROM document_chunks WHERE document_id = %s ORDER BY chunk_index",
                (document_id,),
            ).fetchall()
        assert second_chunk_ids == first_chunk_ids
    finally:
        try:
            s3_client.delete_object(Bucket=settings.minio_bucket, Key=object_key)
        finally:
            with connect() as connection, connection.transaction():
                connection.execute(
                    "DELETE FROM document_chunks WHERE document_id = %s", (document_id,)
                )
                connection.execute("DELETE FROM ingestion_jobs WHERE id = %s", (job_id,))
                connection.execute(
                    "DELETE FROM document_versions WHERE document_id = %s", (document_id,)
                )
                connection.execute("DELETE FROM document_records WHERE id = %s", (document_id,))
