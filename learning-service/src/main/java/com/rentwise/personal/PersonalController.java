package com.rentwise.personal;

import com.fasterxml.jackson.databind.JsonNode;
import com.rentwise.common.response.ApiResponse;
import com.rentwise.security.CurrentUser;
import jakarta.servlet.http.HttpServletRequest;
import org.springframework.security.core.annotation.AuthenticationPrincipal;
import org.springframework.web.bind.annotation.*;

import java.io.IOException;
import java.util.Set;

import static com.rentwise.personal.PersonalCatalog.invalid;
import static com.rentwise.personal.PersonalWorkspace.Articles.*;

@RestController
@RequestMapping("/api/me")
class PersonalController {
    private final PersonalWorkspace workspace;

    PersonalController(PersonalWorkspace workspace) { this.workspace = workspace; }

    record Saved(boolean saved) {}
    record Recorded(boolean recorded) {}
    record Preference(boolean enabled) {}

    @ModelAttribute
    void validateRequest(HttpServletRequest request) throws IOException {
        String path = request.getServletPath();
        if (path.isEmpty()) path = request.getRequestURI().substring(request.getContextPath().length());
        boolean get = "GET".equals(request.getMethod());
        Set<String> allowed = Set.of();
        if (get && (path.equals("/api/me/favorites") || path.equals("/api/me/reading-history"))) {
            allowed = Set.of("page", "size", "type");
        } else if (get && path.equals("/api/me/compare-plans")) {
            allowed = Set.of("page", "size");
        }
        var params = request.getParameterMap();
        if (!allowed.containsAll(params.keySet()) || params.values().stream().anyMatch(
                values -> values.length != 1 || values[0].isBlank())) throw invalid();
        boolean acceptsBody = ("PUT".equals(request.getMethod()) && path.equals("/api/me/reading-preference"))
                || ("POST".equals(request.getMethod()) && path.equals("/api/me/compare-plans"));
        if (!acceptsBody && (request.getContentLengthLong() > 0 || (request.getContentLengthLong() < 0
                && request.getInputStream().read() != -1))) {
            throw invalid();
        }
    }

    private int number(String value, int fallback, int min, int max) {
        if (value == null) return fallback;
        try {
            int n = Integer.parseInt(value);
            if (n >= min && n <= max) return n;
        } catch (NumberFormatException ignored) { }
        throw invalid();
    }

    @GetMapping("/favorites")
    ApiResponse<PersonalWorkspace.Page<PersonalWorkspace.Article>> favorites(@AuthenticationPrincipal CurrentUser user,
            @RequestParam(required = false) String type, @RequestParam(required = false) String page,
            @RequestParam(required = false) String size) {
        return ApiResponse.ok(workspace.articles(user.id(), FAVORITES, type,
                number(page, 0, 0, 10000), number(size, 10, 1, 50)));
    }

    @GetMapping("/favorites/{type}/{id}")
    ApiResponse<Saved> favorite(@AuthenticationPrincipal CurrentUser user, @PathVariable String type, @PathVariable String id) {
        return ApiResponse.ok(new Saved(workspace.favorite(user.id(), type, id)));
    }

    @PutMapping("/favorites/{type}/{id}")
    ApiResponse<Saved> saveFavorite(@AuthenticationPrincipal CurrentUser user, @PathVariable String type, @PathVariable String id) {
        workspace.saveFavorite(user.id(), type, id);
        return ApiResponse.ok(new Saved(true));
    }

    @DeleteMapping("/favorites/{type}/{id}")
    ApiResponse<Saved> deleteFavorite(@AuthenticationPrincipal CurrentUser user, @PathVariable String type, @PathVariable String id) {
        workspace.removeArticle(user.id(), FAVORITES, type, id);
        return ApiResponse.ok(new Saved(false));
    }

    @GetMapping("/reading-history")
    ApiResponse<PersonalWorkspace.Page<PersonalWorkspace.Article>> history(@AuthenticationPrincipal CurrentUser user,
            @RequestParam(required = false) String type, @RequestParam(required = false) String page,
            @RequestParam(required = false) String size) {
        return ApiResponse.ok(workspace.articles(user.id(), READING, type,
                number(page, 0, 0, 10000), number(size, 10, 1, 50)));
    }

    @PutMapping("/reading-history/{type}/{id}")
    ApiResponse<Recorded> read(@AuthenticationPrincipal CurrentUser user, @PathVariable String type, @PathVariable String id) {
        return ApiResponse.ok(new Recorded(workspace.recordReading(user.id(), type, id)));
    }

    @DeleteMapping("/reading-history/{type}/{id}")
    ApiResponse<Void> deleteReading(@AuthenticationPrincipal CurrentUser user, @PathVariable String type, @PathVariable String id) {
        workspace.removeArticle(user.id(), READING, type, id);
        return ApiResponse.ok(null);
    }

    @DeleteMapping("/reading-history")
    ApiResponse<Void> clearHistory(@AuthenticationPrincipal CurrentUser user) {
        workspace.clearReading(user.id());
        return ApiResponse.ok(null);
    }

    @GetMapping("/reading-preference")
    ApiResponse<Preference> preference(@AuthenticationPrincipal CurrentUser user) {
        return ApiResponse.ok(new Preference(workspace.readingEnabled(user.id())));
    }

    @PutMapping("/reading-preference")
    ApiResponse<Preference> preference(@AuthenticationPrincipal CurrentUser user, @RequestBody JsonNode body) {
        if (!body.isObject() || body.size() != 1 || !body.path("enabled").isBoolean()) throw invalid();
        boolean enabled = body.get("enabled").booleanValue();
        workspace.setReadingEnabled(user.id(), enabled);
        return ApiResponse.ok(new Preference(enabled));
    }

    @GetMapping("/compare-plans")
    ApiResponse<PersonalWorkspace.Page<PersonalWorkspace.Comparison>> plans(@AuthenticationPrincipal CurrentUser user,
            @RequestParam(required = false) String page, @RequestParam(required = false) String size) {
        return ApiResponse.ok(workspace.comparisons(user.id(), number(page, 0, 0, 10000), number(size, 10, 1, 50)));
    }

    @PostMapping("/compare-plans")
    ApiResponse<PersonalWorkspace.Comparison> savePlan(@AuthenticationPrincipal CurrentUser user, @RequestBody JsonNode body) {
        if (!body.isObject() || body.size() != 2 || !body.path("left").isTextual() || !body.path("right").isTextual()) {
            throw invalid();
        }
        return ApiResponse.ok(workspace.saveComparison(user.id(), body.get("left").textValue(), body.get("right").textValue()));
    }

    @DeleteMapping("/compare-plans/{id}")
    ApiResponse<Void> deletePlan(@AuthenticationPrincipal CurrentUser user, @PathVariable long id) {
        workspace.removeComparison(user.id(), id);
        return ApiResponse.ok(null);
    }
}
