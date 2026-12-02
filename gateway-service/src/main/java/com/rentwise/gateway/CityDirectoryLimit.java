package com.rentwise.gateway;

import com.alibaba.csp.sentinel.EntryType;
import com.alibaba.csp.sentinel.SphO;
import com.alibaba.csp.sentinel.slots.block.RuleConstant;
import com.alibaba.csp.sentinel.slots.block.flow.FlowRule;
import com.alibaba.csp.sentinel.slots.block.flow.FlowRuleManager;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.boot.autoconfigure.condition.ConditionalOnProperty;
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
import java.util.List;

@Component
@Order(-90)
@ConditionalOnProperty(name = "rentwise.sentinel.enabled", havingValue = "true")
final class CityDirectoryLimit implements WebFilter {
    private static final String RESOURCE = "rentwise.city-directory";
    private static final byte[] LIMITED =
            "{\"success\":false,\"data\":null,\"message\":\"City directory request rate exceeded\"}"
                    .getBytes(StandardCharsets.UTF_8);

    CityDirectoryLimit(@Value("${rentwise.sentinel.directory-qps}") int qps) {
        if (qps < 1) {
            throw new IllegalArgumentException("directory-qps must be positive");
        }
        var rule = new FlowRule(RESOURCE);
        rule.setGrade(RuleConstant.FLOW_GRADE_QPS);
        rule.setCount(qps);
        FlowRuleManager.loadRules(List.of(rule));
    }

    @Override
    public Mono<Void> filter(ServerWebExchange exchange, WebFilterChain chain) {
        var request = exchange.getRequest();
        if (request.getMethod() != HttpMethod.GET || !"/api/content/cities".equals(request.getURI().getRawPath())) {
            return chain.filter(exchange);
        }
        // Only the admission decision is synchronous; no thread-local entry crosses a Reactor boundary.
        if (SphO.entry(RESOURCE, EntryType.IN)) {
            SphO.exit();
            return chain.filter(exchange);
        }
        var response = exchange.getResponse();
        response.setStatusCode(HttpStatus.TOO_MANY_REQUESTS);
        response.getHeaders().set(HttpHeaders.RETRY_AFTER, "1");
        response.getHeaders().setCacheControl("no-store");
        response.getHeaders().setContentType(MediaType.APPLICATION_JSON);
        return response.writeWith(Mono.just(response.bufferFactory().wrap(LIMITED)));
    }
}
