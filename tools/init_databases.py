"""Provision three NEW, isolated MySQL schemas; never an upgrade or reset tool."""
import argparse
import os
import re
import subprocess
import sys
from pathlib import Path

SQL = Path(__file__).resolve().parents[1] / "sql"
BASELINES = {"training": "learning", "profile": "profile", "content": "content"}
V004 = SQL / "migrations" / "V004__personal_workspace.sql"
ARCHIVE = {"training": SQL / "migrations/V005__assessment_report.sql",
           "profile": SQL / "migrations/profile/V002__assessment_snapshot.sql"}


def archive_sql(role, target, preflight=False):
    if role not in ARCHIVE or not re.fullmatch(rf"rentwise_{role}_test_[a-z][a-z0-9_]{{0,31}}", target):
        raise ValueError("Expected an isolated database for this migration role")
    sql = ARCHIVE[role].read_text(encoding="utf-8")
    checks, marker, _ = sql.partition("-- End of read-only preflight")
    if not marker:
        raise ValueError("Missing archive migration preflight boundary")
    return f"SET @rw_archive_target='{target}';\n" + (checks if preflight else sql)


def schema_names(suffix):
    if not re.fullmatch(r"[a-z][a-z0-9_]{0,31}", suffix):
        raise ValueError("suffix must start with a lowercase letter and contain up to 32 lowercase letters, digits or underscores")
    return {role: f"rentwise_{role}_test_{suffix}" for role in BASELINES}


def mysql(sql, schema=None):
    args = [os.environ.get("MYSQL_BIN", "mysql"), "--no-defaults", "--protocol=TCP",
            "--default-character-set=utf8mb4", "--connect-timeout=5", "--batch", "--skip-column-names",
            "--host=" + os.environ.get("MYSQL_HOST", "127.0.0.1"),
            "--port=" + os.environ.get("MYSQL_TCP_PORT", "3306"),
            "--user=" + os.environ.get("MYSQL_USER", "root")]
    if schema:
        args.append("--database=" + schema)
    result = subprocess.run(args, input=sql.encode("utf-8"), stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if result.returncode:
        raise RuntimeError(result.stderr.decode("utf-8", errors="replace").strip())
    return result.stdout.decode("utf-8").strip()


def provision(suffix, execute=mysql):
    schemas = schema_names(suffix)
    version = execute("SELECT VERSION()")
    match = re.match(r"(\d+)\.(\d+)\.(\d+)", version)
    if not match or "mariadb" in version.lower() or tuple(map(int, match.groups())) < (8, 0, 16):
        raise RuntimeError("MySQL 8.0.16 or newer is required for enforced CHECK constraints")
    # Fail before the first CREATE if ANY member already exists, even when empty.
    names = ",".join(f"'{name}'" for name in schemas.values())
    existing = execute(f"SELECT schema_name FROM information_schema.schemata WHERE schema_name IN ({names})")
    if existing:
        raise RuntimeError("Target already exists. No writes performed: " + ", ".join(existing.splitlines()))
    # No IF NOT EXISTS. A collision after preflight fails closed rather than adopting that schema.
    files = {role: [(SQL / "fresh" / (name + ".sql")).read_text(encoding="utf-8")]
             for role, name in BASELINES.items()}
    files["content"].append((SQL / "compare-households-2025.sql").read_text(encoding="utf-8"))
    files["content"].append((SQL / "compare-households-2025-d3.sql").read_text(encoding="utf-8"))
    files["training"].append((SQL / "learning-approved-d1.sql").read_text(encoding="utf-8"))
    files["training"].append(f"SET @rw_v004_target='{schemas['training']}';\n" + V004.read_text(encoding="utf-8"))
    for role in ARCHIVE:
        files[role].append(archive_sql(role, schemas[role]))
    for name in schemas.values():
        execute(f"CREATE DATABASE `{name}` CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci")
    for role, schema in schemas.items():
        print(f"Initializing {schema}", flush=True)
        for sql in files[role]:
            execute(sql, schema)
    checks = {
        "training": ("SELECT (SELECT GROUP_CONCAT(version ORDER BY version) FROM rentwise_schema_history),"
                     "COUNT(*),COUNT(DISTINCT topic),(SELECT COUNT(*) FROM learning_card),"
                     "(SELECT COUNT(*) FROM users),(SELECT COUNT(*) FROM training_case WHERE id BETWEEN 1001 AND 1030 "
                     "AND active AND NOT diagnosis_eligible),(SELECT COUNT(*) FROM training_case WHERE active),"
                     "(SELECT COUNT(*) FROM assessment_report),(SELECT COUNT(*) FROM undo_log) "
                     "FROM training_case WHERE active AND diagnosis_eligible", "2,3,4,5\t10\t5\t5\t0\t30\t40\t0\t0"),
        "profile": ("SELECT (SELECT GROUP_CONCAT(version ORDER BY version) FROM rentwise_schema_history),"
                    "(SELECT COUNT(*) FROM user_mastery),(SELECT COUNT(*) FROM profile_sync_checkpoint),"
                    "(SELECT COUNT(*) FROM assessment_snapshot),(SELECT COUNT(*) FROM undo_log)", "1,2\t0\t0\t0\t0"),
        "content": ("SELECT (SELECT COUNT(*) FROM city),(SELECT COUNT(*) FROM metric),(SELECT COUNT(*) FROM source),"
                    "COUNT(*),COUNT(numeric_value) FROM city_metric_value", "8\t6\t17\t23\t14"),
    }
    for role, (sql, expected) in checks.items():
        if execute(sql, schemas[role]) != expected:
            raise RuntimeError("Unexpected baseline counts or version in " + schemas[role])
    print("Ready: Learning forty active training cases (ten diagnosis-eligible) / five cards; empty Profile; Content eight cities / 23 observations (14 numeric).")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--suffix", required=True, help="New schema set, e.g. demo")
    args = parser.parse_args()
    try:
        provision(args.suffix)
    except (OSError, ValueError, RuntimeError) as exc:
        print(f"Initialization stopped: {exc}\nNo automatic cleanup. MySQL DDL commits individually; "
              "inspect any partially created schemas before using a different suffix.", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
