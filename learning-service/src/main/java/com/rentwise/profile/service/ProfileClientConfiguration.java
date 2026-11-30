package com.rentwise.profile.service;

import org.springframework.beans.factory.ObjectProvider;
import org.springframework.beans.factory.annotation.Qualifier;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.boot.autoconfigure.condition.ConditionalOnProperty;
import org.springframework.cloud.client.loadbalancer.LoadBalanced;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.http.client.SimpleClientHttpRequestFactory;
import org.springframework.web.client.RestClient;
import org.springframework.web.client.RestClientException;

import java.net.URI;

@Configuration(proxyBeanMethods = false)
@ConditionalOnProperty(prefix = "rentwise.profile", name = "remote-enabled", havingValue = "true")
public class ProfileClientConfiguration {
    @Bean
    @LoadBalanced
    @ConditionalOnProperty(prefix = "rentwise.profile", name = "mode", havingValue = "discovery")
    RestClient.Builder profileDiscoveryBuilder() {
        // This interceptor wraps Cloud's resolution failure, without leaking instance addresses.
        return RestClient.builder().requestInterceptor((request, body, execution) -> {
            try {
                return execution.execute(request, body);
            } catch (IllegalStateException ex) {
                throw new RestClientException("Profile service discovery failed", ex);
            }
        });
    }

    @Bean
    RestClient profileRestClient(
            @Qualifier("profileDiscoveryBuilder") ObjectProvider<RestClient.Builder> discoveryBuilder,
            @Value("${rentwise.profile.mode:fixed}") String mode,
            @Value("${rentwise.profile.base-url:http://127.0.0.1:8083}") String baseUrl,
            @Value("${rentwise.profile.service-id:profile-service}") String serviceId,
            @Value("${rentwise.profile.connect-timeout-ms:2000}") int connectTimeout,
            @Value("${rentwise.profile.read-timeout-ms:5000}") int readTimeout,
            @Value("${rentwise.internal-key}") String internalKey) {
        if (connectTimeout <= 0 || readTimeout <= 0) {
            throw new IllegalArgumentException("Profile timeouts must be positive milliseconds");
        }
        if (internalKey.isBlank()) {
            throw new IllegalArgumentException("INTERNAL_API_KEY must not be blank");
        }
        RestClient.Builder builder;
        String target;
        switch (mode) {
            case "fixed" -> {
                URI uri = URI.create(baseUrl);
                if (!("http".equals(uri.getScheme()) || "https".equals(uri.getScheme()))
                        || uri.getHost() == null || uri.getUserInfo() != null
                        || uri.getQuery() != null || uri.getFragment() != null) {
                    throw new IllegalArgumentException("Profile fixed URL must be HTTP(S) without credentials, query or fragment");
                }
                builder = RestClient.builder();
                target = baseUrl;
            }
            case "discovery" -> {
                if (!serviceId.matches("[A-Za-z0-9][A-Za-z0-9-]*")) {
                    throw new IllegalArgumentException("Invalid Profile service ID");
                }
                builder = discoveryBuilder.getObject().clone();
                target = "http://" + serviceId;
            }
            default -> throw new IllegalArgumentException("Profile mode must be fixed or discovery");
        }
        var factory = new SimpleClientHttpRequestFactory() {
            @Override
            protected void prepareConnection(java.net.HttpURLConnection connection, String method)
                    throws java.io.IOException {
                super.prepareConnection(connection, method);
                // An instance must never redirect the internal credential to another origin.
                connection.setInstanceFollowRedirects(false);
            }
        };
        factory.setConnectTimeout(connectTimeout);
        factory.setReadTimeout(readTimeout);
        return builder.requestFactory(factory).baseUrl(target)
                .defaultHeader("X-Internal-Key", internalKey)
                .defaultStatusHandler(org.springframework.http.HttpStatusCode::is3xxRedirection,
                        (request, response) -> { throw new RestClientException("Profile redirects are not allowed"); })
                .build();
    }
}
