CREATE TABLE document_records (
    id UUID PRIMARY KEY,
    tenant_id UUID NOT NULL,
    created_at TIMESTAMPTZ NOT NULL,
    deleted_at TIMESTAMPTZ,
    CONSTRAINT uq_document_records_id_tenant UNIQUE (id, tenant_id)
);

CREATE TABLE document_versions (
    document_id UUID NOT NULL,
    tenant_id UUID NOT NULL,
    version_number INTEGER NOT NULL,
    file_name VARCHAR(255) NOT NULL,
    content_type VARCHAR(127) NOT NULL,
    size_bytes BIGINT NOT NULL,
    checksum_sha256 VARCHAR(64) NOT NULL,
    object_key VARCHAR(512) NOT NULL UNIQUE,
    created_at TIMESTAMPTZ NOT NULL,
    created_by TEXT NOT NULL,
    CONSTRAINT pk_document_versions PRIMARY KEY (document_id, version_number),
    CONSTRAINT fk_document_versions_record FOREIGN KEY (document_id, tenant_id)
        REFERENCES document_records (id, tenant_id),
    CONSTRAINT ck_document_versions_number CHECK (version_number > 0),
    CONSTRAINT ck_document_versions_size CHECK (size_bytes > 0),
    CONSTRAINT ck_document_versions_checksum CHECK (checksum_sha256 ~ '^[0-9a-f]{64}$')
);

CREATE INDEX ix_document_records_tenant_active
    ON document_records (tenant_id, id)
    WHERE deleted_at IS NULL;

CREATE INDEX ix_document_versions_tenant_latest
    ON document_versions (tenant_id, document_id, version_number DESC);
