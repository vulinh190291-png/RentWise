"""Build and smoke-test the four current services together on localhost."""
import argparse
from contextlib import ExitStack, contextmanager
from datetime import datetime, timezone
import filecmp
import hashlib
import json
import os
from pathlib import Path
import secrets
import socket
import subprocess
import sys
import tempfile
import time
import traceback
from urllib.parse import urlencode
from uuid import uuid4

from backend06 import live as lab

# Reuse the pinned agent profile, OAP query contract and conditional config cleanup.
sys.path.insert(0, str(lab.ROOT / "tools/backend05"))
import local as sky
import verify as traces
sys.path.insert(0, str(lab.ROOT / "gateway-service/src/test/python"))
import backend04_live as nacos

NAMES = {"profile": traces.P, "content": traces.C, "learning": traces.L, "gateway": traces.G}
require = lab.require


@contextmanager
def config_group(group):
    key = {"dataId": "city-directory-cache-seconds", "group": group}
    url = nacos.CONFIG_API + "?" + urlencode(key)
    status, _, body = nacos.request(url)
    require(status == 404 and body.strip() == b"config data not exist", "Expected an unused local Nacos group")
    try:
        status, _, body = nacos.request(nacos.CONFIG_API, "POST", urlencode({**key, "content": "37"}).encode(),
                                        {"Content-Type": "application/x-www-form-urlencoded"})
        require(status == 200 and body.strip() == b"true", "Nacos Config publish failed")
        yield
    finally:
        nacos.cleanup_config(key)


def registered(group):
    deadline = time.monotonic() + 30
    while True:
        seen = {}
        for role, name in NAMES.items():
            url = "http://127.0.0.1:8848/nacos/v1/ns/instance/list?" + urlencode(
                {"serviceName": name, "groupName": group, "healthyOnly": "true"})
            status, _, body = nacos.request(url)
            require(status == 200, f"Nacos discovery returned {status} for {name}")
            hosts = json.loads(body)["hosts"]
            if len(hosts) == 1 and hosts[0]["healthy"] and hosts[0]["enabled"] and (
                    hosts[0]["ip"], hosts[0]["port"]) == ("127.0.0.1", lab.PORTS[role]):
                seen[name] = lab.PORTS[role]
        if len(seen) == len(NAMES):
            return seen
        require(time.monotonic() < deadline, f"Incomplete healthy discovery registration: {sorted(seen)}")
        time.sleep(1)


def compare_probe(report):
    status, compare, _ = lab.api("/api/content/compare?left=beijing&right=shanghai", (200,))
    metrics = compare["metrics"]
    require((compare["leftCity"]["slug"], compare["rightCity"]["slug"]) == ("beijing", "shanghai")
            and len({m["dimension"] for m in metrics}) == 6
            and all(m["status"] in {"MISSING", "INCOMPARABLE", "COMPARABLE", "DIFFERENT_PERIOD"} for m in metrics),
            "Unexpected Compare response")
    report.update(compareHttp=status, compareDimensions=6)


def smoke(report, private):
    _, cities, headers = lab.api("/api/content/cities", (200,))
    require(len(cities) == 8 and "max-age=37" in headers.get("Cache-Control", "").split(", "),
            "Directory or Nacos cache setting mismatch")
    for _ in range(5):
        if lab.api("/api/content/cities", (200, 429))[0] == 429:
            break
    else:
        raise RuntimeError("Gateway Sentinel did not return 429")
    report.update(cities=len(cities), cacheSeconds=37, directoryLimited=429)
    compare_probe(report)

    account = {"username": "final_" + secrets.token_hex(6), "password": secrets.token_urlsafe(24)}
    lab.api("/api/users/me", (401,))
    user = int(lab.api("/api/auth/register", (200,), account)[1]["data"]["id"])
    token = lab.api("/api/auth/login", (200,), account)[1]["data"]["accessToken"]
    private.extend([token, *account.values()])

    def data(path, payload=None):
        return lab.api(path, (200,), payload, token)[1]["data"]

    require(data("/api/users/me")["id"] == user, "Identity mismatch")
    report["authenticated"] = True
    diagnosis = data("/api/diagnosis/start", {})
    base = "/api/diagnosis/" + str(int(diagnosis["sessionId"]))
    require(len(diagnosis["cases"]) == 10, "Expected ten diagnosis cases")
    for case in diagnosis["cases"]:
        data(base + "/answers", {"caseId": case["caseId"], "selectedClarify": True})
    completed = data(base + "/finish", {})
    require(completed["syncStatus"] == "SYNCED", "Diagnosis did not sync")
    case_id = completed["nextTraining"]["trainingCase"]["caseId"]
    trained = data("/api/training/answers", {"caseId": case_id, "selectedClarify": True, "requestId": str(uuid4())})
    require(trained["syncStatus"] == "SYNCED" and trained["feedback"], "Training feedback or sync missing")
    assessment = data("/api/assessment/start", {})
    answers = [{"caseId": case["caseId"], "selectedClarify": True} for case in assessment["cases"]]
    require(len(answers) == 5, "Expected five assessment cases")
    result = data(f"/api/assessment/{int(assessment['sessionId'])}/finish", {"answers": answers})
    profile = data("/api/profile/me")
    require(result["syncStatus"] == "SYNCED" and profile == result["profile"] and len(profile["topics"]) == 5,
            "Assessment/profile mismatch")
    revision = int(profile["snapshotVersion"])
    facts = dict(line.split() for line in lab.sql(lab.LEARNING,
        f"SELECT source, COUNT(*) FROM answer_record WHERE user_id={user} GROUP BY source").splitlines())
    require(facts == {"DIAGNOSIS": "10", "TRAINING": "1", "ASSESSMENT": "5"}, "Unexpected persisted facts")
    for schema, table, column in ((lab.LEARNING, "learning_fact_revision", "revision"),
                                   (lab.LEARNING, "training_plan", "profile_revision"),
                                   (lab.PROFILE, "profile_sync_checkpoint", "last_answer_id")):
        require(revision > 0 and lab.sql(schema, f"SELECT {column} FROM {table} WHERE user_id={user}") == str(revision),
                f"Profile version differs from {table}")
    report.update(facts=facts, topics=5, revision=revision)


def candidate_ids(window, service_id):
    # OAP pages segments, so several rows may identify the same trace.
    page, size = 1, 50
    seen = set()
    while True:
        condition = {"serviceId": service_id, "queryDuration": window, "traceState": "ALL",
                     "queryOrder": "BY_START_TIME", "paging": {"pageNum": page, "pageSize": size}}
        rows = traces.query(traces.LIST, c=condition)["queryBasicTraces"]["traces"]
        for row in rows:
            for tid in row["traceIds"]:
                if tid not in seen:
                    seen.add(tid)
                    yield tid
        if len(rows) < size:
            return
        page += 1


def trace_paths(start, instance, private, expected, found):
    services = traces.query('{listServices(layer:"GENERAL"){id name}}')["listServices"]
    ids = {s["name"]: s["id"] for s in services}
    deadline = time.monotonic() + 100
    while time.monotonic() < deadline:
        window = traces.minute_window(start)
        for path, roles in expected.items():
            if path in found:
                continue
            for tid in candidate_ids(window, ids[roles[-1]]):
                spans = [s for s in traces.query(traces.DETAIL, id=tid)["queryTrace"]["spans"]
                         if s["serviceInstanceName"] == instance and s["traceId"] == tid]
                traces.check_privacy(spans, private)
                entries = [s for s in spans if s["type"].lower() == "entry" and not s["isError"]]
                roots = [s for s in entries if s["serviceCode"] == traces.G and traces.path_matches(s, path)]
                leaves = [s for s in entries if s["serviceCode"] == roles[-1]
                          and (roles[-1] != traces.C or traces.path_matches(s, path))
                          and any(t["key"] == "http.status_code" and t["value"] == "200" for t in s["tags"])]
                for root in roots:
                    for leaf in leaves:
                        edges = traces.chain_refs(spans, leaf, root, roles)
                        if edges:
                            found[path] = {"traceId": tid, "services": roles, "downstreamHttp": 200, "edges": edges}
                            break
                    if path in found:
                        break
                if path in found:
                    break
        if found.keys() == expected.keys():
            return
        time.sleep(2)
    raise RuntimeError(f"Missing correlated OAP traces: {sorted(expected.keys() - found.keys())}")


def verified_build(previous):
    """Reuse a local build only when its inputs and all four outputs still match."""
    manifest = json.loads((previous / "evidence.json").read_text(encoding="utf-8"))
    build = previous / "build"
    inputs = [Path("pom.xml")]
    jars = {}
    for role in NAMES:
        module = Path(role + "-service")
        inputs.append(module / "pom.xml")
        sources = module / "src/main"
        def files(root):
            return {p.relative_to(root) for p in (root / sources).rglob("*") if p.is_file()}
        current = files(lab.ROOT)
        require(current and current == files(build), f"{role}: build source list changed")
        inputs.extend(current)
        jar = build / module / "target" / f"{role}-service-0.4.0-SNAPSHOT.jar"
        require(hashlib.sha256(jar.read_bytes()).hexdigest() == manifest["jarSha256"][role],
                f"{role}: build artifact hash mismatch")
        jars[role] = jar
    require(all(filecmp.cmp(lab.ROOT / p, build / p, shallow=False) for p in inputs),
            "Rebuild required: POM or packaged sources differ")
    return jars


def run(args, work, report):
    kit = args.kit.resolve()
    oap, agent = kit / "apache-skywalking-apm-bin", kit / "skywalking-agent"
    require((oap / "oap-libs/server-starter-10.1.0.jar").is_file(), "Missing local SkyWalking 10.1 kit")
    instance = "final-" + secrets.token_hex(6)
    group = "RENTWISE_FINAL_" + instance[6:]
    report["nacosGroup"] = group
    for port in (11800, 12800):
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", port))
    lab.preflight()
    db_user = os.getenv("DB_USERNAME", "root")
    content_user = os.getenv("CONTENT_DB_USERNAME", "root")
    db = os.environ["DB_PASSWORD"]
    profile_db = os.environ["PROFILE_DB_PASSWORD"]
    content_db = os.getenv("CONTENT_DB_PASSWORD") or (db if content_user == db_user else None)
    require(content_db, "Set CONTENT_DB_PASSWORD")
    args_by_role = {role: sky.agent_args(agent, work, name, instance) for role, name in NAMES.items()}
    report["phase"] = "four-service build"
    if args.reuse_build:
        jars = verified_build(args.reuse_build.resolve())
        report["reusedBuild"] = args.reuse_build.name
    else:
        jars = lab.build(work)
    report["gitHead"] = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=lab.ROOT, text=True).strip()
    report["jarSha256"] = {role: hashlib.sha256(path.read_bytes()).hexdigest() for role, path in jars.items()}
    lab.preflight()
    jwt, internal = secrets.token_urlsafe(40), secrets.token_urlsafe(32)
    private = [jwt, internal, db, profile_db, content_db]
    def jdbc(schema):
        return f"jdbc:mysql://127.0.0.1:3306/{schema}?serverTimezone=Asia/Shanghai&allowPublicKeyRetrieval=true&useSSL=false"

    environments = {
        "profile": {"PROFILE_DB_URL": jdbc(lab.PROFILE), "PROFILE_DB_PASSWORD": profile_db,
                    "PROFILE_DB_USERNAME": os.getenv("PROFILE_DB_USERNAME", "root"), "INTERNAL_API_KEY": internal},
        "content": {"CONTENT_DB_USERNAME": content_user, "CONTENT_DB_PASSWORD": content_db},
        "learning": {"DB_URL": jdbc(lab.LEARNING), "DB_USERNAME": db_user, "DB_PASSWORD": db, "JWT_SECRET": jwt,
                     "INTERNAL_API_KEY": internal, "PROFILE_CLIENT_MODE": "discovery", "PROFILE_SYNC_WORKER_ENABLED": "true",
                     "SENTINEL_ENABLED": "true"},
        "gateway": {"JWT_SECRET": jwt, "NACOS_CONFIG_ENABLED": "true", "SENTINEL_ENABLED": "true",
                    "SENTINEL_DIRECTORY_QPS": "1", "CITY_DIRECTORY_CACHE_SECONDS": "0"}}
    start = datetime.now(timezone.utc)
    with ExitStack() as stack:
        report["phase"] = "OAP startup"
        stack.enter_context(sky.collector(oap, work, lab.LOCAL))
        report["phase"] = "Nacos Config"
        stack.enter_context(config_group(group))
        for role in NAMES:
            report["phase"] = f"{role} startup"
            common = {"NACOS_ENABLED": "true", "NACOS_GROUP": group, "NACOS_DISCOVERY_IP": "127.0.0.1"}
            stack.enter_context(lab.service(role, jars, work, {**common, **environments[role]}, [],
                                           discovery=True, vm_args=args_by_role[role],
                                           startup_evidence=report.setdefault("startupFailures", {})))
        report["phase"] = "service and agent registration"
        report["registered"] = registered(group)
        traces.wait_for_agents(instance, start)
        expected = {"/api/content/compare": (traces.G, traces.C)}
        probe_start = datetime.now(timezone.utc)
        if args.compare_trace_only:
            report["phase"] = "city compare probe"
            compare_probe(report)
        else:
            report["phase"] = "business smoke"
            smoke(report, private)
            expected["/api/profile/me"] = (traces.G, traces.L, traces.P)
        report["phase"] = "cross-process traces"
        report["traces"] = {}
        trace_paths(probe_start, instance, private, expected, report["traces"])
        if args.keep:
            input("Smoke passed. Local Gateway 127.0.0.1:8680. Press Enter to stop. ")
        report["phase"] = "cleanup"


def failure_chain(error):
    """Retain locations and codes, never exception messages, arguments or frame locals."""
    chain = []
    seen = set()
    while error is not None and id(error) not in seen:
        seen.add(id(error))
        frames = traceback.extract_tb(error.__traceback__)
        item = {"type": type(error).__name__,
                "frames": [f"{Path(f.filename).name}:{f.lineno}:{f.name}" for f in frames]}
        if isinstance(error, OSError):
            item.update(errno=error.errno, winerror=getattr(error, "winerror", None))
        if isinstance(error, SystemExit) and isinstance(error.code, int):
            item["exitCode"] = error.code
        chain.append(item)
        error = error.__cause__ if error.__cause__ is not None else error.__context__
    return chain


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reuse-build", type=Path, help="Verify and reuse four JARs from a previous Foundation run")
    parser.add_argument("--compare-trace-only", action="store_true",
                        help="Run only the read-only city comparison and its correlated OAP trace")
    parser.add_argument("--kit", type=Path, default=Path(tempfile.gettempdir()) / "rentwise-backend05-kit")
    parser.add_argument("--keep", action="store_true", help="Keep this verified environment running until Enter")
    args = parser.parse_args()
    if args.compare_trace_only and not args.reuse_build:
        parser.error("--compare-trace-only requires --reuse-build")
    work = Path(tempfile.mkdtemp(prefix="rentwise-foundation-"))
    print(f"Local evidence: {work}", flush=True)
    report = {"status": "incomplete", "phase": "preflight",
              "scope": "compare-trace" if args.compare_trace_only else "foundation"}
    try:
        run(args, work, report)
        report["phase"] = "complete"
        report["status"] = "passed"
    except BaseException as error:
        report["failure"] = failure_chain(error)
        print(f"{report['phase']}: {type(error).__name__}; details: {work / 'evidence.json'}",
              file=sys.stderr, flush=True)
        raise
    finally:
        (work / "evidence.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(f"{report['scope']} passed.", flush=True)


if __name__ == "__main__":
    main()
