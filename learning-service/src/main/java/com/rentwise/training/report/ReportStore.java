package com.rentwise.training.report;

import com.rentwise.common.exception.DomainException;
import com.rentwise.training.domain.SessionStatus;
import com.rentwise.training.domain.SessionType;
import com.rentwise.training.repository.DiagnosisSessionRepository;
import jakarta.persistence.EntityManager;
import org.apache.seata.core.context.RootContext;
import org.apache.seata.rm.datasource.ConnectionProxy;
import org.hibernate.Session;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import static org.springframework.http.HttpStatus.*;

@Service
public class ReportStore {
    public record Target(long userId, long sessionId, long revision) {}
    public record State(Target target, boolean saved) {}

    private final DiagnosisSessionRepository sessions;
    private final EntityManager entities;

    ReportStore(DiagnosisSessionRepository sessions, EntityManager entities) {
        this.sessions = sessions;
        this.entities = entities;
    }

    private Target target(long user, long session, boolean lock) {
        var row = (lock ? sessions.lockOwned(session, user) : sessions.findByIdAndUserId(session, user))
                .orElseThrow(() -> new DomainException(NOT_FOUND, "Assessment not found"));
        if (row.getSessionType() != SessionType.ASSESSMENT || row.getStatus() != SessionStatus.FINISHED
                || row.getAssessmentRevision() == null || row.getAssessmentRevision() <= 0) {
            throw new DomainException(CONFLICT, "No verifiable completed assessment revision");
        }
        return new Target(user, session, row.getAssessmentRevision());
    }

    @Transactional(readOnly = true)
    public State read(long user, long session) {
        Target target = target(user, session, false);
        var report = entities.find(AssessmentReport.class, session);
        if (report == null) return new State(target, false);
        if (!report.matches(target) || !report.confirmed()) throw pending();
        return new State(target, true);
    }

    @Transactional
    public void prepare(Target requested) {
        if (!RootContext.inGlobalTransaction()) throw disabled();
        entities.unwrap(Session.class).doWork(connection -> {
            if (!(connection instanceof ConnectionProxy)) throw disabled();
        });
        Target current = target(requested.userId(), requested.sessionId(), true);
        if (!current.equals(requested)) throw new DomainException(CONFLICT, "Assessment revision changed");
        // Serialize concurrent saves on the owned session. Never adopt another AT branch's unconfirmed row.
        if (entities.find(AssessmentReport.class, current.sessionId()) != null) throw pending();
        entities.persist(new AssessmentReport(current));
        entities.flush();
    }

    @Transactional
    public void confirm(Target expected) {
        if (RootContext.inGlobalTransaction()) throw pending();
        var row = entities.find(AssessmentReport.class, expected.sessionId(), jakarta.persistence.LockModeType.PESSIMISTIC_WRITE);
        if (row == null || !row.matches(expected)) throw pending();
        row.confirm();
    }

    static DomainException pending() { return new DomainException(ACCEPTED, "Report confirmation pending"); }
    static DomainException disabled() { return new DomainException(SERVICE_UNAVAILABLE, "Report archive unavailable"); }
}
