package com.enterprise.rag.modules.documents.application;

import com.enterprise.rag.modules.documents.domain.DocumentVersion;
import java.time.Instant;
import java.util.Optional;
import java.util.UUID;

public interface DocumentRepository {

    int nextVersionNumber(UUID tenantId, UUID documentId);

    DocumentVersion createDocument(DocumentVersion firstVersion);

    DocumentVersion addVersion(DocumentVersion version);

    Optional<DocumentVersion> findLatest(UUID tenantId, UUID documentId);

    Optional<DocumentVersion> findVersion(UUID tenantId, UUID documentId, int versionNumber);

    boolean softDelete(UUID tenantId, UUID documentId, Instant deletedAt);
}
