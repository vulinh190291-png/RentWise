package com.rentwise.profile.sync;

import jakarta.persistence.*;
import java.time.Instant;

@Entity
@Table(
        name = "profile_sync_outbox",
        indexes = @Index(
                name = "idx_profile_sync_due",
                columnList = "status,next_attempt_at"
        )
)
public class ProfileSyncJob {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    @Column(name = "user_id", nullable = false)
    private Long userId;

    @Column(nullable = false, length = 16)
    private String status;

    @Column(nullable = false)
    private int attempts;

    @Column(name = "next_attempt_at", nullable = false)
    private Instant nextAttemptAt;

    @Column(name = "created_at", nullable = false)
    private Instant createdAt;

    @Column(name = "finished_at")
    private Instant finishedAt;

    @Column(name = "last_error", length = 256)
    private String lastError;

    @Column(name = "lease_token", length = 36)
    private String leaseToken;
    @Column(name = "lease_until")
    private Instant leaseUntil;

    protected ProfileSyncJob() {
    }

    public ProfileSyncJob(Long userId) {
        this.userId = userId;
        this.status = "PENDING";
        this.attempts = 0;
        this.createdAt = Instant.now();
        this.nextAttemptAt = Instant.now();
    }

    public Long getId() {
        return id;
    }

    public Long getUserId() {
        return userId;
    }

    public String getStatus() {
        return status;
    }

    public int getAttempts() {
        return attempts;
    }

    public Instant getNextAttemptAt() {
        return nextAttemptAt;
    }
}
