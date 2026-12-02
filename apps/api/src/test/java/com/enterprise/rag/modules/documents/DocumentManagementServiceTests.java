package com.enterprise.rag.modules.documents;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.Mockito.doThrow;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.never;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.when;

import com.enterprise.rag.modules.documents.application.DocumentErrors.InvalidUpload;
import com.enterprise.rag.modules.documents.application.DocumentErrors.StorageFailure;
import com.enterprise.rag.modules.documents.application.DocumentManagementService;
import com.enterprise.rag.modules.documents.application.DocumentIngestionDispatcher;
import com.enterprise.rag.modules.documents.application.DocumentRepository;
import com.enterprise.rag.modules.documents.application.DocumentStorage;
import com.enterprise.rag.modules.documents.domain.DocumentVersion;
import java.time.Clock;
import java.time.Instant;
import java.time.ZoneOffset;
import java.util.Optional;
import java.util.UUID;
import org.junit.jupiter.api.Test;

class DocumentManagementServiceTests {

    private final DocumentRepository repository = mock(DocumentRepository.class);
    private final DocumentStorage storage = mock(DocumentStorage.class);
    private final DocumentIngestionDispatcher ingestionDispatcher = mock(DocumentIngestionDispatcher.class);
    private final Clock clock = Clock.fixed(Instant.parse("2026-11-30T00:00:00Z"), ZoneOffset.UTC);
    private final DocumentManagementService service = new DocumentManagementService(
            repository, storage, ingestionDispatcher, clock, 1024);

    @Test
    void storesChecksumMetadataAfterSuccessfulObjectUpload() {
        UUID tenantId = UUID.randomUUID();
        byte[] content = "hello".getBytes();
        when(repository.createDocument(any())).thenAnswer(invocation -> invocation.getArgument(0));

        DocumentVersion saved = service.upload(tenantId, "user-1", "hello.txt", "text/plain", content);

        assertThat(saved.checksumSha256())
                .isEqualTo("2cf24dba5fb0a30e26e83b2ac5b9e29e1b161e5c1fa7425e73043362938b9824");
        assertThat(saved.versionNumber()).isEqualTo(1);
        assertThat(saved.tenantId()).isEqualTo(tenantId);
        verify(storage).put(saved.objectKey(), content, "text/plain");
        verify(repository).createDocument(saved);
        verify(ingestionDispatcher).dispatch(saved.ingestionJobId());
    }

    @Test
    void rejectsMalformedPdfBeforeCallingStorage() {
        assertThatThrownBy(() -> service.upload(UUID.randomUUID(), "user-1", "broken.pdf",
                "application/pdf", "not a pdf".getBytes()))
                .isInstanceOf(InvalidUpload.class);

        verify(storage, never()).put(any(), any(), any());
        verify(repository, never()).createDocument(any());
    }

    @Test
    void rejectsUploadsLargerThanConfiguredLimit() {
        assertThatThrownBy(() -> service.upload(UUID.randomUUID(), "user-1", "large.txt",
                "text/plain", new byte[1025]))
                .hasMessage("Document exceeds the configured upload limit.");

        verify(storage, never()).put(any(), any(), any());
    }

    @Test
    void rejectsInvalidUtf8TextBeforeCallingStorage() {
        assertThatThrownBy(() -> service.upload(UUID.randomUUID(), "user-1", "invalid.txt",
                "text/plain", new byte[] {(byte) 0xc3, 0x28}))
                .isInstanceOf(InvalidUpload.class);

        verify(storage, never()).put(any(), any(), any());
    }

    @Test
    void reportsStorageFailureAndDoesNotPersistMetadata() {
        doThrow(new IllegalStateException("storage offline"))
                .when(storage).put(any(), any(), any());

        assertThatThrownBy(() -> service.upload(UUID.randomUUID(), "user-1", "hello.txt",
                "text/plain", "hello".getBytes()))
                .isInstanceOf(StorageFailure.class);

        verify(repository, never()).createDocument(any());
    }

    @Test
    void cleansStoredObjectWhenMetadataInsertFails() {
        UUID tenantId = UUID.randomUUID();
        when(repository.createDocument(any())).thenThrow(new IllegalStateException("database offline"));

        assertThatThrownBy(() -> service.upload(tenantId, "user-1", "hello.txt",
                "text/plain", "hello".getBytes()))
                .isInstanceOf(IllegalStateException.class);

        verify(storage).delete(org.mockito.ArgumentMatchers.startsWith(tenantId.toString() + "/"));
    }

    @Test
    void refusesVersionRequestsForDocumentsOutsideTheCurrentTenant() {
        UUID tenantId = UUID.randomUUID();
        UUID documentId = UUID.randomUUID();
        when(repository.findLatest(tenantId, documentId)).thenReturn(Optional.empty());

        assertThatThrownBy(() -> service.addVersion(tenantId, documentId, "user-1", "new.txt",
                "text/plain", "hello".getBytes()))
                .hasMessage("Document was not found.");

        verify(storage, never()).put(any(), any(), any());
    }
}
