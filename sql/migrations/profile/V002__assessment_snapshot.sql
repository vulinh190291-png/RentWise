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
    AND DATABASE() REGEXP '^rentwise_profile_test_[a-z][a-z0-9_]{0,31}$', FALSE);
INSERT INTO rw_archive_guard(history_ok) SELECT COALESCE(
    (SELECT GROUP_CONCAT(version ORDER BY version) FROM rentwise_schema_history)='1', FALSE);
-- Prior column and index signatures from the supported fresh installation, independent of row counts.
SET SESSION group_concat_max_len=1048576;
SET @rw_columns=(SELECT SHA2(GROUP_CONCAT(CONCAT_WS('|',table_name,ordinal_position,column_name,column_type,
        is_nullable,IFNULL(column_default,'<NULL>'),extra,IFNULL(collation_name,'')) ORDER BY BINARY table_name,ordinal_position SEPARATOR '\n'),256)
    FROM information_schema.columns WHERE table_schema=DATABASE());
SET @rw_indexes=(SELECT SHA2(GROUP_CONCAT(CONCAT_WS('|',table_name,index_name,non_unique,seq_in_index,
        column_name,collation,index_type,IFNULL(sub_part,'')) ORDER BY BINARY table_name,BINARY index_name,seq_in_index SEPARATOR '\n'),256)
    FROM information_schema.statistics WHERE table_schema=DATABASE());
INSERT INTO rw_archive_guard(shape_ok) SELECT COALESCE(
    @rw_columns='b1a9a1df19b9cafe34ef1cf59f1f15df0007821efb081cae9ea86e5b6cea4565'
    AND @rw_indexes='0a006bb47d5fc9765eac83fd43db7d6f1b0b7076ced6ba7a069b25b827df3c8d', FALSE);
INSERT INTO rw_archive_guard(objects_ok) SELECT COUNT(*)=3 AND SUM(engine='InnoDB' AND table_type='BASE TABLE'
    AND table_collation='utf8mb4_unicode_ci')=3 FROM information_schema.tables WHERE table_schema=DATABASE();
INSERT INTO rw_archive_guard(objects_ok) SELECT
    NOT EXISTS (SELECT 1 FROM information_schema.triggers WHERE trigger_schema=DATABASE())
    AND NOT EXISTS (SELECT 1 FROM information_schema.routines WHERE routine_schema=DATABASE())
    AND NOT EXISTS (SELECT 1 FROM information_schema.events WHERE event_schema=DATABASE())
    AND NOT EXISTS (SELECT 1 FROM information_schema.referential_constraints WHERE constraint_schema=DATABASE())
    AND NOT EXISTS (SELECT 1 FROM information_schema.check_constraints WHERE constraint_schema=DATABASE());

-- End of read-only preflight (temporary session guard only).
CREATE TABLE assessment_snapshot (
    session_id BIGINT PRIMARY KEY,
    user_id BIGINT NOT NULL,
    profile_revision BIGINT NOT NULL,
    topics_json TEXT NOT NULL,
    CONSTRAINT ck_snapshot_revision CHECK (profile_revision > 0),
    CONSTRAINT ck_snapshot_topics CHECK (JSON_VALID(topics_json)
        AND JSON_TYPE(topics_json)='ARRAY' AND JSON_LENGTH(topics_json)=5)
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
VALUES (2,'Assessment snapshots and AT support');
DROP TEMPORARY TABLE rw_archive_guard;
