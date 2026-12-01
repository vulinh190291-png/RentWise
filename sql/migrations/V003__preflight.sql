-- Read-only, run in the intended learning schema. Missing permissions/errors are not a pass.
START TRANSACTION READ ONLY;
SELECT DATABASE() AS selected_database;
SELECT version,description FROM rentwise_schema_history ORDER BY version;
SELECT status,COUNT(*) AS jobs,MIN(attempts) AS min_attempts,MAX(attempts) AS max_attempts
  FROM profile_sync_outbox GROUP BY status;
SELECT COUNT(*) AS invalid_outbox FROM profile_sync_outbox
  WHERE user_id<=0 OR attempts<0 OR next_attempt_at IS NULL OR status NOT IN ('PENDING','DONE','PROCESSING','FAILED','REQUEUED');
SELECT COUNT(*) AS duplicate_plan_users FROM
  (SELECT user_id FROM training_plan GROUP BY user_id HAVING COUNT(*)>1) d;
SELECT 'answer_record' AS table_name,COUNT(*) AS rows_count FROM answer_record
UNION ALL SELECT 'diagnosis_session',COUNT(*) FROM diagnosis_session
UNION ALL SELECT 'profile_sync_outbox',COUNT(*) FROM profile_sync_outbox
UNION ALL SELECT 'training_plan',COUNT(*) FROM training_plan
UNION ALL SELECT 'learning_fact_revision',COUNT(*) FROM learning_fact_revision;
SELECT table_name,column_name,column_type,is_nullable FROM information_schema.columns
 WHERE table_schema=DATABASE() AND ((table_name='profile_sync_outbox' AND column_name IN ('lease_token','lease_until'))
   OR (table_name='training_plan' AND column_name='profile_revision'));
COMMIT;
-- Also establish the maintenance window: no old Learning writers/workers, no active transactions.
-- Do not run the old Worker against V003 PROCESSING/FAILED jobs. No automatic migration at startup.
