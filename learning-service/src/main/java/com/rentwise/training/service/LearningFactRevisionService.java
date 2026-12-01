package com.rentwise.training.service;

import com.rentwise.common.exception.DomainException;
import org.springframework.http.HttpStatus;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Propagation;
import org.springframework.transaction.annotation.Transactional;

@Service
public class LearningFactRevisionService {
    private final JdbcTemplate jdbc;
    public LearningFactRevisionService(JdbcTemplate jdbc) { this.jdbc = jdbc; }

    @Transactional(propagation = Propagation.MANDATORY)
    public void advance(Long userId) {
        // InnoDB atomically creates/locks this user's row until commit. No separate transaction.
        // A rollback removes both the answer and this increment. MySQL and H2 MySQL mode support it.
        jdbc.update("""
                INSERT INTO learning_fact_revision(user_id, revision) VALUES (?, 1)
                ON DUPLICATE KEY UPDATE revision = revision + 1
                """, userId);
    }

    @Transactional(propagation = Propagation.MANDATORY, readOnly = true)
    public long current(Long userId) {
        var revisions = jdbc.queryForList("SELECT revision FROM learning_fact_revision WHERE user_id = ?", Long.class, userId);
        if (revisions.isEmpty()) throw new DomainException(HttpStatus.CONFLICT, "No answer revision for user " + userId);
        return revisions.get(0);
    }
}
