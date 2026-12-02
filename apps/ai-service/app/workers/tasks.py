import logging
from uuid import UUID

from botocore.exceptions import BotoCoreError
from openai import APIError
from psycopg import Error as PostgresError

from app.core.config import get_settings
from app.ingestion.loaders.document_loader import PermanentIngestionError
from app.ingestion.pipeline.processor import RetryableIngestionError, process_ingestion
from app.repositories import ingestion_jobs
from app.workers.celery_app import celery_app

logger = logging.getLogger(__name__)
TRANSIENT_ERRORS = (
    RetryableIngestionError,
    APIError,
    BotoCoreError,
    PostgresError,
    TimeoutError,
    ConnectionError,
)


@celery_app.task(bind=True, name="app.workers.tasks.process_ingestion", max_retries=4)
def process_ingestion_task(self, job_id: str) -> dict[str, int | str]:
    parsed_job_id = UUID(job_id)
    try:
        return process_ingestion(parsed_job_id)
    except PermanentIngestionError as error:
        ingestion_jobs.mark_failed(parsed_job_id, type(error).__name__)
        logger.warning(
            "Document ingestion rejected job_id=%s error=%s", job_id, type(error).__name__
        )
        return {"status": "FAILED", "chunk_count": 0}
    except TRANSIENT_ERRORS as error:
        job = ingestion_jobs.get_job(parsed_job_id)
        attempts = job["attempts"] if job is not None else get_settings().max_attempts
        if attempts >= get_settings().max_attempts:
            ingestion_jobs.mark_failed(parsed_job_id, type(error).__name__)
            logger.error(
                "Document ingestion exhausted retries job_id=%s error=%s",
                job_id,
                type(error).__name__,
            )
            return {"status": "FAILED", "chunk_count": 0}
        countdown = min(2 ** (attempts - 1), 300)
        ingestion_jobs.mark_retry(parsed_job_id, type(error).__name__, countdown)
        logger.warning(
            "Document ingestion scheduled for retry job_id=%s attempt=%s delay_seconds=%s error=%s",
            job_id,
            attempts,
            countdown,
            type(error).__name__,
        )
        raise self.retry(exc=error, countdown=countdown) from error
    except Exception as error:  # noqa: BLE001 - Unclassified processing errors must fail the job.
        ingestion_jobs.mark_failed(parsed_job_id, type(error).__name__)
        logger.error(
            "Document ingestion failed permanently job_id=%s error=%s",
            job_id,
            type(error).__name__,
        )
        return {"status": "FAILED", "chunk_count": 0}


def enqueue_job(job_id: UUID) -> bool:
    settings = get_settings()
    if not ingestion_jobs.reserve_dispatch(job_id, settings.dispatch_stale_seconds):
        return False
    try:
        process_ingestion_task.apply_async(
            args=[str(job_id)], task_id=str(job_id), queue="ingestion"
        )
    except Exception:
        ingestion_jobs.release_dispatch(job_id)
        raise
    return True


@celery_app.task(name="app.workers.tasks.dispatch_pending_jobs")
def dispatch_pending_jobs() -> dict[str, int]:
    settings = get_settings()
    ingestion_jobs.reset_stale_jobs(settings.stale_job_seconds, settings.max_attempts)
    dispatched = 0
    for job_id in ingestion_jobs.pending_job_ids(settings.dispatch_stale_seconds):
        try:
            dispatched += int(enqueue_job(job_id))
        except Exception as error:  # noqa: BLE001 - Beat retries failed dispatches from durable state.
            logger.error(
                "Could not dispatch document ingestion job_id=%s error=%s",
                job_id,
                type(error).__name__,
            )
    return {"dispatched": dispatched}
