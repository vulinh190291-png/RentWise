package com.rentwise.training.history;

import com.rentwise.common.exception.DomainException;
import com.rentwise.training.domain.*;
import com.rentwise.training.repository.*;
import org.springframework.data.domain.PageRequest;
import org.springframework.data.domain.Sort;
import org.springframework.data.jpa.domain.Specification;
import org.springframework.http.HttpStatus;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import java.time.Instant;
import java.util.List;

@Service
@Transactional(readOnly = true)
public class LearningHistory {
    private final AnswerRecordRepository answers;
    private final TrainingCaseRepository cases;
    private final TrainingAnswerSubmissionRepository submissions;

    public LearningHistory(AnswerRecordRepository answers, TrainingCaseRepository cases,
                           TrainingAnswerSubmissionRepository submissions) {
        this.answers = answers;
        this.cases = cases;
        this.submissions = submissions;
    }

    public record Row(long id, AnswerSource source, RiskTopic topic, Difficulty difficulty,
                      boolean correct, Instant answeredAt, long caseId, Long sessionId) {
        static Row from(AnswerRecord a) {
            return new Row(a.getId(), a.getSource(), a.getTopic(), a.getDifficulty(),
                    a.isCorrect(), a.getAnsweredAt(), a.getCaseId(), a.getSessionId());
        }
    }
    public record Results(int page, int size, long total, List<Row> items) {}
    public record Stats(long total, long correct, long incorrect) {}
    public record CurrentCase(String clauseText, String question, String explanation, String followUpQuestion) {}
    public record Detail(Row record, Boolean selectedClarify, CurrentCase currentCase) {}

    public Results list(long owner, int page, int size, AnswerSource source, RiskTopic topic, Boolean correct) {
        Specification<AnswerRecord> filter = (r,q,b) -> b.equal(r.get("userId"), owner);
        if (source != null) filter = filter.and((r,q,b) -> b.equal(r.get("source"), source));
        if (topic != null) filter = filter.and((r,q,b) -> b.equal(r.get("topic"), topic));
        if (correct != null) filter = filter.and((r,q,b) -> b.equal(r.get("correct"), correct));
        var matches = answers.findAll(filter, PageRequest.of(page, size,
                Sort.by(Sort.Direction.DESC, "answeredAt", "id")));
        return new Results(page, size, matches.getTotalElements(), matches.stream().map(Row::from).toList());
    }

    public Stats stats(long owner) {
        var counts = answers.historyCounts(owner);
        return new Stats(counts.getTotal(), counts.getRightCount(), counts.getTotal() - counts.getRightCount());
    }

    public Detail detail(long owner, long id) {
        var a = answers.findByUserIdAndId(owner, id).orElseThrow(() ->
                new DomainException(HttpStatus.NOT_FOUND, "Learning record not found"));
        Boolean selected = a.getSelectedClarify();
        if (selected == null && a.getSource() == AnswerSource.TRAINING) {
            var saved = submissions.originalSelections(owner, id, a.getCaseId());
            if (saved.size() == 1) selected = saved.get(0);
        }
        var current = cases.findById(a.getCaseId()).filter(TrainingCase::isActive)
                .map(c -> new CurrentCase(c.getClauseText(), c.getQuestion(), c.getExplanation(), c.getFollowUpQuestion()))
                .orElse(null);
        return new Detail(Row.from(a), selected, current);
    }
}
