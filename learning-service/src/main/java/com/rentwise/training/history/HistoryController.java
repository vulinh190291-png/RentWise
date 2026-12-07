package com.rentwise.training.history;

import com.rentwise.common.exception.DomainException;
import com.rentwise.common.response.ApiResponse;
import com.rentwise.security.CurrentUser;
import com.rentwise.training.domain.AnswerSource;
import com.rentwise.training.domain.RiskTopic;
import org.springframework.http.HttpStatus;
import org.springframework.security.core.annotation.AuthenticationPrincipal;
import org.springframework.util.MultiValueMap;
import org.springframework.web.bind.annotation.*;
import java.util.Set;

@RestController
@RequestMapping("/api/learning/history")
public class HistoryController {
    private final LearningHistory history;
    public HistoryController(LearningHistory history) { this.history = history; }

    @GetMapping
    public ApiResponse<LearningHistory.Results> list(@AuthenticationPrincipal CurrentUser user,
            @RequestParam MultiValueMap<String,String> query) {
        validateKeys(query, Set.of("page", "size", "source", "topic", "correct"));
        int page = number(query.getFirst("page"), 0, 0, 10000);
        int size = number(query.getFirst("size"), 10, 1, 50);
        var correct = query.getFirst("correct");
        if (correct != null && !Set.of("true", "false").contains(correct)) throw invalid();
        AnswerSource source;
        RiskTopic topic;
        try {
            source = query.containsKey("source") ? AnswerSource.valueOf(query.getFirst("source")) : null;
            topic = query.containsKey("topic") ? RiskTopic.valueOf(query.getFirst("topic")) : null;
        } catch (IllegalArgumentException e) {
            throw invalid();
        }
        return ApiResponse.ok(history.list(user.id(), page, size, source, topic,
                correct == null ? null : Boolean.valueOf(correct)));
    }

    @GetMapping("/stats")
    public ApiResponse<LearningHistory.Stats> stats(@AuthenticationPrincipal CurrentUser user,
            @RequestParam MultiValueMap<String,String> query) {
        validateKeys(query, Set.of());
        return ApiResponse.ok(history.stats(user.id()));
    }

    @GetMapping("/{id}")
    public ApiResponse<LearningHistory.Detail> detail(@AuthenticationPrincipal CurrentUser user,
            @PathVariable long id, @RequestParam MultiValueMap<String,String> query) {
        validateKeys(query, Set.of());
        if (id < 1) throw invalid();
        return ApiResponse.ok(history.detail(user.id(), id));
    }

    private static void validateKeys(MultiValueMap<String,String> query, Set<String> allowed) {
        if (!allowed.containsAll(query.keySet()) ||
                query.values().stream().anyMatch(v -> v.size() != 1 || v.get(0).isBlank())) throw invalid();
    }
    private static int number(String value, int fallback, int min, int max) {
        if (value == null) return fallback;
        try {
            int n = Integer.parseInt(value);
            if (n >= min && n <= max) return n;
        } catch (NumberFormatException ignored) { }
        throw invalid();
    }
    private static DomainException invalid() {
        return new DomainException(HttpStatus.BAD_REQUEST, "Invalid learning history parameters");
    }
}
