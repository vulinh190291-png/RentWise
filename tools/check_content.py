"""Offline content checks. Reads versioned seed literals, never opens MySQL."""
from datetime import date
from pathlib import Path
import json
import math
import re
import shutil
import sqlite3
import subprocess
import sys
from urllib.parse import urlsplit


ROOT = Path(__file__).resolve().parents[1]
BASE = "sql/fresh/content.sql"
INCOME = "sql/compare-households-2025.sql"
D3 = "sql/compare-households-2025-d3.sql"


def require(ok, where):
    if not ok:
        raise ValueError(where)


def nonblank(value):
    return isinstance(value, str) and bool(value.strip())


def secure_url(s):
    return nonblank(s) and urlsplit(s).scheme == "https" and bool(urlsplit(s).hostname)


def values(sql, table, source):
    """Read the restricted INSERT ... VALUES form used by these two content seeds."""
    statements = []
    buf = ""
    for line in sql.splitlines(keepends=True):
        if not buf.strip() and line.lstrip().startswith("--"):
            continue
        buf += line
        if sqlite3.complete_statement(buf):
            statements.append(buf.strip())
            buf = ""
    require(not buf.strip(), source + ": unterminated statement")
    rows = []
    with sqlite3.connect(":memory:") as db:
        for stmt in statements:
            if not re.match(rf"INSERT\s+INTO\s+{table}\b", stmt, re.I):
                continue
            match = re.fullmatch(rf"INSERT\s+INTO\s+{table}\s+(VALUES\s*\(.*\))\s*;", stmt, re.I | re.S)
            require(match, f"{source}:{table}: unsupported seed insert; update the checker")
            try:
                rows.extend(db.execute(match[1]))
            except sqlite3.Error as exc:
                raise ValueError(f"{source}:{table}: {exc}") from exc
    require(rows, f"{source}:{table}: missing seed rows")
    return rows


def check_compare(base, income, cities, extension):
    city_rows = values(base, "city", BASE)
    metric_rows = values(base, "metric", BASE)
    source_rows = values(base, "source", BASE)
    value_rows = values(base, "city_metric_value", BASE)
    cities_by_id = {row[0]: row[1] for row in city_rows}
    require(len(cities_by_id) == len(city_rows) == len(set(cities_by_id.values())), BASE + ": duplicate city ID or slug")
    require(set(cities_by_id.values()) == cities, BASE + ": city slugs differ from Explore directory")
    metrics = {row[0]: row[4] for row in metric_rows}
    require(len(metrics) == len(metric_rows) == len({r[1] for r in metric_rows}), BASE + ": duplicate metric ID or code")
    for id_, code, name, dimension, kind in metric_rows:
        require(all(map(nonblank, [code, name, dimension])) and kind in {"TEXT", "NUMBER"}, f"{BASE}:metric {id_}")
    known_sources = set()

    def source(id_, title, url, checked, where):
        require(type(id_) is int and id_ not in known_sources and nonblank(title) and secure_url(url), where + ": invalid source ID/title/URL")
        try:
            date.fromisoformat(checked)
        except (TypeError, ValueError):
            raise ValueError(where + ": invalid source verification date") from None
        known_sources.add(id_)

    for row in source_rows:
        source(*row, f"{BASE}:source {row[0]}")
    seen_ids, seen_pairs = set(), set()
    for id_, city, metric, ref, text, number, period, unit, scope, method in value_rows:
        where = f"{BASE}:city_metric_value {id_}"
        require(id_ not in seen_ids and (city, metric) not in seen_pairs, where + ": duplicate ID or observation")
        require(city in cities_by_id and metric in metrics and ref in known_sources, where + ": broken reference")
        require(all(map(nonblank, [period, unit, scope, method])), where + ": missing period/unit/scope/method")
        if metrics[metric] == "TEXT":
            require(nonblank(text) and number is None, where + ": invalid qualitative observation")
        else:
            require(type(number) in (int, float) and math.isfinite(number) and text is None and period != "UNSPECIFIED", where + ": invalid numeric observation")
        seen_ids.add(id_)
        seen_pairs.add((city, metric))
    meta = dict(re.findall(r"@(\w+)\s*=\s*'([^']*)'", income))
    for field in ("period", "unit", "scope", "method", "checked"):
        require(nonblank(meta.get(field)), f"{INCOME}: @{field} missing")
    require(bool(re.search(r"(19|20)\d{2}", meta["period"])), INCOME + ": no statistical year")
    household = values(income, "household_2025", INCOME)
    seen_slugs = set()
    for slug, id_, title, url, cost, earnings in household:
        where = f"{INCOME}:household_2025 {slug}"
        require(slug in cities and slug not in seen_slugs, where + ": duplicate or unknown city")
        source(id_, title, url, meta["checked"], where)
        require(all(type(v) is int and v >= 0 for v in (cost, earnings)), where + ": numeric values required")
        seen_slugs.add(slug)
    # D3 contains only audited observations. An absent metric is not stored as zero.
    extra_meta = dict(re.findall(r"@(\w+)\s*=\s*'([^']*)'", extension))
    for field in ("period", "unit", "scope", "method"):
        require(extra_meta.get(field) == meta[field], f"{D3}: @{field} differs from the audited 2025 series")
    sources = values(extension, "d3_sources", D3)
    extra_ids = {row[0] for row in sources}
    for id_, title, url in sources:
        source(id_, title, url, extra_meta.get("checked"), f"{D3}:source {id_}")
    observations = values(extension, "d3_observations", D3)
    used, pairs = set(), set()
    for slug, code, source_id, amount in observations:
        where = f"{D3}: {slug}/{code}"
        require(slug in cities - seen_slugs and code in ("cost", "employment"), where + ": target outside D3")
        require((slug, code) not in pairs and source_id in extra_ids, where + ": duplicate or unknown source")
        require(type(amount) is int and amount > 0, where + ": positive annual amount required")
        obs_id = source_id * 10 + (3 if code == "cost" else 5)
        require(obs_id not in seen_ids, where + ": duplicate observation ID")
        seen_ids.add(obs_id)
        pairs.add((slug, code))
        used.add(source_id)
    require(used == extra_ids, D3 + ": unused source")
    return len(value_rows), len(household) * 2 + len(observations)


def main():
    base = (ROOT / BASE).read_text(encoding="utf8")
    income = (ROOT / INCOME).read_text(encoding="utf8")
    extension = (ROOT / D3).read_text(encoding="utf8")
    cities = {c["id"] for c in json.loads((ROOT / "frontend/public/data/explore-cities.json").read_text(encoding="utf8"))["cities"]}
    qualitative, numeric = check_compare(base, income, cities, extension)
    # Exercise publication guards without changing the input files.
    for malformed, message in [(re.sub(r"@scope\s*=\s*'[^']*'", "@scope = ''", income), "@scope"),
                               (income.replace("https://tjj.beijing.gov.cn/", "unverified/"), "source ID/title/URL")]:
        try:
            check_compare(base, malformed, cities, extension)
        except ValueError as exc:
            require(message in str(exc), "unexpected diagnostic: " + str(exc))
        else:
            raise ValueError("invalid Compare fixture accepted: " + message)
    print(f"PASS Compare seed metadata: {qualitative} base observations, {numeric} household observations, 2 rejection fixtures", flush=True)
    subprocess.run([sys.executable, "-B", "tools/check_learning_cases.py"], cwd=ROOT, check=True)
    node = shutil.which("node")
    require(node, "Node.js required. Install frontend lockfile dependencies before validation.")
    subprocess.run([node, "tests/check-content.mjs"], cwd=ROOT / "frontend", check=True)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        sys.exit(f"Content validation failed: {exc}")
