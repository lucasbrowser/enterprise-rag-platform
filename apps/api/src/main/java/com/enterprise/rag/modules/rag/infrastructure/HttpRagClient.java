package com.enterprise.rag.modules.rag.infrastructure;

import com.enterprise.rag.modules.rag.application.RagClient;
import java.net.http.HttpClient;
import java.time.Duration;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.http.HttpHeaders;
import org.springframework.http.HttpStatus;
import org.springframework.http.client.JdkClientHttpRequestFactory;
import org.springframework.stereotype.Component;
import org.springframework.web.client.RestClient;
import org.springframework.web.client.RestClientException;
import org.springframework.web.client.RestClientResponseException;
import org.springframework.web.server.ResponseStatusException;

@Component
public class HttpRagClient implements RagClient {
    private final RestClient client;
    private final String serviceToken;

    public HttpRagClient(
            @Value("${ai.service.base-url:http://localhost:8000}") String baseUrl,
            @Value("${AI_SERVICE_TOKEN:}") String serviceToken) {
        HttpClient httpClient = HttpClient.newBuilder().connectTimeout(Duration.ofSeconds(2)).build();
        JdkClientHttpRequestFactory requestFactory = new JdkClientHttpRequestFactory(httpClient);
        requestFactory.setReadTimeout(Duration.ofSeconds(45));
        this.client = RestClient.builder().baseUrl(baseUrl).requestFactory(requestFactory).build();
        this.serviceToken = serviceToken;
    }

    @Override
    public RagResponse answer(RagRequest request) {
        if (serviceToken.isBlank()) {
            throw new ResponseStatusException(HttpStatus.SERVICE_UNAVAILABLE, "RAG is unavailable.");
        }
        try {
            RagResponse response = client.post()
                    .uri("/internal/v1/rag/answers")
                    .header(HttpHeaders.AUTHORIZATION, "Bearer " + serviceToken)
                    .body(request)
                    .retrieve()
                    .body(RagResponse.class);
            if (response == null) {
                throw new ResponseStatusException(
                        HttpStatus.BAD_GATEWAY, "RAG service returned no result.");
            }
            return response;
        } catch (RestClientResponseException exception) {
            if (exception.getStatusCode().is5xxServerError()) {
                throw new ResponseStatusException(
                        HttpStatus.SERVICE_UNAVAILABLE,
                        "RAG processing is temporarily unavailable.",
                        exception);
            }
            throw new ResponseStatusException(
                    HttpStatus.BAD_GATEWAY, "RAG service rejected the request.", exception);
        } catch (RestClientException exception) {
            throw new ResponseStatusException(
                    HttpStatus.SERVICE_UNAVAILABLE,
                    "RAG processing is temporarily unavailable.",
                    exception);
        }
    }
}
