package com.rentwise.gateway;

import org.springframework.beans.factory.annotation.Value;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.core.annotation.Order;
import org.springframework.web.cors.CorsConfiguration;
import org.springframework.web.cors.reactive.CorsWebFilter;
import org.springframework.web.cors.reactive.UrlBasedCorsConfigurationSource;

import java.util.List;

@Configuration
class GatewayCorsConfiguration {
    @Bean
    @Order(-200)
    CorsWebFilter gatewayCors(@Value("${rentwise.cors.origins}") List<String> origins) {
        if (origins.contains("*")) {
            throw new IllegalArgumentException("Configure explicit CORS origins");
        }
        var policy = new CorsConfiguration();
        policy.setAllowedOrigins(origins);
        policy.setAllowedMethods(List.of("GET", "POST"));
        policy.setAllowedHeaders(List.of("Authorization", "Content-Type", "Accept"));
        policy.setMaxAge(600L);
        var paths = new UrlBasedCorsConfigurationSource();
        var personal = new CorsConfiguration(policy);
        personal.setAllowedMethods(List.of("GET", "POST", "PUT", "DELETE"));
        paths.registerCorsConfiguration("/api/me/**", personal);
        paths.registerCorsConfiguration("/api/**", policy);
        return new CorsWebFilter(paths);
    }
}
