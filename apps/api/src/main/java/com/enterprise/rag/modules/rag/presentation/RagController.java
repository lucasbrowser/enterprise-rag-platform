package com.enterprise.rag.modules.rag.presentation;

import com.enterprise.rag.modules.rag.application.RagClient.RagResponse;
import com.enterprise.rag.modules.rag.application.RagService;
import jakarta.validation.Valid;
import jakarta.validation.constraints.DecimalMax;
import jakarta.validation.constraints.DecimalMin;
import jakarta.validation.constraints.Max;
import jakarta.validation.constraints.Min;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.Pattern;
import jakarta.validation.constraints.Size;
import java.util.List;
import java.util.UUID;
import org.springframework.security.access.AccessDeniedException;
import org.springframework.security.core.annotation.AuthenticationPrincipal;
import org.springframework.security.oauth2.jwt.Jwt;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

@RestController
@RequestMapping("/api/v1/rag/answers")
public class RagController {
    private final RagService ragService;

    public RagController(RagService ragService) {
        this.ragService = ragService;
    }

    @PostMapping
    public RagResponse answer(
            @AuthenticationPrincipal Jwt jwt, @Valid @RequestBody AnswerRequest request) {
        return ragService.answer(
                tenantId(jwt),
                request.question(),
                request.documentIds(),
                request.contentTypes(),
                request.topK() == null ? 5 : request.topK(),
                request.threshold() == null ? 0.0 : request.threshold());
    }

    private static UUID tenantId(Jwt jwt) {
        Object claim = jwt.getClaims().get("tenant_id");
        if (!(claim instanceof String value)) {
            throw new AccessDeniedException("Authenticated token does not include a valid tenant.");
        }
        try {
            return UUID.fromString(value);
        } catch (IllegalArgumentException exception) {
            throw new AccessDeniedException(
                    "Authenticated token does not include a valid tenant.", exception);
        }
    }

    public record AnswerRequest(
            @NotBlank @Size(max = 2000) String question,
            @Size(max = 100) List<UUID> documentIds,
            @Size(max = 2) List<@Pattern(regexp = "application/pdf|text/plain") String> contentTypes,
            @Min(1) @Max(50) Integer topK,
            @DecimalMin("-1.0") @DecimalMax("1.0") Double threshold) {}
}
