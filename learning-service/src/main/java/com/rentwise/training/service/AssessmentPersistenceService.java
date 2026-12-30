
package com.rentwise.training.service;

import com.rentwise.profile.sync.ProfileSyncQueue;
import com.rentwise.training.dto.AssessmentFinishRequest;
import com.rentwise.training.dto.DiagnosisFinishResult;
import com.rentwise.common.exception.DomainException;
import com.rentwise.training.domain.*;
import com.rentwise.training.repository.*;
import org.springframework.http.HttpStatus;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.util.*;
import java.util.stream.Collectors;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

@Service
public class AssessmentPersistenceService {

    private final TrainingFacade trainingFacade;
    private final ProfileSyncQueue syncQueue;
    private final DiagnosisSessionRepository sessions;
    private final AnswerRecordRepository answers;
    private final LearningFactRevisionService revisions;

    public AssessmentPersistenceService(
            TrainingFacade trainingFacade,
            ProfileSyncQueue syncQueue,
            DiagnosisSessionRepository sessions,
            AnswerRecordRepository answers,
            LearningFactRevisionService revisions
    ) {
        this.trainingFacade = trainingFacade;
        this.syncQueue = syncQueue;
        this.sessions = sessions;
        this.answers = answers;
        this.revisions = revisions;
    }

    @Transactional
    public DiagnosisFinishResult saveAndFinish(
            Long userId,
            Long sessionId,
            AssessmentFinishRequest request
    ) {
        var session = sessions.lockOwned(sessionId, userId)
                .orElseThrow(() -> new DomainException(HttpStatus.NOT_FOUND, "Assessment session not found"));
        if (session.getSessionType() != SessionType.ASSESSMENT) {
            throw new DomainException(HttpStatus.BAD_REQUEST, "Not an assessment session");
        }
        String fingerprint = fingerprint(request);
        if (session.getStatus() == SessionStatus.FINISHED) {
            if (!fingerprint.equals(session.getFinishFingerprint())) {
                throw new DomainException(HttpStatus.CONFLICT, session.getFinishFingerprint() == null
                        ? "Historical assessment payload cannot be verified"
                        : "Assessment already finished with different answers");
            }
            return new DiagnosisFinishResult(sessionId, userId, true);
        }
        if (session.getStatus() != SessionStatus.STARTED) {
            throw new DomainException(HttpStatus.BAD_REQUEST, "Session is not open");
        }
        var existing = answers.findBySessionId(sessionId).stream()
                .collect(Collectors.toMap(AnswerRecord::getCaseId, a -> a));
        for (var input : request.answers()) {
            var previous = existing.get(input.caseId());
            if (previous != null) {
                if (!Objects.equals(previous.getSelectedClarify(), input.selectedClarify())) {
                    throw new DomainException(HttpStatus.CONFLICT, "Existing assessment answer differs or cannot be verified");
                }
            } else {
                trainingFacade.submitAssessmentAnswer(userId, sessionId, input.caseId(), input.selectedClarify());
            }
        }
        session.setFinishFingerprint(fingerprint);

        // 2. 验证测评答案并完成会话
        DiagnosisFinishResult finish =
                trainingFacade.finishAssessment(
                        userId,
                        sessionId
                );

        // 3. 同一事务内创建 Outbox 任务
        if (!finish.alreadyFinished()) {
            // The answer writes still own the user's revision lock. A replay must never rebind it.
            session.bindAssessmentRevision(revisions.current(userId));
            syncQueue.enqueue(finish.userId());
        }

        return finish;
    }

    private String fingerprint(AssessmentFinishRequest request) {
        if (request == null || request.answers() == null || request.answers().size() != RiskTopic.values().length
                || request.answers().stream().anyMatch(a -> a == null || a.caseId() == null)
                || request.answers().stream().map(a -> a.caseId()).distinct().count() != RiskTopic.values().length) {
            throw new DomainException(HttpStatus.BAD_REQUEST, "Assessment requires 5 distinct cases");
        }
        String canonical = request.answers().stream().sorted(Comparator.comparing(a -> a.caseId()))
                .map(a -> a.caseId() + ":" + a.selectedClarify()).collect(Collectors.joining(";"));
        try {
            return HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(canonical.getBytes(StandardCharsets.UTF_8)));
        } catch (NoSuchAlgorithmException e) { throw new IllegalStateException("SHA-256 unavailable", e); }
    }
}
