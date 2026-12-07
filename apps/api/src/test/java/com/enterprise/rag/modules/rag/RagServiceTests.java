package com.enterprise.rag.modules.rag;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;

import com.enterprise.rag.modules.rag.application.RagClient;
import com.enterprise.rag.modules.rag.application.RagService;
import com.enterprise.rag.modules.rag.presentation.RagController;
import java.util.List;
import java.util.UUID;
import org.junit.jupiter.api.Test;
import org.springframework.security.access.AccessDeniedException;
import org.springframework.security.oauth2.jwt.Jwt;

class RagServiceTests {

    @Test
    void forwardsOnlyTenantFromValidatedJwtAndAppliesSearchDefaults() {
        UUID trustedTenant = UUID.randomUUID();
        RagClient.RagRequest[] captured = new RagClient.RagRequest[1];
        RagClient.RagResponse expected = new RagClient.RagResponse(
                UUID.randomUUID(),
                "Grounded answer [S1].",
                RagClient.RagStatus.ANSWERED,
                List.of(),
                new RagClient.RagMetrics(
                        1,
                        2,
                        3,
                        6,
                        1,
                        1,
                        1,
                        "model",
                        "1",
                        10,
                        5,
                        List.of(new RagClient.RagNodeMetric("retrieve", "COMPLETED", 1)),
                        2,
                        1,
                        1,
                        "SUFFICIENT",
                        "VALID",
                        "ANSWERED",
                        null));
        RagService service = new RagService(request -> {
            captured[0] = request;
            return expected;
        });
        RagController controller = new RagController(service);
        Jwt jwt = Jwt.withTokenValue("opaque-test-token")
                .header("alg", "none")
                .claim("tenant_id", trustedTenant.toString())
                .build();

        RagClient.RagResponse actual = controller.answer(
                jwt, new RagController.AnswerRequest("Question?", null, null, null, null));

        assertThat(actual).isEqualTo(expected);
        assertThat(captured[0].tenantId()).isEqualTo(trustedTenant);
        assertThat(captured[0].topK()).isEqualTo(5);
        assertThat(captured[0].threshold()).isZero();
    }

    @Test
    void rejectsMissingTenantClaimBeforeCallingPython() {
        RagService service = new RagService(request -> {
            throw new AssertionError("RAG must not run without trusted tenant context.");
        });
        RagController controller = new RagController(service);
        Jwt jwt = Jwt.withTokenValue("opaque-test-token")
                .header("alg", "none")
                .claim("sub", "test-user")
                .build();

        assertThatThrownBy(() -> controller.answer(
                        jwt, new RagController.AnswerRequest("Question?", null, null, 5, 0.0)))
                .isInstanceOf(AccessDeniedException.class);
    }
}
