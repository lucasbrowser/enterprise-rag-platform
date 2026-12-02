package com.enterprise.rag.modules.documents.infrastructure;

import com.enterprise.rag.modules.documents.application.DocumentRepository;
import com.enterprise.rag.modules.documents.domain.DocumentVersion;
import java.sql.ResultSet;
import java.sql.SQLException;
import java.sql.Timestamp;
import java.time.Instant;
import java.util.Optional;
import java.util.UUID;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.jdbc.core.RowMapper;
import org.springframework.stereotype.Repository;
import org.springframework.transaction.annotation.Transactional;

@Repository
public class JdbcDocumentRepository implements DocumentRepository {

    private static final String VERSION_COLUMNS = """
            SELECT v.document_id, v.tenant_id, v.version_number, v.file_name, v.content_type,
                   v.size_bytes, v.checksum_sha256, v.object_key, v.created_at, v.created_by
            FROM document_versions v
            JOIN document_records d ON d.id = v.document_id AND d.tenant_id = v.tenant_id
            """;

    private final JdbcTemplate jdbcTemplate;

    public JdbcDocumentRepository(JdbcTemplate jdbcTemplate) {
        this.jdbcTemplate = jdbcTemplate;
    }

    @Override
    public int nextVersionNumber(UUID tenantId, UUID documentId) {
        Integer currentVersion = jdbcTemplate.queryForObject("""
                SELECT COALESCE(MAX(v.version_number), 0)
                FROM document_versions v
                JOIN document_records d ON d.id = v.document_id AND d.tenant_id = v.tenant_id
                WHERE v.tenant_id = ? AND v.document_id = ? AND d.deleted_at IS NULL
                """, Integer.class, tenantId, documentId);
        return currentVersion + 1;
    }

    @Override
    @Transactional
    public DocumentVersion createDocument(DocumentVersion version) {
        jdbcTemplate.update("""
                INSERT INTO document_records (id, tenant_id, created_at)
                VALUES (?, ?, ?)
                """, version.documentId(), version.tenantId(), Timestamp.from(version.createdAt()));
        insertVersion(version);
        return version;
    }

    @Override
    @Transactional
    public DocumentVersion addVersion(DocumentVersion version) {
        insertVersion(version);
        return version;
    }

    @Override
    public Optional<DocumentVersion> findLatest(UUID tenantId, UUID documentId) {
        return jdbcTemplate.query(VERSION_COLUMNS + """
                WHERE v.tenant_id = ? AND v.document_id = ? AND d.deleted_at IS NULL
                ORDER BY v.version_number DESC
                LIMIT 1
                """, DOCUMENT_VERSION_MAPPER, tenantId, documentId).stream().findFirst();
    }

    @Override
    public Optional<DocumentVersion> findVersion(UUID tenantId, UUID documentId, int versionNumber) {
        if (versionNumber < 1) {
            return Optional.empty();
        }
        return jdbcTemplate.query(VERSION_COLUMNS + """
                WHERE v.tenant_id = ? AND v.document_id = ? AND v.version_number = ? AND d.deleted_at IS NULL
                """, DOCUMENT_VERSION_MAPPER, tenantId, documentId, versionNumber).stream().findFirst();
    }

    @Override
    @Transactional
    public boolean softDelete(UUID tenantId, UUID documentId, Instant deletedAt) {
        return jdbcTemplate.update("""
                UPDATE document_records
                SET deleted_at = ?
                WHERE tenant_id = ? AND id = ? AND deleted_at IS NULL
                """, Timestamp.from(deletedAt), tenantId, documentId) == 1;
    }

    private void insertVersion(DocumentVersion version) {
        jdbcTemplate.update("""
                INSERT INTO document_versions (
                    document_id, tenant_id, version_number, file_name, content_type,
                    size_bytes, checksum_sha256, object_key, created_at, created_by
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, version.documentId(), version.tenantId(), version.versionNumber(), version.fileName(),
                version.contentType(), version.sizeBytes(), version.checksumSha256(), version.objectKey(),
                Timestamp.from(version.createdAt()), version.createdBy());
        jdbcTemplate.update("""
                INSERT INTO ingestion_jobs (
                    id, tenant_id, document_id, version_number, checksum_sha256,
                    status, attempts, created_at, updated_at, next_attempt_at
                ) VALUES (?, ?, ?, ?, ?, 'PENDING', 0, ?, ?, ?)
                """, version.ingestionJobId(), version.tenantId(), version.documentId(),
                version.versionNumber(), version.checksumSha256(), Timestamp.from(version.createdAt()),
                Timestamp.from(version.createdAt()), Timestamp.from(version.createdAt()));
    }

    private static final RowMapper<DocumentVersion> DOCUMENT_VERSION_MAPPER =
            JdbcDocumentRepository::mapVersion;

    private static DocumentVersion mapVersion(ResultSet resultSet, int rowNumber) throws SQLException {
        return new DocumentVersion(
                resultSet.getObject("document_id", UUID.class),
                resultSet.getObject("tenant_id", UUID.class),
                resultSet.getInt("version_number"),
                resultSet.getString("file_name"),
                resultSet.getString("content_type"),
                resultSet.getLong("size_bytes"),
                resultSet.getString("checksum_sha256"),
                resultSet.getString("object_key"),
                resultSet.getTimestamp("created_at").toInstant(),
                resultSet.getString("created_by"));
    }
}
