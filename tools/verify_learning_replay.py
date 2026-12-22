"""Target a ready, isolated tools/local_run.py instance. No start, stop, SQL writes or credential files.

Set the launcher's RW_DB_SUFFIX, RW_RUN_DIR, port overrides and Learning/Profile inspection
credentials in the same environment, then run python -B tools/verify_learning_replay.py.
Two random synthetic accounts are created via Gateway and retained. The optional fault case
requires a test harness explicitly placing profile_relay(c).url between Learning and Profile
in business mode and calling verify(c, relay) in the relay's own process.
"""
from contextlib import contextmanager, nullcontext
import hmac
import http.client
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import re
import secrets
import shutil
import subprocess
import sys
import threading
import time
from uuid import uuid4

import local_run
from local_run import need

TOPICS = frozenset(("DEPOSIT_RETURN", "EARLY_TERMINATION", "REPAIR_RESPONSIBILITY",
                    "COST_BEARING", "BREACH_LIABILITY"))
HISTORY = "/learning/history"


def positive(value):
    need(type(value) is int and value > 0, "Expected a positive integer identifier")
    return value


def check_target(c):
    port, _ = local_run.db_settings(c)  # only rentwise_*_test_<suffix>
    home = local_run.runtime_home(c)
    need((home / "supervisor.lock").is_file(), "No active local supervisor")
    with local_run.ownership(home) as acquired:
        need(not acquired, "No active local supervisor")
        state = local_run.state(home)
    need(state.get("status") == "ready" and state.get("run")
         and state.get("ports") == local_run.configured_ports(c)
         and state.get("dbSuffix") == c["RW_DB_SUFFIX"] and state.get("dbPort") == port,
         "Ready instance does not match requested ports and isolated schemas")
    return state


def same_answer(first, replay):
    positive(first["answerId"])
    need(first == replay, "Replay changed the persisted answer")


def check_training(data, case_id, pending=False):
    answer, feedback = data["answer"], data["feedback"]
    positive(answer["answerId"])
    need(answer["caseId"] == case_id and type(answer["correct"]) is bool
         and feedback["correct"] is answer["correct"] and feedback["explanation"], "Missing training feedback")
    need(data["syncStatus"] == ("PENDING" if pending else "SYNCED"), "Unexpected training sync status")
    if pending:
        need(data["updatedMastery"] is None and data["nextTraining"] is None, "Pending response invented results")
    else:
        need(data["updatedMastery"] and data["nextTraining"], "Incomplete training sync")


def check_profile(profile, user, version):
    topics = profile["topics"]
    need(profile["snapshotVersion"] == version and profile["userId"] == user and len(topics) == 5
         and {t["topic"] for t in topics} == TOPICS
         and all(type(t["masteryScore"]) is int and 0 <= t["masteryScore"] <= 100 for t in topics),
         "Profile is stale, incomplete or owned by another account")


def check_facts(values, version, pending=False):
    training = int(version >= 11)
    assessment = int(version == 16)
    jobs = 1 + training + assessment
    expected = (10, training, 5 * assessment, version, version, jobs, jobs - int(pending),
                int(pending), 1 + assessment, training, version - int(pending))
    need(values == expected, "Facts, revision, Outbox, sessions, submissions or plan differ")


class Probe:
    def __init__(self, c):
        self.c = c
        self.state = check_target(c)
        self.db_port, self.schemas = local_run.db_settings(c)
        self.mysql = c.get("RW_MYSQL_CLIENT") or shutil.which("mysql")
        if not self.mysql and os.name == "nt":
            self.mysql = str(Path(os.environ["ProgramFiles"]) / "MySQL/MySQL Server 8.0/bin/mysql.exe")
        need(self.mysql and Path(self.mysql).is_file(), "Set RW_MYSQL_CLIENT")
        for role, table in (("learning", "training_case"), ("profile", "user_mastery")):
            schema = self.schemas[role]
            need(self.read(role, f"SELECT DATABASE()='{schema}',COUNT(*)>=0 FROM {table}") == (1, 1),
                 "Schema or inspection privileges mismatch")
        need(self.read("learning", "SELECT SUM(active),SUM(active AND diagnosis_eligible),"
                       "SUM(active AND NOT diagnosis_eligible AND id BETWEEN 1001 AND 1030) FROM training_case")
             == (40, 10, 30), "Expected D1 learning seed")

    def read(self, role, query):
        key = local_run.DB_KEYS[role][0]
        need(query.startswith("SELECT ") and ";" not in query, "Only a single SELECT allowed")
        result = subprocess.run([self.mysql, "--no-defaults", "--protocol=TCP", "--host=127.0.0.1",
                                 "--port=" + str(self.db_port), "--user=" + self.c[key + "_USERNAME"],
                                 "--database=" + self.schemas[role], "--connect-timeout=4", "-BN"],
                                env={**local_run.LOCAL, "MYSQL_PWD": self.c[key + "_PASSWORD"]},
                                input=query.encode("ascii"), timeout=12, capture_output=True)
        need(not result.returncode and re.fullmatch(rb"\d+(?:\t\d+)*", result.stdout.strip()),
             f"Unexpected {role} SQL result")
        return tuple(map(int, result.stdout.split()))

    def request(self, path, token=None, body=None, status=200, discard=False):
        if body is not None:
            need(check_target(self.c)["run"] == self.state["run"], "Supervisor changed during acceptance")
        conn = http.client.HTTPConnection("127.0.0.1", self.state["ports"]["gateway"], timeout=18)
        headers = {"Content-Type": "application/json"}
        if token:
            headers["Authorization"] = "Bearer " + token
        try:
            conn.request("GET" if body is None else "POST", "/api" + path,
                         None if body is None else json.dumps(body).encode(), headers)
            res = conn.getresponse()
            need(res.status == status, f"{path.split('/')[1]} expected {status}, received {res.status}")
            if not discard and status == 200:
                data = json.loads(res.read())
                need(data.get("success") is True and data.get("data") is not None, "Unsuccessful API envelope")
                return data["data"]
        finally:
            conn.close()  # discard=True intentionally drops the successful response body before parsing

    def account(self):
        auth = {"username": "replay_" + secrets.token_hex(9), "password": secrets.token_urlsafe(22)}
        uid = positive(self.request("/auth/register", body=auth)["id"])
        token = self.request("/auth/login", body=auth)["accessToken"]
        need(token and self.request("/users/me", token)["id"] == uid, "Login owner mismatch")
        need(self.read("learning", f"SELECT COUNT(*) FROM users WHERE id={uid} AND username='{auth['username']}'")
             == (1,), "Gateway and isolated database mismatch")
        self.request("/profile/me", token, status=404)
        need(self.request(HISTORY, token)["total"] == 0, "New account history not empty")
        return uid, token

    def facts(self, uid):
        return self.read("learning",
            "SELECT SUM(source='DIAGNOSIS'),SUM(source='TRAINING'),SUM(source='ASSESSMENT'),COUNT(*),"
            f"(SELECT revision FROM learning_fact_revision WHERE user_id={uid}),"
            f"(SELECT COUNT(*) FROM profile_sync_outbox WHERE user_id={uid}),"
            f"(SELECT COUNT(*) FROM profile_sync_outbox WHERE user_id={uid} AND status='DONE'),"
            f"(SELECT COUNT(*) FROM profile_sync_outbox WHERE user_id={uid} AND status IN ('PENDING','PROCESSING')),"
            f"(SELECT COUNT(*) FROM diagnosis_session WHERE user_id={uid} AND status='FINISHED'),"
            f"(SELECT COUNT(*) FROM training_answer_submission WHERE user_id={uid}),"
            f"(SELECT profile_revision FROM training_plan WHERE user_id={uid}) FROM answer_record WHERE user_id={uid}")

    def synced(self, uid, token, version):
        # Read persisted state first. A replay or /training/next could itself repair derived state.
        deadline = time.monotonic() + 75
        while True:
            values = self.facts(uid)
            if values[7] == 0:
                break
            need(time.monotonic() < deadline, "Outbox did not finish before deadline")
            time.sleep(1)
        check_facts(values, version)
        profile = self.request("/profile/me", token)
        check_profile(profile, uid, version)
        match = " OR ".join(f"(topic='{t['topic']}' AND mastery_score={t['masteryScore']})"
                            for t in profile["topics"])
        need(self.read("profile", "SELECT COUNT(*),SUM(" + match + "),"
                       f"(SELECT last_answer_id FROM profile_sync_checkpoint WHERE user_id={uid})"
                       f" FROM user_mastery WHERE user_id={uid}") == (5, 5, version),
             "Profile SQL or checkpoint differs from API")
        return profile

    def diagnose(self, uid, token, other):
        session = self.request("/diagnosis/start", token, {})
        sid = positive(session["sessionId"])
        prefix = f"/diagnosis/{sid}"
        cases = [c["caseId"] for c in session["cases"]]
        need(cases == list(range(1, 11)), "Unexpected diagnosis set")
        for cid in cases:
            payload = {"caseId": cid, "selectedClarify": cid % 2 == 1}
            if cid not in (1, 10):
                self.request(prefix + "/answers", token, payload)
                continue
            self.request(prefix + "/answers", token, payload, discard=True)
            # The first ID is obtained independently before the retry, not from a discarded response.
            (original,) = self.read("learning", f"SELECT id FROM answer_record WHERE user_id={uid}"
                                    f" AND session_id={sid} AND case_id={cid} AND source='DIAGNOSIS'"
                                    f" AND selected_clarify={int(payload['selectedClarify'])}")
            replay = self.request(prefix + "/answers", token, payload)
            need(replay["answerId"] == original and replay["caseId"] == cid and replay["correct"] is True,
                 "Diagnosis retry did not return original answer")
            self.request(prefix + "/answers", token, {**payload, "selectedClarify": not payload["selectedClarify"]}, 409)
            self.request(prefix + "/answers", other, payload, 404)
            need(self.read("learning", f"SELECT COUNT(*),SUM(correct),"
                           f"(SELECT revision FROM learning_fact_revision WHERE user_id={uid}),"
                           f"(SELECT COUNT(*) FROM profile_sync_outbox WHERE user_id={uid})"
                           f" FROM answer_record WHERE user_id={uid}") == (cid, cid, cid, 0),
                 "Diagnosis retry changed counts before finish")
        result = self.request(prefix + "/finish", token, {})
        need(result["syncStatus"] == "SYNCED", "Diagnosis pending")
        need(self.request(prefix + "/finish", token, {})["syncStatus"] == "SYNCED", "Finish replay pending")
        self.request(prefix + "/answers", token, payload, 400)
        need(self.synced(uid, token, 10) == result["profile"], "Diagnosis profile mismatch")
        cid = positive(result["nextTraining"]["trainingCase"]["caseId"])
        need(1001 <= cid <= 1030, "Expected D1 training recommendation after 10 correct answers")
        return cid

    def train(self, uid, token, cid, selected, relay=None):
        path = "/training/answers"
        payload = {"caseId": cid, "selectedClarify": selected, "requestId": str(uuid4())}
        with relay.outage(uid) if relay else nullcontext():
            data = self.request(path, token, payload)
            check_training(data, cid, pending=bool(relay))
            if relay:
                need(relay.blocked > 0, "The fault did not reach the relay")
                check_facts(self.facts(uid), 11, pending=True)
                need(self.read("profile", f"SELECT last_answer_id FROM profile_sync_checkpoint WHERE user_id={uid}")
                     == (10,), "Checkpoint moved despite Profile outage")
        self.synced(uid, token, 11)
        replay = self.request(path, token, payload)
        check_training(replay, cid)
        same_answer(data["answer"], replay["answer"])
        self.request(path, token, {**payload, "selectedClarify": not selected}, 409)
        check_facts(self.facts(uid), 11)
        aid = positive(data["answer"]["answerId"])
        detail = self.request(f"{HISTORY}/{aid}", token)
        need(detail["selectedClarify"] is selected and detail["record"]["caseId"] == cid
             and detail["record"]["source"] == "TRAINING" and detail["currentCase"]["explanation"],
             "Training history lost the submitted choice or explanation")
        return aid

    def assess(self, uid, token, other):
        session = self.request("/assessment/start", token, {})
        path = f"/assessment/{positive(session['sessionId'])}/finish"
        answers = [{"caseId": positive(c["caseId"]), "selectedClarify": False} for c in session["cases"]]
        need(len(answers) == 5, "Expected five assessment questions")
        self.request(path, other, {"answers": answers}, 404)
        self.request(path, token, {"answers": answers[:-1]}, 400)
        self.request(path, token, {"answers": answers[:4] + answers[:1]}, 400)
        result = self.request(path, token, {"answers": answers})
        need(result["syncStatus"] == "SYNCED", "Assessment pending")
        changed = [{**answers[0], "selectedClarify": True}, *answers[1:]]
        self.request(path, token, {"answers": changed}, 409)
        need(self.synced(uid, token, 16) == result["profile"], "Assessment profile mismatch")
        history = self.request(HISTORY + "?size=50", token)
        stats = self.request(HISTORY + "/stats", token)
        wrong = self.request(HISTORY + "?correct=false&size=50", token)
        ids = {r["id"] for r in history["items"] if not r["correct"]}
        need(history["total"] == len(history["items"]) == 16 and stats["total"] == 16
             and 0 < len(ids) == wrong["total"] == stats["incorrect"] == 16 - stats["correct"]
             and ids == {r["id"] for r in wrong["items"]}, "History and wrong-answer statistics disagree")
        need(self.read("learning", f"SELECT COUNT(*),SUM(correct) FROM answer_record WHERE user_id={uid}")
             == (16, stats["correct"]), "History SQL differs")
        return stats["incorrect"]


def verify(c, relay=None):
    probe = Probe(c)
    need(not relay or probe.state["mode"] == "business", "Fault mode requires isolated business startup")
    probe.request(HISTORY, status=401)
    a, b = probe.account(), probe.account()
    need(a[0] != b[0], "Synthetic accounts have the same owner")
    cid = probe.diagnose(*a, b[1])
    need(probe.diagnose(*b, a[1]) == cid, "Two equivalent diagnoses recommended different cases")
    answer_a = probe.train(*a, cid, True)
    answer_b = probe.train(*b, cid, False, relay)
    need(answer_a != answer_b, "Different users share an answer")
    probe.request(f"{HISTORY}/{answer_a}", b[1], status=404)
    probe.request(f"{HISTORY}/{answer_b}", a[1], status=404)
    wrong = probe.assess(*a, b[1])
    check_facts(probe.facts(b[0]), 11)
    return {"result": "PASS", "run": probe.state["run"], "mode": probe.state["mode"],
            "diagnosis": {"discardThenRetry": [1, 10], "originalIdFromSQL": True,
                          "changed": 409, "other": 404, "finished": 400, "finishReplay": "SYNCED"},
            "training": {"sameCase": cid, "separateAnswers": True, "sameRequestSameAnswer": True, "changed": 409},
            "history": {"other": 404, "anonymous": 401, "wrongA": wrong},
            "A": {"sources": [10, 1, 5], "revisionPlanCheckpoint": 16, "jobsDone": 3, "topics": 5},
            "B": {"sources": [10, 1, 0], "revisionPlanCheckpoint": 11, "jobsDone": 2, "topics": 5},
            "relay": {"blockedSyncs": relay.blocked, "training": "PENDING", "checkpointBefore": 10,
                      "workerConvergedBeforeReplay": True} if relay else "not exercised"}


def read_sync_body(handler):
    """Bound both buffered and chunked JSON sent by Spring's SimpleClientHttpRequestFactory."""
    limit = 256 * 1024
    if handler.headers.get("Transfer-Encoding") is None:
        length = int(handler.headers["Content-Length"])
        need(0 < length <= limit, "Invalid body size")
        body = handler.rfile.read(length)
        need(len(body) == length, "Incomplete body")
        return body
    need(handler.headers["Transfer-Encoding"].lower() == "chunked" and "Content-Length" not in handler.headers,
         "Invalid framing")
    body = bytearray()
    while True:
        raw = handler.rfile.readline(32)
        need(re.fullmatch(rb"[a-fA-F0-9]{1,8}\r\n", raw), "Invalid chunk")
        size = int(raw, 16)
        need(len(body) + size <= limit, "Oversized body")
        body.extend(handler.rfile.read(size))
        need(handler.rfile.read(2) == b"\r\n", "Invalid chunk end")
        if not size:
            return bytes(body)


class Relay(ThreadingHTTPServer):
    blocked = 0
    blocked_path = None

    def handle_error(self, request, client_address):
        # No request details or tracebacks: clients see a failed request.
        request.close()

    @contextmanager
    def outage(self, uid):
        need(self.blocked_path is None, "Outage already active")
        self.blocked = 0
        self.blocked_path = f"/internal/profiles/{positive(uid)}/sync"
        try:
            yield
        finally:
            self.blocked_path = None


@contextmanager
def profile_relay(c):
    """Explicit business-test hook. No control over HTTP, external routing or forwarded browser credentials."""
    local_run.db_settings(c)
    port = local_run.configured_ports(c)["profile"]
    internal = c["INTERNAL_API_KEY"]
    need(internal, "Missing INTERNAL_API_KEY")

    class Handler(BaseHTTPRequestHandler):
        timeout = 7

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
            route = r"/internal/profiles/[1-9][0-9]{0,18}" + ("/sync" if post else "")
            if (not re.fullmatch(route, self.path) or self.headers.get("Host") != f"127.0.0.1:{relay.port}"
                    or not hmac.compare_digest(self.headers.get("X-Internal-Key", ""), internal)):
                return self.respond(403)
            client = http.client.HTTPConnection("127.0.0.1", port, timeout=6)
            try:
                body = read_sync_body(self) if post else None
                if self.path == relay.blocked_path:
                    relay.blocked += 1
                    return self.respond(503)
                client.request(self.command, self.path, body,
                               {"Content-Type": "application/json", "X-Internal-Key": internal})
                response = client.getresponse()
                self.respond(response.status, response.read())
            except (OSError, RuntimeError, http.client.HTTPException, ValueError, TypeError):
                self.respond(502)
            finally:
                client.close()

        do_GET = do_POST = handle_call

    with Relay(("127.0.0.1", 0), Handler) as relay:
        relay.port = relay.server_port
        relay.url = f"http://127.0.0.1:{relay.port}"
        thread = threading.Thread(target=relay.serve_forever, daemon=True)
        thread.start()
        try:
            yield relay
        finally:
            relay.shutdown()
            thread.join(5)


if __name__ == "__main__":
    try:
        print(json.dumps(verify(local_run.settings()), indent=2))
    except RuntimeError as exc:
        sys.exit(str(exc))
    except Exception as exc:
        sys.exit("Learning verification failed: " + type(exc).__name__)
