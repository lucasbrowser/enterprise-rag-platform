from celery import Celery, signals

from app.core.config import get_settings
from app.core.logging import configure_logging

settings = get_settings()
celery_app = Celery(
    "enterprise_rag_ai",
    broker=settings.redis_url,
    include=["app.workers.tasks"],
)
celery_app.conf.update(
    task_default_queue="ingestion",
    task_acks_late=True,
    task_reject_on_worker_lost=True,
    worker_prefetch_multiplier=1,
    task_track_started=True,
    broker_connection_retry_on_startup=True,
    broker_transport_options={"visibility_timeout": 1800},
    beat_schedule={
        "dispatch-pending-document-ingestions": {
            "task": "app.workers.tasks.dispatch_pending_jobs",
            "schedule": 15.0,
        },
    },
)


@signals.setup_logging.connect
def configure_worker_logging(**_: object) -> None:
    configure_logging()
