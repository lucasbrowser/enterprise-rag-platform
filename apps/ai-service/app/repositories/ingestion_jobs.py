from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import UUID, uuid4

from pgvector import Vector

from app.core.database import connect


def get_job(job_id: UUID) -> dict[str, Any] | None:
    with connect() as connection:
        row = connection.execute(
            """SELECT id, tenant_id, document_id, version_number, status, attempts,
                      created_at, updated_at, started_at, finished_at, duration_ms,
                      page_count, chunk_count, embedding_model, last_error
                 FROM ingestion_jobs WHERE id = %s""",
            (job_id,),
        ).fetchone()
        return dict(row) if row is not None else None


def job_exists(job_id: UUID) -> bool:
    with connect() as connection:
        return (
            connection.execute("SELECT 1 FROM ingestion_jobs WHERE id = %s", (job_id,)).fetchone()
            is not None
        )


def claim_job(job_id: UUID) -> dict[str, Any] | None:
    with connect() as connection, connection.transaction():
        row = connection.execute(
            """UPDATE ingestion_jobs
                  SET status = 'PROCESSING', attempts = attempts + 1,
                      started_at = COALESCE(started_at, now()), updated_at = now(),
                      dispatched_at = NULL, last_error = NULL
                WHERE id = %s AND status = 'PENDING' AND next_attempt_at <= now()
                RETURNING id, tenant_id, document_id, version_number, checksum_sha256, attempts""",
            (job_id,),
        ).fetchone()
        if row is None:
            return None
        metadata = connection.execute(
            """SELECT v.file_name, v.content_type, v.size_bytes, v.object_key,
                      d.deleted_at
                 FROM document_versions v
                 JOIN document_records d ON d.id = v.document_id AND d.tenant_id = v.tenant_id
                WHERE v.document_id = %s AND v.tenant_id = %s AND v.version_number = %s""",
            (row["document_id"], row["tenant_id"], row["version_number"]),
        ).fetchone()
        if metadata is None:
            connection.execute(
                """UPDATE ingestion_jobs SET status = 'FAILED', updated_at = now(),
                          finished_at = now(), last_error = 'Document version metadata is missing.'
                    WHERE id = %s""",
                (job_id,),
            )
            return None
        return {**dict(row), **dict(metadata)}


def mark_retry(job_id: UUID, error_code: str, delay_seconds: int) -> None:
    retry_at = datetime.now(UTC) + timedelta(seconds=delay_seconds)
    with connect() as connection:
        connection.execute(
            """UPDATE ingestion_jobs
                  SET status = 'PENDING', updated_at = now(), next_attempt_at = %s,
                      dispatched_at = now(), last_error = %s
                WHERE id = %s AND status = 'PROCESSING'""",
            (retry_at, error_code[:1000], job_id),
        )


def mark_failed(job_id: UUID, error_code: str, duration_ms: int | None = None) -> None:
    with connect() as connection:
        connection.execute(
            """UPDATE ingestion_jobs
                  SET status = 'FAILED', updated_at = now(), finished_at = now(),
                      duration_ms = COALESCE(%s, duration_ms), last_error = %s
                WHERE id = %s AND status <> 'COMPLETED'""",
            (duration_ms, error_code[:1000], job_id),
        )


def complete_job(
    job: dict[str, Any],
    chunks: list[dict[str, Any]],
    page_count: int,
    embedding_model: str,
    duration_ms: int,
) -> None:
    with connect() as connection, connection.transaction():
        still_active = connection.execute(
            """SELECT 1 FROM document_records
                WHERE id = %s AND tenant_id = %s AND deleted_at IS NULL
                FOR UPDATE""",
            (job["document_id"], job["tenant_id"]),
        ).fetchone()
        if still_active is None:
            raise ValueError("Document has been logically deleted.")
        connection.execute(
            """DELETE FROM document_chunks
                WHERE tenant_id = %s AND document_id = %s AND version_number = %s""",
            (job["tenant_id"], job["document_id"], job["version_number"]),
        )
        for chunk in chunks:
            connection.execute(
                """INSERT INTO document_chunks
                      (id, tenant_id, document_id, version_number, chunk_index, page_number,
                       content, checksum_sha256, embedding_model, pipeline_version, embedding,
                       created_at)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, now())""",
                (
                    uuid4(),
                    job["tenant_id"],
                    job["document_id"],
                    job["version_number"],
                    chunk["chunk_index"],
                    chunk["page_number"],
                    chunk["content"],
                    job["checksum_sha256"],
                    embedding_model,
                    chunk["pipeline_version"],
                    Vector(chunk["embedding"]),
                ),
            )
        connection.execute(
            """UPDATE ingestion_jobs
                  SET status = 'COMPLETED', updated_at = now(), finished_at = now(),
                      duration_ms = %s, page_count = %s, chunk_count = %s,
                      embedding_model = %s, last_error = NULL
                WHERE id = %s AND status = 'PROCESSING'""",
            (duration_ms, page_count, len(chunks), embedding_model, job["id"]),
        )


def reset_stale_jobs(stale_seconds: int, max_attempts: int) -> int:
    with connect() as connection, connection.transaction():
        connection.execute(
            """UPDATE ingestion_jobs
                  SET status = 'FAILED', updated_at = now(), finished_at = now(),
                      last_error = 'Worker lease expired after maximum attempts.'
                WHERE status = 'PROCESSING' AND updated_at < now() - (%s * interval '1 second')
                  AND attempts >= %s""",
            (stale_seconds, max_attempts),
        )
        result = connection.execute(
            """UPDATE ingestion_jobs
                  SET status = 'PENDING', updated_at = now(), next_attempt_at = now(),
                      dispatched_at = NULL, last_error = 'Worker lease expired; job re-queued.'
                WHERE status = 'PROCESSING' AND updated_at < now() - (%s * interval '1 second')""",
            (stale_seconds,),
        )
        return result.rowcount


def pending_job_ids(dispatch_stale_seconds: int, limit: int = 100) -> list[UUID]:
    with connect() as connection:
        rows = connection.execute(
            """SELECT id FROM ingestion_jobs
                WHERE status = 'PENDING' AND next_attempt_at <= now()
                  AND (dispatched_at IS NULL OR dispatched_at < now() - (%s * interval '1 second'))
                ORDER BY created_at LIMIT %s""",
            (dispatch_stale_seconds, limit),
        ).fetchall()
        return [row["id"] for row in rows]


def reserve_dispatch(job_id: UUID, dispatch_stale_seconds: int) -> bool:
    with connect() as connection:
        row = connection.execute(
            """UPDATE ingestion_jobs SET dispatched_at = now(), updated_at = now()
                WHERE id = %s AND status = 'PENDING' AND next_attempt_at <= now()
                  AND (dispatched_at IS NULL OR dispatched_at < now() - (%s * interval '1 second'))
                RETURNING id""",
            (job_id, dispatch_stale_seconds),
        ).fetchone()
        return row is not None


def release_dispatch(job_id: UUID) -> None:
    with connect() as connection:
        connection.execute(
            "UPDATE ingestion_jobs SET dispatched_at = NULL WHERE id = %s AND status = 'PENDING'",
            (job_id,),
        )
