package com.enterprise.rag.modules.rag.application;

import java.util.List;
import java.util.UUID;

public interface RagClient {
    RagResponse answer(RagRequest request);

    record RagRequest(
            UUID tenantId,
            String question,
            List<UUID> documentIds,
            List<String> contentTypes,
            int topK,
            double threshold) {}

    record RagResponse(
            UUID executionId,
            String answer,
            RagStatus status,
            List<RagCitation> citations,
            RagMetrics metrics) {}

    record RagCitation(
            String sourceId,
            UUID chunkId,
            UUID documentId,
            String documentVersionId,
            String documentName,
            Integer pageNumber,
            int chunkIndex,
            double similarityScore) {}

    record RagMetrics(
            double retrievalMs,
            double contextBuildMs,
            double generationMs,
            double totalMs,
            int retrievedSourceCount,
            int usedSourceCount,
            int citedSourceCount,
            String model,
            String promptVersion,
            Integer inputTokens,
            Integer outputTokens,
            List<RagNodeMetric> nodeMetrics,
            int transitionCount,
            int retrievalAttemptCount,
            int llmCallCount,
            String evidenceAssessment,
            String citationValidation,
            String finalStatus,
            String failureStage) {}

    record RagNodeMetric(String node, String status, double durationMs) {}

    enum RagStatus {
        ANSWERED,
        INSUFFICIENT_EVIDENCE,
        NO_RESULTS,
        PROVIDER_UNAVAILABLE,
        PROCESSING_ERROR
    }
}
