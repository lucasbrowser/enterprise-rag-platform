package com.enterprise.rag.modules.search;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;

import com.enterprise.rag.modules.search.application.SemanticSearchClient;
import com.enterprise.rag.modules.search.application.SemanticSearchService;
import com.enterprise.rag.modules.search.presentation.SearchController;
import java.util.List;
import java.util.UUID;
import org.junit.jupiter.api.Test;
import org.springframework.security.access.AccessDeniedException;
import org.springframework.security.oauth2.jwt.Jwt;

class SemanticSearchServiceTests {

    @Test
    void forwardsTenantFromValidatedJwtAndDefaultsSearchControls() {
        UUID trustedTenant = UUID.randomUUID();
        SemanticSearchClient.SearchRequest[] captured = new SemanticSearchClient.SearchRequest[1];
        SemanticSearchService service = new SemanticSearchService(request -> {
            captured[0] = request;
            return new SemanticSearchClient.SearchResponse(List.of(), 1, 0.5, 0.5);
        });
        SearchController controller = new SearchController(service);
        Jwt jwt = Jwt.withTokenValue("opaque-test-token")
                .header("alg", "none")
                .claim("tenant_id", trustedTenant.toString())
                .build();

        controller.search(jwt, new SearchController.SearchRequest("policy query", null, null, null, null));

        assertThat(captured[0].tenantId()).isEqualTo(trustedTenant);
        assertThat(captured[0].topK()).isEqualTo(5);
        assertThat(captured[0].threshold()).isZero();
    }

    @Test
    void rejectsMissingTenantClaim() {
        SemanticSearchService service = new SemanticSearchService(request -> {
            throw new AssertionError("Search must not be called without trusted tenant context.");
        });
        SearchController controller = new SearchController(service);
        Jwt jwt = Jwt.withTokenValue("opaque-test-token")
                .header("alg", "none")
                .claim("sub", "test-user")
                .build();

        assertThatThrownBy(() -> controller.search(
                jwt, new SearchController.SearchRequest("policy query", null, null, 5, 0.0)))
                .isInstanceOf(AccessDeniedException.class);
    }
}
