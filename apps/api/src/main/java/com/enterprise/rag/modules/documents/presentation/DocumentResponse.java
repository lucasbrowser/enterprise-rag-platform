package com.enterprise.rag.modules.documents.presentation;

import com.enterprise.rag.modules.documents.domain.DocumentVersion;
import java.time.Instant;
import java.util.UUID;

public record DocumentResponse(
        UUID id,
        UUID ingestionJobId,
        int version,
        String fileName,
        String contentType,
        long sizeBytes,
        String checksumSha256,
        Instant createdAt) {

    static DocumentResponse from(DocumentVersion version) {
        return new DocumentResponse(version.documentId(), version.ingestionJobId(), version.versionNumber(), version.fileName(),
                version.contentType(), version.sizeBytes(), version.checksumSha256(), version.createdAt());
    }
}
