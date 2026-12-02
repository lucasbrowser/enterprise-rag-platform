import hashlib
import logging
import time
from typing import Any
from uuid import UUID

from botocore.exceptions import ClientError
from langchain_core.documents import Document

from app.core.config import get_settings
from app.ingestion.embeddings.provider import EmbeddingProvider, OpenAIEmbeddingProvider
from app.ingestion.loaders.document_loader import PermanentIngestionError, load_documents
from app.ingestion.splitters.chunker import split_documents
from app.integrations.object_storage import create_s3_client
from app.repositories import ingestion_jobs

logger = logging.getLogger(__name__)


class RetryableIngestionError(RuntimeError):
    """A transient provider or infrastructure failure that Celery may retry."""


def _load_object(job: dict[str, Any], s3_client: Any) -> bytes:
    settings = get_settings()
    try:
        response = s3_client.get_object(Bucket=settings.minio_bucket, Key=job["object_key"])
        content = response["Body"].read(settings.max_document_bytes + 1)
    except ClientError as error:
        code = str(error.response.get("Error", {}).get("Code", ""))
        if code in {"NoSuchKey", "NotFound", "404"}:
            raise PermanentIngestionError("Stored object is missing.") from error
        raise RetryableIngestionError("Object storage is temporarily unavailable.") from error
    if len(content) > settings.max_document_bytes:
        raise PermanentIngestionError("Stored document exceeds the ingestion size limit.")
    if len(content) != job["size_bytes"]:
        raise PermanentIngestionError("Stored object size does not match registered metadata.")
    checksum = hashlib.sha256(content).hexdigest()
    if checksum != job["checksum_sha256"]:
        raise PermanentIngestionError("Stored object checksum does not match registered metadata.")
    return content


def _page_count(documents: list[Document]) -> int:
    return max(int(document.metadata.get("source_page_count", 1)) for document in documents)


def process_ingestion(
    job_id: UUID,
    embedding_provider: EmbeddingProvider | None = None,
    s3_client: Any | None = None,
) -> dict[str, int | str]:
    job = ingestion_jobs.claim_job(job_id)
    if job is None:
        current = ingestion_jobs.get_job(job_id)
        return {"status": current["status"] if current else "NOT_FOUND", "chunk_count": 0}
    if job["deleted_at"] is not None:
        raise PermanentIngestionError("Document has been logically deleted.")

    started_at = time.monotonic()
    settings = get_settings()
    try:
        content = _load_object(job, s3_client or create_s3_client())
        documents = load_documents(job["file_name"], job["content_type"], content)
        chunks = split_documents(documents)
        provider = embedding_provider or OpenAIEmbeddingProvider()
        vectors = provider.embed_documents([chunk.page_content for chunk in chunks])
        if len(vectors) != len(chunks):
            raise ValueError(
                "Embedding provider returned a vector count that does not match chunks."
            )
        prepared_chunks = [
            {
                "chunk_index": index,
                "page_number": chunk.metadata.get("page_number"),
                "content": chunk.page_content,
                "embedding": vector,
                "pipeline_version": settings.pipeline_version,
            }
            for index, (chunk, vector) in enumerate(zip(chunks, vectors, strict=True))
        ]
        duration_ms = int((time.monotonic() - started_at) * 1000)
        ingestion_jobs.complete_job(
            job, prepared_chunks, _page_count(documents), settings.embedding_model, duration_ms
        )
    except PermanentIngestionError:
        raise
    except (TimeoutError, ConnectionError) as error:
        raise RetryableIngestionError("A configured ingestion dependency timed out.") from error
    except Exception as error:
        logger.error(
            "Ingestion failed unexpectedly",
            extra={
                "job_id": str(job_id),
                "document_id": str(job["document_id"]),
                "document_version": job["version_number"],
                "error_type": type(error).__name__,
            },
        )
        raise

    logger.info(
        "Document ingestion completed",
        extra={
            "job_id": str(job_id),
            "document_id": str(job["document_id"]),
            "document_version": job["version_number"],
            "page_count": _page_count(documents),
            "chunk_count": len(prepared_chunks),
            "embedding_model": settings.embedding_model,
            "duration_ms": duration_ms,
            "tokens_used": None,
        },
    )
    return {"status": "COMPLETED", "chunk_count": len(prepared_chunks)}
