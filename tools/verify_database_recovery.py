import argparse
import os
from pathlib import Path
import secrets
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
        INSERT INTO diagnosis_session VALUES(1,1,'DIAGNOSIS','FINISHED',NOW(6),NOW(6),NULL);
        INSERT INTO answer_record VALUES
          (1,1,1,1,'DEPOSIT_RETURN','EASY',1,1,'DIAGNOSIS',NOW(6)),
          (2,1,NULL,1001,'DEPOSIT_RETURN','EASY',0,0,'TRAINING',NOW(6));
        INSERT INTO training_answer_submission VALUES
          (1,1,'fixture-request',1001,0,2,'DEPOSIT_RETURN','EASY',0,NOW(6));
        INSERT INTO training_plan VALUES(1,1,'DEPOSIT_RETURN','EASY',NOW(6),2);
        INSERT INTO profile_sync_outbox VALUES(1,1,'DONE',1,NOW(6),NOW(6),NOW(6),NULL,NULL,NULL);
        INSERT INTO learning_fact_revision VALUES(1,2);
        COMMIT; ALTER TABLE answer_record AUTO_INCREMENT=10;
    """, names["training"])
    db.query("""
        START TRANSACTION;
        INSERT INTO user_mastery VALUES(1,1,'DEPOSIT_RETURN',50,1,'EASY',NOW(6));
        INSERT INTO profile_sync_checkpoint VALUES(1,2,0);
        COMMIT;
    """, names["profile"])
    stored = backup(db, names, path)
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
    assert learning == "40\t40\t10" and content == "23\t14"
    print("PASS. Re-read schema signatures, ordered data digests and next IDs for",
          sum(len(v) for v in layout().values()), "tables; existing-target restore rejected.")
    print("Learning all/active/diagnostic:", learning, "Content observations/numeric:", content)
    print("Protected backup:", path, "; isolated schema suffixes:", suffix, suffix + "_r")


if __name__ == "__main__":
    main()
