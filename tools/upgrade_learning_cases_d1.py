"""Preflight or explicitly promote the complete D1 set in one existing Learning database.

Apply only in a backed-up maintenance window with Learning/Workers stopped. One
mysql batch connection (no --force) holds table locks across checks and UPDATE.
The only persistent table written is training_case. No DDL migration or Git
checkout of past seed versions is required at runtime.
"""
import argparse
import re
import sys

from check_learning_cases import SQL, read_cases
from init_databases import mysql


COLUMNS = ("id", "topic", "difficulty", "clause_text", "question", "should_clarify",
           "diagnosis_eligible", "explanation", "follow_up_question", "active")
# SHA-256 of comma-joined lowercase row SHA-256s in ID order. Each row hashes
# ten colon-separated uppercase hex strings of UTF-8 field values (bits 0/1,
# ID decimal). Hex makes field boundaries unambiguous, including whitespace.
V1 = "834bc545e3deb168f93910c353e1c36d722de614e942c8be4a7d5b522580d412"  # 2e5e32a
V2 = "8ece4f3db74a372043f7eb863d05b6549eb6810e70885fb4066ed615d23459b7"  # 86c6d02
FINAL = "6b3bd74d91e531256a7803d5f7682e7d8616c7a779066e42369c43147400cbe7"  # 2026-12-08
TARGET = "id BETWEEN 1001 AND 1030"


def fingerprint(table):
    fields = [f"HEX(CAST({c}{'+0' if c in ('should_clarify', 'diagnosis_eligible', 'active') else ''} AS CHAR CHARACTER SET utf8mb4))"
              for c in COLUMNS]
    row = "SHA2(CONCAT_WS(':'," + ",".join(fields) + "),256)"
    return (f"(SELECT SHA2(GROUP_CONCAT({row} ORDER BY id SEPARATOR ','),256) "
            f"FROM {table} WHERE {TARGET})")


def require(name, condition):
    # A duplicate key aborts the batch even on servers where CHECK is ignored.
    return (f"INSERT INTO d1_guard VALUES ('{name}');\n"
            f"INSERT INTO d1_guard SELECT '{name}' WHERE NOT COALESCE(({condition}),FALSE);")


def batch(database, apply):
    if not re.fullmatch(r"rentwise_training_(?:v04|test_[a-z0-9_]+)", database) or len(database) > 64:
        raise ValueError("Expected rentwise_training_v04 or a named isolated rentwise_training_test_ database")
    rows = [r for _, r in read_cases(SQL / "learning-approved-d1.sql", "d1_approved")]
    if ([r[0] for r in rows] != list(range(1001, 1031))
            or any(eligible or not active for *_, eligible, _explain, _follow, active in rows)):
        raise ValueError("Invalid approved D1 catalogue IDs or publication flags")

    def literal(value):
        return (f"CONVERT(X'{value.encode('utf-8').hex()}' USING utf8mb4)" if isinstance(value, str)
                else str(int(value)))
    values = ",\n".join("(" + ",".join(literal(v) for v in r) + ")" for r in rows)
    # No START TRANSACTION after LOCK TABLES: it would release the explicit
    # locks. Set autocommit=0 first, COMMIT before UNLOCK, and let disconnect
    # roll back if a guard or postcondition fails.
    sql = ["SET NAMES utf8mb4;", "SET SESSION group_concat_max_len=8192;",
           "SET SESSION lock_wait_timeout=10;", "SET SESSION innodb_lock_wait_timeout=10;",
           "SET SESSION innodb_table_locks=ON;",
           "CREATE TEMPORARY TABLE d1_guard(reason VARCHAR(64) PRIMARY KEY) ENGINE=InnoDB;",
           require("d1_database", f"BINARY DATABASE()=BINARY '{database}'"),
           "CREATE TEMPORARY TABLE d1_approved LIKE training_case;",
           f"INSERT INTO d1_approved ({','.join(COLUMNS)}) VALUES {values};",
           require("d1_approved_catalogue", f"{fingerprint('d1_approved')}='{FINAL}'"),
           "SET autocommit=0;",
           f"LOCK TABLES training_case {'WRITE' if apply else 'READ'}, answer_record READ, "
           "training_answer_submission READ, rentwise_schema_history READ;",
           require("d1_innodb", "(SELECT COUNT(*) FROM information_schema.tables WHERE "
                   "table_schema=DATABASE() AND table_name IN ('training_case','answer_record',"
                   "'training_answer_submission','rentwise_schema_history') AND engine='InnoDB')=4"),
           require("d1_schema_v003", "(SELECT GROUP_CONCAT(version ORDER BY version) "
                   "FROM rentwise_schema_history)='2,3'"),
           require("d1_baseline", "(SELECT SUM(id BETWEEN 1 AND 10 AND active=1 AND diagnosis_eligible=1)=10 "
                   "AND SUM(id NOT BETWEEN 1 AND 10 AND id NOT BETWEEN 1001 AND 1030 AND "
                   "(active OR diagnosis_eligible))=0 FROM training_case)"),
           require("d1_complete_batch", f"(SELECT COUNT(*) FROM training_case WHERE {TARGET})=30"),
           f"SET @before={fingerprint('training_case')};",
           require("d1_known_revision", f"@before IN ('{V1}','{V2}','{FINAL}')"),
           require("d1_unreferenced", f"@before='{FINAL}' OR "
                   "(NOT EXISTS (SELECT 1 FROM answer_record WHERE case_id BETWEEN 1001 AND 1030) "
                   "AND NOT EXISTS (SELECT 1 FROM training_answer_submission WHERE case_id BETWEEN 1001 AND 1030))"),
           "SET @updated=0;"]
    if apply:
        setters = ",".join(f"training_case.{c}=d1_approved.{c}" for c in COLUMNS[1:])
        sql += [f"UPDATE training_case JOIN d1_approved USING(id) SET {setters} WHERE @before <> '{FINAL}';",
                "SET @updated=ROW_COUNT();",
                require("d1_updated_count", f"@updated=IF(@before='{FINAL}',0,30)"),
                require("d1_approved_result", f"{fingerprint('training_case')}='{FINAL}'")]
    sql += ["COMMIT;", "UNLOCK TABLES;",
            f"SELECT CONCAT('mode={'apply' if apply else 'preflight'} revision=',"
            f"CASE @before WHEN '{V1}' THEN 'v1' WHEN '{V2}' THEN 'v2' ELSE 'approved' END,"
            "', updated=',@updated);"]
    return "\n".join(sql)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--database", required=True, help="Explicit existing Learning database, no default")
    parser.add_argument("--apply", action="store_true", help="Promote only a known complete unused revision")
    args = parser.parse_args()
    try:
        sql = batch(args.database, args.apply)
        print(mysql(sql, args.database))
    except (OSError, RuntimeError, ValueError) as exc:
        print(f"D1 upgrade stopped: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
