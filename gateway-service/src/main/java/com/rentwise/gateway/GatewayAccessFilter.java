package com.rentwise.gateway;

import io.jsonwebtoken.JwtException;
import io.jsonwebtoken.JwtParser;
import io.jsonwebtoken.Jwts;
import io.jsonwebtoken.security.Keys;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.core.annotation.Order;
import org.springframework.http.HttpHeaders;
import org.springframework.http.HttpMethod;
import org.springframework.http.HttpStatus;
import org.springframework.http.MediaType;
import org.springframework.stereotype.Component;
import org.springframework.web.server.ServerWebExchange;
import org.springframework.web.server.WebFilter;
import org.springframework.web.server.WebFilterChain;
import reactor.core.publisher.Mono;

import java.nio.charset.StandardCharsets;
import java.util.Locale;
import java.util.Set;
import java.util.regex.Pattern;

@Component
@Order(-100)
final class GatewayAccessFilter implements WebFilter {
    private static final Pattern CITY = Pattern.compile("/api/content/cities/[a-z0-9]+(?:-[a-z0-9]+)*");
    private static final Set<String> ROLES = Set.of("LEARNER", "CONTENT_EDITOR", "ADMIN");
    private final JwtParser parser;

    GatewayAccessFilter(@Value("${security.jwt.secret}") String secret) {
        var key = Keys.hmacShaKeyFor(secret.getBytes(StandardCharsets.UTF_8));
        parser = Jwts.parser().verifyWith(key)
                .sig().clear().add(Jwts.SIG.HS256).and().build();
    }

    @Override
    public Mono<Void> filter(ServerWebExchange exchange, WebFilterChain chain) {
        var request = exchange.getRequest();
        String path = request.getURI().getRawPath();
        if (path.startsWith("/api/me/")) {
            exchange.getResponse().beforeCommit(() -> {
                exchange.getResponse().getHeaders().setCacheControl("no-store");
                return Mono.empty();
            });
        }
        if (!path.startsWith("/api/") || path.equals("/api/internal") || path.startsWith("/api/internal/")) {
            exchange.getResponse().setStatusCode(HttpStatus.NOT_FOUND);
            return exchange.getResponse().setComplete();
        }
        boolean anonymous = publicEndpoint(request.getMethod(), path);
        if (!anonymous && !validBearer(request.getHeaders())) {
            var response = exchange.getResponse();
            response.setStatusCode(HttpStatus.UNAUTHORIZED);
            response.getHeaders().set(HttpHeaders.WWW_AUTHENTICATE, "Bearer");
            response.getHeaders().setContentType(MediaType.APPLICATION_JSON);
            response.getHeaders().setCacheControl("no-store");
            byte[] body = "{\"success\":false,\"data\":null,\"message\":\"Authentication required\"}"
                    .getBytes(StandardCharsets.UTF_8);
            return response.writeWith(Mono.just(response.bufferFactory().wrap(body)));
        }
        var sanitized = request.mutate().headers(headers -> {
            // External clients never supply internal credentials or trusted identities.
            headers.keySet().removeIf(name -> {
                String lower = name.toLowerCase(Locale.ROOT);
                return lower.startsWith("x-") || lower.equals("remote-user") || lower.equals("tx_xid");
            });
            if (anonymous) {
                headers.remove(HttpHeaders.AUTHORIZATION);
            }
        }).build();
        return chain.filter(exchange.mutate().request(sanitized).build());
    }

    private static boolean publicEndpoint(HttpMethod method, String path) {
        if (HttpMethod.POST.equals(method)) {
            return path.equals("/api/auth/register") || path.equals("/api/auth/login");
        }
        return HttpMethod.GET.equals(method) && (path.equals("/api/content/cities")
                || path.equals("/api/content/compare") || CITY.matcher(path).matches());
    }

    private boolean validBearer(HttpHeaders headers) {
        var values = headers.get(HttpHeaders.AUTHORIZATION);
        if (values == null || values.size() != 1 || !values.get(0).startsWith("Bearer ")) {
            return false;
        }
        try {
            var claims = parser.parseSignedClaims(values.get(0).substring(7).trim()).getPayload();
            String username = claims.get("username", String.class);
            String role = claims.get("role", String.class);
            return claims.getExpiration() != null && Long.parseLong(claims.getSubject()) > 0
                    && username != null && !username.isBlank() && role != null && ROLES.contains(role);
        } catch (JwtException | IllegalArgumentException ex) {
            return false;
        }
    }
}
