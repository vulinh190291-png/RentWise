"""EXPLAIN ANALYZE the history queries on deterministic synthetic rows in a NEW local MySQL schema.

Uses the same client settings as init_databases. Only a previously absent, generated
rentwise_training_test_b6perf_* schema can be created. Never opens a business schema.
"""
import re
import hashlib
import statistics
import uuid
from init_databases import SQL, mysql

QUERIES = {
    "recent": "SELECT * FROM answer_record WHERE user_id=7 ORDER BY answered_at DESC,id DESC LIMIT 10",
    "later-page": "SELECT * FROM answer_record WHERE user_id=7 ORDER BY answered_at DESC,id DESC LIMIT 10 OFFSET 200",
    "wrong": "SELECT * FROM answer_record WHERE user_id=7 AND correct=0 ORDER BY answered_at DESC,id DESC LIMIT 10",
    "topic": "SELECT * FROM answer_record WHERE user_id=7 AND topic='REPAIR_RESPONSIBILITY' ORDER BY answered_at DESC,id DESC LIMIT 10",
    "combined": "SELECT * FROM answer_record WHERE user_id=7 AND topic='REPAIR_RESPONSIBILITY' AND source='TRAINING' AND correct=0 ORDER BY answered_at DESC,id DESC LIMIT 10",
    "count": "SELECT COUNT(*) FROM answer_record WHERE user_id=7 AND correct=0",
    "stats": "SELECT COUNT(*),COALESCE(SUM(CASE WHEN correct THEN 1 ELSE 0 END),0) FROM answer_record WHERE user_id=7",
    "detail": "SELECT * FROM answer_record WHERE user_id=7 AND id=7",
}


def measure(db):
    digests = {}
    for label, query in QUERIES.items():
        result = mysql(query, db)
        digests[label] = hashlib.sha256(result.encode("utf-8")).hexdigest()
        if label in ("count", "stats"):
            expected = {"count": "125", "stats": "500\t375"}[label]
            if result != expected:
                raise RuntimeError("Synthetic counts disagree for " + label)
        if label == "detail":
            print(label, mysql("EXPLAIN " + query, db), sep="\n")
            continue
        times = []
        for n in range(6):
            plan = mysql("EXPLAIN ANALYZE " + query, db).replace(r"\n", "\n")
            timing = re.search(r"actual time=[\d.]+\.\.([\d.]+) rows=", plan)
            if not timing:
                raise RuntimeError("EXPLAIN ANALYZE output not recognized")
            if n:
                times.append(float(timing.group(1)))
        print(label, f"median_ms={statistics.median(times):g}", plan, sep="\n")
    return digests


def main():
    import os
    if os.environ.get("MYSQL_HOST", "127.0.0.1") not in ("localhost", "127.0.0.1"):
        raise SystemExit("Local MySQL required")
    db = "rentwise_training_test_b6perf_" + uuid.uuid4().hex[:12]
    # CREATE without IF NOT EXISTS, stop on collisions. Retain the synthetic fixture for inspection.
    mysql(f"CREATE DATABASE `{db}` CHARACTER SET utf8mb4")
    print("Synthetic fixture:", db, flush=True)
    src = (SQL / "fresh" / "learning.sql").read_text(encoding="utf-8")
    ddl = re.search(r"CREATE TABLE answer_record \(.*?\) ENGINE=InnoDB;", src, re.S)
    if not ddl:
        raise RuntimeError("Learning answer_record DDL missing")
    mysql(ddl.group(), db)
    mysql("""
        INSERT INTO answer_record (user_id,case_id,topic,difficulty,correct,source,answered_at)
        WITH RECURSIVE u(n) AS (SELECT 1 UNION ALL SELECT n+1 FROM u WHERE n<64),
                       f(n) AS (SELECT 1 UNION ALL SELECT n+1 FROM f WHERE n<500)
        SELECT u.n, 1+MOD(f.n,10),
          ELT(1+MOD(f.n,5),'DEPOSIT_RETURN','EARLY_TERMINATION','COST_BEARING','REPAIR_RESPONSIBILITY','BREACH_LIABILITY'),
          'EASY', MOD(f.n,4)<>0, ELT(1+MOD(f.n,3),'TRAINING','DIAGNOSIS','ASSESSMENT'),
          DATE_ADD('2025-01-01', INTERVAL f.n SECOND)
        FROM f CROSS JOIN u ORDER BY f.n,u.n
    """, db)
    mysql("ANALYZE TABLE answer_record", db)
    print("Version/rows/users", mysql("SELECT VERSION(),COUNT(*),COUNT(DISTINCT user_id) FROM answer_record", db))
    index = "idx_answer_user_time_id"
    if index in ddl.group():
        raise RuntimeError("The fresh schema has changed; review the comparison first")
    mysql("ALTER TABLE answer_record ADD INDEX " + index + " (user_id,answered_at DESC,id DESC)", db)
    mysql("ANALYZE TABLE answer_record", db)
    try:
        results = []
        for visibility in ("INVISIBLE", "VISIBLE"):
            mysql("ALTER TABLE answer_record ALTER INDEX " + index + " " + visibility, db)
            print("History index:", visibility, flush=True)
            results.append(measure(db))
        if results[0] != results[1]:
            raise RuntimeError("Result mismatch between index conditions")
        print("Eight query result digests match")
    finally:
        mysql("ALTER TABLE answer_record DROP INDEX " + index, db)
        print("Removed synthetic candidate index; retained synthetic rows", flush=True)


if __name__ == "__main__":
    main()
