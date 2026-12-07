import json
import logging
from datetime import UTC, datetime


class JsonLogFormatter(logging.Formatter):
    _FIELDS = (
        "job_id",
        "document_id",
        "document_version",
        "page_count",
        "chunk_count",
        "embedding_model",
        "duration_ms",
        "tokens_used",
        "attempt",
        "delay_seconds",
        "error_type",
        "rag_execution_id",
        "rag_status",
        "retrieval_elapsed_ms",
        "context_build_elapsed_ms",
        "generation_elapsed_ms",
        "total_elapsed_ms",
        "retrieved_source_count",
        "used_source_count",
        "cited_source_count",
        "llm_model",
        "input_tokens",
        "output_tokens",
    )

    def format(self, record: logging.LogRecord) -> str:
        event: dict[str, object] = {
            "timestamp": datetime.fromtimestamp(record.created, UTC).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }
        for field in self._FIELDS:
            value = getattr(record, field, None)
            if value is not None:
                event[field] = value
        return json.dumps(event, ensure_ascii=False, separators=(",", ":"))


def configure_logging() -> None:
    root = logging.getLogger()
    if any(isinstance(handler.formatter, JsonLogFormatter) for handler in root.handlers):
        return
    handler = logging.StreamHandler()
    handler.setFormatter(JsonLogFormatter())
    root.handlers.clear()
    root.addHandler(handler)
    root.setLevel(logging.INFO)
