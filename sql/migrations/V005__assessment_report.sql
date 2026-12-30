-- Offline MySQL >= 8.0.16. One dedicated mysql connection, exact @rw_archive_target, never --force.
-- Check both databases first. Stop all writers, back up and rehearse recovery before existing-set upgrades.
SET NAMES utf8mb4;
CREATE TEMPORARY TABLE rw_archive_guard (
    target_ok BOOLEAN NOT NULL DEFAULT TRUE CONSTRAINT ck_archive_target CHECK (target_ok=TRUE),
    history_ok BOOLEAN NOT NULL DEFAULT TRUE CONSTRAINT ck_archive_history CHECK (history_ok=TRUE),
    shape_ok BOOLEAN NOT NULL DEFAULT TRUE CONSTRAINT ck_archive_structure CHECK (shape_ok=TRUE),
    objects_ok BOOLEAN NOT NULL DEFAULT TRUE CONSTRAINT ck_archive_objects CHECK (objects_ok=TRUE)
);
INSERT INTO rw_archive_guard(target_ok) SELECT COALESCE(
    BINARY DATABASE()=BINARY @rw_archive_target
    AND DATABASE() REGEXP '^rentwise_training_test_[a-z][a-z0-9_]{0,31}$', FALSE);
INSERT INTO rw_archive_guard(history_ok) SELECT COALESCE(
    (SELECT GROUP_CONCAT(version ORDER BY version) FROM rentwise_schema_history)='2,3,4', FALSE);
-- Prior column and index signatures from the supported fresh installation, independent of row counts.
SET SESSION group_concat_max_len=1048576;
SET @rw_columns=(SELECT SHA2(GROUP_CONCAT(CONCAT_WS('|',table_name,ordinal_position,column_name,column_type,
        is_nullable,IFNULL(column_default,'<NULL>'),extra,IFNULL(collation_name,'')) ORDER BY BINARY table_name,ordinal_position SEPARATOR '\n'),256)
    FROM information_schema.columns WHERE table_schema=DATABASE());
SET @rw_indexes=(SELECT SHA2(GROUP_CONCAT(CONCAT_WS('|',table_name,index_name,non_unique,seq_in_index,
        column_name,collation,index_type,IFNULL(sub_part,'')) ORDER BY BINARY table_name,BINARY index_name,seq_in_index SEPARATOR '\n'),256)
    FROM information_schema.statistics WHERE table_schema=DATABASE());
INSERT INTO rw_archive_guard(shape_ok) SELECT COALESCE(
    @rw_columns='13c8a685cc72409582a6d21ad4efe8d24ebd1dc80a35706779d58d140a6614ec'
    AND @rw_indexes='5dbd272cf51d4336b64c55df53d3ff3d050a6b73784ec19893733f0348326455', FALSE);
INSERT INTO rw_archive_guard(objects_ok) SELECT COUNT(*)=15 AND SUM(engine='InnoDB' AND table_type='BASE TABLE'
    AND table_collation='utf8mb4_unicode_ci')=15 FROM information_schema.tables WHERE table_schema=DATABASE();
INSERT INTO rw_archive_guard(objects_ok) SELECT
    NOT EXISTS (SELECT 1 FROM information_schema.triggers WHERE trigger_schema=DATABASE())
    AND NOT EXISTS (SELECT 1 FROM information_schema.routines WHERE routine_schema=DATABASE())
    AND NOT EXISTS (SELECT 1 FROM information_schema.events WHERE event_schema=DATABASE())
    AND (SELECT COUNT(*)=4 AND SUM(rc.delete_rule='CASCADE' AND rc.update_rule='NO ACTION'
        AND k.column_name='user_id' AND k.referenced_table_schema=DATABASE() AND k.referenced_table_name='users'
        AND k.referenced_column_name='id' AND k.table_name IN
            ('personal_favorite','personal_reading','personal_preference','personal_compare'))=4
        FROM information_schema.referential_constraints rc
        JOIN information_schema.key_column_usage k USING (constraint_schema,table_name,constraint_name)
        WHERE rc.constraint_schema=DATABASE())
    AND (SELECT COUNT(*)=4 AND SUM(enforced='YES' AND constraint_name IN
        ('ck_compare_pair','ck_favorite_type','ck_preference_enabled','ck_reading_type'))=4
        FROM information_schema.table_constraints WHERE constraint_schema=DATABASE() AND constraint_type='CHECK');

-- End of read-only preflight (temporary session guard only).
-- Unversioned historical assessments deliberately keep NULL.
ALTER TABLE diagnosis_session
    ADD COLUMN assessment_revision BIGINT NULL,
    ADD CONSTRAINT ck_assessment_revision CHECK (assessment_revision IS NULL OR
        (session_type='ASSESSMENT' AND status='FINISHED' AND assessment_revision > 0)),
    ADD UNIQUE KEY uk_assessment_owner_revision (id,user_id,assessment_revision);
CREATE TABLE assessment_report (
    session_id BIGINT PRIMARY KEY,
    user_id BIGINT NOT NULL,
    profile_revision BIGINT NOT NULL,
    confirmed BOOLEAN NOT NULL DEFAULT FALSE,
    CONSTRAINT ck_report_confirmed CHECK (confirmed IN (0,1)),
    CONSTRAINT fk_report_session_version FOREIGN KEY (session_id,user_id,profile_revision)
        REFERENCES diagnosis_session (id,user_id,assessment_revision),
    CONSTRAINT fk_report_user FOREIGN KEY (user_id) REFERENCES users(id)
) ENGINE=InnoDB;
-- Apache Seata 2.5.0 AT client layout, MySQL. XID + branch_id identifies the undo record.
-- https://github.com/apache/incubator-seata/blob/v2.5.0/script/client/at/db/mysql.sql
CREATE TABLE undo_log (
    branch_id BIGINT NOT NULL, xid VARCHAR(128) NOT NULL, context VARCHAR(128) NOT NULL,
    rollback_info LONGBLOB NOT NULL, log_status INT NOT NULL,
    log_created DATETIME(6) NOT NULL, log_modified DATETIME(6) NOT NULL,
    UNIQUE KEY ux_undo_log (xid,branch_id), KEY ix_log_created (log_created)
) ENGINE=InnoDB;
INSERT INTO rentwise_schema_history(version,description)
VALUES (5,'Bound assessment revisions, reports and AT support');
DROP TEMPORARY TABLE rw_archive_guard;
