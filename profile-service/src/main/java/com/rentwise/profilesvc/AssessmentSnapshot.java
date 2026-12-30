package com.rentwise.profilesvc;

import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.Id;
import jakarta.persistence.Table;

@Entity
@Table(name = "assessment_snapshot")
class AssessmentSnapshot {
    @Id
    @Column(name = "session_id")
    private Long sessionId;

    @Column(name = "user_id", nullable = false, updatable = false)
    private Long userId;

    @Column(name = "profile_revision", nullable = false, updatable = false)
    private long revision;

    @Column(name = "topics_json", nullable = false, updatable = false, columnDefinition = "TEXT")
    private String topics;

    protected AssessmentSnapshot() {}

    AssessmentSnapshot(Long sessionId, Long userId, long revision, String topics) {
        this.sessionId = sessionId;
        this.userId = userId;
        this.revision = revision;
        this.topics = topics;
    }

    boolean matches(Long owner, long version) {
        return userId.equals(owner) && revision == version;
    }

    String topics() {
        return topics;
    }
}
