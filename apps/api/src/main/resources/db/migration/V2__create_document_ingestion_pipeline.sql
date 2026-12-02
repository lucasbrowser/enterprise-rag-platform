-- AI workers own job state, while Flyway remains the schema source of truth.
CREATE TABLE ingestion_jobs (
    id UUID PRIMARY KEY,
    tenant_id UUID NOT NULL,
    document_id UUID NOT NULL,
    version_number INTEGER NOT NULL,
    checksum_sha256 VARCHAR(64) NOT NULL,
    status VARCHAR(16) NOT NULL DEFAULT 'PENDING',
    attempts INTEGER NOT NULL DEFAULT 0,
    created_at TIMESTAMPTZ NOT NULL,
    updated_at TIMESTAMPTZ NOT NULL,
    started_at TIMESTAMPTZ,
    finished_at TIMESTAMPTZ,
    next_attempt_at TIMESTAMPTZ NOT NULL,
    dispatched_at TIMESTAMPTZ,
    duration_ms BIGINT,
    page_count INTEGER,
    chunk_count INTEGER,
    embedding_model VARCHAR(100),
    last_error VARCHAR(1000),
    CONSTRAINT uq_ingestion_jobs_document_version UNIQUE (document_id, version_number, checksum_sha256),
    CONSTRAINT fk_ingestion_jobs_document FOREIGN KEY (document_id, tenant_id)
        REFERENCES document_records (id, tenant_id),
    CONSTRAINT fk_ingestion_jobs_version FOREIGN KEY (document_id, version_number)
        REFERENCES document_versions (document_id, version_number),
    CONSTRAINT ck_ingestion_jobs_status CHECK (status IN ('PENDING', 'PROCESSING', 'COMPLETED', 'FAILED')),
    CONSTRAINT ck_ingestion_jobs_attempts CHECK (attempts >= 0),
    CONSTRAINT ck_ingestion_jobs_duration CHECK (duration_ms IS NULL OR duration_ms >= 0),
    CONSTRAINT ck_ingestion_jobs_page_count CHECK (page_count IS NULL OR page_count >= 0),
    CONSTRAINT ck_ingestion_jobs_chunk_count CHECK (chunk_count IS NULL OR chunk_count >= 0),
    CONSTRAINT ck_ingestion_jobs_checksum CHECK (checksum_sha256 ~ '^[0-9a-f]{64}$')
);

CREATE INDEX ix_ingestion_jobs_dispatch
    ON ingestion_jobs (next_attempt_at, created_at)
    WHERE status = 'PENDING';

CREATE INDEX ix_ingestion_jobs_tenant_document
    ON ingestion_jobs (tenant_id, document_id, version_number, created_at DESC);

CREATE TABLE document_chunks (
    id UUID PRIMARY KEY,
    tenant_id UUID NOT NULL,
    document_id UUID NOT NULL,
    version_number INTEGER NOT NULL,
    chunk_index INTEGER NOT NULL,
    page_number INTEGER,
    content TEXT NOT NULL,
    checksum_sha256 VARCHAR(64) NOT NULL,
    embedding_model VARCHAR(100) NOT NULL,
    pipeline_version VARCHAR(32) NOT NULL,
    embedding VECTOR(1536) NOT NULL,
    created_at TIMESTAMPTZ NOT NULL,
    CONSTRAINT uq_document_chunks_version_index UNIQUE (tenant_id, document_id, version_number, chunk_index),
    CONSTRAINT fk_document_chunks_document FOREIGN KEY (document_id, tenant_id)
        REFERENCES document_records (id, tenant_id),
    CONSTRAINT fk_document_chunks_version FOREIGN KEY (document_id, version_number)
        REFERENCES document_versions (document_id, version_number),
    CONSTRAINT ck_document_chunks_index CHECK (chunk_index >= 0),
    CONSTRAINT ck_document_chunks_page CHECK (page_number IS NULL OR page_number > 0),
    CONSTRAINT ck_document_chunks_content CHECK (length(content) > 0),
    CONSTRAINT ck_document_chunks_checksum CHECK (checksum_sha256 ~ '^[0-9a-f]{64}$')
);

CREATE INDEX ix_document_chunks_tenant_document_version
    ON document_chunks (tenant_id, document_id, version_number, chunk_index);

CREATE INDEX ix_document_chunks_embedding_cosine
    ON document_chunks USING hnsw (embedding vector_cosine_ops);
