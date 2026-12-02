package com.rentwise.profile.service;

import com.alibaba.csp.sentinel.Entry;
import com.alibaba.csp.sentinel.SphU;
import com.alibaba.csp.sentinel.Tracer;
import com.alibaba.csp.sentinel.slots.block.BlockException;
import com.alibaba.csp.sentinel.slots.block.RuleConstant;
import com.alibaba.csp.sentinel.slots.block.degrade.DegradeRule;
import com.alibaba.csp.sentinel.slots.block.degrade.DegradeRuleManager;
import com.rentwise.common.exception.DomainException;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.boot.autoconfigure.condition.ConditionalOnProperty;
import org.springframework.http.HttpStatus;
import org.springframework.stereotype.Component;

import java.util.List;
import java.util.function.Supplier;

@Component
@ConditionalOnProperty(name = "rentwise.sentinel.enabled", havingValue = "true")
public final class ProfileCircuit {
    private static final String RESOURCE = "rentwise.profile.remote";

    public ProfileCircuit(@Value("${rentwise.sentinel.failure-limit}") int failures,
                          @Value("${rentwise.sentinel.open-seconds}") int openSeconds) {
        if (failures < 2 || openSeconds < 1) {
            throw new IllegalArgumentException("failure-limit must be >= 2 and open-seconds positive");
        }
        var rule = new DegradeRule(RESOURCE);
        rule.setGrade(RuleConstant.DEGRADE_GRADE_EXCEPTION_COUNT);
        // Sentinel 1.8.9 opens when errorCount is strictly greater than count.
        rule.setCount(failures - 1);
        rule.setMinRequestAmount(failures);
        rule.setStatIntervalMs(10_000);
        rule.setTimeWindow(openSeconds);
        DegradeRuleManager.loadRules(List.of(rule));
    }

    <T> T call(Supplier<T> remote) {
        Entry entry;
        try {
            entry = SphU.entry(RESOURCE);
        } catch (BlockException blocked) {
            throw new DomainException(HttpStatus.SERVICE_UNAVAILABLE, "Profile Service circuit is open");
        }
        try {
            return remote.get();
        } catch (RuntimeException ex) {
            // GET 404 proves the downstream responded, including during a half-open probe.
            if (!(ex instanceof DomainException domain && domain.status() == HttpStatus.NOT_FOUND)) {
                Tracer.traceEntry(ex, entry);
            }
            throw ex;
        } finally {
            entry.exit();
        }
    }
}
