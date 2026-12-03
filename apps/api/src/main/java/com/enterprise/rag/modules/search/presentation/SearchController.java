package com.enterprise.rag.modules.search.presentation;

import com.enterprise.rag.modules.search.application.SemanticSearchClient.SearchResponse;
import com.enterprise.rag.modules.search.application.SemanticSearchService;
import java.util.List;
import java.util.UUID;
import jakarta.validation.Valid;
import jakarta.validation.constraints.DecimalMax;
import jakarta.validation.constraints.DecimalMin;
import jakarta.validation.constraints.Max;
import jakarta.validation.constraints.Min;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.Pattern;
import jakarta.validation.constraints.Size;
import org.springframework.security.access.AccessDeniedException;
import org.springframework.security.core.annotation.AuthenticationPrincipal;
import org.springframework.security.oauth2.jwt.Jwt;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

@RestController
@RequestMapping("/api/v1/search")
public class SearchController {
    private final SemanticSearchService searchService;

    public SearchController(SemanticSearchService searchService) {
        this.searchService = searchService;
    }

    @PostMapping
    public SearchResponse search(@AuthenticationPrincipal Jwt jwt, @Valid @RequestBody SearchRequest request) {
        return searchService.search(tenantId(jwt), request.query(), request.documentIds(),
                request.contentTypes(), request.topK() == null ? 5 : request.topK(),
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
            throw new AccessDeniedException("Authenticated token does not include a valid tenant.", exception);
        }
    }

    public record SearchRequest(
            @NotBlank @Size(max = 2000) String query,
            @Size(max = 100) List<UUID> documentIds,
            @Size(max = 2) List<@Pattern(regexp = "application/pdf|text/plain") String> contentTypes,
            @Min(1) @Max(50) Integer topK,
            @DecimalMin("-1.0") @DecimalMax("1.0") Double threshold) {}
}
