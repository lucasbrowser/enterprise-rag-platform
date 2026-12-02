package com.enterprise.rag.modules.documents.domain;

import java.time.Instant;
import java.nio.charset.StandardCharsets;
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

    public UUID ingestionJobId() {
        String key = tenantId + ":" + documentId + ":" + versionNumber + ":" + checksumSha256;
        return UUID.nameUUIDFromBytes(key.getBytes(StandardCharsets.UTF_8));
    }
}
