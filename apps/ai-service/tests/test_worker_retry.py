from uuid import uuid4

from app.ingestion.loaders.document_loader import PermanentIngestionError
from app.ingestion.pipeline.processor import RetryableIngestionError
from app.repositories import ingestion_jobs
from app.workers import tasks


class RetryRequested(Exception):
    pass


def test_worker_retries_transient_provider_failures_with_backoff(monkeypatch) -> None:
    job_id = uuid4()
    monkeypatch.setattr(
        tasks,
        "process_ingestion",
        lambda *_: (_ for _ in ()).throw(RetryableIngestionError("provider timeout")),
    )
    monkeypatch.setattr(ingestion_jobs, "get_job", lambda _: {"attempts": 2})
    retries: list[int] = []
    monkeypatch.setattr(ingestion_jobs, "mark_retry", lambda _, code, delay: retries.append(delay))

    def retry(*, exc, countdown):
        raise RetryRequested(countdown)

    monkeypatch.setattr(tasks.process_ingestion_task, "retry", retry)

    try:
        tasks.process_ingestion_task.run(str(job_id))
    except RetryRequested as error:
        assert error.args == (2,)
    else:
        raise AssertionError("A transient error must request a Celery retry.")
    assert retries == [2]


def test_worker_marks_permanent_document_errors_failed(monkeypatch) -> None:
    job_id = uuid4()
    monkeypatch.setattr(
        tasks,
        "process_ingestion",
        lambda *_: (_ for _ in ()).throw(PermanentIngestionError("unsupported fixture")),
    )
    failures: list[tuple] = []
    monkeypatch.setattr(ingestion_jobs, "mark_failed", lambda *args: failures.append(args))

    assert tasks.process_ingestion_task.run(str(job_id))["status"] == "FAILED"
    assert failures[0][0] == job_id
