package com.enterprise.rag.modules.search.infrastructure;

import com.enterprise.rag.modules.search.application.SemanticSearchClient;
import java.net.http.HttpClient;
import java.time.Duration;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.http.HttpHeaders;
import org.springframework.http.client.JdkClientHttpRequestFactory;
import org.springframework.stereotype.Component;
import org.springframework.web.client.RestClient;
import org.springframework.web.client.RestClientException;
import org.springframework.web.server.ResponseStatusException;
import org.springframework.http.HttpStatus;

@Component
public class HttpSemanticSearchClient implements SemanticSearchClient {
    private final RestClient client;
    private final String serviceToken;

    public HttpSemanticSearchClient(
            @Value("${ai.service.base-url:http://localhost:8000}") String baseUrl,
            @Value("${AI_SERVICE_TOKEN:}") String serviceToken) {
        HttpClient httpClient = HttpClient.newBuilder().connectTimeout(Duration.ofSeconds(2)).build();
        JdkClientHttpRequestFactory requestFactory = new JdkClientHttpRequestFactory(httpClient);
        requestFactory.setReadTimeout(Duration.ofSeconds(15));
        this.client = RestClient.builder().baseUrl(baseUrl).requestFactory(requestFactory).build();
        this.serviceToken = serviceToken;
    }

    @Override
    public SearchResponse search(SearchRequest request) {
        if (serviceToken.isBlank()) {
            throw new ResponseStatusException(HttpStatus.SERVICE_UNAVAILABLE, "Search is unavailable.");
        }
        try {
            SearchResponse response = client.post()
                    .uri("/internal/v1/search")
                    .header(HttpHeaders.AUTHORIZATION, "Bearer " + serviceToken)
                    .body(request)
                    .retrieve()
                    .body(SearchResponse.class);
            if (response == null) {
                throw new ResponseStatusException(HttpStatus.BAD_GATEWAY, "Search service returned no result.");
            }
            return response;
        } catch (RestClientException exception) {
            throw new ResponseStatusException(
                    HttpStatus.SERVICE_UNAVAILABLE, "Search is temporarily unavailable.", exception);
        }
    }
}
