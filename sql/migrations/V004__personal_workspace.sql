-- Offline migration, MySQL 8.0.16+. Use one dedicated mysql connection without --force.
-- Run with @rw_v004_target set to the exact database name; see docs/engineering/v004-personal-workspace.md.
-- No persistent writes before all preconditions pass. DDL commits individually; history is written last.
SET NAMES utf8mb4;
SET SESSION group_concat_max_len=1048576;
CREATE TEMPORARY TABLE rw_v004_guard (
    target_ok BOOLEAN NOT NULL DEFAULT TRUE CONSTRAINT ck_v004_target CHECK (target_ok=TRUE),
    history_ok BOOLEAN NOT NULL DEFAULT TRUE CONSTRAINT ck_v004_history CHECK (history_ok=TRUE),
    clean_ok BOOLEAN NOT NULL DEFAULT TRUE CONSTRAINT ck_v004_partial CHECK (clean_ok=TRUE),
    shape_ok BOOLEAN NOT NULL DEFAULT TRUE CONSTRAINT ck_v004_structure CHECK (shape_ok=TRUE),
    objects_ok BOOLEAN NOT NULL DEFAULT TRUE CONSTRAINT ck_v004_objects CHECK (objects_ok=TRUE),
    count_ok BOOLEAN NOT NULL DEFAULT TRUE CONSTRAINT ck_v004_catalogue CHECK (count_ok=TRUE),
    content_ok BOOLEAN NOT NULL DEFAULT TRUE CONSTRAINT ck_v004_d1 CHECK (content_ok=TRUE)
);
INSERT INTO rw_v004_guard(target_ok) SELECT COALESCE(
    BINARY DATABASE()=BINARY @rw_v004_target AND DATABASE() REGEXP '^rentwise_training_(v04|test_[a-z0-9_]+)$',FALSE);
INSERT INTO rw_v004_guard(history_ok) SELECT COALESCE(
    (SELECT GROUP_CONCAT(version ORDER BY version) FROM rentwise_schema_history)='2,3',FALSE);
INSERT INTO rw_v004_guard(clean_ok) SELECT NOT EXISTS (SELECT 1 FROM information_schema.tables
    WHERE table_schema=DATABASE() AND table_name IN ('personal_favorite','personal_reading','personal_preference','personal_compare'));
-- Hash the V003 column definitions and ordered index parts, independently of data, schema name and AUTO_INCREMENT counters.
SET @rw_columns=(SELECT SHA2(GROUP_CONCAT(CONCAT_WS('|',table_name,ordinal_position,column_name,column_type,
        is_nullable,IFNULL(column_default,'<NULL>'),extra,IFNULL(collation_name,'')) ORDER BY BINARY table_name,ordinal_position SEPARATOR '\n'),256)
    FROM information_schema.columns WHERE table_schema=DATABASE());
SET @rw_indexes=(SELECT SHA2(GROUP_CONCAT(CONCAT_WS('|',table_name,index_name,non_unique,seq_in_index,
        column_name,collation,index_type,IFNULL(sub_part,'')) ORDER BY BINARY table_name,BINARY index_name,seq_in_index SEPARATOR '\n'),256)
    FROM information_schema.statistics WHERE table_schema=DATABASE());
INSERT INTO rw_v004_guard(shape_ok) SELECT COALESCE(
    @rw_columns='3b968544e98a2643dd2125d7f358a18598ab107fcb3cde16232cc306bc055dc9'
    AND @rw_indexes='4377d86c3da1e72f01142de398afc5be1f613a3432aa49df8ba1c604ade836f3',FALSE);
INSERT INTO rw_v004_guard(objects_ok) SELECT COUNT(*)=11 AND SUM(engine='InnoDB' AND table_type='BASE TABLE' AND table_collation='utf8mb4_unicode_ci')=11
    FROM information_schema.tables WHERE table_schema=DATABASE();
INSERT INTO rw_v004_guard(objects_ok) SELECT
    NOT EXISTS (SELECT 1 FROM information_schema.triggers WHERE trigger_schema=DATABASE())
    AND NOT EXISTS (SELECT 1 FROM information_schema.routines WHERE routine_schema=DATABASE())
    AND NOT EXISTS (SELECT 1 FROM information_schema.events WHERE event_schema=DATABASE())
    AND NOT EXISTS (SELECT 1 FROM information_schema.referential_constraints WHERE constraint_schema=DATABASE())
    AND NOT EXISTS (SELECT 1 FROM information_schema.check_constraints WHERE constraint_schema=DATABASE());
INSERT INTO rw_v004_guard(count_ok) SELECT COUNT(*)=40 AND SUM(active)=40 AND SUM(diagnosis_eligible)=10
    AND SUM(id BETWEEN 1 AND 10 AND active AND diagnosis_eligible)=10
    AND SUM(id BETWEEN 1001 AND 1030 AND active AND NOT diagnosis_eligible)=30
    AND (SELECT COUNT(*) FROM learning_card)=5 FROM training_case;
INSERT INTO rw_v004_guard(content_ok) SELECT COALESCE(SHA2(GROUP_CONCAT(SHA2(CONCAT_WS(':',
        HEX(CAST(id AS CHAR CHARACTER SET utf8mb4)),
        HEX(CAST(topic AS CHAR CHARACTER SET utf8mb4)),
        HEX(CAST(difficulty AS CHAR CHARACTER SET utf8mb4)),
        HEX(CAST(clause_text AS CHAR CHARACTER SET utf8mb4)),
        HEX(CAST(question AS CHAR CHARACTER SET utf8mb4)),
        HEX(CAST(should_clarify+0 AS CHAR CHARACTER SET utf8mb4)),
        HEX(CAST(diagnosis_eligible+0 AS CHAR CHARACTER SET utf8mb4)),
        HEX(CAST(explanation AS CHAR CHARACTER SET utf8mb4)),
        HEX(CAST(follow_up_question AS CHAR CHARACTER SET utf8mb4)),
        HEX(CAST(active+0 AS CHAR CHARACTER SET utf8mb4))),256) ORDER BY id SEPARATOR ','),256)
    ='6b3bd74d91e531256a7803d5f7682e7d8616c7a779066e42369c43147400cbe7',FALSE)
    FROM training_case WHERE id BETWEEN 1001 AND 1030;

-- End of read-only preflight (temporary session guard only).
CREATE TABLE personal_favorite (
    id BIGINT PRIMARY KEY AUTO_INCREMENT,
    user_id BIGINT NOT NULL,
    content_type VARCHAR(8) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
    content_id VARCHAR(96) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
    updated_at DATETIME(6) NOT NULL,
    CONSTRAINT fk_favorite_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    CONSTRAINT ck_favorite_type CHECK (content_type IN (_ascii'story',_ascii'living')),
    UNIQUE KEY uk_favorite_article (user_id,content_type,content_id),
    KEY ix_favorite_time (user_id,updated_at,id),
    KEY ix_favorite_type_time (user_id,content_type,updated_at,id)
) ENGINE=InnoDB;
CREATE TABLE personal_reading (
    id BIGINT PRIMARY KEY AUTO_INCREMENT,
    user_id BIGINT NOT NULL,
    content_type VARCHAR(8) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
    content_id VARCHAR(96) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
    updated_at DATETIME(6) NOT NULL,
    CONSTRAINT fk_reading_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    CONSTRAINT ck_reading_type CHECK (content_type IN (_ascii'story',_ascii'living')),
    UNIQUE KEY uk_reading_article (user_id,content_type,content_id),
    KEY ix_reading_time (user_id,updated_at,id),
    KEY ix_reading_type_time (user_id,content_type,updated_at,id)
) ENGINE=InnoDB;
CREATE TABLE personal_preference (
    user_id BIGINT PRIMARY KEY,
    enabled BOOLEAN NOT NULL DEFAULT FALSE,
    CONSTRAINT ck_preference_enabled CHECK (enabled IN (0,1)),
    CONSTRAINT fk_preference_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB;
CREATE TABLE personal_compare (
    id BIGINT PRIMARY KEY AUTO_INCREMENT,
    user_id BIGINT NOT NULL,
    left_slug VARCHAR(64) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
    right_slug VARCHAR(64) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
    pair_key VARCHAR(129) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
    saved_at DATETIME(6) NOT NULL,
    CONSTRAINT fk_compare_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    CONSTRAINT ck_compare_pair CHECK (left_slug<>right_slug AND
        pair_key=CONCAT(LEAST(left_slug,right_slug),_ascii':',GREATEST(left_slug,right_slug))),
    UNIQUE KEY uk_compare_pair (user_id,pair_key),
    KEY ix_compare_time (user_id,saved_at,id)
) ENGINE=InnoDB;
INSERT INTO rentwise_schema_history(version,description)
VALUES (4,'Personal favorites, reading preference/history and saved city pairs');
DROP TEMPORARY TABLE rw_v004_guard;
