package com.enterprise.rag.modules.documents.infrastructure;

import com.enterprise.rag.modules.documents.application.DocumentIngestionDispatcher;
import java.net.http.HttpClient;
import java.time.Duration;
import java.util.UUID;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.http.HttpHeaders;
import org.springframework.http.client.JdkClientHttpRequestFactory;
import org.springframework.stereotype.Component;
import org.springframework.web.client.RestClient;
import org.springframework.web.client.RestClientException;

@Component
public class HttpDocumentIngestionDispatcher implements DocumentIngestionDispatcher {

    private static final Logger LOGGER = LoggerFactory.getLogger(HttpDocumentIngestionDispatcher.class);

    private final RestClient client;
    private final String serviceToken;

    public HttpDocumentIngestionDispatcher(
            @Value("${ai.service.base-url:http://localhost:8000}") String baseUrl,
            @Value("${AI_SERVICE_TOKEN:}") String serviceToken) {
        HttpClient httpClient = HttpClient.newBuilder().connectTimeout(Duration.ofSeconds(1)).build();
        JdkClientHttpRequestFactory requestFactory = new JdkClientHttpRequestFactory(httpClient);
        requestFactory.setReadTimeout(Duration.ofSeconds(2));
        this.client = RestClient.builder().baseUrl(baseUrl).requestFactory(requestFactory).build();
        this.serviceToken = serviceToken;
    }

    @Override
    public void dispatch(UUID ingestionJobId) {
        if (serviceToken.isBlank()) {
            LOGGER.warn("AI_SERVICE_TOKEN is not configured; durable ingestion job will be picked up by the worker. jobId={}",
                    ingestionJobId);
            return;
        }
        try {
            client.post()
                    .uri("/internal/v1/ingestion/jobs/{jobId}/dispatch", ingestionJobId)
                    .header(HttpHeaders.AUTHORIZATION, "Bearer " + serviceToken)
                    .retrieve()
                    .toBodilessEntity();
        } catch (RestClientException exception) {
            LOGGER.warn("Could not notify AI service; durable job remains pending for reconciliation. jobId={}",
                    ingestionJobId);
        }
    }
}
