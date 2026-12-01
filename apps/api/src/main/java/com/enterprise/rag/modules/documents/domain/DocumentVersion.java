package com.enterprise.rag.modules.documents.domain;

import java.time.Instant;
import java.util.UUID;

public record DocumentVersion(
        UUID documentId,
        UUID tenantId,
        int versionNumber,
        String fileName,
        String contentType,
        long sizeBytes,
        String checksumSha256,
        String objectKey,
        Instant createdAt,
        String createdBy) {
}
