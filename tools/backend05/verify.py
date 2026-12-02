"""One local probe; only whitelisted evidence is returned to the caller."""
import json
import secrets
import time
from datetime import datetime, timedelta, timezone
from urllib.error import HTTPError
from urllib.parse import urlsplit
from urllib.request import build_opener, HTTPRedirectHandler, ProxyHandler, Request


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


HTTP = build_opener(ProxyHandler({}), NoRedirect())
GATEWAY = "http://127.0.0.1:8580"
GRAPHQL = "http://127.0.0.1:12800/graphql"
G, L, P, C = "gateway-service", "training-service", "profile-service", "content-service"


def call(url, payload=None, token=None):
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = "Bearer " + token
    data = None if payload is None else json.dumps(payload).encode()
    try:
        response = HTTP.open(Request(url, data=data, headers=headers), timeout=10)
    except HTTPError as exc:
        response = exc
    with response:
        return response.status, response.read()


def query(document, **variables):
    status, body = call(GRAPHQL, {"query": document, "variables": variables})
    result = json.loads(body)
    if status != 200 or "errors" in result:
        raise RuntimeError("OAP GraphQL query rejected; check the selected OAP schema")
    return result["data"]


DETAIL = """query ($id:ID!){queryTrace(traceId:$id){spans{
  traceId segmentId spanId parentSpanId refs{traceId parentSegmentId parentSpanId type}
  type serviceCode serviceInstanceName endpointName startTime endTime isError component
  tags{key value} logs{data{key value}}
}}}"""
LIST = """query ($c:TraceQueryCondition!){queryBasicTraces(condition:$c){traces{traceIds}}}"""
TOPOLOGY = """query ($d:Duration!){getGlobalTopology(duration:$d){
  nodes{id name isReal} calls{source target}
}}"""


def check_privacy(spans, private):
    text = json.dumps(spans, ensure_ascii=False)
    if any(value and json.dumps(value, ensure_ascii=False)[1:-1] in text for value in private):
        raise RuntimeError("Sensitive test value found in trace; raw trace withheld")
    forbidden = {"authorization", "x-internal-key", "cookie", "set-cookie", "password",
                 "db.statement", "db.bind_vars", "db.sql.parameters", "http.params", "http.body",
                 "http.request.body", "http.response.body"}
    for span in spans:
        keys = [tag["key"].lower() for tag in span["tags"]]
        if span["logs"] or any(key in forbidden or key.startswith(("http.request.header.", "http.response.header."))
                               for key in keys):
            raise RuntimeError("Unexpected span log or sensitive tag; raw trace withheld")


def path_matches(span, path):
    if (span["endpointName"] or "").endswith(path):
        return True
    return any(t["key"] == "url" and urlsplit(t["value"]).path == path for t in span["tags"])


def chain_refs(spans, leaf, root, roles):
    """Walk backwards from the observed response; record only edges on this exact path."""
    index = {(s["segmentId"], s["spanId"]): s for s in spans
             if s["traceId"] == root["traceId"] and s["serviceInstanceName"] == root["serviceInstanceName"]}
    todo = [((leaf["segmentId"], leaf["spanId"]), len(roles) - 1, [])]
    visited = set()
    while todo:
        key, step, edges = todo.pop()
        child = index.get(key)
        if not child or child["serviceCode"] != roles[step] or (key, step) in visited:
            continue
        visited.add((key, step))
        if child is root and step == 0:
            return list(reversed(edges))
        todo.append(((child["segmentId"], child["parentSpanId"]), step, edges))
        for ref in child["refs"]:
            parent_key = (ref["parentSegmentId"], ref["parentSpanId"])
            parent = index.get(parent_key)
            if ref["traceId"] != root["traceId"] or not parent:
                continue
            if ref["type"] == "CROSS_THREAD":
                todo.append((parent_key, step, edges))
            elif (step and ref["type"] == "CROSS_PROCESS" and child["type"].lower() == "entry"
                  and parent["type"].lower() == "exit" and parent["serviceCode"] == roles[step - 1]):
                edge = {"caller": parent["serviceCode"], "callee": child["serviceCode"],
                        "exit": parent_key, "entry": key, "clientComponent": parent["component"]}
                todo.append((parent_key, step - 1, [*edges, edge]))
    return []


def minute_window(start):
    end = datetime.now(timezone.utc) + timedelta(minutes=1)
    return {"start": (start - timedelta(minutes=1)).strftime("%Y-%m-%d %H%M"),
            "end": end.strftime("%Y-%m-%d %H%M"), "step": "MINUTE"}


def wait_for_agents(instance, start):
    deadline = time.monotonic() + 90
    pending = {G, L, P, C}
    observed = dict.fromkeys(sorted(pending), "service not seen")
    while time.monotonic() < deadline:
        window = minute_window(start)
        for service in query("{listServices(layer:\"GENERAL\"){id name}}")["listServices"]:
            if service["name"] in pending:
                rows = query("query($d:Duration!,$s:ID!){listInstances(duration:$d,serviceId:$s){name}}",
                             d=window, s=service["id"])["listInstances"]
                matched = sum(row["name"] == instance for row in rows)
                observed[service["name"]] = f"{matched}/{len(rows)} instances match"
                if matched:
                    pending.remove(service["name"])
        if not pending:
            print(f"OAP GENERAL registration: {observed}", flush=True)
            return
        time.sleep(2)
    raise RuntimeError(f"No fresh agent registration for {sorted(pending)}; business probes have not started. "
                       f"OAP GENERAL observations: {observed}, last UTC window: {window}")


def verify(instance, private, report):
    started = datetime.now(timezone.utc)
    wait_for_agents(instance, started)
    user = {"username": "b05_" + secrets.token_hex(6), "password": secrets.token_urlsafe(24)}
    for path in ("register", "login"):
        status, result = call(GATEWAY + "/api/auth/" + path, user)
        if status != 200:
            raise RuntimeError(f"{path}: HTTP {status}")
    token = json.loads(result)["data"]["accessToken"]
    private = [*private, *user.values(), token]
    probes = {
        "cities": ("/api/content/cities", 200, (G, C)),
        "uninitialized_profile": ("/api/profile/me", 404, (G, L, P)),
    }
    evidence = {}
    for name, (path, expected, _) in probes.items():
        begin = time.monotonic()
        status, result = call(GATEWAY + path, token=token if name != "cities" else None)
        evidence[name] = {"http": status, "elapsedMs": round((time.monotonic() - begin) * 1000, 1)}
        if status != expected:
            raise RuntimeError(f"{path}: expected {expected}, observed {status}")
        if name == "cities" and len(json.loads(result)) != 8:
            raise RuntimeError("Unexpected city directory")
        if name != "cities" and "Profile not initialized" not in json.loads(result).get("message", ""):
            raise RuntimeError("404 came from an unexpected layer")

    deadline = time.monotonic() + 120
    auth_seen = set()
    topology = set()
    topology_expected = {(G, C), (G, L), (L, P)}
    report.write_text(json.dumps({"status": "pending", "samples": evidence}, indent=2), encoding="utf-8")
    while time.monotonic() < deadline:
        window = minute_window(started)
        condition = {"queryDuration": window, "traceState": "ALL", "queryOrder": "BY_START_TIME",
                     "paging": {"pageNum": 1, "pageSize": 100}}
        rows = query(LIST, c=condition)["queryBasicTraces"]["traces"]
        for trace_id in {tid for row in rows for tid in row["traceIds"]}:
            spans = query(DETAIL, id=trace_id)["queryTrace"]["spans"]
            own = [s for s in spans if s["serviceInstanceName"] == instance]
            if not own:
                continue
            check_privacy(own, private)
            entries = [s for s in own if s["traceId"] == trace_id and s["type"].lower() == "entry"]
            for path in ("register", "login"):
                if any(s["serviceCode"] == L and path_matches(s, "/api/auth/" + path) for s in entries):
                    auth_seen.add(path)
            for name, (path, expected, roles) in probes.items():
                roots = [s for s in entries if s["serviceCode"] == G and path_matches(s, path)]
                if not roots:
                    continue
                downstream = roles[-1]
                leaf = next((s for s in entries if s["serviceCode"] == downstream and
                             any(t["key"] == "http.status_code" and t["value"] == str(expected)
                                 for t in s["tags"])), None)
                edges = chain_refs(own, leaf, roots[0], roles) if leaf else []
                if not edges:
                    continue
                evidence[name].update(traceId=trace_id, edges=edges,
                                      gatewayMs=int(roots[0]["endTime"]) - int(roots[0]["startTime"]),
                                      downstream=downstream, downstreamHttp=expected, downstreamError=leaf["isError"],
                                      downstreamMs=int(leaf["endTime"]) - int(leaf["startTime"]))
        topo = query(TOPOLOGY, d=window)["getGlobalTopology"]
        names = {n["id"]: n["name"] for n in topo["nodes"] if n["isReal"]}
        topology = {(names.get(e["source"]), names.get(e["target"])) for e in topo["calls"]}
        complete = topology_expected <= topology and len(auth_seen) == 2 and all("traceId" in e for e in evidence.values())
        record = {"status": "passed" if complete else "pending", "instance": instance, "samples": evidence,
                  "topology": sorted(topology_expected & topology),
                  "privacyChecked": sorted(auth_seen | {n for n, e in evidence.items() if "traceId" in e})}
        report.write_text(json.dumps(record, indent=2), encoding="utf-8")
        if complete:
            return
        time.sleep(3)
    found = [name for name, sample in evidence.items() if "traceId" in sample]
    raise RuntimeError(f"Incomplete telemetry: linked samples={found}, auth samples={sorted(auth_seen)}, "
                       f"expected topology edges present={len(topology_expected & topology)}/3")
