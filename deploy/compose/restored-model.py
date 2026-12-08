"""Generate a non-secret, versioned Compose override for already-verified restored databases."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re


def model(suffix):
    if not re.fullmatch(r"[a-z][a-z0-9_]{0,31}", suffix) or suffix == "compose":
        raise ValueError("Expected a NEW isolated restore suffix, 1-32 lowercase letters, digits or underscores")
    tag = hashlib.sha256(suffix.encode("ascii")).hexdigest()[:16]
    services = {}
    for service, role, code, prefix in (("learning", "training", "t", ""), ("profile", "profile", "p", "PROFILE_"),
                                        ("content", "content", "c", "CONTENT_")):
        db = f"rentwise_{role}_test_{suffix}"
        user = f"rw_r_{code}_{tag}"
        services[service] = {"environment": {
            prefix + "DB_URL": f"jdbc:mysql://mysql:3306/{db}?serverTimezone=Asia/Shanghai&allowPublicKeyRetrieval=true&useSSL=false",
            prefix + "DB_USERNAME": user,
        }}
    services["mysql"] = {"healthcheck": {"test": [
        "CMD-SHELL", f"MYSQL_PWD=$$RW_CONTENT_PASSWORD mysql --protocol=TCP -h127.0.0.1 "
        f"-u{user} {db} --batch --skip-column-names -e 'SELECT COUNT(*) FROM city' | grep -qx 8"
    ]}}
    return {"services": services}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--suffix", required=True)
    p.add_argument("--output", type=Path, required=True)
    args = p.parse_args()
    try:
        content = json.dumps(model(args.suffix), indent=2)
        with os.fdopen(os.open(args.output, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w", encoding="utf-8") as out:
            out.write(content + "\n")
    except (ValueError, OSError) as e:
        p.exit(2, f"{e}\n")
    print("Created restore overlay. No grants executed or services changed.")


if __name__ == "__main__":
    main()
