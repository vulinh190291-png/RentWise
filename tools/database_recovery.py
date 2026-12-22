"""Offline logical backup and non-overwriting restore for the three v0.4 fresh schemas."""
import argparse
import contextlib
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys

from init_databases import ARCHIVE, BASELINES, SQL, V004, schema_names

ROOT = SQL.parent
UTC = "SET time_zone='+00:00'; SET SESSION information_schema_stats_expiry=0;"
FORMAT = "rentwise-fresh-v3"
VERSIONS = {"training": "2,3,4,5", "profile": "1,2", "content": "1"}
# MySQL 8.0.46 SHOW CREATE signatures for the supported 27 tables, with dynamic
# auto-increment positions stripped by describe(). Check before target DDL.
LAYOUT_SIGNATURE = "249afd2040119a9d01f5ac59483b4fdad4ed98e01043af5b3ee2d2520915373e"
HEX = re.compile(r"(?:[0-9A-F]{2})*\Z")


def layout():
    # DDL comes exclusively from the trusted checkout, never from a backup file.
    out = {}
    for role, file in BASELINES.items():
        source = (SQL / "fresh" / (file + ".sql")).read_text(encoding="utf-8")
        if role == "training":
            source += "\n" + V004.read_text(encoding="utf-8")
        if role in ARCHIVE:
            source += "\n" + ARCHIVE[role].read_text(encoding="utf-8")
        tables = re.findall(r"^(CREATE TABLE ([a-z][a-z_0-9]*)\s*\(.*?;)$", source, re.M | re.S)
        if not tables or len(tables) != source.count("CREATE TABLE "):
            raise ValueError("unsupported fresh DDL in " + file)
        out[role] = {name: ddl for ddl, name in tables}
        if role == "training":
            # Apply the same trusted ALTER before loading any session rows or child tables.
            alter = re.findall(r"^ALTER TABLE diagnosis_session\s+.*?;", source, re.M | re.S)
            if len(alter) != 1:
                raise ValueError("Missing or ambiguous assessment revision migration")
            out[role]["diagnosis_session"] += "\n" + alter[0]
    return out


class Client:
    def __init__(self, args):
        flags = ["--batch", "--raw", "--skip-column-names", "--quick", "--unbuffered", "--skip-reconnect",
                 "--default-character-set=utf8mb4", "--connect-timeout=5", "--local-infile=0",
                 "--binary-mode", "--init-command=" + "SET time_zone='+00:00'"]
        if args.project:
            if not args.env_file or not re.fullmatch(r"[a-z0-9][a-z0-9_-]*", args.project):
                raise ValueError("Compose requires --project and --env-file")
            self.cmd = ["docker", "compose", "--env-file", str(args.env_file.resolve()), "-f",
                        str(ROOT / "compose.yaml"), "-p", args.project, "exec", "-T", "mysql",
                        "sh", "-ec", 'export MYSQL_PWD="$MYSQL_ROOT_PASSWORD"; exec mysql --no-defaults --protocol=socket --user=root "$@"',
                        "sh", *flags]
        else:
            if args.env_file:
                raise ValueError("--env-file requires --project")
            self.cmd = [os.getenv("MYSQL_BIN", "mysql"), "--no-defaults", "--protocol=TCP",
                        "--host=" + os.getenv("MYSQL_HOST", "127.0.0.1"),
                        "--port=" + os.getenv("MYSQL_TCP_PORT", "3306"),
                        "--user=" + os.getenv("MYSQL_USER", "root"), *flags]

    def query(self, sql, schema=None):
        cmd = self.cmd + (["--database=" + schema] if schema else [])
        proc = subprocess.run(cmd, input=(UTC + sql + "\n").encode(), stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        if proc.returncode:
            # Client diagnostics can contain field values from rejected inserts.
            code = re.search(rb"ERROR (\d+)", proc.stderr)
            guard = re.search(rb"'(ck_(?:v004|archive)_(?:target|history|partial|structure|objects|catalogue|d1))'", proc.stderr)
            detail = " (error " + code[1].decode() + ")" if code else ""
            raise ValueError("mysql command failed" + detail + (": " + guard[1].decode() if guard else ""))
        return proc.stdout.replace(b"\r\n", b"\n").decode("utf-8").rstrip("\n")

    @contextlib.contextmanager
    def locked(self, names, tables):
        targets = [f"{ident(names[role])}.{ident(t)} READ" for role, ts in tables.items() for t in ts]
        proc = subprocess.Popen(self.cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
        try:
            proc.stdin.write(("SET SESSION lock_wait_timeout=8; SET SESSION innodb_lock_wait_timeout=8; "
                              "SET autocommit=0; SET innodb_table_locks=1; LOCK TABLES " + ",".join(targets)
                              + ";SELECT 'locked';\n").encode())
            proc.stdin.flush()
            if proc.stdout.readline().strip() != b"locked":
                raise ValueError("could not acquire read locks on all three schemas")
            yield
            if proc.poll() is not None:
                raise ValueError("backup lock session ended early")
            proc.stdin.write(b"UNLOCK TABLES;SELECT 'released';\n")
            proc.stdin.flush()
            if proc.stdout.readline().strip() != b"released":
                raise ValueError("backup lock release not confirmed")
        finally:
            proc.stdin.close()
            try:
                proc.wait(timeout=8)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()
            proc.stdout.close()


def ident(name):
    if not re.fullmatch(r"[a-z][a-z0-9_]*", name):
        raise ValueError("unsupported identifier")
    return chr(96) + name + chr(96)


def inventory(db, schema, expected):
    defaults = db.query("SELECT default_collation_name FROM information_schema.schemata "
                        "WHERE schema_name=DATABASE()", schema)
    if defaults != "utf8mb4_unicode_ci":
        raise ValueError("unsupported schema default collation in " + schema)
    sql = """SELECT table_name FROM information_schema.tables WHERE table_schema=DATABASE()
             AND table_type='BASE TABLE' AND engine='InnoDB' ORDER BY table_name"""
    if db.query(sql, schema).splitlines() != sorted(expected):
        raise ValueError("unexpected table inventory for " + schema)
    checks = ("(SELECT COUNT(*) FROM information_schema.tables WHERE table_schema=DATABASE() "
              "AND (table_type!='BASE TABLE' OR engine!='InnoDB'))")
    for kind, col in [("triggers", "trigger_schema"), ("routines", "routine_schema"), ("events", "event_schema")]:
        checks += f"+(SELECT COUNT(*) FROM information_schema.{kind} WHERE {col}=DATABASE())"
    if db.query("SELECT " + checks, schema) != "0":
        raise ValueError("views, triggers, routines and events are outside the recovery format")


def describe(db, schema, table):
    sql = f"""SELECT column_name,data_type,column_key FROM information_schema.columns
              WHERE table_schema=DATABASE() AND table_name='{table}' ORDER BY ordinal_position"""
    cols = [line.split("\t") for line in db.query(sql, schema).splitlines()]
    keys = [ident(n) for n, _, key in cols if key == "PRI"]
    if table == "undo_log":
        keys = [ident("xid"), ident("branch_id")]  # Seata's unique key. Only empty tables can be archived.
    if not keys or not cols:
        raise ValueError("missing primary key on " + table)
    ddl = db.query("SHOW CREATE TABLE " + ident(table), schema)
    # Next generated id is state, not structure. Preserve it separately, including gaps.
    sequence = re.search(r"\bAUTO_INCREMENT=(\d+)", ddl)
    structure = re.sub(r" AUTO_INCREMENT=\d+", "", ddl)
    return cols, keys, hashlib.sha256(structure.encode()).hexdigest(), int(sequence[1]) if sequence else None


def snapshot(db, schema, table, stream=None):
    cols, keys, ddl, seq = describe(db, schema, table)
    exprs = ["HEX(CAST(" + (f"CAST({ident(n)} AS UNSIGNED)" if ty == "bit" else ident(n))
             + " AS CHAR CHARACTER SET utf8mb4))" for n, ty, _ in cols]
    sql = "SELECT JSON_ARRAY(" + ",".join(exprs) + ") FROM " + ident(table) + " ORDER BY " + ",".join(keys)
    cmd = db.cmd + ["--database=" + schema, "--execute=" + sql]
    digest = hashlib.sha256()
    rows = 0
    with subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL) as proc:
        for line in proc.stdout:
            line = line.rstrip(b"\r\n") + b"\n"
            digest.update(line)
            if stream:
                stream.write(line)
            rows += 1
        if proc.wait():
            raise ValueError("failed reading " + table)
    return {"rows": rows, "width": len(cols), "sha256": digest.hexdigest(), "ddl": ddl, "next_id": seq}


def private_dir(path):
    path.mkdir(mode=0o700, exist_ok=False)
    if os.name == "nt":
        who = subprocess.check_output(["whoami", "/user", "/fo", "csv", "/nh"])
        sid = re.search(rb"S-1-[0-9-]+", who)[0].decode()
        subprocess.run(["icacls", str(path), "/inheritance:r", "/grant:r", "*" + sid + ":(OI)(CI)F"],
                       stdout=subprocess.DEVNULL, check=True)


def archive_dir(path):
    path = path.resolve()
    if path == ROOT or ROOT in path.parents:
        raise ValueError("store backups outside this checkout")
    return path


def check_archive_pair(db, names):
    learning, profile = ident(names["training"]), ident(names["profile"])
    for schema in (learning, profile):
        if db.query(f"SELECT COUNT(*) FROM {schema}.undo_log") != "0":
            raise ValueError("AT undo_log must be empty; wait for coordinator cleanup")
    # A confirmation flag can lag the global commit. Both branch rows must match either way.
    counts = db.query(f"""SELECT
        (SELECT COUNT(*) FROM {learning}.assessment_report),
        (SELECT COUNT(*) FROM {profile}.assessment_snapshot),
        (SELECT COUNT(*) FROM {learning}.assessment_report r JOIN {profile}.assessment_snapshot s
         USING(session_id,user_id,profile_revision))""").split("\t")
    if len(counts) != 3 or len(set(counts)) != 1:
        raise ValueError("assessment reports and snapshots do not match")


def backup(db, names, path):
    tables = layout()
    private_dir(path)
    manifest = {"format": FORMAT, "versions": VERSIONS, "tables": {}}
    for role, ts in tables.items():
        inventory(db, names[role], ts)
    with db.locked(names, tables):
        check_archive_pair(db, names)
        for role, ts in tables.items():
            versions = db.query("SELECT GROUP_CONCAT(version ORDER BY version) FROM rentwise_schema_history", names[role])
            if versions != VERSIONS[role]:
                raise ValueError("unsupported schema history for " + role)
            for t in ts:
                key = f"{role}.{t}"
                with (path / (key + ".rows")).open("xb") as target:
                    manifest["tables"][key] = snapshot(db, names[role], t, target)
    check_signatures(manifest["tables"])
    # Only a completed, released snapshot receives a manifest.
    (path / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return manifest


def checked_rows(path, metadata):
    if path.is_symlink() or not path.is_file():
        raise ValueError("missing or linked member " + path.name)
    digest = hashlib.sha256()
    count = 0
    with path.open("rb") as file:
        for line in file:
            digest.update(line)
            count += 1
            yield json.loads(line)
    if count != metadata["rows"] or digest.hexdigest() != metadata["sha256"]:
        raise ValueError("checksum/count mismatch for " + path.name)


def sql_row(row, cols):
    if not isinstance(row, list) or len(row) != len(cols):
        raise ValueError("invalid backup row width")
    values = []
    for val, (_, ty, _) in zip(row, cols):
        if val is None:
            values.append("NULL")
        elif isinstance(val, str) and HEX.fullmatch(val):
            text = "CONVERT(UNHEX('" + val + "') USING utf8mb4)"
            values.append(f"CAST({text} AS UNSIGNED)" if ty == "bit" else text)
        else:
            raise ValueError("invalid encoded field")
    return "(" + ",".join(values) + ")"


def check_signatures(tables):
    text = "\n".join(f"{name}:{tables[name]['ddl']}:{tables[name]['width']}" for name in sorted(tables))
    if hashlib.sha256(text.encode()).hexdigest() != LAYOUT_SIGNATURE:
        raise ValueError("incompatible table structure; use matching checkout and MySQL")


def restore(db, names, path):
    mf = path / "manifest.json"
    if mf.is_symlink() or not mf.is_file():
        raise ValueError("missing complete manifest")
    manifest = json.loads(mf.read_text(encoding="utf-8"))
    tables = layout()
    keys = {f"{r}.{t}" for r in tables for t in tables[r]}
    if manifest.get("format") != FORMAT or manifest.get("versions") != VERSIONS or set(manifest["tables"]) != keys:
        raise ValueError("unsupported or incomplete backup")
    check_signatures(manifest["tables"])
    # Never adopt an existing schema, including empty or partially restored ones.
    targets = ",".join("'" + n + "'" for n in names.values())
    if db.query("SELECT schema_name FROM information_schema.schemata WHERE schema_name IN (" + targets + ")"):
        raise ValueError("target already exists; refusing before any CREATE")
    for key in sorted(keys):
        m = manifest["tables"][key]
        if key.endswith(".undo_log") and m["rows"] != 0:
            raise ValueError("AT undo_log must be empty in the archive")
        if m["next_id"] is not None and (type(m["next_id"]) is not int or not 0 < m["next_id"] < 2**64):
            raise ValueError("invalid auto increment")
        history = []
        for row in checked_rows(path / (key + ".rows"), m):
            if not isinstance(row, list) or len(row) != m["width"]:
                raise ValueError("invalid backup row width: " + key)
            if not all(v is None or isinstance(v, str) and HEX.fullmatch(v) for v in row):
                raise ValueError("invalid encoded row")
            if key.endswith(".rentwise_schema_history"):
                if len(row) != 3 or row[0] is None:
                    raise ValueError("invalid archived schema history")
                history.append(bytes.fromhex(row[0]).decode("ascii"))
        if key.endswith(".rentwise_schema_history") and ",".join(history) != VERSIONS[key.split(".")[0]]:
            raise ValueError("archived schema history differs from required versions")
    for role, ts in tables.items():
        schema = names[role]
        db.query("CREATE DATABASE " + ident(schema) + " CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci")
        for t, ddl in ts.items():
            key = f"{role}.{t}"
            meta = manifest["tables"][key]
            db.query(ddl, schema)
            cols, _, structure, _ = describe(db, schema, t)
            if structure != meta["ddl"]:
                raise ValueError("schema signature differs from this checkout: " + key)
            prefix = "INSERT INTO " + ident(t) + "(" + ",".join(ident(n) for n, _, _ in cols) + ") VALUES "
            batch = []
            for row in checked_rows(path / (key + ".rows"), meta):
                batch.append(sql_row(row, cols))
                if len(batch) == 64:
                    db.query(prefix + ",".join(batch), schema)
                    batch = []
            if batch:
                db.query(prefix + ",".join(batch), schema)
            if meta["next_id"]:
                db.query("ALTER TABLE " + ident(t) + " AUTO_INCREMENT=" + str(meta["next_id"]), schema)
            if snapshot(db, schema, t) != meta:
                raise ValueError("restored data, structure or sequence differs: " + key)
    check_archive_pair(db, names)
    return manifest


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("action", choices=("backup", "restore"))
    p.add_argument("--suffix", required=True, help="The three rentwise_*_test_SUFFIX databases")
    p.add_argument("--directory", required=True, type=Path, help="Trusted private directory outside the checkout")
    p.add_argument("--writers-stopped", action="store_true", help="Operator has quiesced writers and schema changes")
    p.add_argument("--project", help="Use the mysql service inside this existing Compose project")
    p.add_argument("--env-file", type=Path, help="Compose interpolation file for that project")
    args = p.parse_args()
    os.umask(0o077)
    try:
        names, path, db = schema_names(args.suffix), archive_dir(args.directory), Client(args)
        if args.action == "backup":
            if not args.writers_stopped:
                p.error("backup requires a quiesced writer/worker maintenance window and --writers-stopped")
            result = backup(db, names, path)
        else:
            result = restore(db, names, path)
        print(args.action + " verified:", len(result["tables"]), "tables;", sum(m["rows"] for m in result["tables"].values()), "rows")
    except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError) as exc:
        print("Stopped:", exc, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
