package com.enterprise.rag.modules.rag.application;

import java.util.List;
import java.util.UUID;
import org.springframework.stereotype.Service;

@Service
public class RagService {
    private final RagClient client;

    public RagService(RagClient client) {
        this.client = client;
    }

    public RagClient.RagResponse answer(
            UUID trustedTenantId,
            String question,
            List<UUID> documentIds,
            List<String> contentTypes,
            int topK,
            double threshold) {
        if (trustedTenantId == null) {
            throw new IllegalArgumentException("Authenticated tenant context is required.");
        }
        return client.answer(new RagClient.RagRequest(
                trustedTenantId, question, documentIds, contentTypes, topK, threshold));
    }
}
