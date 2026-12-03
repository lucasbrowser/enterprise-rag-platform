package com.enterprise.rag.modules.search.application;

import java.util.List;
import java.util.UUID;
import org.springframework.stereotype.Service;

@Service
public class SemanticSearchService {
    private final SemanticSearchClient client;

    public SemanticSearchService(SemanticSearchClient client) {
        this.client = client;
    }

    public SemanticSearchClient.SearchResponse search(
            UUID trustedTenantId, String query, List<UUID> documentIds, List<String> contentTypes,
            int topK, double threshold) {
        if (trustedTenantId == null) {
            throw new IllegalArgumentException("Authenticated tenant context is required.");
        }
        return client.search(new SemanticSearchClient.SearchRequest(
                trustedTenantId, query, documentIds, contentTypes, topK, threshold));
    }
}
