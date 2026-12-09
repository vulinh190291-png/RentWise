package com.rentwise.personal;

import com.fasterxml.jackson.databind.ObjectMapper;
import com.rentwise.common.exception.DomainException;
import org.springframework.core.io.ClassPathResource;
import org.springframework.http.HttpStatus;
import org.springframework.stereotype.Component;

import java.io.IOException;
import java.util.List;
import java.util.Set;
import java.util.regex.Pattern;

@Component
class PersonalCatalog {
    private static final Pattern SLUG = Pattern.compile("[a-z0-9]+(?:-[a-z0-9]+)*");
    record Catalog(List<String> story, List<String> living, List<String> cities) {}

    private final Set<String> stories;
    private final Set<String> living;
    private final Set<String> cities;

    PersonalCatalog(ObjectMapper mapper) throws IOException {
        try (var stream = new ClassPathResource("personal-catalog.json").getInputStream()) {
            var catalog = mapper.readValue(stream, Catalog.class);
            stories = Set.copyOf(catalog.story());
            living = Set.copyOf(catalog.living());
            cities = Set.copyOf(catalog.cities());
        }
    }

    static DomainException invalid() {
        return new DomainException(HttpStatus.BAD_REQUEST, "Invalid personal workspace parameters");
    }

    static void checkType(String type) {
        if (!"story".equals(type) && !"living".equals(type)) throw invalid();
    }

    static void checkSlug(String slug) {
        if (slug == null || slug.length() > 96 || !SLUG.matcher(slug).matches()) throw invalid();
    }

    void requireArticle(String type, String id) {
        checkType(type);
        checkSlug(id);
        if (!(type.equals("story") ? stories : living).contains(id)) throw invalid();
    }

    void requirePair(String left, String right) {
        checkSlug(left);
        checkSlug(right);
        if (left.length() > 64 || right.length() > 64
                || left.equals(right) || !cities.contains(left) || !cities.contains(right)) throw invalid();
    }
}
