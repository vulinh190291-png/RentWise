package com.rentwise.training.service;

import org.springframework.transaction.annotation.Isolation;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.transaction.annotation.Propagation;
import com.rentwise.common.exception.DomainException;
import com.rentwise.training.domain.RiskTopic;
import com.rentwise.training.dto.AnswerFactDto;
import org.springframework.http.HttpStatus;
import org.springframework.stereotype.Service;

import java.util.Arrays;
import java.util.List;

@Service
public class TrainingSnapshotService {

    private static final int WINDOW_SIZE = 8;

    private final TrainingFacade trainingFacade;
    private final LearningFactRevisionService factRevisions;

    public TrainingSnapshotService(
            TrainingFacade trainingFacade, LearningFactRevisionService factRevisions
    ) {
        this.trainingFacade = trainingFacade;
        this.factRevisions = factRevisions;
    }
    @Transactional(
            readOnly = true,
            isolation = Isolation.REPEATABLE_READ,
            propagation = Propagation.REQUIRES_NEW
    )

    public ProfileSnapshot build(Long userId) {

        // The revision and all facts must come from one committed MVCC snapshot.
        long snapshotVersion = factRevisions.current(userId);

        List<AnswerFactDto> recent =
                trainingFacade.recentAnswersForUser(
                        userId,
                        WINDOW_SIZE
                );

        if (recent.isEmpty()) {
            throw new DomainException(
                    HttpStatus.CONFLICT,
                    "No answer facts for user " + userId
            );
        }

        List<TopicFacts> topics =
                Arrays.stream(RiskTopic.values())
                        .map(topic -> new TopicFacts(
                                topic.name(),
                                topicAnswers(userId, topic)
                        ))
                        .toList();

        List<AnswerFact> recentUserAnswers =
                recent.stream()
                        .map(this::convert)
                        .toList();

        return new ProfileSnapshot(
                snapshotVersion,
                topics,
                recentUserAnswers
        );
    }

    private List<AnswerFact> topicAnswers(
            Long userId,
            RiskTopic topic
    ) {
        List<AnswerFactDto> records =
                trainingFacade.recentAnswers(
                        userId,
                        topic,
                        WINDOW_SIZE
                );

        if (records.isEmpty()) {
            throw new DomainException(
                    HttpStatus.CONFLICT,
                    "No answer facts for topic " + topic
            );
        }

        return records.stream()
                .map(this::convert)
                .toList();
    }

    private AnswerFact convert(AnswerFactDto fact) {
        return new AnswerFact(
                fact.topic().name(),
                fact.difficulty().name(),
                fact.correct()
        );
    }

    public record ProfileSnapshot(
            long snapshotVersion,
            List<TopicFacts> topics,
            List<AnswerFact> recentUserAnswers
    ) {
    }

    public record TopicFacts(
            String topic,
            List<AnswerFact> answers
    ) {
    }

    public record AnswerFact(
            String topic,
            String difficulty,
            boolean correct
    ) {
    }
}
