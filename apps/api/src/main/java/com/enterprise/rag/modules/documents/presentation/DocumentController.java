package com.enterprise.rag.modules.documents.presentation;

import com.enterprise.rag.modules.documents.application.DocumentManagementService;
import com.enterprise.rag.modules.documents.domain.DocumentVersion;
import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.util.Optional;
import java.util.UUID;
import org.springframework.core.io.InputStreamResource;
import org.springframework.core.io.Resource;
import org.springframework.http.ContentDisposition;
import org.springframework.http.HttpHeaders;
import org.springframework.http.HttpStatus;
import org.springframework.http.MediaType;
import org.springframework.http.ResponseEntity;
import org.springframework.security.access.AccessDeniedException;
import org.springframework.security.core.annotation.AuthenticationPrincipal;
import org.springframework.security.oauth2.jwt.Jwt;
import org.springframework.web.bind.annotation.DeleteMapping;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RequestPart;
import org.springframework.web.bind.annotation.RestController;
import org.springframework.web.multipart.MultipartFile;
import org.springframework.web.servlet.support.ServletUriComponentsBuilder;

@RestController
@RequestMapping("/api/v1/documents")
public class DocumentController {

    private final DocumentManagementService documentManagement;

    public DocumentController(DocumentManagementService documentManagement) {
        this.documentManagement = documentManagement;
    }

    @PostMapping(consumes = MediaType.MULTIPART_FORM_DATA_VALUE)
    public ResponseEntity<DocumentResponse> upload(
            @AuthenticationPrincipal Jwt jwt,
            @RequestPart("file") MultipartFile file) throws IOException {
        DocumentVersion version = documentManagement.upload(tenantId(jwt), actorId(jwt),
                file.getOriginalFilename(), file.getContentType(), file.getBytes());
        return created(version);
    }

    @PostMapping(path = "/{documentId}/versions", consumes = MediaType.MULTIPART_FORM_DATA_VALUE)
    public ResponseEntity<DocumentResponse> addVersion(
            @AuthenticationPrincipal Jwt jwt,
            @PathVariable UUID documentId,
            @RequestPart("file") MultipartFile file) throws IOException {
        DocumentVersion version = documentManagement.addVersion(tenantId(jwt), documentId, actorId(jwt),
                file.getOriginalFilename(), file.getContentType(), file.getBytes());
        return created(version);
    }

    @GetMapping("/{documentId}")
    public DocumentResponse getMetadata(
            @AuthenticationPrincipal Jwt jwt,
            @PathVariable UUID documentId) {
        return DocumentResponse.from(documentManagement.getLatest(tenantId(jwt), documentId));
    }

    @GetMapping("/{documentId}/content")
    public ResponseEntity<Resource> download(
            @AuthenticationPrincipal Jwt jwt,
            @PathVariable UUID documentId,
            @RequestParam(required = false) Integer version) {
        DocumentManagementService.Download download = documentManagement.open(
                tenantId(jwt), documentId, Optional.ofNullable(version));
        DocumentVersion metadata = download.metadata();
        Resource body = new InputStreamResource(download.content());
        return ResponseEntity.ok()
                .contentType(MediaType.parseMediaType(metadata.contentType()))
                .contentLength(metadata.sizeBytes())
                .header(HttpHeaders.CONTENT_DISPOSITION,
                        ContentDisposition.attachment().filename(metadata.fileName(), StandardCharsets.UTF_8).build().toString())
                .body(body);
    }

    @DeleteMapping("/{documentId}")
    public ResponseEntity<Void> delete(
            @AuthenticationPrincipal Jwt jwt,
            @PathVariable UUID documentId) {
        documentManagement.delete(tenantId(jwt), documentId);
        return ResponseEntity.noContent().build();
    }

    private ResponseEntity<DocumentResponse> created(DocumentVersion version) {
        return ResponseEntity.status(HttpStatus.CREATED)
                .location(ServletUriComponentsBuilder.fromCurrentContextPath()
                        .path("/api/v1/documents/{documentId}")
                        .buildAndExpand(version.documentId()).toUri())
                .body(DocumentResponse.from(version));
    }

    private static UUID tenantId(Jwt jwt) {
        Object claim = jwt.getClaims().get("tenant_id");
        if (!(claim instanceof String tenantValue)) {
            throw new AccessDeniedException("Authenticated token does not include a valid tenant.");
        }
        try {
            return UUID.fromString(tenantValue);
        } catch (IllegalArgumentException exception) {
            throw new AccessDeniedException("Authenticated token does not include a valid tenant.", exception);
        }
    }

    private static String actorId(Jwt jwt) {
        if (jwt.getSubject() == null || jwt.getSubject().isBlank()) {
            throw new AccessDeniedException("Authenticated token does not include a subject.");
        }
        return jwt.getSubject();
    }
}
