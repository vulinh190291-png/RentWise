package com.rentwise.integration;

import com.rentwise.training.dto.AssessmentAnswerInput;
import com.rentwise.training.dto.AssessmentFinishRequest;
import com.rentwise.training.service.AssessmentWorkflowService;
import com.rentwise.training.service.DiagnosisWorkflowService;
import com.rentwise.training.service.TrainingFacade;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.test.context.ActiveProfiles;
import org.springframework.transaction.annotation.Transactional;

import static org.assertj.core.api.Assertions.assertThat;

@SpringBootTest
@ActiveProfiles("test")
@Transactional
class AssessmentWorkflowIntegrationTest {
    @Autowired TrainingFacade trainingFacade;
    @Autowired DiagnosisWorkflowService diagnosisWorkflowService;
    @Autowired AssessmentWorkflowService assessmentWorkflowService;
    @Autowired com.rentwise.training.repository.DiagnosisSessionRepository sessions;
    @Autowired com.rentwise.training.service.LearningFactRevisionService revisions;
    @Autowired org.springframework.jdbc.core.JdbcTemplate jdbc;

    @Test
    void completedAssessmentKeepsItsOriginalRevisionAfterTrainingAndFinishReplay() {
        long user = 612L;
        var diagnosis = trainingFacade.startDiagnosis(user);
        diagnosis.cases().forEach(c -> trainingFacade.submitDiagnosisAnswer(user, diagnosis.sessionId(), c.caseId(), false));
        diagnosisWorkflowService.finish(user, diagnosis.sessionId());
        var exam = assessmentWorkflowService.start(user);
        var request = new AssessmentFinishRequest(exam.cases().stream()
                .map(c -> new AssessmentAnswerInput(c.caseId(), true)).toList());
        assessmentWorkflowService.finish(user, exam.sessionId(), request);
        long captured = revisions.current(user);
        trainingFacade.recordAnswer(user, null, exam.cases().get(0).caseId(), false,
                com.rentwise.training.domain.AnswerSource.TRAINING);
        assessmentWorkflowService.finish(user, exam.sessionId(), request);
        sessions.flush();
        assertThat(revisions.current(user)).isEqualTo(captured + 1);
        assertThat(jdbc.queryForObject("select assessment_revision from diagnosis_session where id=?",
                Long.class, exam.sessionId())).isEqualTo(captured);
    }

    @Test
    void mixedTopicAssessmentPersistsAnswersUpdatesMasteryAndReturnsNextStageRecommendation() {
        Long userId = 601L;
        var diagnosis = trainingFacade.startDiagnosis(userId);
        diagnosis.cases().forEach(c -> trainingFacade.submitDiagnosisAnswer(userId, diagnosis.sessionId(), c.caseId(), false));
        var before = diagnosisWorkflowService.finish(userId, diagnosis.sessionId()).profile();

        var assessment = assessmentWorkflowService.start(userId);
        assertThat(assessment.cases()).extracting(c -> c.topic()).doesNotHaveDuplicates();
        assertThat(assessment.cases()).hasSize(5);

        var request = new AssessmentFinishRequest(assessment.cases().stream()
                .map(c -> new AssessmentAnswerInput(c.caseId(), true))
                .toList());
        var result = assessmentWorkflowService.finish(userId, assessment.sessionId(), request);

        assertThat(result.profile().topics()).hasSize(5);
        assertThat(result.profile().topics()).isNotEqualTo(before.topics());
        assertThat(result.nextTraining()).isNotNull();
        assertThat(trainingFacade.recentAnswersForUser(userId, 5)).hasSize(5);
    }
}
