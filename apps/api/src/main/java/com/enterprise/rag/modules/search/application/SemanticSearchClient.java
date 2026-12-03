package com.enterprise.rag.modules.search.application;

import java.util.List;
import java.util.UUID;

public interface SemanticSearchClient {
    SearchResponse search(SearchRequest request);

    record SearchRequest(
            UUID tenantId, String query, List<UUID> documentIds, List<String> contentTypes,
            int topK, double threshold) {}

    record SearchResponse(
            List<SearchResult> results, double elapsedMs, double embeddingElapsedMs, double databaseElapsedMs) {}

    record SearchResult(
            UUID chunkId,
            UUID documentId,
            String documentVersionId,
            String documentName,
            Integer pageNumber,
            int chunkIndex,
            String content,
            double similarityScore) {}
}
