"""Fail CI on private configuration artifacts or literal Spring runtime secrets.

This bounded check complements review. It never prints the offending value.
"""
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SENSITIVE = re.compile(r"^\s*(?:password|secret|internal-key):\s*([^#\n]*)", re.MULTILINE)
EXTERNAL = re.compile(r"\$\{[A-Z][A-Z0-9_]*(?::)?\}")
KEY = re.compile(rb"-----BEGIN (?:[A-Z0-9 ]* )?PRIVATE KEY-----")


def violations(name, data):
    path = Path(name)
    issues = []
    if path.suffix.lower() == ".rows" or path.name.lower().endswith(".sql.gz"):
        issues.append("private database archive")
    if ((path.name == ".env" or path.name.startswith(".env.") or path.suffix == ".env")
            and not path.name.endswith(".example")) or path.suffix.lower() in {".p12", ".pfx", ".jks"}:
        issues.append("private configuration artifact")
    if KEY.search(data):
        issues.append("private key material")
    if "/src/main/resources/" in name and path.suffix in {".yml", ".yaml"}:
        for value in SENSITIVE.findall(data.decode("utf-8")):
            if not EXTERNAL.fullmatch(value.strip().strip("\"'")):
                issues.append("runtime credential must come from the environment")
    return issues


def main():
    files = subprocess.check_output(["git", "ls-files", "-z"], cwd=ROOT).decode().split("\0")
    problems = []
    for name in filter(None, files):
        path = ROOT / name
        if path.is_file():
            problems.extend((name, issue) for issue in violations(name, path.read_bytes()))
    for name, issue in problems:
        print(f"{name}: {issue}")
    if problems:
        return 1
    print("Tracked configuration and private-key checks passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
