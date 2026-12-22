"""F3–F6 and F8, only for a ready Windows local_run demo paired with its own nacos_lab.

verify_demo(lab, record, c, evidence) never starts or stops services. It temporarily
changes the lab's directory cache setting and retains two synthetic accounts in
the isolated Learning schema. Profile outage/half-open checks are separate.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from datetime import datetime, timezone
from http.client import HTTPConnection
import json
import re
from pathlib import Path
import secrets
import time

import backend_foundation as foundation
from database_recovery import archive_dir
import local_run as local
from local_run import need, probes as traces
import nacos_lab
from verify_learning_replay import Probe, check_target, positive


def ensure_run(record, c):
    actual = check_target(c)
    need(record.get("mode") == actual.get("mode") == "demo" and actual.get("run") == record.get("run")
         and actual["children"] == record["children"] and actual["ports"] == record["ports"],
         "Expected this supervisor's ready isolated technical demo")


def registration(lab, record, c):
    need(int(c["RW_NACOS_PORT"]) == lab.port and c["RW_NACOS_GROUP"] == lab.group, "Different Nacos lab")
    nacos_lab.validate_live(lab, record["ports"]["gateway"], record["children"]["gateway"])
    instances = {}
    for role, name in local.NAMES.items():
        port, pid = record["ports"][role], record["children"][role]
        need(port in nacos_lab.listeners(pid), f"Unexpected {role} listener owner")
        hosts = local.nacos_hosts(c, name)
        need(len(hosts) == 1 and hosts[0]["healthy"] and hosts[0]["enabled"]
             and (hosts[0]["ip"], hosts[0]["port"]) == ("127.0.0.1", port), f"Unexpected {role} registration")
        instances[name] = dict(module=role + "-service", port=port, pid=pid, healthy=True, enabled=True)
    env, _ = local.role_config(c, "learning", record["ports"], True)
    need(env["PROFILE_CLIENT_MODE"] == "discovery", "Demo requires Profile discovery")
    return dict(group=lab.group, instances=instances, profileClientMode=env["PROFILE_CLIENT_MODE"],
                gatewayRoutes=["lb://content-service", "lb://training-service"])


def get(port, path, token=None, extra=None):
    conn = HTTPConnection("127.0.0.1", port, timeout=15)
    headers = dict(extra or {})
    if token:
        headers["Authorization"] = "Bearer " + token
    try:
        conn.request("GET", path, headers=headers)
        response = conn.getresponse()
        body = response.read()
        return response.status, {k.lower(): v for k, v in response.getheaders()}, json.loads(body) if body else None
    finally:
        conn.close()


def identities(probe, private):
    users = []
    for _ in range(2):
        auth = dict(username="demo_" + secrets.token_hex(8), password=secrets.token_urlsafe(24))
        uid = positive(probe.request("/auth/register", body=auth)["id"])
        token = probe.request("/auth/login", body=auth)["accessToken"]
        need(token and probe.read("learning", f"SELECT COUNT(*) FROM users WHERE id={uid} "
                                  f"AND username='{auth['username']}'") == (1,), "Isolated account mismatch")
        users.append((uid, token))
        private.extend([*auth.values(), token])
    need(users[0][0] != users[1][0], "Expected distinct synthetic users")
    ports = probe.state["ports"]
    for role in ("gateway", "learning"):
        for invalid in (None, "invalid"):
            status, headers, _ = get(ports[role], "/api/users/me", invalid, {"X-User-Id": str(users[0][0])})
            need(status == 401, f"{role} accepted an untrusted identity")
            if role == "gateway":
                need(headers.get("www-authenticate") == "Bearer" and headers.get("cache-control") == "no-store",
                     "Expected non-cacheable Bearer challenge")
        for i, (uid, token) in enumerate(users):
            other = str(users[1-i][0])
            status, _, body = get(ports[role], "/api/users/me", token,
                                  {"X-User-Id": other, "Remote-User": other, "X-User-Role": "ADMIN"})
            need(status == 200 and body["success"] is True and body["data"]["id"] == uid
                 and body["data"]["role"] == "LEARNER", f"{role} did not preserve the JWT owner")
    uid, token = users[0]
    need(get(ports["gateway"], f"/internal/training/users/{uid}/snapshot", token)[0] == 404,
         "Internal endpoint must not be routed")
    return uid, token


@dataclass(frozen=True)
class Sample:
    path: str
    leaf: str
    status: int
    roles: tuple
    start: int
    end: int


def samples(port, uid, token):
    path = "/api/content/compare"
    start = time.time_ns() // 1_000_000
    status, _, data = get(port, path + "?left=beijing&right=shanghai")
    end = time.time_ns() // 1_000_000
    need(status == 200 and data["leftCity"]["slug"] == "beijing" and data["rightCity"]["slug"] == "shanghai"
         and len({m["dimension"] for m in data["metrics"]}) == 6
         and all(m["status"] in {"COMPARABLE", "INCOMPARABLE", "MISSING", "DIFFERENT_PERIOD"}
                 for m in data["metrics"]), "Unexpected comparison result")
    compare = Sample(path, path, 200, (traces.G, traces.C), start, end)
    path = "/api/profile/me"
    start = time.time_ns() // 1_000_000
    status, _, data = get(port, path, token)
    end = time.time_ns() // 1_000_000
    need(status == 404 and "Profile not initialized" in data["message"], "Expected business 404 from Profile")
    return compare, Sample(path, f"/internal/profiles/{uid}", 404, (traces.G, traces.L, traces.P), start, end)


def http_status(span):
    return next((int(t["value"]) for t in span["tags"] if t["key"] == "http.status_code"), None)


def linked(sample, trace_id, instance, spans, private):
    own = [s for s in spans if s["serviceInstanceName"] == instance and s["traceId"] == trace_id]
    traces.check_privacy(own, private)
    entries = [s for s in own if s["type"].lower() == "entry"]
    roots = [s for s in entries if s["serviceCode"] == traces.G and traces.path_matches(s, sample.path)
             and sample.start <= int(s["startTime"]) <= sample.end]
    leaves = [s for s in entries if s["serviceCode"] == sample.roles[-1] and http_status(s) == sample.status
              and (traces.path_matches(s, sample.leaf) or (sample.roles[-1] == traces.P
                   and traces.path_matches(s, "/internal/profiles/{userId}")))]
    for root in roots:
        for leaf in leaves:
            edges = traces.chain_refs(own, leaf, root, sample.roles)
            if len(edges) != len(sample.roles) - 1:
                continue
            index = {(s["segmentId"], s["spanId"]): s for s in own}
            critical = [root] + [index[edge[key]] for edge in edges for key in ("exit", "entry")]
            parts = [dict(service=s["serviceCode"], kind=s["type"], component=s["component"],
                          elapsedMs=int(s["endTime"]) - int(s["startTime"]), error=s["isError"], http=http_status(s))
                     for s in critical]
            return dict(traceId=trace_id, edges=edges, spans=parts, downstreamHttp=http_status(leaf),
                        firstNonSuccess=leaf["serviceCode"] if sample.status >= 400 else None)


def trace_check(record, probes, private, evidence):
    ids = {s["name"]: s["id"] for s in traces.query('{listServices(layer:"GENERAL"){id name}}')["listServices"]}
    start = datetime.fromtimestamp(probes[0].start / 1000, timezone.utc)
    deadline = time.monotonic() + 100
    for sample in probes:
        evidence[sample.path] = dict(http=sample.status, startMs=sample.start, elapsedMs=sample.end - sample.start)
    while time.monotonic() < deadline:
        for sample in probes:
            item = evidence[sample.path]
            if "traceId" in item:
                continue
            for tid in foundation.candidate_ids(traces.minute_window(start), ids[sample.roles[-1]]):
                trace = traces.query(traces.DETAIL, id=tid)["queryTrace"]
                match = linked(sample, tid, record["run"], (trace or {}).get("spans") or [], private)
                if match:
                    item.update(match)
                    break
        if all("traceId" in item for item in evidence.values()):
            return
        time.sleep(2)
    raise RuntimeError("Missing linked trace for " + ", ".join(k for k, v in evidence.items() if "traceId" not in v))


def access_match(rows, start, end, status):
    # Independent time/status corroboration. Only SkyWalking references prove causality.
    found = []
    for row in rows:
        fields = re.fullmatch(r"(\d+) ([A-Z]+) (\d{3})", row)
        need(fields, "Unexpected access log fields; raw log withheld")
        t, method, code = fields.groups()
        if method == "GET" and int(code) == status and start <= int(t) <= end:
            found.append(int(t))
    need(len(found) == 1, "Missing or ambiguous access evidence")
    return found[0]


def city(port):
    status, headers, body = get(port, "/api/content/cities")
    if status == 429:
        need(headers.get("retry-after") == "1" and headers.get("cache-control") == "no-store"
             and body == dict(success=False, data=None, message="City directory request rate exceeded"),
             "Missing Sentinel 429 response contract")
    else:
        need(status == 200 and isinstance(body, list) and len(body) == 8, "Unexpected directory result")
    return status


def sentinel(port, token):
    # Check that several ordinary 404s do not turn into a short-circuited 503.
    for _ in range(4):
        status, _, data = get(port, "/api/profile/me", token)
        need(status == 404 and "Profile not initialized" in data["message"], "Unexpected Profile fallback")
    time.sleep(1.2)
    start = time.monotonic()
    with ThreadPoolExecutor(max_workers=6) as pool:
        result = list(pool.map(city, [port] * 26))
    elapsed = round(1000 * (time.monotonic() - start))
    need(set(result) == {200, 429}, "No mixed directory successes and Sentinel blocks")
    need(get(port, "/api/content/cities/beijing")[0] == 200, "Unexpected city detail block")
    time.sleep(1.2)
    need(city(port) == 200, "Directory did not recover")
    return dict(directory200=result.count(200), directory429=result.count(429), burstMs=elapsed, detail=200,
                retryAfterSeconds=1, recovered=200, business404=4, circuit503AndHalfOpen="separate relay check")


def source_lines():
    # Relative locations for live inspection, no host-specific paths or log text.
    result = {}
    for role, name, token in [
        ("gateway", "GatewayAccessFilter", "headers.keySet().removeIf"),
        ("gateway", "DirectoryConfigSubscription", "cache.apply(config)"),
        ("gateway", "CityDirectoryCache", "headers.setCacheControl"),
        ("gateway", "CityDirectoryLimit", "HttpStatus.TOO_MANY_REQUESTS"),
        ("learning", "JwtAuthenticationFilter", "jwtService.parse"),
        ("learning", "ProfileClientConfiguration", 'target = "http://" + serviceId'),
        ("learning", "ProfileCircuit", "rule.setCount"),
        ("learning", "RemoteProfileFacade", "status.value() == 404"),
        ("profile", "ProfileSnapshotService", "Profile not initialized"),
        ("content", "ContentController", '@GetMapping("/compare")'),
    ]:
        path, = (local.ROOT / f"{role}-service/src/main/java").rglob(name + ".java")
        line = next(i for i, text in enumerate(path.read_text(encoding="utf-8").splitlines(), 1) if token in text)
        result[name] = f"{path.relative_to(local.ROOT).as_posix()}:{line}"
    return result


def verify_demo(lab, record, c, evidence):
    evidence = archive_dir(Path(evidence))
    report = dict(status="incomplete", phase="ownership")
    with evidence.open("x", encoding="utf-8") as out:
        try:
            ensure_run(record, c)
            probe = Probe(c)
            gateway = record["ports"]["gateway"]
            private = [c.get("JWT_SECRET"), c.get("INTERNAL_API_KEY")]
            report.update(instance=record["run"], sources=source_lines(), phase="F3")
            report["F3"] = registration(lab, record, c)
            report["phase"] = "F4"
            report["F4"] = nacos_lab.verify_refresh(lab, record)
            report["phase"] = "F5"
            ensure_run(record, c)
            uid, token = identities(probe, private)
            report["F5"] = dict(syntheticAccounts=2, internal=404, missing=401, invalid=401, swappedIdentityHeaders=200,
                                verifiedOwnerAt=["gateway", "learning"], headerRemovalEvidence="GatewayAccessFilter source")
            report.update(phase="F8", F8={})
            probes = samples(gateway, uid, token)
            trace_check(record, probes, private, report["F8"])
            work = local.runtime_home(c) / record["run"]
            for role, sample in zip(("content", "profile"), probes):
                rows = (work / (role + "-status.txt")).read_text(encoding="ascii").splitlines()
                when = access_match(rows, sample.start, sample.end, sample.status)
                report["F8"][sample.path]["access"] = dict(role=role, beginMs=when, method="GET", http=sample.status)
            logs = {role: (work / (role + ".log")).read_bytes() for role in local.NAMES}
            report["logMatches"] = {
                role: dict(started=b"Started " in content, business404=content.count(b"Profile not initialized"),
                           traceIds=sum(s["traceId"].encode() in content for s in report["F8"].values()))
                for role, content in logs.items()}
            report["phase"] = "F6"
            ensure_run(record, c)
            nacos_lab.validate_live(lab, gateway, record["children"]["gateway"])
            report["F6"] = sentinel(gateway, token)
            ensure_run(record, c)
            report.update(status="passed", phase="complete")
        except Exception as exc:
            report["errorType"] = type(exc).__name__
            raise
        finally:
            json.dump(report, out, indent=2)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--nacos-parent", required=True, type=Path)
    parser.add_argument("--evidence", required=True, type=Path)
    args = parser.parse_args()
    c = local.settings()
    port, group = int(c["RW_NACOS_PORT"]), c["RW_NACOS_GROUP"]
    nacos_lab.validate(port, group)
    home = archive_dir(args.nacos_parent / group)
    ticket = json.loads((home / "owned.json").read_text(encoding="ascii"))
    lab = nacos_lab.Lab(port, group, ticket["pid"], home)
    result = verify_demo(lab, check_target(c), c, args.evidence)
    print(result["status"], "F3/F4/F5/F6-directory/F8")


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        raise SystemExit(f"Demo incomplete ({type(error).__name__}). Check the evidence phase.") from None
