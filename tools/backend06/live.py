"""Run one local Sentinel acceptance on existing, idle test schemas. No DDL."""
from contextlib import ExitStack, contextmanager
import json
import os
from pathlib import Path
import re
import secrets
import shutil
import socket
import subprocess
import tempfile
import time
from urllib.error import HTTPError
from urllib.request import build_opener, HTTPRedirectHandler, ProxyHandler, Request

ROOT = Path(__file__).resolve().parents[2]
PORTS = {"gateway": 8680, "learning": 8682, "profile": 8683, "content": 8684}
LEARNING = os.getenv("B06_LEARNING_SCHEMA", "rentwise_backend03_fault_learning_20261201_1730")
PROFILE = os.getenv("B06_PROFILE_SCHEMA", "rentwise_backend03_fault_profile_20261201_1730")
WINDOW = 5
LOCAL = {k: v for k, v in os.environ.items() if k.upper() in {
    "PATH", "SYSTEMROOT", "WINDIR", "TEMP", "TMP", "USERPROFILE", "HOME", "JAVA_HOME",
    "LOCALAPPDATA", "APPDATA", "LANG", "LD_LIBRARY_PATH", "COMSPEC", "PATHEXT"}}


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def sql(schema, statement):
    client = shutil.which("mysql") or str(Path(os.getenv("ProgramFiles", "")) /
                                          "MySQL/MySQL Server 8.0/bin/mysql.exe")
    prefix = "PROFILE_" if schema == PROFILE else ""
    return subprocess.check_output(
        [client, "--no-defaults", "--protocol=TCP", "--host=127.0.0.1", "--port=3306",
         "--user=" + os.getenv(prefix + "DB_USERNAME", "root"), "-BN", schema, "-e", statement],
        env={**LOCAL, "MYSQL_PWD": os.environ[prefix + "DB_PASSWORD"]}, text=True, timeout=10).strip()


def preflight():
    for schema, role in ((LEARNING, "learning"), (PROFILE, "profile")):
        require(re.fullmatch(r"rentwise_backend(?:03|06)_[a-z0-9_]+", schema) and role in schema,
                "Use existing isolated test schemas only")
        require(sql(schema, "SELECT COUNT(*) FROM information_schema.processlist "
                    f"WHERE db='{schema}' AND id<>CONNECTION_ID()") == "0", f"{role} test schema in use")
    require(sql(LEARNING, "SELECT COUNT(*) FROM profile_sync_outbox WHERE status IN ('PENDING','PROCESSING')") == "0",
            "Existing work in test schema; refusing to start a Worker")
    require(sql(LEARNING, "SELECT COUNT(*) FROM training_case WHERE active AND diagnosis_eligible") == "10",
            "Test schema must have ten diagnosis cases")
    for port in PORTS.values():
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", port))


def build(work):
    # Package in a fresh directory so a running service's target JAR is never overwritten.
    project = work / "build"
    project.mkdir()
    shutil.copy2(ROOT / "pom.xml", project)
    for role in PORTS:
        module = role + "-service"
        shutil.copytree(ROOT / module / "src/main", project / module / "src/main")
        shutil.copy2(ROOT / module / "pom.xml", project / module)
    mvn = shutil.which("mvn")
    require(mvn, "Maven is required")
    subprocess.run([mvn, "-B", "-ntp", "-Dmaven.test.skip=true",
                    "-Dmaven.repo.local=" + str(Path.home() / ".m2/repository"), "package"],
                   cwd=project, env=LOCAL, check=True)
    return {role: project / f"{role}-service/target/{role}-service-0.4.0-SNAPSHOT.jar" for role in PORTS}


@contextmanager
def service(role, jars, work, credentials, settings, *, vm_args=(), discovery=False, startup_evidence=None):
    port = PORTS[role]
    log = work / (role + ".log")
    command = ["java", "-Xmx384m", "-XX:ActiveProcessorCount=2", f"-Dcsp.sentinel.log.dir={work / role}",
               *vm_args, "-jar", str(jars[role]), "--server.address=127.0.0.1", f"--server.port={port}",
               "--spring.jpa.hibernate.ddl-auto=validate", "--spring.sql.init.mode=never",
               f"--spring.cloud.nacos.discovery.enabled={str(discovery).lower()}", *settings]
    with log.open("ab") as out:
        start_offset = out.tell()  # A restarted Profile appends to the same file.
        proc = subprocess.Popen(command, cwd=work, env={**LOCAL, **credentials}, stdout=out,
                                stderr=subprocess.STDOUT, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        started = time.monotonic()
        ready = False
        try:
            deadline = started + 90
            while proc.poll() is None and time.monotonic() < deadline:
                with log.open("rb") as current:
                    current.seek(start_offset)
                    startup = current.read()
                if b"Unable to establish loopback connection" in startup or b"Invalid argument: connect" in startup:
                    raise RuntimeError(f"{role}: Java loopback; see {log}")
                if not re.search(rb"Started \S+ in [\d.]+ seconds", startup):
                    time.sleep(0.25)
                    continue
                try:
                    with socket.create_connection(("127.0.0.1", port), timeout=0.5):
                        ready = True
                        break
                except OSError:
                    time.sleep(0.25)
            else:
                content = log.read_bytes().lower()
                loopback = any(msg in content for msg in (b"unable to establish loopback", b"invalid argument: connect"))
                code = proc.poll()
                reason = "readiness timeout" if code is None else f"JVM exited with code {code} (0x{code & 0xffffffff:08x})"
                if loopback:
                    reason += ", Java loopback"
                print(f"{role} PID {proc.pid}: {reason}", flush=True)
                raise RuntimeError(f"{role}: {reason}; see {log}")
            yield
        finally:
            code = proc.poll()
            if startup_evidence is not None and not ready:
                startup_evidence[role] = {"pid": proc.pid, "elapsedMs": round((time.monotonic() - started) * 1000),
                                          "exitCodeBeforeCleanup": code, "aliveBeforeCleanup": code is None}
            if code is None:
                proc.terminate()
                try:
                    proc.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    proc.kill()
                    proc.wait()


class LocalOnly(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


HTTP = build_opener(ProxyHandler({}), LocalOnly())


def api(path, expected, payload=None, token=None):
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = "Bearer " + token
    body = None if payload is None else json.dumps(payload).encode()
    req = Request("http://127.0.0.1:8680" + path, body, headers)
    try:
        response = HTTP.open(req, timeout=15)
    except HTTPError as error:
        response = error
    with response:
        require(response.status in expected, f"{path}: HTTP {response.status}, expected {expected}")
        return response.status, json.load(response), response.headers


def check_directory():
    path = "/api/content/cities"
    _, cities, _ = api(path, (200,))
    require(len(cities) == 8, "Expected eight cities")
    for _ in range(5):
        status, _, headers = api(path, (200, 429))
        if status == 429:
            require(headers.get("Retry-After") == "1" and headers.get("Cache-Control") == "no-store",
                    "Incomplete 429 response")
            break
    else:
        raise RuntimeError("Directory burst was not limited")
    api(path + "/beijing", (200,))
    time.sleep(1.1)
    api(path, (200,))


def scenario(stop_profile, start_profile, report):
    check_directory()
    credentials = {"username": "b06_" + secrets.token_hex(6), "password": secrets.token_urlsafe(24)}
    _, registered, _ = api("/api/auth/register", (200,), credentials)
    user = int(registered["data"]["id"])
    token = api("/api/auth/login", (200,), credentials)[1]["data"]["accessToken"]
    profile_path = "/api/profile/me"
    # Prepare exactly the five topics required by the existing snapshot contract.
    session = api("/api/diagnosis/start", (200,), {}, token)[1]["data"]
    base = "/api/diagnosis/" + str(int(session["sessionId"]))
    require(len(session["cases"]) == 10, "Incomplete fixture cases")
    for case in session["cases"]:
        api(base + "/answers", (200,), {"caseId": case["caseId"], "selectedClarify": True}, token)
    for _ in range(3):
        api(profile_path, (404,), token=token)

    stop_profile()  # Only the Profile JVM started by this script.
    observed = []
    for _ in range(5):
        status, body, _ = api(profile_path, (502, 503), token=token)
        observed.append(status)
        if status == 503:
            require(body["data"] is None and body["message"] == "Profile Service circuit is open", "Unexpected 503")
            break
    require(observed[:2] == [502, 502] and observed[-1] == 503, "Missing fault-to-open transition")
    pending = api(base + "/finish", (503,), {}, token)[1]
    require(pending["success"] is False and pending["data"]["factsCommitted"] is True
            and pending["data"]["syncStatus"] == "PENDING", "Invalid committed recovery response")
    def counts():
        return sql(LEARNING, f"SELECT (SELECT COUNT(*) FROM answer_record WHERE user_id={user}),"
                             f"(SELECT COUNT(*) FROM profile_sync_outbox WHERE user_id={user}),"
                             f"(SELECT revision FROM learning_fact_revision WHERE user_id={user})")

    before = counts()
    facts, jobs, revision = map(int, before.split())
    require(facts == 10 and jobs == 1 and revision > 0, "Unexpected persisted facts or jobs")
    job = f"SELECT status FROM profile_sync_outbox WHERE user_id={user}"
    require(sql(LEARNING, job) in ("PENDING", "PROCESSING"), "Outbox not retained")
    start_profile()
    deadline = time.monotonic() + 75
    while sql(LEARNING, job) != "DONE":
        require(time.monotonic() < deadline, "Worker did not complete recovered task")
        time.sleep(1)
    # Check automatic recovery before any replay capable of repairing derived state.
    profile = api(profile_path, (200,), token=token)[1]["data"]
    require(profile["snapshotVersion"] == revision and len(profile["topics"]) == 5, "Wrong recovered profile")
    require(sql(LEARNING, f"SELECT profile_revision FROM training_plan WHERE user_id={user}") == str(revision),
            "Plan did not catch up")
    require(sql(PROFILE, f"SELECT last_answer_id FROM profile_sync_checkpoint WHERE user_id={user}") == str(revision),
            "Checkpoint did not catch up")
    replay = api(base + "/finish", (200,), {}, token)[1]["data"]
    require(replay["syncStatus"] == "SYNCED" and counts() == before, "Replay added facts or tasks")
    report.update(directory=[200, 429, 200], missingProfile=[404]*3, outage=observed, finish=503,
                  factsCommitted=True, syncStatus="PENDING", outbox="DONE", answers=facts, jobs=jobs,
                  revision=revision, checkpoint=revision, planRevision=revision, replay="SYNCED")


def main():
    preflight()
    work = Path(tempfile.mkdtemp(prefix="rentwise-backend06-"))
    print("Local logs and evidence:", work, flush=True)
    jars = build(work)
    preflight()
    jwt, internal = secrets.token_urlsafe(40), secrets.token_urlsafe(32)
    db_user = os.getenv("DB_USERNAME", "root")
    content_user = os.getenv("CONTENT_DB_USERNAME", "root")
    content_password = os.getenv("CONTENT_DB_PASSWORD") or (os.environ["DB_PASSWORD"] if content_user == db_user else "")
    require(content_password, "Set CONTENT_DB_PASSWORD")
    def db_url(schema):
        return f"jdbc:mysql://127.0.0.1:3306/{schema}?serverTimezone=Asia/Shanghai&allowPublicKeyRetrieval=true&useSSL=false"

    def profile_service():
        return service("profile", jars, work, {"INTERNAL_API_KEY": internal, "PROFILE_DB_URL": db_url(PROFILE),
                       "PROFILE_DB_USERNAME": os.getenv("PROFILE_DB_USERNAME", "root"),
                       "PROFILE_DB_PASSWORD": os.environ["PROFILE_DB_PASSWORD"]}, [])

    report = {}
    with ExitStack() as stack:
        first_profile = stack.enter_context(ExitStack())
        first_profile.enter_context(profile_service())
        stack.enter_context(service("content", jars, work, {"CONTENT_DB_USERNAME": content_user,
                                    "CONTENT_DB_PASSWORD": content_password}, []))
        stack.enter_context(service("learning", jars, work, {"JWT_SECRET": jwt, "INTERNAL_API_KEY": internal,
                                    "DB_URL": db_url(LEARNING), "DB_USERNAME": db_user, "DB_PASSWORD": os.environ["DB_PASSWORD"]},
                                    ["--rentwise.sentinel.enabled=true", "--rentwise.sentinel.failure-limit=2",
                                     f"--rentwise.sentinel.open-seconds={WINDOW}", "--rentwise.profile.mode=fixed",
                                     "--rentwise.profile.base-url=http://127.0.0.1:8683",
                                     "--rentwise.profile.worker-enabled=true", "--rentwise.profile.retry-delay-ms=1000",
                                     "--rentwise.profile.retry-base-seconds=2", "--rentwise.profile.retry-max-seconds=5",
                                     "--rentwise.profile.max-attempts=20"]))
        stack.enter_context(service("gateway", jars, work, {"JWT_SECRET": jwt}, [
            "--rentwise.sentinel.enabled=true", "--rentwise.sentinel.directory-qps=1",
            "--spring.cloud.discovery.client.simple.instances.training-service[0].uri=http://127.0.0.1:8682",
            "--spring.cloud.discovery.client.simple.instances.content-service[0].uri=http://127.0.0.1:8684"]))
        scenario(first_profile.close, lambda: stack.enter_context(profile_service()), report)
    report["status"] = "passed"
    result = work / "evidence.json"
    result.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(result, flush=True)


if __name__ == "__main__":
    main()
