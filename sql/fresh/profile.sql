-- Fresh installation only; MySQL >= 8.0.16, dedicated connection, never --force.
-- Base step only: init_databases.py / init-mysql.sh then apply Profile V002.
SET NAMES utf8mb4;
CREATE TEMPORARY TABLE rw_fresh_guard (
    ok BOOLEAN NOT NULL CONSTRAINT ck_empty_profile_target CHECK (ok = TRUE)
);
INSERT INTO rw_fresh_guard
SELECT COALESCE(DATABASE() REGEXP '^rentwise_profile_test_[a-z0-9_]+$',FALSE)
   AND NOT EXISTS (SELECT 1 FROM information_schema.tables WHERE table_schema=DATABASE())
   AND NOT EXISTS (SELECT 1 FROM information_schema.routines WHERE routine_schema=DATABASE())
   AND NOT EXISTS (SELECT 1 FROM information_schema.events WHERE event_schema=DATABASE());
CREATE TABLE rentwise_schema_history (
    version INT PRIMARY KEY, description VARCHAR(200) NOT NULL,
    applied_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;
-- Separate Profile contract: topic/difficulty are strings, not the Learning enums.
CREATE TABLE user_mastery (
    id BIGINT PRIMARY KEY AUTO_INCREMENT, user_id BIGINT NOT NULL, topic VARCHAR(64) NOT NULL,
    mastery_score INT NOT NULL, consecutive_wrong INT NOT NULL, last_difficulty VARCHAR(32),
    updated_at DATETIME(6) NOT NULL, UNIQUE KEY uk_mastery_user_topic(user_id,topic)
) ENGINE=InnoDB;
CREATE TABLE profile_sync_checkpoint (
    user_id BIGINT PRIMARY KEY, last_answer_id BIGINT NOT NULL, row_version BIGINT NOT NULL
) ENGINE=InnoDB;
INSERT INTO rentwise_schema_history(version,description)
VALUES (1,'Fresh Profile baseline with optimistic checkpoint version');
