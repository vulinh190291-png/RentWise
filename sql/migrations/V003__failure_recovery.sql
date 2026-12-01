-- MySQL 8.0; operator-approved maintenance window, all old Learning writers/workers stopped.
-- Back up Learning AND Profile first; no --force. DDL auto-commits; never auto-retry after a failure.
DELIMITER $$
CREATE PROCEDURE rentwise_apply_v003()
main: BEGIN
    IF DATABASE() IS NULL OR (DATABASE()<>'rentwise_training_v04' AND DATABASE() NOT REGEXP '^rentwise_backend03_[a-z0-9_]+$') THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='V003: wrong database';
    END IF;
    IF NOT EXISTS(SELECT 1 FROM rentwise_schema_history WHERE version=2) THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='V003: V002 required';
    END IF;
    IF EXISTS(SELECT 1 FROM profile_sync_outbox WHERE user_id<=0 OR attempts<0 OR next_attempt_at IS NULL
              OR status NOT IN ('PENDING','DONE','PROCESSING','FAILED','REQUEUED'))
       OR EXISTS(SELECT 1 FROM training_plan GROUP BY user_id HAVING COUNT(*)>1) THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='V003: preflight conflicts; preserve records';
    END IF;
    IF NOT EXISTS(SELECT 1 FROM information_schema.columns WHERE table_schema=DATABASE() AND table_name='profile_sync_outbox' AND column_name='lease_token') THEN
        ALTER TABLE profile_sync_outbox ADD COLUMN lease_token VARCHAR(36) NULL;
    END IF;
    IF NOT EXISTS(SELECT 1 FROM information_schema.columns WHERE table_schema=DATABASE() AND table_name='profile_sync_outbox' AND column_name='lease_until') THEN
        ALTER TABLE profile_sync_outbox ADD COLUMN lease_until DATETIME(6) NULL;
    END IF;
    IF NOT EXISTS(SELECT 1 FROM information_schema.columns WHERE table_schema=DATABASE() AND table_name='training_plan' AND column_name='profile_revision') THEN
        ALTER TABLE training_plan ADD COLUMN profile_revision BIGINT NOT NULL DEFAULT 0;
    END IF;
    IF NOT EXISTS(SELECT 1 FROM information_schema.columns WHERE table_schema=DATABASE() AND table_name='profile_sync_outbox' AND column_name='lease_token' AND column_type='varchar(36)' AND is_nullable='YES')
       OR NOT EXISTS(SELECT 1 FROM information_schema.columns WHERE table_schema=DATABASE() AND table_name='profile_sync_outbox' AND column_name='lease_until' AND column_type='datetime(6)' AND is_nullable='YES')
       OR NOT EXISTS(SELECT 1 FROM information_schema.columns WHERE table_schema=DATABASE() AND table_name='training_plan' AND column_name='profile_revision' AND column_type='bigint' AND is_nullable='NO') THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='V003: unexpected column definition';
    END IF;
    IF NOT EXISTS(SELECT 1 FROM information_schema.statistics WHERE table_schema=DATABASE() AND table_name='profile_sync_outbox' AND index_name='idx_profile_sync_lease') THEN
        ALTER TABLE profile_sync_outbox ADD INDEX idx_profile_sync_lease(status,lease_until);
    END IF;
    IF (SELECT GROUP_CONCAT(column_name ORDER BY seq_in_index) FROM information_schema.statistics
         WHERE table_schema=DATABASE() AND table_name='profile_sync_outbox' AND index_name='idx_profile_sync_lease')<>'status,lease_until'
       OR EXISTS(SELECT 1 FROM information_schema.statistics WHERE table_schema=DATABASE() AND table_name='profile_sync_outbox' AND index_name='idx_profile_sync_lease' AND non_unique<>1) THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='V003: unexpected lease index';
    END IF;
    INSERT INTO rentwise_schema_history(version,description)
      VALUES(3,'Backend 03 fenced Outbox leases and monotonic recommendation revision')
      ON DUPLICATE KEY UPDATE version=version;
    SELECT 'V003 applied/verified; original business columns preserved' AS result;
END$$
DELIMITER ;
CALL rentwise_apply_v003();
DROP PROCEDURE rentwise_apply_v003;
-- On failure: stop; inspect which DDL committed. The helper may remain. Do not auto-restore or re-run.
