-- Read-only. Select the target learning database. Counts only, no credentials or user identities.
START TRANSACTION READ ONLY;
SELECT 'duplicate_session_case_groups' AS check_name, COUNT(*) AS conflicts FROM
    (SELECT session_id,case_id FROM answer_record WHERE session_id IS NOT NULL
     GROUP BY session_id,case_id HAVING COUNT(*)>1) d;
SELECT 'ownership_or_source_conflicts' AS check_name, COUNT(*) AS conflicts
FROM answer_record a LEFT JOIN diagnosis_session s ON s.id=a.session_id
WHERE (a.session_id IS NOT NULL AND (s.id IS NULL OR a.user_id<>s.user_id OR a.source<>s.session_type))
   OR (a.source IN ('DIAGNOSIS','ASSESSMENT') AND a.session_id IS NULL)
   OR (a.source='TRAINING' AND a.session_id IS NOT NULL);
SELECT 'finished_session_conflicts' AS check_name, COUNT(*) AS conflicts FROM
    (SELECT s.id,s.session_type,COUNT(a.id) n,COUNT(DISTINCT a.topic) topics
     FROM diagnosis_session s LEFT JOIN answer_record a ON a.session_id=s.id
     WHERE s.status='FINISHED' GROUP BY s.id,s.session_type
     HAVING (s.session_type='DIAGNOSIS' AND n<>10)
         OR (s.session_type='ASSESSMENT' AND (n<>5 OR topics<>5))) d;
SELECT 'legacy_finished_assessments_unverifiable' AS check_name,COUNT(*) AS records
FROM diagnosis_session WHERE session_type='ASSESSMENT' AND status='FINISHED';
-- Before deploying, compare MAX(answer_record.id) per user with the OLD Profile checkpoint.
-- On this project's local three-database deployment, with SELECT permission on both databases:
SELECT 'checkpoint_ahead_of_facts' AS check_name,COUNT(*) AS conflicts
FROM rentwise_profile_v04.profile_sync_checkpoint p
LEFT JOIN (SELECT user_id,MAX(id) max_id FROM answer_record GROUP BY user_id) a ON a.user_id=p.user_id
WHERE p.last_answer_id>COALESCE(a.max_id,0);
COMMIT;
-- Any conflicts: STOP. Missing permissions also mean Unverified, not zero conflicts.
-- The legacy assessment count is a documented replay limitation, not permission to infer old inputs.
