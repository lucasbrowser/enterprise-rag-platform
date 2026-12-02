package com.enterprise.rag.modules.documents;

import static org.assertj.core.api.Assertions.assertThat;
import static org.springframework.security.test.web.servlet.request.SecurityMockMvcRequestPostProcessors.jwt;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.delete;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.multipart;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.content;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

import com.enterprise.rag.AbstractDocumentIntegrationTest;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.util.HexFormat;
import java.util.UUID;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.boot.webmvc.test.autoconfigure.AutoConfigureMockMvc;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.mock.web.MockMultipartFile;
import org.springframework.test.web.servlet.MockMvc;
import org.springframework.test.web.servlet.MvcResult;

@SpringBootTest(properties = {
        "spring.security.oauth2.resourceserver.jwt.issuer-uri=https://issuer.invalid/realms/test",
        "spring.security.oauth2.resourceserver.jwt.audiences[0]=enterprise-rag-api"
})
@AutoConfigureMockMvc
class DocumentManagementIntegrationTests extends AbstractDocumentIntegrationTest {

    @Autowired
    private MockMvc mockMvc;

    @Autowired
    private JdbcTemplate jdbcTemplate;

    @Test
    void uploadsPersistsMetadataAndStoresSha256() throws Exception {
        UUID tenantId = UUID.randomUUID();
        byte[] content = "confidential document".getBytes(StandardCharsets.UTF_8);

        MvcResult result = mockMvc.perform(multipart("/api/v1/documents")
                        .file(textFile("notes.txt", content))
                        .with(jwt().jwt(token -> token.claim("tenant_id", tenantId.toString()))))
                        .andExpect(status().isCreated())
                        .andExpect(jsonPath("$.version").value(1))
                        .andExpect(jsonPath("$.sizeBytes").value(content.length))
                        .andReturn();

        String documentId = json(result, "$.id");
        String expectedChecksum = HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(content));
        assertThat(json(result, "$.checksumSha256")).isEqualTo(expectedChecksum);
        assertThat(jdbcTemplate.queryForObject("""
                SELECT count(*) FROM document_versions
                WHERE tenant_id = ? AND document_id = ? AND checksum_sha256 = ?
                """, Integer.class, tenantId, UUID.fromString(documentId), expectedChecksum)).isEqualTo(1);
        String ingestionJobId = json(result, "$.ingestionJobId");
        assertThat(jdbcTemplate.queryForObject("""
                SELECT status FROM ingestion_jobs
                WHERE id = ? AND tenant_id = ? AND document_id = ?
                """, String.class, UUID.fromString(ingestionJobId), tenantId, UUID.fromString(documentId)))
                .isEqualTo("PENDING");

        mockMvc.perform(get("/api/v1/documents/{id}/content", documentId)
                        .with(jwt().jwt(token -> token.claim("tenant_id", tenantId.toString()))))
                .andExpect(status().isOk())
                .andExpect(content().bytes(content));
    }

    @Test
    void requiresAuthenticationAndRejectsCrossTenantMetadataAndDownload() throws Exception {
        UUID tenantId = UUID.randomUUID();
        UUID anotherTenantId = UUID.randomUUID();
        String documentId = uploadText(tenantId, "private.txt", "private".getBytes(StandardCharsets.UTF_8));

        mockMvc.perform(get("/api/v1/documents/{id}", documentId))
                .andExpect(status().isUnauthorized());
        mockMvc.perform(get("/api/v1/documents/{id}", documentId)
                        .with(jwt().jwt(token -> token.claim("tenant_id", anotherTenantId.toString()))))
                .andExpect(status().isNotFound());
        mockMvc.perform(get("/api/v1/documents/{id}/content", documentId)
                        .with(jwt().jwt(token -> token.claim("tenant_id", anotherTenantId.toString()))))
                .andExpect(status().isNotFound());
    }

    @Test
    void rejectsAuthenticatedTokenWithoutTrustedTenantClaim() throws Exception {
        mockMvc.perform(multipart("/api/v1/documents")
                        .file(textFile("notes.txt", "content".getBytes(StandardCharsets.UTF_8)))
                        .with(jwt()))
                .andExpect(status().isForbidden());
    }

    @Test
    void storesAndDownloadsImmutableVersions() throws Exception {
        UUID tenantId = UUID.randomUUID();
        byte[] first = "version one".getBytes(StandardCharsets.UTF_8);
        byte[] second = "version two".getBytes(StandardCharsets.UTF_8);
        String documentId = uploadText(tenantId, "notes.txt", first);

        mockMvc.perform(multipart("/api/v1/documents/{id}/versions", documentId)
                        .file(textFile("notes.txt", second))
                        .with(jwt().jwt(token -> token.claim("tenant_id", tenantId.toString()))))
                .andExpect(status().isCreated())
                .andExpect(jsonPath("$.version").value(2));
        mockMvc.perform(get("/api/v1/documents/{id}/content", documentId)
                        .with(jwt().jwt(token -> token.claim("tenant_id", tenantId.toString()))))
                .andExpect(content().bytes(second));
        mockMvc.perform(get("/api/v1/documents/{id}/content?version=1", documentId)
                        .with(jwt().jwt(token -> token.claim("tenant_id", tenantId.toString()))))
                .andExpect(content().bytes(first));
    }

    @Test
    void rejectsUnsupportedAndMalformedDocuments() throws Exception {
        UUID tenantId = UUID.randomUUID();
        mockMvc.perform(multipart("/api/v1/documents")
                        .file(new MockMultipartFile("file", "notes.exe", "application/octet-stream", new byte[] {1}))
                        .with(jwt().jwt(token -> token.claim("tenant_id", tenantId.toString()))))
                .andExpect(status().isUnsupportedMediaType());
        mockMvc.perform(multipart("/api/v1/documents")
                        .file(new MockMultipartFile("file", "notes.txt", "text/plain", new byte[0]))
                        .with(jwt().jwt(token -> token.claim("tenant_id", tenantId.toString()))))
                .andExpect(status().isBadRequest());
        mockMvc.perform(multipart("/api/v1/documents")
                        .file(new MockMultipartFile("file", "fake.pdf", "application/pdf", "not pdf".getBytes()))
                        .with(jwt().jwt(token -> token.claim("tenant_id", tenantId.toString()))))
                .andExpect(status().isBadRequest());
    }

    @Test
    void logicalDeleteHidesAllVersionsAndKeepsMetadataForAudit() throws Exception {
        UUID tenantId = UUID.randomUUID();
        String documentId = uploadText(tenantId, "notes.txt", "content".getBytes(StandardCharsets.UTF_8));

        mockMvc.perform(delete("/api/v1/documents/{id}", documentId)
                        .with(jwt().jwt(token -> token.claim("tenant_id", tenantId.toString()))))
                .andExpect(status().isNoContent());
        mockMvc.perform(get("/api/v1/documents/{id}", documentId)
                        .with(jwt().jwt(token -> token.claim("tenant_id", tenantId.toString()))))
                .andExpect(status().isNotFound());
        assertThat(jdbcTemplate.queryForObject("""
                SELECT deleted_at IS NOT NULL FROM document_records WHERE id = ?
                """, Boolean.class, UUID.fromString(documentId))).isTrue();
    }

    private String uploadText(UUID tenantId, String fileName, byte[] content) throws Exception {
        MvcResult result = mockMvc.perform(multipart("/api/v1/documents")
                        .file(textFile(fileName, content))
                        .with(jwt().jwt(token -> token.claim("tenant_id", tenantId.toString()))))
                .andExpect(status().isCreated())
                .andReturn();
        return json(result, "$.id");
    }

    private static MockMultipartFile textFile(String fileName, byte[] content) {
        return new MockMultipartFile("file", fileName, "text/plain", content);
    }

    private static String json(MvcResult result, String expression) throws Exception {
        return com.jayway.jsonpath.JsonPath.read(result.getResponse().getContentAsString(), expression);
    }
}
