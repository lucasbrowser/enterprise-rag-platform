import boto3
from botocore.config import Config

from app.core.config import get_settings


def create_s3_client():
    settings = get_settings()
    if not settings.minio_access_key or not settings.minio_secret_key:
        raise RuntimeError("MINIO_ACCESS_KEY and MINIO_SECRET_KEY are required for ingestion.")
    return boto3.client(
        "s3",
        endpoint_url=settings.minio_endpoint,
        aws_access_key_id=settings.minio_access_key,
        aws_secret_access_key=settings.minio_secret_key,
        region_name="us-east-1",
        config=Config(connect_timeout=3, read_timeout=15, retries={"max_attempts": 2}),
    )
