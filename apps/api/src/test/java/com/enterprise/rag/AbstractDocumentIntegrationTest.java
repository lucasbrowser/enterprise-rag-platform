package com.enterprise.rag;

import io.minio.BucketExistsArgs;
import io.minio.MakeBucketArgs;
import io.minio.MinioClient;
import org.junit.jupiter.api.BeforeEach;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.test.context.DynamicPropertyRegistry;
import org.springframework.test.context.DynamicPropertySource;
import org.testcontainers.containers.GenericContainer;
import org.testcontainers.containers.PostgreSQLContainer;
import org.testcontainers.containers.wait.strategy.Wait;

public abstract class AbstractDocumentIntegrationTest {

    private static final String STORAGE_USER = "test-access";
    private static final String STORAGE_PASSWORD = "test-secret-password";

    static final PostgreSQLContainer<?> POSTGRES = new PostgreSQLContainer<>("pgvector/pgvector:0.8.1-pg18")
            .withDatabaseName("rag")
            .withUsername("rag_test")
            .withPassword("rag_test_password")
            .withInitScript("init-pgvector.sql");

    static final GenericContainer<?> OBJECT_STORAGE = new GenericContainer<>(
            "pgsty/silo:RELEASE.2026-09-16T00-00-00Z")
            .withEnv("MINIO_ROOT_USER", STORAGE_USER)
            .withEnv("MINIO_ROOT_PASSWORD", STORAGE_PASSWORD)
            .withCommand("server", "/data", "--console-address", ":9001")
            .withExposedPorts(9000)
            .waitingFor(Wait.forHttp("/minio/health/ready").forPort(9000).forStatusCode(200));

    static {
        POSTGRES.start();
        OBJECT_STORAGE.start();
    }

    @Autowired
    private MinioClient minioClient;

    @DynamicPropertySource
    static void registerInfrastructureProperties(DynamicPropertyRegistry registry) {
        registry.add("DATABASE_URL", POSTGRES::getJdbcUrl);
        registry.add("DATABASE_USER", POSTGRES::getUsername);
        registry.add("DATABASE_PASSWORD", POSTGRES::getPassword);
        registry.add("storage.minio.endpoint", () -> "http://" + OBJECT_STORAGE.getHost()
                + ":" + OBJECT_STORAGE.getMappedPort(9000));
        registry.add("storage.minio.access-key", () -> STORAGE_USER);
        registry.add("storage.minio.secret-key", () -> STORAGE_PASSWORD);
        registry.add("storage.minio.bucket", () -> "documents");
    }

    @BeforeEach
    void ensureObjectStorageBucket() throws Exception {
        if (!minioClient.bucketExists(BucketExistsArgs.builder().bucket("documents").build())) {
            minioClient.makeBucket(MakeBucketArgs.builder().bucket("documents").build());
        }
    }
}
