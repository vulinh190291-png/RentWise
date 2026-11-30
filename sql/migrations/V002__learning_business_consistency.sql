-- Backend 02 / MySQL 8.0. Run only in an operator-approved maintenance window.
-- Select the intended learning database first. No USE, account deletion, or automatic startup migration.
-- Stop ALL learning writers/old workers externally, back up, run preflight, then run this file without --force.
-- MySQL DDL auto-commits: this is resumable additive DDL, NOT an atomic/automatically reversible migration.
DELIMITER $$
CREATE PROCEDURE rentwise_apply_v002()
main: BEGIN
    IF DATABASE() <> 'rentwise_training_v04' AND DATABASE() NOT REGEXP '^rentwise_backend02_[a-z0-9_]+$' THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'V002: wrong database';
    END IF;
    IF EXISTS (SELECT 1 FROM answer_record WHERE session_id IS NOT NULL
               GROUP BY session_id, case_id HAVING COUNT(*) > 1) THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'V002: duplicate session answers; preserve records and resolve manually';
    END IF;
    IF EXISTS (SELECT 1 FROM answer_record a LEFT JOIN diagnosis_session s ON s.id=a.session_id
               WHERE (a.session_id IS NOT NULL AND (s.id IS NULL OR a.user_id<>s.user_id OR a.source<>s.session_type))
                  OR (a.source IN ('DIAGNOSIS','ASSESSMENT') AND a.session_id IS NULL)
                  OR (a.source='TRAINING' AND a.session_id IS NOT NULL)) THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'V002: inconsistent answer ownership/source';
    END IF;
    IF EXISTS (SELECT 1 FROM diagnosis_session s LEFT JOIN answer_record a ON a.session_id=s.id
               WHERE s.status='FINISHED' GROUP BY s.id,s.session_type
               HAVING (s.session_type='DIAGNOSIS' AND COUNT(a.id)<>10)
                   OR (s.session_type='ASSESSMENT' AND (COUNT(a.id)<>5 OR COUNT(DISTINCT a.topic)<>5))) THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'V002: inconsistent finished session';
    END IF;

    CREATE TABLE IF NOT EXISTS rentwise_schema_history (
        version INT PRIMARY KEY, description VARCHAR(200) NOT NULL,
        applied_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
    ) ENGINE=InnoDB;
    IF EXISTS (SELECT 1 FROM rentwise_schema_history WHERE version=2) THEN
        SELECT 'V002 already applied; no mutations' AS result;
        LEAVE main;
    END IF;
    IF NOT EXISTS (SELECT 1 FROM information_schema.columns WHERE table_schema=DATABASE()
                   AND table_name='answer_record' AND column_name='selected_clarify') THEN
        ALTER TABLE answer_record ADD COLUMN selected_clarify BIT(1) NULL;
    END IF;
    IF NOT EXISTS (SELECT 1 FROM information_schema.columns WHERE table_schema=DATABASE()
                   AND table_name='diagnosis_session' AND column_name='finish_fingerprint') THEN
        ALTER TABLE diagnosis_session ADD COLUMN finish_fingerprint VARCHAR(64) NULL;
    END IF;
    IF NOT EXISTS (SELECT 1 FROM information_schema.statistics WHERE table_schema=DATABASE()
                   AND table_name='answer_record' AND index_name='uk_answer_session_case') THEN
        ALTER TABLE answer_record ADD CONSTRAINT uk_answer_session_case UNIQUE(session_id,case_id);
    ELSEIF (SELECT GROUP_CONCAT(column_name ORDER BY seq_in_index) FROM information_schema.statistics
            WHERE table_schema=DATABASE() AND table_name='answer_record' AND index_name='uk_answer_session_case')
            <> 'session_id,case_id'
        OR EXISTS (SELECT 1 FROM information_schema.statistics WHERE table_schema=DATABASE()
                   AND table_name='answer_record' AND index_name='uk_answer_session_case' AND non_unique<>0) THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'V002: unexpected existing index definition';
    END IF;
    CREATE TABLE IF NOT EXISTS learning_fact_revision (
        user_id BIGINT NOT NULL PRIMARY KEY, revision BIGINT NOT NULL
    ) ENGINE=InnoDB;
    -- Offset above every historical answer ID, including facts absent from the old recent window.
    -- NULL historical selections/fingerprints deliberately remain unknown. Do not backfill from current cases.
    INSERT INTO learning_fact_revision(user_id,revision)
        SELECT a.user_id,MAX(a.id)+1 FROM answer_record a
        LEFT JOIN learning_fact_revision r ON r.user_id=a.user_id
        WHERE r.user_id IS NULL GROUP BY a.user_id;
    INSERT INTO rentwise_schema_history(version,description)
        VALUES(2,'Backend 02 session uniqueness, finish replay, committed fact revision');
    SELECT 'V002 applied' AS result;
END$$
DELIMITER ;
CALL rentwise_apply_v002();
DROP PROCEDURE rentwise_apply_v002;
-- If CALL fails, preserve all rows. The helper procedure can remain after client abort:
-- inspect the error, then DROP PROCEDURE rentwise_apply_v002 before retrying this same script.
