package com.rentwise.integration;

import com.rentwise.common.exception.DomainException;
import com.rentwise.plan.repository.TrainingPlanRepository;
import com.rentwise.profile.repository.UserMasteryRepository;
import com.rentwise.training.domain.AnswerRecord;
import com.rentwise.training.domain.AnswerSource;
import com.rentwise.training.domain.Difficulty;
import com.rentwise.training.domain.RiskTopic;
import com.rentwise.training.repository.AnswerRecordRepository;
import com.rentwise.training.service.DiagnosisWorkflowService;
import com.rentwise.training.service.LearningFactRevisionService;
import com.rentwise.training.service.TrainingFacade;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.http.HttpStatus;
import org.springframework.test.context.ActiveProfiles;
import org.springframework.transaction.annotation.Transactional;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;

@SpringBootTest
@ActiveProfiles("test")
@Transactional
class DiagnosisWorkflowIntegrationTest {
    @Autowired TrainingFacade trainingFacade;
    @Autowired DiagnosisWorkflowService diagnosisWorkflowService;
    @Autowired UserMasteryRepository masteryRepository;
    @Autowired TrainingPlanRepository planRepository;
    @Autowired AnswerRecordRepository answers;
    @Autowired LearningFactRevisionService revisions;

    @Test
    void replayAfterLostFirstAndLastResponsesReturnsOriginalAnswersAndFinishesOnce() {
        long user = 503L;
        var session = trainingFacade.startDiagnosis(user);
        assertThat(session.cases()).hasSize(10);
        long correct = 0;
        for (int i = 0; i < 10; i++) {
            long caseId = session.cases().get(i).caseId();
            boolean selected = i % 2 == 0;
            var first = trainingFacade.submitDiagnosisAnswer(user, session.sessionId(), caseId, selected);
            if (first.correct()) correct++;
            if (i == 0 || i == 9) {
                var replay = trainingFacade.submitDiagnosisAnswer(user, session.sessionId(), caseId, selected);
                assertThat(replay).isEqualTo(first);
                assertThat(revisions.current(user)).isEqualTo(i + 1L);
            }
        }
        var result = diagnosisWorkflowService.finish(user, session.sessionId());
        assertThat(result.profile().topics()).hasSize(5);
        assertThat(answers.countBySessionId(session.sessionId())).isEqualTo(10);
        assertThat(answers.historyCounts(user).getRightCount()).isEqualTo(correct);
        assertThat(revisions.current(user)).isEqualTo(10);
    }

    @Test
    void changedChoiceDoesNotReplaceOriginalAnswer() {
        long user = 504L;
        var session = trainingFacade.startDiagnosis(user);
        long caseId = session.cases().get(0).caseId();
        var first = trainingFacade.submitDiagnosisAnswer(user, session.sessionId(), caseId, false);
        assertThatThrownBy(() -> trainingFacade.submitDiagnosisAnswer(user, session.sessionId(), caseId, true))
                .isInstanceOfSatisfying(DomainException.class, e -> assertThat(e.status()).isEqualTo(HttpStatus.CONFLICT));
        assertThat(answers.findById(first.answerId()).orElseThrow().getSelectedClarify()).isFalse();
        assertThat(revisions.current(user)).isOne();
    }

    @Test
    void answerCannotBeReplayedByAnotherUser() {
        var session = trainingFacade.startDiagnosis(505L);
        long caseId = session.cases().get(0).caseId();
        trainingFacade.submitDiagnosisAnswer(505L, session.sessionId(), caseId, true);
        assertThatThrownBy(() -> trainingFacade.submitDiagnosisAnswer(506L, session.sessionId(), caseId, true))
                .isInstanceOfSatisfying(DomainException.class, e -> assertThat(e.status()).isEqualTo(HttpStatus.NOT_FOUND));
    }

    @Test
    void legacyAnswerWithoutOriginalChoiceIsNotInferredFromCurrentCase() {
        long user = 507L;
        var session = trainingFacade.startDiagnosis(user);
        var c = session.cases().get(0);
        answers.saveAndFlush(new AnswerRecord(user, session.sessionId(), c.caseId(),
                c.topic(), c.difficulty(), true, AnswerSource.DIAGNOSIS));
        assertThatThrownBy(() -> trainingFacade.submitDiagnosisAnswer(user, session.sessionId(), c.caseId(), true))
                .isInstanceOfSatisfying(DomainException.class, e -> assertThat(e.status()).isEqualTo(HttpStatus.CONFLICT));
        assertThat(answers.countBySessionId(session.sessionId())).isOne();
    }

    @Test
    void completesDiagnosisBuildsFiveTopicProfileAndRecommendsWeakestTopic() {
        Long userId = 501L;
        var started = trainingFacade.startDiagnosis(userId);
        started.cases().forEach(c -> {
            boolean correctChoice = c.difficulty() == Difficulty.EASY;
            boolean selected = c.topic() == RiskTopic.REPAIR_RESPONSIBILITY ? !correctChoice : correctChoice;
            trainingFacade.submitDiagnosisAnswer(userId, started.sessionId(), c.caseId(), selected);
        });

        var completed = diagnosisWorkflowService.finish(userId, started.sessionId());

        assertThat(completed.profile().topics()).hasSize(5);
        assertThat(completed.nextTraining().topic()).isEqualTo(RiskTopic.REPAIR_RESPONSIBILITY);
    }

    @Test
    void finishingSameDiagnosisTwiceDoesNotDuplicateMasteryOrPlan() {
        Long userId = 502L;
        var started = trainingFacade.startDiagnosis(userId);
        started.cases().forEach(c -> trainingFacade.submitDiagnosisAnswer(userId, started.sessionId(), c.caseId(), c.difficulty() == Difficulty.EASY));

        diagnosisWorkflowService.finish(userId, started.sessionId());
        diagnosisWorkflowService.finish(userId, started.sessionId());

        assertThat(masteryRepository.countByUserId(userId)).isEqualTo(5);
        assertThat(planRepository.countByUserId(userId)).isEqualTo(1);
    }
}
