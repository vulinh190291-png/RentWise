"""Persistent local defense environment, using the Foundation runtime contracts."""
import argparse
from contextlib import ExitStack
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import socket
import subprocess
import sys
import tempfile
import time
from urllib.parse import urlencode

# Read only explicitly named user settings. Values never enter CLI arguments or reports.
if os.name == "nt":
    import winreg
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment") as key:
        for name in ("DB_PASSWORD", "PROFILE_DB_PASSWORD", "CONTENT_DB_PASSWORD",
                     "DB_USERNAME", "PROFILE_DB_USERNAME", "CONTENT_DB_USERNAME",
                     "JWT_SECRET", "INTERNAL_API_KEY"):
            if not os.environ.get(name):
                try:
                    os.environ[name] = winreg.QueryValueEx(key, name)[0]
                except FileNotFoundError:
                    pass

import backend_foundation as foundation

lab, sky, traces, nacos = foundation.lab, foundation.sky, foundation.traces, foundation.nacos
ROOT = lab.ROOT
HOME = ROOT.parents[1] / "05_临时文件" / "RentWise-defense"
STATE = HOME / "state.json"
STOP = HOME / "stop.request"
GROUP = "RENTWISE_DEFENSE_V04"
LOCK_PORT = 18690
FRONT_PORT = 5178
KIT = Path(tempfile.gettempdir()) / "rentwise-backend05-kit"
BUILD = Path(tempfile.gettempdir()) / "rentwise-foundation-9kw5501m"


def save(report):
    temporary = HOME / "state.next"
    temporary.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    temporary.replace(STATE)


def occupied(port):
    try:
        with socket.create_connection(("127.0.0.1", port), timeout=1):
            return True
    except OSError:
        return False


def supervisor_running():
    # Probe ownership by binding, avoiding a backlog of unaccepted TCP connections.
    with socket.socket() as probe:
        if os.name == "nt":
            probe.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        try:
            probe.bind(("127.0.0.1", LOCK_PORT))
            return False
        except OSError:
            return True


def wait_started(pid):
    deadline = time.monotonic() + 10
    while time.monotonic() < deadline:
        if STATE.is_file():
            record = json.loads(STATE.read_text(encoding="utf-8"))
            if record["pid"] == pid and supervisor_running():
                lab.require(record["status"] in ("starting", "ready"), "Startup failed; inspect status")
                return
        time.sleep(.2)
    raise RuntimeError("Supervisor did not acknowledge startup")


def check(report):
    keys = ("DB_PASSWORD", "PROFILE_DB_PASSWORD", "JWT_SECRET", "INTERNAL_API_KEY")
    report["environmentPresent"] = {key: bool(os.getenv(key)) for key in keys}
    lab.require(all(report["environmentPresent"].values()), "Required environment missing")
    lab.require(len(os.environ["JWT_SECRET"].encode()) >= 32, "JWT_SECRET is too short")
    report["jarSha256"] = {}
    jars = foundation.verified_build(BUILD)
    report["jarSha256"] = {key: hashlib.sha256(path.read_bytes()).hexdigest() for key, path in jars.items()}
    report["buildMatchesCurrentSources"] = True
    report["gitHead"] = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    report["schemas"] = {"learning": lab.LEARNING, "profile": lab.PROFILE, "content": "rentwise_content_v04"}
    # Existing isolated Foundation schemas only, with no other writers or outstanding work.
    lab.preflight()
    lab.require(lab.sql(lab.LEARNING, "SELECT GROUP_CONCAT(version ORDER BY version) FROM rentwise_schema_history") == "2,3,4",
                "Learning requires completed V004")
    lab.require(lab.sql(lab.LEARNING, "SELECT COUNT(*) FROM information_schema.columns WHERE "
                "table_schema=DATABASE() AND table_name='training_plan' AND column_name='profile_revision'") == "1",
                "Missing plan revision")
    lab.require(lab.sql(lab.PROFILE, "SELECT COUNT(*) FROM information_schema.columns WHERE "
                "table_schema=DATABASE() AND table_name='profile_sync_checkpoint' AND column_name='last_answer_id'") == "1",
                "Missing Profile checkpoint")
    report["learningSchemaVersion"] = 4
    for port in (11800, 12800, 18080, FRONT_PORT):
        with socket.socket() as connection:
            connection.bind(("127.0.0.1", port))
    report["dependencies"] = {str(port): occupied(port) for port in (3306, 8848, 9848)}
    lab.require(all(report["dependencies"].values()), "MySQL/Nacos prerequisite unavailable; see state.json")
    lab.require((KIT / "apache-skywalking-apm-bin/oap-libs/server-starter-10.1.0.jar").is_file(), "Missing OAP kit")
    lab.require((ROOT / "frontend/node_modules/vite/bin/vite.js").is_file(), "Existing frontend dependencies required")
    for name in foundation.NAMES.values():
        status, _, body = nacos.request("http://127.0.0.1:8848/nacos/v1/ns/instance/list?" +
                                      urlencode({"serviceName": name, "groupName": GROUP}))
        lab.require(status == 200 and not json.loads(body)["hosts"], "Defense Nacos group already has instances")
    return jars


def configure():
    key = {"dataId": "city-directory-cache-seconds", "group": GROUP}
    status, _, body = nacos.request(nacos.CONFIG_API + "?" + urlencode(key))
    if status == 404 and body.strip() == b"config data not exist":
        status, _, body = nacos.request(nacos.CONFIG_API, "POST",
            urlencode({**key, "content": "0"}).encode(), {"Content-Type": "application/x-www-form-urlencoded"})
        lab.require(status == 200 and body.strip() == b"true", "Cannot initialize defense configuration")
    else:
        lab.require(status == 200 and re.fullmatch(rb"\d{1,4}", body.strip())
                    and 0 <= int(body) <= 3600, "Existing defense config invalid; inspect in Nacos")
    # Persistent, non-sensitive defense configuration is retained on stop.


def internal_probe(report):
    snapshot = "/internal/training/users/1/snapshot"
    report["internalHttp"] = {}
    for path in (snapshot, "/api" + snapshot):
        status, _ = traces.call(f"http://127.0.0.1:{lab.PORTS['gateway']}" + path)
        report["internalHttp"][path] = status
        lab.require(status == 404, f"{path}: HTTP {status}, expected 404")


def smoke(report, instance, started):
    report["registered"] = foundation.registered(GROUP)
    traces.wait_for_agents(instance, started)
    _, cities, _ = lab.api("/api/content/cities", (200,))
    lab.require(len(cities) == 8, "Expected eight cities")
    foundation.compare_probe(report)
    lab.api("/api/users/me", (401,))
    internal_probe(report)
    report["frontendHttp"] = {}
    for path in ("/", "/explore", "/living", "/compare", "/login", "/dashboard"):
        status, body = traces.call(f"http://127.0.0.1:{FRONT_PORT}" + path)
        report["frontendHttp"][path] = status
        lab.require(status == 200 and b"/src/main.ts" in body, "Frontend document unavailable")
    status, body = traces.call(f"http://127.0.0.1:{FRONT_PORT}/api/content/cities")
    report["proxyHttp"] = status
    lab.require(status == 200 and len(json.loads(body)) == 8, "Vite to Gateway proxy failed")
    report["traces"] = {}
    foundation.trace_paths(started, instance, [], {"/api/content/compare": (traces.G, traces.C)}, report["traces"])
    report["smoke"] = "passed"
    report["smokeScope"] = "public APIs, JWT boundary, SPA documents, Vite proxy, registrations, Gateway to Content trace"
    report["browserInteraction"] = "not tested; previous acceptance retained"


def serve():
    HOME.mkdir(parents=True, exist_ok=True)
    with socket.socket() as lock:
        if os.name == "nt":
            lock.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        lock.bind(("127.0.0.1", LOCK_PORT))
        lock.listen()
        STOP.unlink(missing_ok=True)
        work = HOME / datetime.now().strftime("%Y%m%d-%H%M%S")
        work.mkdir()
        report = {"status": "starting", "phase": "preflight", "pid": os.getpid(),
                  "group": GROUP, "logs": str(work), "processes": {}}
        save(report)
        try:
            jars = check(report)
            save(report)
            configure()
            started = datetime.now(timezone.utc)
            instance = "defense-" + work.name
            oap = KIT / "apache-skywalking-apm-bin"
            common = {"NACOS_ENABLED": "true", "NACOS_GROUP": GROUP, "NACOS_DISCOVERY_IP": "127.0.0.1"}
            def jdbc(schema):
                return f"jdbc:mysql://127.0.0.1:3306/{schema}?serverTimezone=Asia/Shanghai&allowPublicKeyRetrieval=true&useSSL=false"
            dbuser = os.getenv("DB_USERNAME", "root")
            contentuser = os.getenv("CONTENT_DB_USERNAME", "root")
            contentpw = os.getenv("CONTENT_DB_PASSWORD") or (os.environ["DB_PASSWORD"] if dbuser == contentuser else "")
            lab.require(contentpw, "CONTENT_DB_PASSWORD required for different database user")
            envs = {
                "profile": {"PROFILE_DB_URL": jdbc(lab.PROFILE), "PROFILE_DB_USERNAME": os.getenv("PROFILE_DB_USERNAME", "root"),
                            "PROFILE_DB_PASSWORD": os.environ["PROFILE_DB_PASSWORD"], "INTERNAL_API_KEY": os.environ["INTERNAL_API_KEY"]},
                "content": {"CONTENT_DB_USERNAME": contentuser, "CONTENT_DB_PASSWORD": contentpw,
                            "CONTENT_DB_URL": jdbc("rentwise_content_v04")},
                "learning": {"DB_URL": jdbc(lab.LEARNING), "DB_USERNAME": dbuser, "DB_PASSWORD": os.environ["DB_PASSWORD"],
                             "JWT_SECRET": os.environ["JWT_SECRET"], "INTERNAL_API_KEY": os.environ["INTERNAL_API_KEY"],
                             "PROFILE_CLIENT_MODE": "discovery", "PROFILE_SYNC_WORKER_ENABLED": "true", "SENTINEL_ENABLED": "true"},
                "gateway": {"JWT_SECRET": os.environ["JWT_SECRET"], "NACOS_CONFIG_ENABLED": "true", "SENTINEL_ENABLED": "true",
                            "SENTINEL_DIRECTORY_QPS": "20", "CITY_DIRECTORY_CACHE_SECONDS": "0",
                            "CORS_ALLOWED_ORIGINS": f"http://127.0.0.1:{FRONT_PORT}"}}
            with ExitStack() as stack:
                report["phase"] = "OAP startup"
                save(report)
                cp = os.pathsep.join(str(oap / part) for part in ("config", "oap-libs/*"))
                collector = stack.enter_context(sky.java("oap",
                    ["-Xmx640m", "-Duser.timezone=UTC", f"-Doap.logDir={work}", "-cp", cp,
                     "org.apache.skywalking.oap.server.starter.OAPServerStartUp"], work, lab.LOCAL,
                    {"SW_STORAGE": "h2", "SW_CORE_GRPC_HOST": "127.0.0.1", "SW_CORE_REST_HOST": "127.0.0.1",
                     "SW_PROMQL": "-", "SW_LOGQL": "-", "SW_RECEIVER_AWS_FIREHOSE": "-", "SW_CORE_PERSISTENT_PERIOD": "3"}))
                report["processes"]["oap"] = collector.pid
                save(report)
                sky.ready("oap", 12800, collector, work)
                stack.enter_context(sky.ui(oap / "webapp/skywalking-webapp.jar"))
                processes = [collector]
                for role, name in foundation.NAMES.items():
                    report["phase"] = role + " startup"
                    args = ["-Xmx384m", f"-Dcsp.sentinel.log.dir={work / role}",
                            *sky.agent_args(KIT / "skywalking-agent", work, name, instance),
                            "-jar", str(jars[role]), "--server.address=127.0.0.1", f"--server.port={lab.PORTS[role]}",
                            "--spring.jpa.hibernate.ddl-auto=validate", "--spring.sql.init.mode=never"]
                    proc = stack.enter_context(sky.java(role, args, work, lab.LOCAL, {**common, **envs[role]}))
                    processes.append(proc)
                    report["processes"][role] = proc.pid
                    save(report)
                    deadline = time.monotonic() + 90
                    while True:
                        log = (work / (role + ".log")).read_bytes()
                        lab.require(b"Invalid argument: connect" not in log and b"Unable to establish loopback" not in log,
                                    "Java loopback blocked")
                        lab.require(proc.poll() is None, role + " exited")
                        if re.search(rb"Started \S+ in [\d.]+ seconds", log) and occupied(lab.PORTS[role]):
                            break
                        lab.require(time.monotonic() < deadline, role + " startup timed out")
                        time.sleep(.3)
                frontendlog = stack.enter_context((work / "frontend.log").open("wb"))
                front = subprocess.Popen(["node", str(ROOT / "frontend/node_modules/vite/bin/vite.js"),
                                          "--host", "127.0.0.1", "--port", str(FRONT_PORT), "--strictPort"],
                    cwd=ROOT / "frontend", env={**lab.LOCAL, "RENTWISE_API_PROXY": "http://127.0.0.1:8680"},
                    stdout=frontendlog, stderr=subprocess.STDOUT,
                    creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
                def close_front():
                    if front.poll() is None:
                        front.terminate()
                        try:
                            front.wait(timeout=10)
                        except subprocess.TimeoutExpired:
                            front.kill()
                            front.wait()
                stack.callback(close_front)
                processes.append(front)
                report["processes"]["frontend"] = front.pid
                save(report)
                deadline = time.monotonic() + 20
                while not occupied(FRONT_PORT):
                    lab.require(front.poll() is None and time.monotonic() < deadline, "Frontend failed")
                    time.sleep(.3)
                report["phase"] = "one smoke"
                save(report)
                try:
                    smoke(report, instance, started)
                    report["status"] = "ready"
                except Exception as error:
                    report["status"] = "running-smoke-failed"
                    report["failure"] = foundation.failure_chain(error)
                report["phase"] = "serving"
                save(report)
                while not STOP.exists():
                    dead = [p.pid for p in processes if p.poll() is not None]
                    if dead:
                        report["status"] = "degraded"
                        report["exitedPids"] = dead
                        save(report)
                    time.sleep(1)
            report["status"] = "stopped"
            report["phase"] = "owned processes closed"
        except Exception as error:
            report["status"] = "failed"
            report["failure"] = foundation.failure_chain(error)
            if isinstance(error, subprocess.CalledProcessError):
                report["childExitCode"] = error.returncode
            # Exception text is deliberately omitted; it may embed connection details.
        finally:
            save(report)
            (work / "evidence.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")


def main():
    action = argparse.ArgumentParser(description=__doc__)
    action.add_argument("action", choices=("run", "stop", "status", "check"))
    args = action.parse_args()
    if args.action == "run":
        serve()
        return
    HOME.mkdir(parents=True, exist_ok=True)
    if args.action == "check":
        report = {}
        try:
            check(report)
            report["preflight"] = "passed"
        except Exception as error:
            report["preflight"] = "blocked"
            report["failure"] = foundation.failure_chain(error)
        (HOME / "preflight.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
        print(json.dumps(report, ensure_ascii=False, indent=2))
        if report["preflight"] != "passed":
            sys.exit(1)
        return
    if args.action == "stop":
        if supervisor_running():
            STOP.touch()
            deadline = time.monotonic() + 60
            while supervisor_running() and time.monotonic() < deadline:
                time.sleep(1)
            lab.require(not supervisor_running(), "Shutdown pending; inspect state, do not kill unrelated PIDs")
        print("Defense supervisor offline. External MySQL, Nacos and retained config were left untouched.")
    if STATE.exists():
        report = json.loads(STATE.read_text(encoding="utf-8"))
        report["supervisorRunning"] = supervisor_running()
        if not report["supervisorRunning"] and report["status"] not in ("stopped", "failed"):
            report["lastRecordedStatus"] = report["status"]
            report["status"] = "offline"
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print("No defense run recorded.")


if __name__ == "__main__":
    main()
