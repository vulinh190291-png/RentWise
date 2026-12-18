"""Check or apply V004 to one explicitly named, quiesced V003 Learning schema."""
import argparse
from pathlib import Path
import re
import sys

from database_recovery import Client
from init_databases import V004


def migration(db, target, apply=False):
    if not re.fullmatch(r"rentwise_training_(v04|test_[a-z0-9_]{1,32})", target):
        raise ValueError("name one existing RentWise Learning schema")
    sql = V004.read_text(encoding="utf-8")
    preflight, marker, _ = sql.partition("-- End of read-only preflight")
    if not marker:
        raise ValueError("missing V004 preflight boundary")
    db.query(f"SET @rw_v004_target='{target}';\n" + (sql if apply else preflight), target)
    if apply:
        check = db.query("SELECT GROUP_CONCAT(version ORDER BY version), "
            "(SELECT COUNT(*) FROM information_schema.tables WHERE table_schema=DATABASE() "
            "AND table_name IN ('personal_favorite','personal_reading','personal_preference','personal_compare')) "
            "FROM rentwise_schema_history", target)
        if check != "2,3,4\t4":
            raise ValueError("V004 postcondition failed; keep writers stopped and inspect this database")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--database", required=True)
    p.add_argument("--apply", action="store_true")
    p.add_argument("--writers-stopped", action="store_true", help="Confirm backed-up offline maintenance window")
    p.add_argument("--project")
    p.add_argument("--env-file", type=Path)
    args = p.parse_args()
    if args.apply and not args.writers_stopped:
        p.error("applying requires --writers-stopped and a verified V003 backup")
    try:
        migration(Client(args), args.database, args.apply)
    except (ValueError, OSError) as exc:
        sys.exit(f"V004 stopped: {exc}. Inspect history and table inventory before any further DDL.")
    print("PASS V004 " + ("applied; history 2,3,4 and four tables present" if args.apply else "preflight; no persistent changes"))
