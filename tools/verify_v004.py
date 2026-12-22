"""Exercise V004, then report migrations, only in randomly named new MySQL schemas."""
import argparse
import hashlib
from pathlib import Path
import secrets

from database_recovery import Client, check_archive_pair
from init_databases import archive_sql, schema_names, SQL
from migrate_personal_workspace import migration


def refused(action, label, expected):
    try:
        action()
    except ValueError as exc:
        if expected not in str(exc):
            raise AssertionError(f"{label} failed for an unexpected reason: {exc}") from exc
        return
    raise AssertionError("expected refusal: " + label)


def fixture(db, suffix, seed=True):
    name = schema_names(suffix)["training"]
    db.query(f"CREATE DATABASE `{name}` CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci")
    db.query((SQL / "fresh/learning.sql").read_text(encoding="utf-8"), name)
    if seed:
        db.query((SQL / "learning-approved-d1.sql").read_text(encoding="utf-8"), name)
    return name


def legacy_snapshot(db, name):
    # Hash every field from these deterministic fixture rows and both pre-existing history rows.
    tables = ("users", "answer_record", "training_case", "learning_card", "training_plan",
              "user_mastery", "learning_fact_revision", "profile_sync_outbox",
              "diagnosis_session", "training_answer_submission", "rentwise_schema_history")
    queries = [f"SELECT * FROM {t} " + ("WHERE version < 4 " if t == "rentwise_schema_history" else "")
               + "ORDER BY 1;" for t in tables]
    return hashlib.sha256(db.query("\n".join(queries), name).encode()).hexdigest()


def verify_archive(db, name, profile):
    old = ("SELECT id,user_id,session_type,status,started_at,finished_at,finish_fingerprint "
           "FROM diagnosis_session ORDER BY id; SELECT * FROM answer_record ORDER BY id; "
           "SELECT * FROM personal_favorite ORDER BY id; SELECT * FROM personal_compare ORDER BY id")
    old_profile = "SELECT * FROM user_mastery ORDER BY id; SELECT * FROM profile_sync_checkpoint ORDER BY user_id"
    db.query("INSERT INTO diagnosis_session VALUES (2,3,'ASSESSMENT','FINISHED',NOW(6),NOW(6),NULL)", name)
    before = db.query(old, name), db.query(old_profile, profile)
    targets = {"training": name, "profile": profile}
    for role, schema in targets.items():
        def apply():
            db.query(archive_sql(role, schema), schema)
        refused(lambda: db.query(archive_sql(role, schema + "_wrong"), schema), "wrong target", "ck_archive_target")
        db.query("INSERT INTO rentwise_schema_history(version,description) VALUES (98,'fixture')", schema)
        refused(apply, "unknown version", "ck_archive_history")
        db.query("DELETE FROM rentwise_schema_history WHERE version=98", schema)
        db.query("ALTER TABLE rentwise_schema_history ADD fixture_extra INT", schema)
        refused(apply, "schema drift", "ck_archive_structure")
        db.query("ALTER TABLE rentwise_schema_history DROP COLUMN fixture_extra", schema)
        db.query("ALTER TABLE rentwise_schema_history ADD CONSTRAINT ck_drift CHECK(version > 0)", schema)
        refused(apply, "unknown constraints", "ck_archive_objects")
        db.query("ALTER TABLE rentwise_schema_history DROP CHECK ck_drift", schema)
        db.query(archive_sql(role, schema, preflight=True), schema)
    for role, schema in targets.items():
        db.query(archive_sql(role, schema), schema)
        refused(lambda: db.query(archive_sql(role, schema), schema), "replay", "ck_archive_history")
        expected = "2,3,4,5" if role == "training" else "1,2"
        if db.query("SELECT GROUP_CONCAT(version ORDER BY version) FROM rentwise_schema_history", schema) != expected:
            raise AssertionError("unexpected report migration version")
        if db.query("SELECT COUNT(*) FROM undo_log", schema) != "0":
            raise AssertionError("new AT table must be empty")
    if (db.query(old, name), db.query(old_profile, profile)) != before:
        raise AssertionError("legacy sessions, facts, personal data or profile rows changed")
    if db.query("SELECT COUNT(*), COUNT(assessment_revision) FROM diagnosis_session", name) != "2\t0":
        raise AssertionError("legacy revisions must remain unknown")

    def report(owner, version):
        db.query(f"INSERT INTO assessment_report(session_id,user_id,profile_revision) VALUES (3,{owner},{version})", name)

    refused(lambda: db.query("UPDATE diagnosis_session SET assessment_revision=1 WHERE id=1", name),
            "revision on diagnosis", "3819")
    refused(lambda: db.query("INSERT INTO diagnosis_session VALUES (3,3,'ASSESSMENT','STARTED',NOW(6),NULL,NULL,6)", name),
            "revision before finish", "3819")
    db.query("INSERT INTO diagnosis_session VALUES (3,3,'ASSESSMENT','FINISHED',NOW(6),NOW(6),NULL,6)", name)
    refused(lambda: report(4, 6), "report for other user", "1452")
    refused(lambda: report(3, 7), "wrong revision", "1452")
    report(3, 6)
    refused(lambda: report(3, 6), "duplicate report", "1062")
    refused(lambda: db.query("INSERT INTO assessment_snapshot VALUES (3,3,6,'[]')", profile),
            "incomplete topic array", "3819")
    refused(lambda: check_archive_pair(db, targets), "report missing snapshot", "do not match")
    db.query("INSERT INTO assessment_snapshot SELECT 3,3,6,JSON_ARRAYAGG(JSON_OBJECT('topic',topic)) "
             f"FROM `{name}`.learning_card", profile)
    check_archive_pair(db, targets)

    class PendingUndo:
        @staticmethod
        def query(sql):
            # Only the probe sees this temporary row, even in the isolated fixture.
            return db.query("START TRANSACTION; INSERT INTO undo_log VALUES "
                            "(1,'fixture','fixture',X'01',0,NOW(6),NOW(6)); " + sql + "; ROLLBACK", profile)
    refused(lambda: check_archive_pair(PendingUndo(), targets), "AT cleanup pending", "undo_log")
    check_archive_pair(db, targets)
    print("Migration fixture suffix:", name[len("rentwise_training_test_"):])
    print("PASS isolated Learning V004 -> V005 and Profile V001 -> V002: scope, history, schema, "
          "repeat, legacy NULL, owner, revision, duplicate, topic array, unmatched pair and pending AT checks.")


def verify(db):
    suffix = "f004_" + secrets.token_hex(6)
    name = fixture(db, suffix)
    profile = schema_names(suffix)["profile"]
    db.query(f"CREATE DATABASE `{profile}` CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci")
    db.query((SQL / "fresh/profile.sql").read_text(encoding="utf-8"), profile)
    db.query("INSERT INTO user_mastery VALUES(9,3,'DEPOSIT_RETURN',60,0,'EASY',NOW(6));"
             "INSERT INTO profile_sync_checkpoint VALUES(3,1,0)", profile)
    profile_rows = "SELECT * FROM user_mastery ORDER BY id; SELECT * FROM profile_sync_checkpoint ORDER BY user_id"
    profile_before = db.query(profile_rows, profile)
    db.query("""
        INSERT INTO users VALUES(3,'v004-nonlogin','disabled','LEARNER',0,NOW(6));
        INSERT INTO diagnosis_session VALUES(1,3,'DIAGNOSIS','FINISHED',NOW(6),NOW(6),NULL);
        INSERT INTO answer_record VALUES (2,3,1,1,'DEPOSIT_RETURN','EASY',1,1,'DIAGNOSIS',NOW(6));
        INSERT INTO training_plan VALUES(1,3,'DEPOSIT_RETURN','EASY',NOW(6),1);
        INSERT INTO learning_fact_revision VALUES(3,1);
        INSERT INTO user_mastery VALUES(1,3,'DEPOSIT_RETURN',60,0,'EASY',NOW(6));
        INSERT INTO profile_sync_outbox VALUES(1,3,'DONE',1,NOW(6),NOW(6),NOW(6),NULL,NULL,NULL);
    """, name)
    before = legacy_snapshot(db, name)
    migration(db, name)
    migration(db, name, True)
    if legacy_snapshot(db, name) != before or db.query(profile_rows, profile) != profile_before:
        raise AssertionError("V003 business rows changed")
    refused(lambda: migration(db, name, True), "repeat", "ck_v004_history")
    if legacy_snapshot(db, name) != before:
        raise AssertionError("rejected repeat changed stored data")
    def q(sql):
        return db.query(sql, name)
    q("INSERT INTO personal_favorite(user_id,content_type,content_id,updated_at) VALUES (3,'story','beijing',NOW(6));"
      "INSERT INTO personal_compare(user_id,left_slug,right_slug,pair_key,saved_at) "
      "VALUES (3,'shanghai','beijing','beijing:shanghai',NOW(6))")
    refused(lambda: q("INSERT INTO personal_favorite SELECT NULL,user_id,content_type,content_id,updated_at FROM personal_favorite"),
            "duplicate favorite", "1062")
    refused(lambda: q("INSERT INTO personal_reading VALUES(1,999,'story','beijing',NOW(6))"), "unknown owner", "1452")
    refused(lambda: q("INSERT INTO personal_compare VALUES(2,3,'beijing','shanghai','beijing:shanghai',NOW(6))"),
            "duplicate reverse pair", "1062")
    refused(lambda: q("INSERT INTO personal_compare VALUES(2,3,'beijing','shanghai','shanghai:beijing',NOW(6))"),
            "wrong canonical pair", "3819")

    # Reuse an isolated second fixture through failure cases; no user tables are dropped.
    bad = fixture(db, suffix + "_bad", seed=False)
    def reject(why, expected):
        inventory = ("SELECT GROUP_CONCAT(table_name ORDER BY table_name), "
            "(SELECT GROUP_CONCAT(version ORDER BY version) FROM rentwise_schema_history) "
            "FROM information_schema.tables WHERE table_schema=DATABASE()")
        old = db.query(inventory, bad)
        refused(lambda: migration(db, bad, True), why, expected)
        if db.query(inventory, bad) != old:
            raise AssertionError(why + " caused persistent changes")
    reject("ten cases only", "ck_v004_catalogue")
    db.query((SQL / "learning-approved-d1.sql").read_text(encoding="utf-8"), bad)
    db.query("UPDATE training_case SET question=CONCAT(question,'?') WHERE id=1001", bad)
    reject("unknown D1 fingerprint", "ck_v004_d1")
    db.query("UPDATE training_case SET question=LEFT(question,CHAR_LENGTH(question)-1) WHERE id=1001", bad)
    db.query("INSERT INTO rentwise_schema_history(version,description) VALUES(99,'fixture')", bad)
    reject("unknown version", "ck_v004_history")
    db.query("DELETE FROM rentwise_schema_history WHERE version=99", bad)
    db.query("ALTER TABLE users ADD fixture_column INT", bad)
    reject("altered V003 structure", "ck_v004_structure")
    db.query("ALTER TABLE users DROP COLUMN fixture_column", bad)
    db.query("CREATE TABLE personal_favorite(id BIGINT PRIMARY KEY)", bad)
    reject("partially applied migration", "ck_v004_partial")
    print("PASS isolated V003+D1 -> V004: legacy rows preserved; repeat, ten-only, changed D1, "
          "wrong history, schema drift and partial migration refused; ownership and uniqueness enforced.")
    verify_archive(db, name, profile)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project")
    parser.add_argument("--env-file", type=Path)
    verify(Client(parser.parse_args()))
