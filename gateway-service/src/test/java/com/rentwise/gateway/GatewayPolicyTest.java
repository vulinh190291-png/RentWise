package com.rentwise.gateway;

import io.jsonwebtoken.Jwts;
import io.jsonwebtoken.security.Keys;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.springframework.http.HttpHeaders;
import org.springframework.http.HttpStatus;
import org.springframework.mock.http.server.reactive.MockServerHttpRequest;
import org.springframework.mock.web.server.MockServerWebExchange;
import org.springframework.test.web.reactive.server.WebTestClient;

import javax.crypto.SecretKey;
import java.nio.charset.StandardCharsets;
import java.time.Instant;
import java.util.Date;
import java.util.List;
import java.util.UUID;

import static org.assertj.core.api.Assertions.assertThat;

class GatewayPolicyTest {
    private static final String ORIGIN = "http://localhost:5173";
    private final String secret = UUID.randomUUID().toString();
    private final SecretKey key = Keys.hmacShaKeyFor(secret.getBytes(StandardCharsets.UTF_8));
    private WebTestClient client;

    @BeforeEach
    void setup() {
        client = WebTestClient.bindToWebHandler(exchange -> {
            var request = exchange.getRequest();
            assertThat(request.getHeaders().getFirst("X-Internal-Key")).isNull();
            assertThat(request.getHeaders().getFirst("TX_XID")).isNull();
            assertThat(request.getHeaders().getFirst("X-User-Id")).isNull();
            var response = exchange.getResponse();
            response.getHeaders().set("Retained-Bearer",
                    Boolean.toString(request.getHeaders().containsKey(HttpHeaders.AUTHORIZATION)));
            response.setStatusCode(HttpStatus.OK);
            return response.setComplete();
        }).webFilter(new GatewayCorsConfiguration().gatewayCors(List.of(ORIGIN)), new GatewayAccessFilter(secret))
          .configureClient().baseUrl("http://localhost:8480").build();
    }

    private String token(SecretKey signingKey, Instant expiry) {
        return Jwts.builder().subject("18").claim("username", "test").claim("role", "LEARNER")
                .expiration(Date.from(expiry)).signWith(signingKey, Jwts.SIG.HS256).compact();
    }

    @Test
    void publicQueriesAndAuthOnlyMatchDeclaredMethodAndPath() {
        for (String path : List.of("/api/content/cities", "/api/content/cities/beijing", "/api/content/compare")) {
            client.get().uri(path).headers(h -> h.setBearerAuth("unused")).exchange()
                    .expectStatus().isOk().expectHeader().valueEquals("Retained-Bearer", "false");
        }
        for (String path : List.of("/api/auth/register", "/api/auth/login")) {
            client.post().uri(path).exchange().expectStatus().isOk();
            client.get().uri(path).exchange().expectStatus().isUnauthorized();
        }
        client.post().uri("/api/content/cities").exchange().expectStatus().isUnauthorized();
        client.get().uri("/api/content/new-feature").exchange().expectStatus().isUnauthorized();
    }

    @Test
    void protectedRequestForwardsOnlyVerifiedBearer() {
        client.get().uri("/api/users/me")
                .headers(h -> h.setBearerAuth(token(key, Instant.now().plusSeconds(60))))
                .header("X-User-Id", "42").header("X-Internal-Key", "untrusted")
                .header("TX_XID", "untrusted")
                .exchange().expectStatus().isOk().expectHeader().valueEquals("Retained-Bearer", "true");
    }

    @Test
    void rejectsMissingExpiredMalformedWrongSignatureAndMissingExpiry() {
        var protectedCall = client.get().uri("/api/users/me");
        protectedCall.header("X-User-Id", "18").exchange().expectStatus().isUnauthorized()
                .expectHeader().valueEquals("WWW-Authenticate", "Bearer")
                .expectBody().jsonPath("$.success").isEqualTo(false);
        for (String invalid : List.of("invalid", token(key, Instant.now().minusSeconds(60)),
                token(Jwts.SIG.HS256.key().build(), Instant.now().plusSeconds(60)),
                Jwts.builder().subject("18").claim("role", "LEARNER").claim("username", "test")
                        .signWith(key, Jwts.SIG.HS256).compact())) {
            client.get().uri("/api/users/me").headers(h -> h.setBearerAuth(invalid))
                    .exchange().expectStatus().isUnauthorized();
        }
    }

    @Test
    void internalPathsAreNotPublishedEvenWithBearer() {
        for (String path : List.of("/internal/training/users/18/snapshot", "/api/internal/training/users/18/snapshot")) {
            client.get().uri(path).headers(h -> h.setBearerAuth(token(key, Instant.now().plusSeconds(60))))
                    .exchange().expectStatus().isNotFound();
        }
    }

    @Test
    void preflightRunsBeforeAuthenticationAndRequiresApprovedOriginAndHeaders() {
        client.options().uri("/api/users/me").header("Origin", ORIGIN)
                .header("Access-Control-Request-Method", "GET")
                .header("Access-Control-Request-Headers", "Authorization")
                .exchange().expectStatus().isOk().expectHeader().valueEquals("Access-Control-Allow-Origin", ORIGIN)
                .expectHeader().doesNotExist("Retained-Bearer");
        client.options().uri("/api/users/me").header("Origin", ORIGIN)
                .header("Access-Control-Request-Method", "GET")
                .header("Access-Control-Request-Headers", "X-Internal-Key")
                .exchange().expectStatus().isForbidden();
        client.get().uri("/api/content/cities").header("Origin", "https://other.example")
                .exchange().expectStatus().isForbidden();
        client.get().uri("/api/users/me").header("Origin", ORIGIN).exchange().expectStatus().isUnauthorized()
                .expectHeader().valueEquals("Access-Control-Allow-Origin", ORIGIN);
    }

    @Test
    void personalRoutesRequireAuthenticationAndHaveScopedWritePreflight() {
        for (String path : List.of("/api/me/favorites", "/api/me/reading-history",
                "/api/me/compare-plans", "/api/me/reading-preference")) {
            client.get().uri(path).exchange().expectStatus().isUnauthorized()
                    .expectHeader().valueEquals(HttpHeaders.CACHE_CONTROL, "no-store");
            client.get().uri(path).headers(h -> h.setBearerAuth(token(key, Instant.now().plusSeconds(60))))
                    .exchange().expectStatus().isOk().expectHeader().valueEquals("Retained-Bearer", "true")
                    .expectHeader().valueEquals(HttpHeaders.CACHE_CONTROL, "no-store");
        }
        for (String method : List.of("PUT", "DELETE")) {
            client.options().uri("/api/me/favorites/story/beijing").header("Origin", ORIGIN)
                    .header("Access-Control-Request-Method", method).exchange().expectStatus().isOk();
            client.options().uri("/api/content/cities").header("Origin", ORIGIN)
                    .header("Access-Control-Request-Method", method).exchange().expectStatus().isForbidden();
        }
    }

    @Test
    void cachePolicyRefreshRetainsLastValidValueAndHonoursResponseBoundaries() {
        var cache = new CityDirectoryCache(0);
        var subscription = new DirectoryConfigSubscription(cache, "localhost", "", "test", "", "");
        subscription.receiveConfigInfo("120");
        subscription.receiveConfigInfo("9999");
        assertThat(cacheHeader(cache, "/api/content/cities", HttpStatus.OK)).contains("max-age=120", "private");
        assertThat(cacheHeader(cache, "/api/users/me", HttpStatus.OK)).isNull();
        assertThat(cacheHeader(cache, "/api/content/cities", HttpStatus.SERVICE_UNAVAILABLE)).isNull();
        subscription.receiveConfigInfo(null);
        assertThat(cacheHeader(cache, "/api/content/cities", HttpStatus.OK)).contains("max-age=0");
    }

    private String cacheHeader(CityDirectoryCache cache, String path, HttpStatus status) {
        var exchange = MockServerWebExchange.from(MockServerHttpRequest.get(path));
        cache.filter(exchange, current -> {
            current.getResponse().setStatusCode(status);
            return current.getResponse().setComplete();
        }).block();
        return exchange.getResponse().getHeaders().getCacheControl();
    }
}
