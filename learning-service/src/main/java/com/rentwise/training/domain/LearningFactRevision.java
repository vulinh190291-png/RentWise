package com.rentwise.training.domain;

import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.Id;
import jakarta.persistence.Table;

/** Atomic SQL updates only; no JPA read-modify-write counter. */
@Entity
@Table(name = "learning_fact_revision")
public class LearningFactRevision {
    @Id @Column(name = "user_id")
    private Long userId;
    @Column(nullable = false)
    private long revision;
    protected LearningFactRevision() {}
}
