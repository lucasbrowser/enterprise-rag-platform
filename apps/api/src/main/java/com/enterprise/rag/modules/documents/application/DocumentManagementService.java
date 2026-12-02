package com.enterprise.rag.modules.documents.application;

import static com.enterprise.rag.modules.documents.application.DocumentErrors.DocumentNotFound;
import static com.enterprise.rag.modules.documents.application.DocumentErrors.InvalidUpload;
import static com.enterprise.rag.modules.documents.application.DocumentErrors.StorageFailure;
import static com.enterprise.rag.modules.documents.application.DocumentErrors.UnsupportedDocumentType;
import static com.enterprise.rag.modules.documents.application.DocumentErrors.UploadTooLarge;
import static com.enterprise.rag.modules.documents.application.DocumentErrors.VersionConflict;

import com.enterprise.rag.modules.documents.domain.DocumentVersion;
import java.nio.ByteBuffer;
import java.nio.charset.CharacterCodingException;
import java.nio.charset.CodingErrorAction;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.time.Clock;
import java.time.Instant;
import java.util.HexFormat;
import java.util.Locale;
import java.util.Optional;
import java.util.UUID;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.dao.DataIntegrityViolationException;
import org.springframework.stereotype.Service;

@Service
public class DocumentManagementService {

    private static final int MAX_FILE_NAME_LENGTH = 255;

    private final DocumentRepository repository;
    private final DocumentStorage storage;
    private final DocumentIngestionDispatcher ingestionDispatcher;
    private final Clock clock;
    private final long maxUploadBytes;

    public DocumentManagementService(
            DocumentRepository repository,
            DocumentStorage storage,
            DocumentIngestionDispatcher ingestionDispatcher,
            Clock clock,
            @Value("${documents.max-upload-bytes}") long maxUploadBytes) {
        this.repository = repository;
        this.storage = storage;
        this.ingestionDispatcher = ingestionDispatcher;
        this.clock = clock;
        this.maxUploadBytes = maxUploadBytes;
    }

    public DocumentVersion upload(
            UUID tenantId, String actorId, String fileName, String contentType, byte[] content) {
        validateUpload(fileName, contentType, content);
        UUID documentId = UUID.randomUUID();
        return saveVersion(tenantId, documentId, 1, actorId, fileName, normalizedType(contentType), content);
    }

    public DocumentVersion addVersion(
            UUID tenantId, UUID documentId, String actorId, String fileName, String contentType, byte[] content) {
        validateUpload(fileName, contentType, content);
        if (repository.findLatest(tenantId, documentId).isEmpty()) {
            throw new DocumentNotFound();
        }
        int versionNumber = repository.nextVersionNumber(tenantId, documentId);
        return saveVersion(tenantId, documentId, versionNumber, actorId,
                fileName, normalizedType(contentType), content);
    }

    public DocumentVersion getLatest(UUID tenantId, UUID documentId) {
        return repository.findLatest(tenantId, documentId).orElseThrow(DocumentNotFound::new);
    }

    public Download open(UUID tenantId, UUID documentId, Optional<Integer> requestedVersion) {
        DocumentVersion metadata = requestedVersion
                .map(version -> repository.findVersion(tenantId, documentId, version))
                .orElseGet(() -> repository.findLatest(tenantId, documentId))
                .orElseThrow(DocumentNotFound::new);
        return new Download(metadata, storage.open(metadata.objectKey()));
    }

    public void delete(UUID tenantId, UUID documentId) {
        if (!repository.softDelete(tenantId, documentId, Instant.now(clock))) {
            throw new DocumentNotFound();
        }
    }

    private DocumentVersion saveVersion(
            UUID tenantId,
            UUID documentId,
            int versionNumber,
            String actorId,
            String fileName,
            String contentType,
            byte[] content) {
        String objectKey = tenantId + "/" + documentId + "/" + versionNumber + "/" + UUID.randomUUID();
        String checksum = sha256(content);
        try {
            storage.put(objectKey, content, contentType);
        } catch (RuntimeException exception) {
            throw new StorageFailure("Document could not be stored.", exception);
        }

        DocumentVersion version = new DocumentVersion(documentId, tenantId, versionNumber,
                fileName, contentType, content.length, checksum, objectKey, Instant.now(clock), actorId);
        DocumentVersion saved;
        try {
            saved = versionNumber == 1 && repository.findLatest(tenantId, documentId).isEmpty()
                    ? repository.createDocument(version)
                    : repository.addVersion(version);
        } catch (DataIntegrityViolationException exception) {
            cleanupObject(objectKey, exception);
            throw new VersionConflict(exception);
        } catch (RuntimeException exception) {
            cleanupObject(objectKey, exception);
            throw exception;
        }
        ingestionDispatcher.dispatch(saved.ingestionJobId());
        return saved;
    }

    private void validateUpload(String fileName, String contentType, byte[] content) {
        if (content == null || content.length == 0) {
            throw new InvalidUpload("Document must not be empty.");
        }
        if (content.length > maxUploadBytes) {
            throw new UploadTooLarge();
        }
        if (fileName == null || fileName.isBlank() || fileName.length() > MAX_FILE_NAME_LENGTH
                || fileName.contains("/") || fileName.contains("\\")
                || fileName.equals(".") || fileName.equals("..")) {
            throw new InvalidUpload("File name is invalid.");
        }

        String normalizedType = normalizedType(contentType);
        String extension = fileName.substring(fileName.lastIndexOf('.') + 1).toLowerCase(Locale.ROOT);
        if (normalizedType.equals("application/pdf") && extension.equals("pdf")) {
            if (content.length < 5 || content[0] != '%' || content[1] != 'P' || content[2] != 'D'
                    || content[3] != 'F' || content[4] != '-') {
                throw new InvalidUpload("File content does not match the declared PDF type.");
            }
            return;
        }
        if (normalizedType.equals("text/plain") && extension.equals("txt")) {
            validateUtf8Text(content);
            return;
        }
        throw new UnsupportedDocumentType();
    }

    private static String normalizedType(String contentType) {
        if (contentType == null) {
            return "";
        }
        return contentType.split(";", 2)[0].trim().toLowerCase(Locale.ROOT);
    }

    private static void validateUtf8Text(byte[] content) {
        try {
            String text = StandardCharsets.UTF_8.newDecoder()
                    .onMalformedInput(CodingErrorAction.REPORT)
                    .onUnmappableCharacter(CodingErrorAction.REPORT)
                    .decode(ByteBuffer.wrap(content)).toString();
            if (text.indexOf('\0') >= 0) {
                throw new InvalidUpload("Text documents must not contain NUL bytes.");
            }
        } catch (CharacterCodingException exception) {
            throw new InvalidUpload("Text documents must use UTF-8 encoding.");
        }
    }

    private static String sha256(byte[] content) {
        try {
            return HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(content));
        } catch (NoSuchAlgorithmException exception) {
            throw new IllegalStateException("SHA-256 is not available in this runtime.", exception);
        }
    }

    private void cleanupObject(String objectKey, RuntimeException originalFailure) {
        try {
            storage.delete(objectKey);
        } catch (RuntimeException cleanupFailure) {
            originalFailure.addSuppressed(cleanupFailure);
        }
    }

    public record Download(DocumentVersion metadata, java.io.InputStream content) implements AutoCloseable {
        @Override
        public void close() throws java.io.IOException {
            content.close();
        }
    }
}
