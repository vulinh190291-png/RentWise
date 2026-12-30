package com.rentwise.integration;

import com.rentwise.common.exception.DomainException;
import com.rentwise.profile.sync.*;
import com.rentwise.training.domain.*;
import com.rentwise.training.dto.*;
import com.rentwise.training.repository.*;
import com.rentwise.training.service.*;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.condition.EnabledIfEnvironmentVariable;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.boot.test.context.TestConfiguration;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Primary;
import org.springframework.dao.DataIntegrityViolationException;
import org.springframework.http.HttpStatus;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.test.context.ActiveProfiles;
import org.springframework.test.context.DynamicPropertyRegistry;
import org.springframework.test.context.DynamicPropertySource;
import org.springframework.test.context.bean.override.mockito.MockitoSpyBean;
import org.springframework.transaction.TransactionDefinition;
import org.springframework.transaction.PlatformTransactionManager;
import org.springframework.transaction.support.TransactionTemplate;

import java.util.*;
import java.util.concurrent.*;
import java.util.concurrent.atomic.AtomicLong;
import static org.assertj.core.api.Assertions.*;
import static org.mockito.Mockito.*;

@SpringBootTest
@ActiveProfiles("test")
class BusinessConsistencyIntegrationTest {
    @Autowired TrainingFacade training;
    @Autowired AssessmentPersistenceService assessment;
    @Autowired DiagnosisPersistenceService diagnosis;
    @Autowired TrainingSnapshotService snapshots;
    @Autowired AnswerRecordRepository answers;
    @Autowired DiagnosisSessionRepository sessions;
    @Autowired ProfileSyncJobRepository jobs;
    @Autowired PlatformTransactionManager transactions;
    @Autowired JdbcTemplate jdbc;
    @Autowired TrainingAnswerPersistenceService trainingPersistence;
    @MockitoSpyBean TrainingService trainingService;
    static final AtomicLong USERS = new AtomicLong(System.currentTimeMillis());

    @TestConfiguration
    static class RealOutbox {
        // Real DB outbox, but remote calls/worker remain disabled by the test profile.
        @Bean @Primary ProfileSyncQueue testQueue(ProfileSyncJobRepository repository) {
            return new ProfileSyncQueue(repository, true);
        }
    }

    @DynamicPropertySource
    static void database(DynamicPropertyRegistry properties) {
        String url = System.getenv("BACKEND02_TEST_DB_URL");
        if (url != null) {
            if (!url.matches("jdbc:mysql://127\\.0\\.0\\.1:3306/rentwise_backend02_[a-z0-9_]+(?:\\?.*)?")) {
                throw new IllegalArgumentException("Only isolated Backend02 test databases are allowed");
            }
            properties.add("spring.datasource.url", () -> url);
            properties.add("spring.datasource.driver-class-name", () -> "com.mysql.cj.jdbc.Driver");
            properties.add("spring.datasource.username", () -> System.getenv().getOrDefault("DB_USERNAME", "root"));
            properties.add("spring.datasource.password", () -> System.getenv("DB_PASSWORD"));
            properties.add("spring.jpa.hibernate.ddl-auto", () -> "validate");
        } else {
            properties.add("spring.datasource.url", () -> "jdbc:h2:mem:backend02;MODE=MySQL;DB_CLOSE_DELAY=-1;LOCK_TIMEOUT=5000");
        }
    }

    @Test void databaseRejectsDuplicateSessionCaseEvenWithoutServiceCheck() {
        long user = USERS.incrementAndGet();
        var s = training.startDiagnosis(user);
        var c = s.cases().get(0);
        training.submitDiagnosisAnswer(user, s.sessionId(), c.caseId(), true);
        assertThatThrownBy(() -> answers.saveAndFlush(new AnswerRecord(user, s.sessionId(), c.caseId(),
                c.topic(), c.difficulty(), true, AnswerSource.DIAGNOSIS)))
                .isInstanceOf(DataIntegrityViolationException.class);
        assertThat(answers.countBySessionId(s.sessionId())).isEqualTo(1);
    }

    @Test void assessmentSamePayloadReplaysAndDifferentPayloadConflicts() {
        long user = USERS.incrementAndGet();
        var s = training.startAssessment(user);
        var request = request(s, true);
        assertThat(assessment.saveAndFinish(user, s.sessionId(), request).alreadyFinished()).isFalse();
        var reversed = new ArrayList<>(request.answers());
        Collections.reverse(reversed);
        assertThat(assessment.saveAndFinish(user, s.sessionId(), new AssessmentFinishRequest(reversed)).alreadyFinished()).isTrue();
        assertStatus(() -> assessment.saveAndFinish(user, s.sessionId(), request(s, false)), HttpStatus.CONFLICT);
        assertThat(answers.countBySessionId(s.sessionId())).isEqualTo(5);
        assertThat(jobCount(user)).isEqualTo(1);
    }

    @Test void simultaneousAssessmentFinishCreatesOnlyOneFactSetAndOneOutbox() throws Exception {
        long user = USERS.incrementAndGet();
        var s = training.startAssessment(user);
        var results = parallel(6, () -> assessment.saveAndFinish(user, s.sessionId(), request(s, true)));
        assertThat(results).allMatch(DiagnosisFinishResult.class::isInstance);
        assertThat(results.stream().map(DiagnosisFinishResult.class::cast).filter(r -> !r.alreadyFinished()).count()).isEqualTo(1);
        assertThat(answers.countBySessionId(s.sessionId())).isEqualTo(5);
        assertThat(jobCount(user)).isEqualTo(1);
    }

    @Test void simultaneousIdenticalDiagnosisAnswersAllReturnTheOnePersistedResult() throws Exception {
        long user = USERS.incrementAndGet();
        var s = training.startDiagnosis(user);
        var results = parallel(8, () -> training.submitDiagnosisAnswer(user, s.sessionId(), s.cases().get(0).caseId(), true));
        assertThat(results).hasSize(8).allMatch(AnswerResult.class::isInstance).containsOnly(results.get(0));
        assertThat(answers.findBySessionId(s.sessionId())).extracting(AnswerRecord::getId)
                .containsExactly(((AnswerResult) results.get(0)).answerId());
        assertThat(revision(user)).isOne();
        assertThat(jobCount(user)).isZero();
    }

    @Test void simultaneousDifferentDiagnosisChoicesHaveOneWinner() throws Exception {
        long user = USERS.incrementAndGet();
        var s = training.startDiagnosis(user);
        var counter = new AtomicLong();
        var results = parallel(2, () -> training.submitDiagnosisAnswer(user, s.sessionId(),
                s.cases().get(0).caseId(), counter.incrementAndGet() == 1));
        assertThat(results.stream().filter(AnswerResult.class::isInstance)).hasSize(1);
        assertThat(results.stream().filter(DomainException.class::isInstance).map(DomainException.class::cast))
                .hasSize(1).allMatch(e -> e.status() == HttpStatus.CONFLICT);
        assertThat(answers.countBySessionId(s.sessionId())).isEqualTo(1);
        assertThat(revision(user)).isOne();
        assertThat(jobCount(user)).isZero();
    }

    @Test void diagnosisFinishIsAtomicIdempotentAndRejectsNewAnswers() throws Exception {
        long user = USERS.incrementAndGet();
        var s = diagnosed(user);
        var results = parallel(6, () -> diagnosis.finishAndEnqueue(user, s.sessionId()));
        assertThat(results).allMatch(DiagnosisFinishResult.class::isInstance);
        assertThat(results.stream().map(DiagnosisFinishResult.class::cast).filter(r -> !r.alreadyFinished()).count()).isEqualTo(1);
        assertThat(jobCount(user)).isEqualTo(1);
        assertStatus(() -> training.submitDiagnosisAnswer(user, s.sessionId(), s.cases().get(0).caseId(), true), HttpStatus.BAD_REQUEST);
        assertStatus(() -> training.submitDiagnosisAnswer(user, s.sessionId(), s.cases().get(0).caseId(), false), HttpStatus.BAD_REQUEST);
        assertThat(snapshots.build(user).snapshotVersion()).isEqualTo(10);
        assertThat(answers.countBySessionId(s.sessionId())).isEqualTo(10);
        assertThat(jobCount(user)).isEqualTo(1);
    }

    @Test void invalidAssessmentRollsBackAllFactsAndStateAndOutbox() {
        long user = USERS.incrementAndGet();
        var s = training.startAssessment(user);
        var invalid = new ArrayList<>(request(s, true).answers());
        invalid.set(4, new AssessmentAnswerInput(Long.MAX_VALUE, true));
        assertThatThrownBy(() -> assessment.saveAndFinish(user, s.sessionId(), new AssessmentFinishRequest(invalid)))
                .isInstanceOf(DomainException.class);
        assertThat(answers.countBySessionId(s.sessionId())).isZero();
        assertThat(sessions.findById(s.sessionId()).orElseThrow().getStatus()).isEqualTo(SessionStatus.STARTED);
        assertThat(jobCount(user)).isZero();
        assertThat(assessment.saveAndFinish(user, s.sessionId(), request(s, true)).alreadyFinished()).isFalse();
    }

    @Test void outerRollbackDoesNotLeaveFinishedStateOrOutbox() {
        long user = USERS.incrementAndGet();
        var s = training.startAssessment(user);
        new TransactionTemplate(transactions).executeWithoutResult(status -> {
            assessment.saveAndFinish(user, s.sessionId(), request(s, true));
            status.setRollbackOnly();
        });
        assertThat(answers.countBySessionId(s.sessionId())).isZero();
        assertThat(jobCount(user)).isZero();
        assertThat(sessions.findById(s.sessionId()).orElseThrow().getStatus()).isEqualTo(SessionStatus.STARTED);
    }

    @Test void secondWriterCannotCommitPastUncommittedFirstWriterForSameUser() throws Exception {
        long user = USERS.incrementAndGet();
        var s = diagnosed(user);
        var before = snapshots.build(user);
        var inserted = new CountDownLatch(1);
        var release = new CountDownLatch(1);
        ExecutorService pool = Executors.newFixedThreadPool(2);
        try {
            var first = pool.submit(() -> new TransactionTemplate(transactions).execute(status -> {
                var result = training.recordAnswer(user, null, s.cases().get(0).caseId(), true, AnswerSource.TRAINING);
                inserted.countDown(); await(release); return result;
            }));
            assertThat(inserted.await(5, TimeUnit.SECONDS)).isTrue();
            var started = new CountDownLatch(1);
            var second = pool.submit(() -> { started.countDown(); return training.recordAnswer(user, null,
                    s.cases().get(1).caseId(), false, AnswerSource.TRAINING); });
            assertThat(started.await(5, TimeUnit.SECONDS)).isTrue();
            assertThatThrownBy(() -> second.get(300, TimeUnit.MILLISECONDS)).isInstanceOf(TimeoutException.class);
            assertThat(snapshots.build(user)).isEqualTo(before);
            release.countDown();
            first.get(10, TimeUnit.SECONDS); second.get(10, TimeUnit.SECONDS);
            assertThat(snapshots.build(user).snapshotVersion()).isGreaterThan(before.snapshotVersion());
        } finally { release.countDown(); pool.shutdownNow(); pool.awaitTermination(10, TimeUnit.SECONDS); }
    }

    @Test void legacyMaxIdReproductionLosesLateLowerIdFactWithoutChangingVersion() throws Exception {
        // Deliberately bypass the new writer to reproduce the OLD allocation/commit protocol.
        // Isolated DB only. No production code uses this direct repository path.
        long user = USERS.incrementAndGet();
        var s = training.startDiagnosis(user);
        var c = s.cases().get(0);
        var inserted = new CountDownLatch(1);
        var release = new CountDownLatch(1);
        ExecutorService pool = Executors.newSingleThreadExecutor();
        try {
            var low = pool.submit(() -> new TransactionTemplate(transactions).execute(status -> {
                var row = answers.saveAndFlush(new AnswerRecord(user, null, c.caseId(), c.topic(), c.difficulty(), true, AnswerSource.TRAINING));
                inserted.countDown(); await(release); return row.getId();
            }));
            assertThat(inserted.await(5, TimeUnit.SECONDS)).isTrue();
            var high = answers.saveAndFlush(new AnswerRecord(user, null, c.caseId(), c.topic(), c.difficulty(), false, AnswerSource.TRAINING));
            long versionBefore = jdbc.queryForObject("select max(id) from answer_record where user_id=?", Long.class, user);
            assertThat(jdbc.queryForObject("select count(*) from answer_record where user_id=?", Long.class, user)).isEqualTo(1);
            release.countDown();
            assertThat(low.get(10, TimeUnit.SECONDS)).isLessThan(high.getId());
            assertThat(jdbc.queryForObject("select count(*) from answer_record where user_id=?", Long.class, user)).isEqualTo(2);
            assertThat(jdbc.queryForObject("select max(id) from answer_record where user_id=?", Long.class, user)).isEqualTo(versionBefore);
        } finally { release.countDown(); pool.shutdownNow(); pool.awaitTermination(10, TimeUnit.SECONDS); }
    }

    @Test void conflictingConcurrentAssessmentRequestsHaveOneWinner() throws Exception {
        long user = USERS.incrementAndGet();
        var s = training.startAssessment(user);
        var payload = new AtomicLong();
        var results = parallel(2, () -> assessment.saveAndFinish(user, s.sessionId(), request(s, payload.incrementAndGet() == 1)));
        assertThat(results.stream().filter(DiagnosisFinishResult.class::isInstance).count()).isEqualTo(1);
        assertThat(results.stream().filter(DomainException.class::isInstance).map(DomainException.class::cast))
                .hasSize(1).allMatch(e -> e.status() == HttpStatus.CONFLICT);
        assertThat(jobCount(user)).isEqualTo(1);
    }

    @Test void malformedAndWrongTopicAssessmentsCannotFinishOrLeavePartialWrites() {
        long user = USERS.incrementAndGet();
        var s = training.startAssessment(user);
        assertStatus(() -> assessment.saveAndFinish(user, s.sessionId(), new AssessmentFinishRequest(
                Collections.nCopies(5, new AssessmentAnswerInput(s.cases().get(0).caseId(), true)))), HttpStatus.BAD_REQUEST);
        var all = training.startDiagnosis(user).cases();
        assertStatus(() -> assessment.saveAndFinish(user, s.sessionId(), new AssessmentFinishRequest(
                all.subList(0, 5).stream().map(c -> new AssessmentAnswerInput(c.caseId(), true)).toList())), HttpStatus.BAD_REQUEST);
        assertThat(answers.countBySessionId(s.sessionId())).isZero();
        assertThat(jobCount(user)).isZero();
        assertStatus(() -> assessment.saveAndFinish(user+1000, s.sessionId(), request(s, true)), HttpStatus.NOT_FOUND);
    }

    @Test void historicalCompletedAssessmentDoesNotInventOriginalPayload() {
        long user = USERS.incrementAndGet();
        var s = training.startAssessment(user);
        s.cases().forEach(c -> training.submitAssessmentAnswer(user, s.sessionId(), c.caseId(), true));
        training.finishAssessment(user, s.sessionId()); // no finish fingerprint, like legacy rows
        assertStatus(() -> assessment.saveAndFinish(user, s.sessionId(), request(s, true)), HttpStatus.CONFLICT);
        assertThat(answers.countBySessionId(s.sessionId())).isEqualTo(5);
    }

    @Test void trainingRequestIdReplayPreservesFactRevisionAndConflictsOnChangedInput() {
        long user = USERS.incrementAndGet();
        var s = diagnosed(user);
        var id = UUID.randomUUID();
        var first = trainingPersistence.saveAnswer(user, s.cases().get(0).caseId(), true, id);
        long revision = snapshots.build(user).snapshotVersion();
        var replay = trainingPersistence.saveAnswer(user, s.cases().get(0).caseId(), true, id);
        assertThat(replay.answer()).isEqualTo(first.answer());
        assertThat(replay.syncJobId()).isNull();
        assertThat(snapshots.build(user).snapshotVersion()).isEqualTo(revision);
        assertStatus(() -> trainingPersistence.saveAnswer(user, s.cases().get(0).caseId(), false, id), HttpStatus.CONFLICT);
        assertThat(jobCount(user)).isEqualTo(1);
    }

    @Test void rolledBackAnswerDoesNotAdvanceRevisionAndLaterCommitDoes() {
        long user = USERS.incrementAndGet();
        var s = diagnosed(user);
        var before = snapshots.build(user);
        new TransactionTemplate(transactions).executeWithoutResult(status -> {
            training.recordAnswer(user, null, s.cases().get(0).caseId(), false, AnswerSource.TRAINING);
            status.setRollbackOnly();
        });
        assertThat(snapshots.build(user)).isEqualTo(before);
        training.recordAnswer(user, null, s.cases().get(0).caseId(), false, AnswerSource.TRAINING);
        assertThat(snapshots.build(user).snapshotVersion()).isEqualTo(before.snapshotVersion()+1);
    }

    @Test
    @EnabledIfEnvironmentVariable(named = "BACKEND02_TEST_DB_URL", matches = "jdbc:mysql:.*",
            disabledReason = "InnoDB RR snapshot contract: H2 RR permits phantom inserts; run against isolated MySQL")
    void snapshotKeepsRevisionAndFactsTogetherDuringConcurrentCommitEvenInsideReadCommitted() throws Exception {
        long user = USERS.incrementAndGet();
        var s = diagnosed(user);
        var before = snapshots.build(user);
        var revisionRead = new CountDownLatch(1);
        var resume = new CountDownLatch(1);
        doAnswer(invocation -> { revisionRead.countDown(); await(resume); return invocation.callRealMethod(); })
                .when(trainingService).recentAnswersForUser(user, 8);
        ExecutorService pool = Executors.newSingleThreadExecutor();
        try {
            var reading = pool.submit(() -> {
                var outer = new TransactionTemplate(transactions);
                outer.setIsolationLevel(TransactionDefinition.ISOLATION_READ_COMMITTED);
                return outer.execute(status -> snapshots.build(user));
            });
            assertThat(revisionRead.await(5, TimeUnit.SECONDS)).isTrue();
            training.recordAnswer(user, null, s.cases().get(0).caseId(), false, AnswerSource.TRAINING);
            resume.countDown();
            assertThat(reading.get(10, TimeUnit.SECONDS)).isEqualTo(before);
            reset(trainingService);
            assertThat(snapshots.build(user).snapshotVersion()).isEqualTo(before.snapshotVersion()+1);
            assertThat(snapshots.build(user).topics()).isNotEqualTo(before.topics());
        } finally { resume.countDown(); reset(trainingService); pool.shutdownNow(); pool.awaitTermination(10, TimeUnit.SECONDS); }
    }

    private DiagnosisStartResponse diagnosed(long user) {
        var s = training.startDiagnosis(user);
        s.cases().forEach(c -> training.submitDiagnosisAnswer(user, s.sessionId(), c.caseId(), true));
        return s;
    }
    private AssessmentFinishRequest request(DiagnosisStartResponse s, boolean value) {
        return new AssessmentFinishRequest(s.cases().stream().map(c -> new AssessmentAnswerInput(c.caseId(), value)).toList());
    }
    private long jobCount(long user) { return jdbc.queryForObject("select count(*) from profile_sync_outbox where user_id=?", Long.class, user); }
    private long revision(long user) { return jdbc.queryForObject("select revision from learning_fact_revision where user_id=?", Long.class, user); }
    private void assertStatus(Runnable action, HttpStatus status) {
        assertThatThrownBy(action::run).isInstanceOfSatisfying(DomainException.class, e -> assertThat(e.status()).isEqualTo(status));
    }
    private static void await(CountDownLatch latch) {
        try { if (!latch.await(10, TimeUnit.SECONDS)) throw new AssertionError("Barrier timed out"); }
        catch (InterruptedException e) { Thread.currentThread().interrupt(); throw new AssertionError(e); }
    }
    private List<Object> parallel(int n, Callable<?> action) throws Exception {
        ExecutorService pool = Executors.newFixedThreadPool(n);
        var start = new CountDownLatch(1);
        try {
            List<Future<Object>> tasks = new ArrayList<>();
            for (int i=0;i<n;i++) tasks.add(pool.submit(() -> { await(start); try { return action.call(); } catch (Exception e) { return e; } }));
            start.countDown();
            List<Object> results = new ArrayList<>();
            for (var task : tasks) results.add(task.get(15, TimeUnit.SECONDS));
            return results;
        } finally { pool.shutdownNow(); pool.awaitTermination(10, TimeUnit.SECONDS); }
    }
}
