package com.rentwise.training.report;

import jakarta.persistence.*;

@Entity
@Table(name = "assessment_report")
class AssessmentReport {
    @Id
    @Column(name = "session_id")
    private Long sessionId;

    @Column(name = "user_id", nullable = false, updatable = false)
    private Long userId;

    @Column(name = "profile_revision", nullable = false, updatable = false)
    private long revision;

    @Column(nullable = false)
    private boolean confirmed;

    protected AssessmentReport() {}

    AssessmentReport(ReportStore.Target target) {
        sessionId = target.sessionId();
        userId = target.userId();
        revision = target.revision();
    }

    boolean matches(ReportStore.Target target) {
        return userId.equals(target.userId()) && revision == target.revision();
    }

    boolean confirmed() { return confirmed; }

    void confirm() { confirmed = true; }
}
