package com.enterprise.rag;

import org.junit.jupiter.api.Test;
import com.enterprise.rag.AbstractDocumentIntegrationTest;
import org.springframework.boot.test.context.SpringBootTest;

@SpringBootTest(properties = {
        "spring.security.oauth2.resourceserver.jwt.issuer-uri=https://issuer.invalid/realms/test",
        "spring.security.oauth2.resourceserver.jwt.audiences[0]=enterprise-rag-api"
})
class ApiApplicationTests extends AbstractDocumentIntegrationTest {

    @Test
    void contextLoads() {
        // The application foundation starts without requiring external services.
    }
}
