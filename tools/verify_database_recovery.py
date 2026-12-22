import argparse
import hashlib
import json
import os
from pathlib import Path
import secrets
import tempfile
from database_recovery import Client, archive_dir, backup, layout, restore
from init_databases import provision, schema_names


def main():
    parser = argparse.ArgumentParser(description="Create two new isolated schema sets and verify a nonempty restore")
    parser.add_argument("--parent", required=True, type=Path, help="Private backup parent outside the repository")
    args = parser.parse_args()
    os.umask(0o077)
    suffix = "drill_" + secrets.token_hex(6)
    names = schema_names(suffix)
    targets = schema_names(suffix + "_r")
    path = archive_dir(args.parent / suffix)
    db = Client(argparse.Namespace(project=None, env_file=None))
    provision(suffix)
    # Non-login fixture. It never comes from a real account or authentication session.
    db.query("""
        START TRANSACTION;
        INSERT INTO users VALUES(1,'restore-fixture','unusable-fixture','LEARNER',0,NOW(6));
        INSERT INTO diagnosis_session VALUES
          (1,1,'DIAGNOSIS','FINISHED',NOW(6),NOW(6),NULL,NULL),
          (2,1,'ASSESSMENT','FINISHED',NOW(6),NOW(6),NULL,7);
        INSERT INTO answer_record VALUES
          (1,1,1,1,'DEPOSIT_RETURN','EASY',1,1,'DIAGNOSIS',NOW(6)),
          (2,1,NULL,1001,'DEPOSIT_RETURN','EASY',0,0,'TRAINING',NOW(6));
        INSERT INTO training_answer_submission VALUES
          (1,1,'fixture-request',1001,0,2,'DEPOSIT_RETURN','EASY',0,NOW(6));
        INSERT INTO answer_record
          SELECT (id+1) DIV 2+2,1,2,id,topic,difficulty,1,should_clarify,'ASSESSMENT',NOW(6)
          FROM training_case WHERE id IN (1,3,5,7,9);
        INSERT INTO assessment_report VALUES(2,1,7,TRUE);
        INSERT INTO training_plan VALUES(1,1,'DEPOSIT_RETURN','EASY',NOW(6),7);
        INSERT INTO profile_sync_outbox VALUES(1,1,'DONE',1,NOW(6),NOW(6),NOW(6),NULL,NULL,NULL);
        INSERT INTO learning_fact_revision VALUES(1,7);
        INSERT INTO personal_favorite VALUES (1,1,'story','beijing',NOW(6));
        INSERT INTO personal_reading VALUES (1,1,'living','life-by-the-window',NOW(6));
        INSERT INTO personal_preference VALUES (1,TRUE);
        INSERT INTO personal_compare VALUES (1,1,'suzhou','beijing','beijing:suzhou',NOW(6));
        COMMIT; ALTER TABLE answer_record AUTO_INCREMENT=10; ALTER TABLE personal_reading AUTO_INCREMENT=11;
    """, names["training"])
    db.query("""
        START TRANSACTION;
        INSERT INTO user_mastery VALUES
          (1,1,'DEPOSIT_RETURN',50,1,'EASY',NOW(6)),(2,1,'EARLY_TERMINATION',70,0,'EASY',NOW(6)),
          (3,1,'REPAIR_RESPONSIBILITY',70,0,'EASY',NOW(6)),(4,1,'COST_BEARING',70,0,'EASY',NOW(6)),
          (5,1,'BREACH_LIABILITY',70,0,'EASY',NOW(6));
        INSERT INTO profile_sync_checkpoint VALUES(1,7,0);
        INSERT INTO assessment_snapshot
          SELECT 2,1,7,JSON_ARRAYAGG(JSON_OBJECT('topic',topic,'topicName',topic,'masteryScore',mastery_score,
             'level','NORMAL','consecutiveWrong',consecutive_wrong,'lastDifficulty',last_difficulty))
          FROM user_mastery;
        COMMIT;
    """, names["profile"])
    stored = backup(db, names, path)
    # A checksum-valid member with the wrong number of fields must fail before target DDL.
    with tempfile.TemporaryDirectory(dir=path.parent) as sub:
        bad = Path(sub)
        key = sorted(stored["tables"])[0]
        mf = json.loads((path / "manifest.json").read_text(encoding="utf-8"))
        data = b"[]\n"
        mf["tables"][key].update(rows=1, sha256=hashlib.sha256(data).hexdigest())
        (bad / (key + ".rows")).write_bytes(data)
        (bad / "manifest.json").write_text(json.dumps(mf), encoding="utf-8")
        try:
            restore(db, targets, bad)
        except ValueError as exc:
            if "invalid backup row width" not in str(exc):
                raise
        else:
            raise RuntimeError("restore accepted a truncated row")
    # Restoring to the same three absent targets also proves the refusal created none of them.
    restored = restore(db, targets, path)
    assert stored == restored
    try:
        restore(db, targets, path)
    except ValueError as exc:
        if "already exists" not in str(exc):
            raise
    else:
        raise RuntimeError("restore accepted existing targets")
    learning = db.query("SELECT COUNT(*),SUM(active),SUM(diagnosis_eligible) FROM training_case", targets["training"])
    content = db.query("SELECT COUNT(*),COUNT(numeric_value) FROM city_metric_value", targets["content"])
    facts = db.query("SELECT COUNT(*),(SELECT COUNT(*) FROM assessment_report WHERE confirmed),"
                     "(SELECT profile_revision FROM training_plan),(SELECT revision FROM learning_fact_revision),"
                     "(SELECT COUNT(*) FROM profile_sync_outbox WHERE status='DONE') FROM answer_record", targets["training"])
    snapshot = db.query("SELECT COUNT(*),(SELECT JSON_LENGTH(topics_json) FROM assessment_snapshot),"
                        "(SELECT last_answer_id FROM profile_sync_checkpoint) FROM user_mastery", targets["profile"])
    if (learning, content, facts, snapshot) != ("40\t40\t10", "23\t14", "7\t1\t7\t7\t1", "5\t5\t7"):
        raise RuntimeError("restored fixture counts or revisions differ")
    print("PASS. Re-read schema signatures, ordered data digests and next IDs for",
          sum(len(v) for v in layout().values()), "tables; existing-target restore rejected.")
    print("Learning all/active/diagnostic:", learning, "Content observations/numeric:", content)
    print("Rows:", sum(m["rows"] for m in stored["tables"].values()), "Facts/report/plan/revision/DONE:", facts,
          "Mastery/topics/checkpoint:", snapshot)
    print("Protected backup:", path, "; isolated schema suffixes:", suffix, suffix + "_r")


if __name__ == "__main__":
    main()
