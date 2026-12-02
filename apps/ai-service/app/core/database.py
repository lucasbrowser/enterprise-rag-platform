from collections.abc import Generator

import psycopg
from pgvector.psycopg import register_vector
from psycopg.rows import dict_row

from app.core.config import get_settings


def connect() -> psycopg.Connection:
    settings = get_settings()
    if settings.database_url:
        connection = psycopg.connect(settings.database_url, connect_timeout=5, row_factory=dict_row)
    else:
        if not settings.database_user or not settings.database_password:
            raise RuntimeError("AI_DATABASE_USER and AI_DATABASE_PASSWORD must be configured.")
        connection = psycopg.connect(
            host=settings.database_host,
            port=settings.database_port,
            dbname=settings.database_name,
            user=settings.database_user,
            password=settings.database_password,
            connect_timeout=5,
            row_factory=dict_row,
        )
    register_vector(connection)
    return connection


def connection_scope() -> Generator[psycopg.Connection, None, None]:
    connection = connect()
    try:
        yield connection
    finally:
        connection.close()
