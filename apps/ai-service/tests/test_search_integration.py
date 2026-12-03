import os
from datetime import UTC, datetime
from uuid import uuid4

import pytest
from pgvector import Vector

from app.core.database import connect
from app.search.repository import VectorSearchRepository

pytestmark = [
    pytest.mark.integration,
    pytest.mark.skipif(
        os.getenv("RUN_INGESTION_INTEGRATION_TESTS") != "1",
        reason="Set RUN_INGESTION_INTEGRATION_TESTS=1 with local Compose dependencies.",
    ),
]


def test_search_is_tenant_scoped_and_excludes_deleted_old_and_unprocessed_documents() -> None:
    tenant_id, other_tenant = uuid4(), uuid4()
    (
        active_document,
        deleted_document,
        old_version_document,
        pending_document,
        other_document,
        less_relevant_document,
    ) = [uuid4() for _ in range(6)]
    documents = [
        active_document,
        deleted_document,
        old_version_document,
        pending_document,
        other_document,
        less_relevant_document,
    ]
    now = datetime.now(UTC)
    vector = [1.0] + [0.0] * 1535
    job_ids: list[tuple] = []
    chunks: list[tuple] = []
    versions: list[tuple] = []
    records: list[tuple] = []

    try:
        with connect() as connection, connection.transaction():

            def execute_many(sql: str, parameters: list[tuple]) -> None:
                with connection.cursor() as cursor:
                    cursor.executemany(sql, parameters)

            for doc_index, document_id in enumerate(documents):
                owner = other_tenant if document_id == other_document else tenant_id
                deleted_at = now if document_id == deleted_document else None
                records.append((document_id, owner, now, deleted_at))
                # The old-version document has two versions; only version 2 is eligible.
                max_version = 2 if document_id == old_version_document else 1
                for version in range(1, max_version + 1):
                    checksum = f"{doc_index + version:064x}"
                    versions.append(
                        (document_id, owner, version, f"doc-{doc_index}.txt", checksum, now)
                    )
                    status = "PENDING" if document_id == pending_document else "COMPLETED"
                    job_id = uuid4()
                    job_ids.append((job_id, owner, document_id, version, checksum, status, now))
                    chunks.append(
                        (
                            uuid4(),
                            owner,
                            document_id,
                            version,
                            "expected semantic content",
                            checksum,
                            Vector(
                                [0.8, 0.6] + [0.0] * 1534
                                if document_id == less_relevant_document
                                else vector
                            ),
                            now,
                        )
                    )
            execute_many(
                """INSERT INTO document_records (id, tenant_id, created_at, deleted_at)
                   VALUES (%s, %s, %s, %s)""",
                records,
            )
            execute_many(
                """INSERT INTO document_versions
                   (document_id, tenant_id, version_number, file_name, content_type, size_bytes,
                    checksum_sha256, object_key, created_at, created_by)
                   VALUES (%s, %s, %s, %s, 'text/plain', 1, %s, %s, %s, 'search-test')""",
                [(*row[:5], f"search/{row[0]}/{row[2]}", row[5]) for row in versions],
            )
            execute_many(
                """INSERT INTO ingestion_jobs
                   (id, tenant_id, document_id, version_number, checksum_sha256, status,
                    attempts, created_at, updated_at, next_attempt_at)
                   VALUES (%s, %s, %s, %s, %s, %s, 1, %s, %s, %s)""",
                [(*row[:6], row[6], row[6], row[6]) for row in job_ids],
            )
            execute_many(
                """INSERT INTO document_chunks
                   (id, tenant_id, document_id, version_number, chunk_index, content,
                    checksum_sha256, embedding_model, pipeline_version, embedding, created_at)
                   VALUES (%s, %s, %s, %s, 0, %s, %s, 'text-embedding-3-small', '1', %s, %s)""",
                chunks,
            )

        repository = VectorSearchRepository()
        results = repository.search(tenant_id, vector, None, None, 10, 0.7)
        result_versions = {(item.document_id, item.document_version_id) for item in results}
        assert result_versions == {
            (active_document, f"{active_document}:1"),
            (old_version_document, f"{old_version_document}:2"),
            (less_relevant_document, f"{less_relevant_document}:1"),
        }
        assert (
            results[0].similarity_score
            >= results[1].similarity_score
            >= results[2].similarity_score
        )
        above_threshold = repository.search(tenant_id, vector, None, None, 10, 0.99)
        assert less_relevant_document not in {item.document_id for item in above_threshold}
        scoped = repository.search(
            tenant_id, vector, [active_document, other_document], None, 10, 0.99
        )
        assert {item.document_id for item in scoped} == {active_document}
        assert repository.search(tenant_id, vector, None, ["application/pdf"], 10, 0.0) == []
        assert len(repository.search(tenant_id, vector, None, None, 1, 0.99)) == 1
        orthogonal_vector = [0.0, 1.0] + [0.0] * 1534
        assert repository.search(tenant_id, orthogonal_vector, None, None, 10, 0.9) == []
    finally:
        with connect() as connection, connection.transaction():
            for document_id in documents:
                connection.execute(
                    "DELETE FROM document_chunks WHERE document_id = %s", (document_id,)
                )
                connection.execute(
                    "DELETE FROM ingestion_jobs WHERE document_id = %s", (document_id,)
                )
                connection.execute(
                    "DELETE FROM document_versions WHERE document_id = %s", (document_id,)
                )
                connection.execute("DELETE FROM document_records WHERE id = %s", (document_id,))
