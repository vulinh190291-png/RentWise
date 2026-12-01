package com.rentwise.gateway;

import org.springframework.beans.factory.annotation.Value;
import org.springframework.cloud.gateway.filter.GatewayFilterChain;
import org.springframework.cloud.gateway.filter.GlobalFilter;
import org.springframework.http.CacheControl;
import org.springframework.http.HttpHeaders;
import org.springframework.http.HttpMethod;
import org.springframework.http.HttpStatus;
import org.springframework.stereotype.Component;
import org.springframework.web.server.ServerWebExchange;
import reactor.core.publisher.Mono;

import java.time.Duration;

@Component
final class CityDirectoryCache implements GlobalFilter {
    private final int localSeconds;
    private volatile int seconds;

    CityDirectoryCache(@Value("${rentwise.directory-cache-seconds}") int localSeconds) {
        this.localSeconds = bounded(localSeconds);
        this.seconds = localSeconds;
    }

    void apply(String config) {
        seconds = config == null ? localSeconds : bounded(Integer.parseInt(config.strip()));
    }

    private static int bounded(int value) {
        if (value < 0 || value > 3600) {
            throw new IllegalArgumentException("City directory cache duration must be between 0 and 3600 seconds");
        }
        return value;
    }

    @Override
    public Mono<Void> filter(ServerWebExchange exchange, GatewayFilterChain chain) {
        var request = exchange.getRequest();
        if (HttpMethod.GET.equals(request.getMethod()) && "/api/content/cities".equals(request.getURI().getRawPath())) {
            var response = exchange.getResponse();
            response.beforeCommit(() -> {
                var headers = response.getHeaders();
                if (HttpStatus.OK.equals(response.getStatusCode()) && !headers.containsKey(HttpHeaders.CACHE_CONTROL)
                        && !headers.containsKey(HttpHeaders.SET_COOKIE)) {
                    headers.setCacheControl(CacheControl.maxAge(Duration.ofSeconds(seconds)).cachePrivate());
                }
                return Mono.empty();
            });
        }
        return chain.filter(exchange);
    }
}
