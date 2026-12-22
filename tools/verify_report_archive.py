"""T08. Run python -B tools/verify_report_archive.py with local_run's isolated V005/V002
settings, matching built applications, RW_SEATA_HOME and Playwright (PLAYWRIGHT_MODULE).
Starts its own business supervisor, creates two synthetic accounts via Gateway, and stops
only that run. No direct SQL writes. Retains aggregate evidence in archive-evidence.json.
"""
from collections import Counter
from contextlib import contextmanager
import hashlib
import hmac
import http.client
from http.server import BaseHTTPRequestHandler
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import threading
import time
from unittest.mock import patch
from uuid import uuid4

import local_run
from local_run import need
from verify_learning_replay import (Probe, Relay, TOPICS, check_profile, check_target, check_training,
                                    positive, read_sync_body)

HASH = r"[a-f0-9]{16}"
XID = r"(?:[0-9]{1,3}\.){3}[0-9]{1,3}:[0-9]{1,5}:[0-9]{1,20}"
CASES = ("G1", "G2", "G3", "G4")


def require_events(case, rows, xid):
    need(case in CASES and re.fullmatch(HASH, xid) and all(r.get("xidHash") == xid for r in rows),
         "Unexpected TC correlation")
    commit = case in ("G1", "G2")
    phase = "COMMIT_BRANCH" if commit else "ROLLBACK_BRANCH"
    terminal = "COMMITTED" if commit else "ROLLED_BACK"
    roles = ["learning"] if case == "G3" else ["learning", "profile"]
    n = len(roles)
    need(Counter(r.get("event") for r in rows) == Counter({"BEGIN":1, "REGISTER":n, phase:n, terminal:1}),
         "Incomplete or contradictory TC lifecycle")
    registered = [r for r in rows if r["event"] == "REGISTER"]
    need([r.get("role") for r in registered] == roles, "TC branch resources differ")
    branches = [r.get("branchHash", "") for r in registered]
    need(len(set(branches)) == n and all(re.fullmatch(HASH, b) for b in branches)
         and {r.get("branchHash") for r in rows if r["event"] == phase} == set(branches),
         "TC branch confirmation mismatch")
    return {"terminal": terminal, "branches": dict(zip(roles, branches)), "phase": phase, "xidHash": xid}


def tc_result(log, case, xid):
    deadline = time.monotonic() + 12
    while True:
        rows = []
        if log.is_file():
            for line in log.read_bytes().splitlines(keepends=True):
                if not line.endswith(b"\n"):
                    break
                event = json.loads(line)
                if event.get("xidHash") == xid:
                    rows.append(event)
        if any(r["event"] in ("ROLLED_BACK", "COMMITTED") for r in rows):
            return require_events(case, rows, xid)
        need(time.monotonic() < deadline, "No correlated TC terminal event")
        time.sleep(.15)


def validate_report(data, sid, version, topics):
    need(data.get("sessionId") == sid and data.get("profileRevision") == version and len(topics) == 5
         and {t["topic"] for t in topics} == TOPICS and len(data.get("topics", [])) == 5
         and {t["topic"]: t for t in data["topics"]} == {t["topic"]: t for t in topics},
         "Historical report differs from original assessment")


def require_sql(state, version, saved):
    expected = [1, 1, 1, 0] if saved else [0, 0, 0, 0]
    need(state["learning"] == state["profile"] == expected and state["facts"] == version,
         "Unexpected report, snapshot, undo or answer count")


def sql_state(p, uid, sid, rev, xid):
    # The two branch rows are read independently, never via the caller's transaction.
    positive(uid), positive(sid), positive(rev)
    need(re.fullmatch(HASH, xid), "Invalid XID digest")
    start = f"SELECT COUNT(*),COALESCE(SUM(user_id={uid} AND profile_revision={rev}),0),"
    undo = f"(SELECT COUNT(*) FROM undo_log WHERE LEFT(SHA2(xid,256),16)='{xid}')"
    learning = p.read("learning", start + f"COALESCE(SUM(confirmed),0),{undo},"
                      f"(SELECT COUNT(*) FROM answer_record WHERE user_id={uid}),"
                      f"(SELECT assessment_revision FROM diagnosis_session WHERE id={sid} AND user_id={uid})"
                      f" FROM assessment_report WHERE session_id={sid}")
    profile = p.read("profile", start + f"COALESCE(SUM(JSON_LENGTH(topics_json)=5),0),{undo}"
                     f" FROM assessment_snapshot WHERE session_id={sid}")
    need(learning[-1] == rev, "Assessment revision does not match")
    return dict(learning=list(learning[:4]), profile=list(profile), facts=learning[-2])


def answer_digest(p, uid):
    # Independent equality check on original IDs, owner, answers and grading, in addition to totals.
    return p.read("learning", "SELECT COUNT(*),BIT_XOR(CRC32(CONCAT_WS('/',id,user_id,session_id,"
                  "source,case_id,selected_clarify,correct))) FROM answer_record WHERE user_id=" + str(positive(uid)))


@contextmanager
def profile_relay(c):
    """Fixed loopback upstream. The fault can only be armed in this process for one exact POST."""
    local_run.db_settings(c)
    port = local_run.configured_ports(c)["profile"]
    key = c["INTERNAL_API_KEY"]
    need(key, "Missing INTERNAL_API_KEY")

    class Handler(BaseHTTPRequestHandler):
        timeout = 8

        def log_message(self, *args):
            pass

        def respond(self, code, data=b"{}"):
            self.send_response(code)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def handle_call(self):
            post = self.command == "POST"
            base = r"/internal/profiles/[1-9][0-9]{0,18}"
            snapshot = re.fullmatch(base + r"/assessments/[1-9][0-9]{0,18}/snapshot\?revision=[1-9][0-9]{0,18}", self.path)
            xid = self.headers.get("TX_XID", "")
            if (self.headers.get("Host") != f"127.0.0.1:{relay.port}"
                    or not hmac.compare_digest(self.headers.get("X-Internal-Key", ""), key)
                    or not (snapshot or re.fullmatch(base + ("/sync" if post else ""), self.path))
                    or (post and snapshot and not re.fullmatch(XID, xid))
                    or (xid and not (post and snapshot))):
                return self.respond(403)
            client = http.client.HTTPConnection("127.0.0.1", port, timeout=6)
            try:
                headers = {"X-Internal-Key":key, "Content-Type":"application/json"}
                body = read_sync_body(self) if post and not snapshot else None
                hook = relay.hook if post and snapshot and self.path == relay.path else None
                if post and snapshot:
                    headers["TX_XID"] = xid
                if hook and hook(xid, before=True):
                    return self.respond(502)
                client.request(self.command, self.path, body, headers)
                res = client.getresponse()
                data = res.read()
                if hook and res.status == 200 and hook(xid, before=False):
                    return self.respond(502)
                return self.respond(res.status, data)
            except (OSError, RuntimeError, ValueError, http.client.HTTPException, TypeError):
                self.respond(502)
            finally:
                client.close()

        do_GET = do_POST = handle_call

    with Relay(("127.0.0.1", 0), Handler) as relay:
        relay.port = relay.server_port
        relay.url = f"http://127.0.0.1:{relay.port}"
        relay.path = relay.hook = None
        thread = threading.Thread(target=relay.serve_forever, daemon=True)
        thread.start()
        try:
            yield relay
        finally:
            relay.shutdown()
            thread.join(5)


# One short-lived browser per history visit. No screenshots, persistent context, login files or JWT in argv.
_BROWSER = r"""
const { chromium } = require(process.env.PLAYWRIGHT_MODULE || 'playwright')
const assert = require('node:assert/strict')
const { origin, token, sid, saved } = JSON.parse(require('node:fs').readFileSync(0, 'utf8'))
let step = 'launch'
;(async () => {
  const b = await chromium.launch({headless:true, ...(process.platform==='win32'?{channel:'msedge'}:{})})
  try {
    const page = await b.newPage({reducedMotion:'reduce', serviceWorkers:'block'})
    page.setDefaultTimeout(12000)
    const calls = []
    await page.route('**/*', route => {
      const req = route.request()
      const u = new URL(req.url())
      if (u.origin !== origin) return route.abort()
      if (u.pathname.endsWith('/report')) calls.push(req.method())
      return req.method() === 'GET' ? route.continue() : route.abort()
    })
    await page.addInitScript(({origin, token}) => {
      if (location.origin === origin) sessionStorage.setItem('rentwise_access_token',token)
    }, {origin, token})
    step='history'
    await page.goto(origin+'/dashboard')
    const click = name => page.getByRole('button',{name,exact:true}).click()
    await click('查看学习记录与错题')
    step='details'
    await page.locator('#answer-journal li').filter({hasText:/·\s*测评/}).first().getByRole('button').click()
    step='report'
    const pending = page.waitForResponse(r => new URL(r.url()).pathname === '/api/me/assessments/'+sid+'/report')
    await click('查看测评报告')
    const res = await pending
    assert.equal(res.status(),saved?200:404)
    const panel = page.getByRole('region',{name:'阶段测评报告'})
    step='presentation'
    await panel.getByText(saved?/报告已归档/:/暂未查到已归档的报告/).waitFor()
    assert.deepEqual(calls,['GET'])
    assert.equal(await panel.locator('dd').count(),saved?5:0)
    if (saved) {
      const data = (await res.json()).data
      assert.equal(data.sessionId, sid)
      assert.equal(await panel.locator('small').innerText(),'测评 #'+sid+' · 画像版本 '+data.profileRevision)
      assert.deepEqual(await panel.locator('dt').allInnerTexts(),data.topics.map(t=>t.topicName))
      assert.deepEqual(await panel.locator('dd').allInnerTexts(),data.topics.map(t=>t.masteryScore+'%'))
    }
  } finally {await b.close()}
})().then(()=>process.stdout.write('ok'),()=>{process.stdout.write(step);process.exitCode=1})
"""


def page_check(case, origin, token, sid, saved):
    need(case in CASES and re.fullmatch(r"http://127\.0\.0\.1:\d{1,5}", origin), "Unexpected browser target")
    env = dict(local_run.LOCAL)
    # Playwright resolves system-wide Edge via the Windows installation roots.
    for name in ("PROGRAMFILES", "PROGRAMFILES(X86)", "PROGRAMW6432", "SYSTEMDRIVE"):
        if os.getenv(name):
            env[name] = os.environ[name]
    if os.getenv("PLAYWRIGHT_MODULE"):
        env["PLAYWRIGHT_MODULE"] = os.environ["PLAYWRIGHT_MODULE"]
    result = subprocess.run(["node", "-e", _BROWSER], cwd=local_run.ROOT / "frontend", env=env,
                            input=json.dumps(dict(origin=origin, token=token, sid=positive(sid), saved=saved)).encode(),
                            timeout=80, capture_output=True)
    step = result.stdout if result.stdout in (b"launch", b"history", b"details", b"report", b"presentation") else b"node"
    need(result.returncode == 0 and result.stdout == b"ok", f"{case} browser check failed at " + step.decode())
    return "history GET 200, version and five topics displayed" if saved else "history GET 404, no report displayed"


def report(p, token, sid, expected, *, post=False, discard=False):
    need(check_target(p.c)["run"] == p.state["run"], "Supervisor changed during acceptance")
    conn = http.client.HTTPConnection("127.0.0.1", p.state["ports"]["gateway"], timeout=40)
    try:
        method = "POST" if post else "GET"
        conn.request(method, f"/api/me/assessments/{positive(sid)}/report",
                     headers={"Authorization":"Bearer " + token} if token else {})
        res = conn.getresponse()
        need(res.status == expected, f"Report {method} expected {expected}, got {res.status}")
        if expected == 200 and not discard:
            body = json.loads(res.read())
            need(body.get("success") is True and body.get("data"), "Missing report payload")
            return body["data"]
    finally:
        conn.close()  # G2 deliberately loses the response body before parsing it.


def assess(p, uid, token, rev):
    session = p.request("/assessment/start", token, {})
    sid = positive(session["sessionId"])
    answers = [{"caseId":positive(item["caseId"]), "selectedClarify":rev == 21} for item in session["cases"]]
    need(len(answers) == 5, "Expected five assessment questions")
    result = p.request(f"/assessment/{sid}/finish", token, {"answers":answers})
    need(result["syncStatus"] == "SYNCED", "Assessment pending")
    check_profile(result["profile"], uid, rev)
    need(p.request("/profile/me", token) == result["profile"], "Profile mismatch")
    return sid, result["profile"]["topics"], positive(result["nextTraining"]["trainingCase"]["caseId"])


def exercise(p, relay, case, owner, other, ui, record):
    uid, token = owner
    saved = case in ("G1", "G2")
    rev = 16 if saved else 21
    sid, topics, next_id = assess(p, uid, token, rev)
    record.update(owner="A" if case in ("G1", "G3") else "B", revision=rev)
    report(p, None, sid, 401)
    report(p, other, sid, 404, post=True)
    report(p, token, sid, 404)
    digest = answer_digest(p, uid)
    # This read is taken before the XID exists. The per-XID undo comparison starts in the relay.
    record["before"] = sql_state(p, uid, sid, rev, "0"*16)
    require_sql(record["before"], rev, saved=False)
    need(digest[0] == rev, "Unexpected initial answer count")

    def branch(xid, before):
        short = hashlib.sha256(xid.encode("ascii")).hexdigest()[:16]
        if before:
            need("xidHash" not in record, "Duplicate snapshot POST")
            record["xidHash"] = short
        if before == (case == "G3"):
            record["during"] = sql_state(p, uid, sid, rev, short)
            record["injected"] = {"G3":"before Profile write", "G4":"after Profile 200, before global commit"}.get(case)
            return not saved
        return False

    relay.hook = branch
    relay.path = f"/internal/profiles/{uid}/assessments/{sid}/snapshot?revision={rev}"
    try:
        status = 200 if saved else 502
        data = report(p, token, sid, status, post=True, discard=case=="G2")
        record["http"] = status
    finally:
        relay.hook = relay.path = None

    need("during" in record and record["during"] == {
        "learning":[1,1,0,1], "profile":[0,0,0,0] if case=="G3" else [1,1,1,1], "facts":rev},
        "Missing independent in-flight row and matching undo evidence")
    xid = record["xidHash"]
    record["tc"] = tc_result(Path(p.state["logs"]) / "seata/events.jsonl", case, xid)
    deadline = time.monotonic() + 12
    while True:
        state = sql_state(p, uid, sid, rev, xid)
        if not (state["learning"][3] or state["profile"][3]) or time.monotonic() >= deadline:
            break
        time.sleep(.25)
    record["after"] = state
    require_sql(state, rev, saved)
    if case == "G1":
        validate_report(data, sid, rev, topics)
    recovered = report(p, token, sid, 200 if saved else 404)
    if saved:
        validate_report(recovered, sid, rev, topics)
        validate_report(report(p, token, sid, 200, post=True), sid, rev, topics)
        record.update(replay=200, droppedBody=case=="G2")
    report(p, other, sid, 404)
    report(p, other, sid, 404, post=True)
    record.update(crossAccountGetPost=404, anonymousGet=401)
    origin = "http://127.0.0.1:" + str(p.state["ports"]["frontend"])
    record["page"] = ui(case, origin, token, sid, saved)
    need(record["page"] and sql_state(p, uid, sid, rev, xid) == state and answer_digest(p, uid) == digest,
         "Report operation changed the answer history or left duplicate records")
    record["answersUnchanged"] = True
    return sid, topics, next_id


def verify(c, relay=None, ui=page_check):
    p = Probe(c)
    need(relay is not None and p.state["mode"] == "business" and p.state.get("seataPort"),
         "Requires the controlled business-mode supervisor with real Seata")
    evidence = Path(p.state["logs"]) / "archive-evidence.json"
    results = {}
    record = dict(run=p.state["run"], result="INCOMPLETE", cases=results,
                  sqlColumns=["rows","ownerAndRevision","confirmedOrFiveTopics","undoForXid"])
    try:
        a, b = p.account(), p.account()
        need(a[0] != b[0], "Expected distinct owners")
        for owner, other in ((a,b), (b,a)):
            cid = p.diagnose(*owner, other[1])
            p.train(*owner, cid, owner == a)
        sessions = {}
        for case, owner, other in zip(CASES, (a,b,a,b), (b,a,b,a)):
            record["phase"] = case
            results[case] = {}
            sessions[case] = exercise(p, relay, case, owner, other[1], ui, results[case])
            print(case, results[case]["tc"]["terminal"], "both schemas and browser verified", flush=True)
        need(len({v["xidHash"] for v in results.values()}) == 4, "Expected distinct global transactions")

        # A advances from revision 21 to 22. The failed G3 must not silently archive the newer profile.
        record["phase"] = "stale and historical snapshots"
        sid, _, cid = sessions["G3"]
        response = p.request("/training/answers", a[1],
                             {"caseId":cid, "selectedClarify":True, "requestId":str(uuid4())})
        check_training(response, cid)
        check_profile(p.request("/profile/me", a[1]), a[0], 22)
        digest = answer_digest(p, a[0])
        report(p, a[1], sid, 409, post=True)
        report(p, a[1], sid, 404)
        require_sql(sql_state(p, a[0], sid, 21, results["G3"]["xidHash"]), 22, False)
        need(answer_digest(p, a[0]) == digest, "Stale request modified answers")
        for case, owner in (("G1",a), ("G2",b)):
            sid, topics, _ = sessions[case]
            validate_report(report(p, owner[1], sid, 200), sid, 16, topics)
        record.update(result="PASS", phase="complete", staleRevision=21, currentRevision=22, stalePost=409,
                      archivedRevisionRechecked=16)
        return record
    finally:
        evidence.write_text(json.dumps(record, indent=2) + "\n", encoding="utf8")


def run(c, page_check=None):
    c = {**c, "RW_SEATA_ENABLED":"true"}
    home = local_run.runtime_home(c)
    local_run.db_settings(c)
    need(c.get("RW_SEATA_HOME"), "Missing RW_SEATA_HOME")
    with local_run.ownership(home) as acquired:
        need(acquired, "Choose an unused RW_RUN_DIR; supervisor already active")
    run_id = uuid4().hex
    work = home / run_id
    original = local_run.role_config
    with profile_relay(c) as relay:
        def private_config(config, role, ports, demo):
            env, args = original(config, role, ports, demo)
            if role == "learning":
                need(not demo and env["PROFILE_CLIENT_MODE"]=="fixed", "Expected fixed business mode")
                env["PROFILE_SERVICE_URL"] = relay.url
            return env, args

        def serve():
            try:
                local_run.supervise(c, "business", run_id, home)
            except Exception:
                # Surface failure to the parent without printing process arguments or credentials.
                return

        with patch.object(local_run, "role_config", private_config):
            thread = threading.Thread(target=serve)
            thread.start()
            try:
                deadline = time.monotonic()+440
                while True:
                    state = local_run.state(home)
                    if state.get("run") == run_id:
                        if state.get("status") == "ready":
                            break
                        need(state.get("status") != "failed", "Startup failed during " + state["phase"])
                    need(thread.is_alive() and time.monotonic() < deadline, "No ready T08 supervisor")
                    time.sleep(.4)
                need(check_target(c)["run"] == run_id, "Wrong running instance")
                print("Isolated T08 ready; run", run_id, flush=True)
                evidence = verify(c, relay, **({"ui":page_check} if page_check else {}))
            finally:
                if work.is_dir() and thread.is_alive():
                    (work / "stop.request").touch()
                thread.join(90)
                need(not thread.is_alive(), "T08 supervisor cleanup not confirmed")
    state = local_run.state(home)
    need(state.get("run")==run_id and state.get("status")=="stopped", "T08 supervisor did not stop normally")
    evidence["supervisor"] = "stopped"
    (work / "archive-evidence.json").write_text(json.dumps(evidence, indent=2) + "\n", encoding="utf8")
    return evidence


if __name__ == "__main__":
    try:
        print(json.dumps(run(local_run.settings()), indent=2))
    except RuntimeError as exc:
        sys.exit(str(exc))
    except Exception as exc:
        sys.exit("Report verification failed: " + type(exc).__name__)
