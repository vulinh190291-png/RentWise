package com.rentwise.gateway;

import com.alibaba.csp.sentinel.slots.block.flow.FlowRuleManager;
import org.junit.jupiter.api.Test;
import org.springframework.mock.http.server.reactive.MockServerHttpRequest;
import org.springframework.mock.web.server.MockServerWebExchange;
import reactor.core.publisher.Mono;

import java.util.List;
import static org.assertj.core.api.Assertions.assertThat;

class CityDirectoryLimitTest {
    @Test
    void directoryBurstIsRejectedBeforeForwardingAndSiblingsRemainAvailable() {
        var filter = new CityDirectoryLimit(1);
        try {
            boolean rejected = false;
            for (int i = 0; i < 5 && !rejected; i++) {
                var exchange = MockServerWebExchange.from(MockServerHttpRequest.get("/api/content/cities"));
                filter.filter(exchange, e -> Mono.empty()).block();
                if (exchange.getResponse().getStatusCode() != null) {
                    assertThat(exchange.getResponse().getStatusCode().value()).isEqualTo(429);
                    assertThat(exchange.getResponse().getHeaders().getFirst("Retry-After")).isEqualTo("1");
                    assertThat(exchange.getResponse().getHeaders().getCacheControl()).isEqualTo("no-store");
                    rejected = true;
                }
                if (i == 0) assertThat(rejected).isFalse();
            }
            assertThat(rejected).isTrue();
            for (var request : List.of(MockServerHttpRequest.get("/api/content/cities/beijing"),
                    MockServerHttpRequest.options("/api/content/cities"))) {
                var exchange = MockServerWebExchange.from(request);
                var forwarded = new java.util.concurrent.atomic.AtomicBoolean();
                filter.filter(exchange, e -> Mono.fromRunnable(() -> forwarded.set(true))).block();
                assertThat(forwarded).isTrue();
            }
        } finally {
            FlowRuleManager.loadRules(List.of());
        }
    }
}
