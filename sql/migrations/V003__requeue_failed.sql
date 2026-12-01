-- Explicit operator recovery only. Back up/review one FAILED task in the intended learning DB.
-- Set @failed_job_id in this same connection. Use a stop-on-error client, never --force.
DELIMITER $$
CREATE PROCEDURE rentwise_requeue_failed(IN target_id BIGINT)
BEGIN
    DECLARE EXIT HANDLER FOR SQLEXCEPTION BEGIN ROLLBACK; RESIGNAL; END;
    IF DATABASE() IS NULL OR (DATABASE()<>'rentwise_training_v04' AND DATABASE() NOT REGEXP '^rentwise_backend03_[a-z0-9_]+$') THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='Recovery: wrong database';
    END IF;
    IF target_id IS NULL OR target_id<=0 THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='Recovery: explicit positive failed job ID required';
    END IF;
    START TRANSACTION;
    SELECT id,user_id,status,attempts,last_error FROM profile_sync_outbox WHERE id=target_id FOR UPDATE;
    INSERT INTO profile_sync_outbox(user_id,status,attempts,next_attempt_at,created_at)
      SELECT user_id,'PENDING',0,CURRENT_TIMESTAMP(6),CURRENT_TIMESTAMP(6)
      FROM profile_sync_outbox WHERE id=target_id AND status='FAILED';
    IF ROW_COUNT()=1 THEN
        UPDATE profile_sync_outbox SET status='REQUEUED' WHERE id=target_id AND status='FAILED';
    END IF;
    COMMIT;
END$$
DELIMITER ;
CALL rentwise_requeue_failed(@failed_job_id);
DROP PROCEDURE rentwise_requeue_failed;
-- The old row retains attempts/error/finished_at. Repeating does not enqueue twice.
-- If CALL fails the transaction is rolled back, but the helper may remain. Inspect before removing it.
