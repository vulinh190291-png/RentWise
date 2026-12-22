"""Persistent, loopback-only development environment. See docs/engineering/local-run.md."""
import argparse
from contextlib import contextmanager, ExitStack
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import socket
import subprocess
import sys
import time
from urllib.parse import urlencode
from uuid import uuid4
import backend_foundation as foundation
from seata import coordinator
from init_databases import schema_names

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools/backend05"))
import local as sky
import verify as probes

NAMES = {"profile": probes.P, "content": probes.C, "learning": probes.L, "gateway": probes.G}
DEFAULT_PORTS = {"profile": 8783, "content": 8784, "learning": 8782, "gateway": 8780, "frontend": 5179, "map": 5175}
DB_KEYS = {"learning": ("DB", "training"), "profile": ("PROFILE_DB", "profile"), "content": ("CONTENT_DB", "content")}
LOCAL = {k: v for k, v in os.environ.items() if k.upper() in {
    "PATH", "SYSTEMROOT", "WINDIR", "TEMP", "TMP", "USERPROFILE", "HOME", "JAVA_HOME",
    "LOCALAPPDATA", "APPDATA", "LANG", "LD_LIBRARY_PATH", "COMSPEC", "PATHEXT", "TMPDIR"}}

def need(ok, message):
    if not ok:
        raise RuntimeError(message)

def settings():
    config = {}
    envfile = ROOT / ".env"
    if envfile.exists():
        for line in envfile.read_text(encoding="utf-8-sig").splitlines():
            if not line.strip() or line.lstrip().startswith("#"):
                continue
            key, sep, value = line.partition("=")
            need(sep and re.fullmatch(r"[A-Za-z_][A-Za-z_0-9]*", key.strip()), "Invalid .env assignment")
            config[key.strip()] = value
    config.update(os.environ)
    return config

def runtime_home(c):
    fingerprint = hashlib.sha256(os.fsencode(str(ROOT))).hexdigest()[:12]
    default = Path(c.get("LOCALAPPDATA") or Path.home() / ".cache") / "RentWise" / fingerprint
    return Path(c.get("RW_RUN_DIR") or default).expanduser().resolve()

@contextmanager
def ownership(home):
    home.mkdir(mode=0o700, parents=True, exist_ok=True)
    # The OS releases the lock when the supervisor exits. Never signal a stale PID.
    with (home / "supervisor.lock").open("a+b") as f:
        if f.tell() == 0:
            f.write(b"L")
            f.flush()
        f.seek(0)
        try:
            if os.name == "nt":
                import msvcrt
                msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(f.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except (BlockingIOError, PermissionError):
            yield False
        else:
            yield True

def state(home):
    path = home / "state.json"
    # Windows can deny the open briefly while the supervisor replaces state.json.
    for retry in range(4):
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except FileNotFoundError:
            return {}
        except PermissionError:
            if retry == 3:
                raise
            time.sleep(.05)

def write_state(home, record):
    tmp = home / "state.next"
    tmp.write_text(json.dumps(record, indent=2), encoding="utf-8")
    for retry in range(4):
        try:
            tmp.replace(home / "state.json")
            break
        except PermissionError:
            if retry == 3:
                raise
            time.sleep(.05)

def configured_ports(c):
    ports = {k: int(c.get("RW_" + k.upper() + "_PORT", v)) for k, v in DEFAULT_PORTS.items()}
    need(len(set(ports.values())) == len(ports) and all(0 < n < 65536 for n in ports.values()),
         "Application ports must be unique and between 1 and 65535")
    return ports

def map_environment(c, ports):
    env = {**LOCAL, "RW_MAP_PORT":str(ports["map"]),
           "RW_MAP_ORIGINS":f"http://127.0.0.1:{ports['frontend']}"}
    for name in ("AMAP_WEB_KEY", "AMAP_SECURITY_JS_CODE"):
        if c.get(name, "").strip():
            env[name] = c[name].strip()
    return env

@contextmanager
def node_service(args, env, log):
    with log.open("wb") as stream:
        proc = subprocess.Popen(["node", *args], cwd=ROOT / "frontend", env=env, stdout=stream,
                               stderr=subprocess.STDOUT, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        try:
            yield proc
        finally:
            if proc.poll() is None:
                proc.terminate()
                try:
                    proc.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    proc.kill()
                    proc.wait()

def db_settings(c):
    suffix = c.get("RW_DB_SUFFIX", "")
    try:
        names = schema_names(suffix)
    except ValueError as exc:
        raise RuntimeError("Set RW_DB_SUFFIX to the fresh installation suffix") from exc
    port = int(c.get("RW_DB_PORT", 3306))
    need(0 < port < 65536, "Invalid RW_DB_PORT")
    schemas = {role: names[part] for role, (_, part) in DB_KEYS.items()}
    return port, schemas

def require_port_free(port):
    with socket.socket() as s:
        if os.name == "nt":
            s.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        try:
            s.bind(("127.0.0.1", port))
        except OSError as e:
            raise RuntimeError(f"Required local port {port} is busy or unavailable") from e

def mysql_check(c, role, schema, port, query, expected):
    client = c.get("RW_MYSQL_CLIENT") or shutil.which("mysql")
    if not client and os.name == "nt":
        client = str(Path(os.getenv("ProgramFiles", "")) / "MySQL/MySQL Server 8.0/bin/mysql.exe")
    need(client and Path(client).is_file(), "Set RW_MYSQL_CLIENT to the MySQL 8 client")
    key = DB_KEYS[role][0]
    command = [client, "--no-defaults", "--protocol=TCP", "--host=127.0.0.1", f"--port={port}",
               "--user=" + c[key + "_USERNAME"], "--database=" + schema, "--connect-timeout=4", "-BN", "-e", query]
    result = subprocess.run(command, env={**LOCAL, "MYSQL_PWD": c[key + "_PASSWORD"]},
                            capture_output=True, timeout=12)
    need(result.returncode == 0 and result.stdout.strip().decode("ascii") == expected,
         role + " schema, credentials or seed preflight failed")

def applications(home):
    pointer = home / "active-build"
    need(pointer.is_file(), "No verified build; run python tools/local_run.py build")
    key = pointer.read_text(encoding="ascii")
    need(re.fullmatch("[a-f0-9]{32}", key), "Invalid local build pointer")
    return foundation.verified_build(home / "builds" / key)

def build(home):
    # Foundation copies current sources/POMs; never clean or replace an in-use application JAR.
    key = uuid4().hex
    folder = home / "builds" / key
    folder.mkdir(mode=0o700, parents=True)
    jars = foundation.lab.build(folder)
    evidence = {"jarSha256":{r:hashlib.sha256(p.read_bytes()).hexdigest() for r,p in jars.items()}}
    (folder / "evidence.json").write_text(json.dumps(evidence), encoding="ascii")
    foundation.verified_build(folder)
    pointer = folder / "pointer"
    pointer.write_text(key, encoding="ascii")
    pointer.replace(home / "active-build")
    print("Four verified current-source JARs:", folder)
    return 0

def nacos_hosts(c, service):
    port = int(c.get("RW_NACOS_PORT", 8848))
    query = urlencode({"serviceName": service, "groupName": c.get("RW_NACOS_GROUP", "RENTWISE_LOCAL_DEMO")})
    code, body = probes.call(f"http://127.0.0.1:{port}/nacos/v1/ns/instance/list?{query}")
    need(code == 200, f"Nacos naming API rejected local lookup ({code})")
    return json.loads(body)["hosts"]

def archive_port(c, ports, demo):
    enabled = c.get("RW_SEATA_ENABLED", "true" if demo else "false").lower()
    need(enabled in ("true", "false"), "Invalid RW_SEATA_ENABLED")
    need(not demo or enabled == "true", "Technical demo requires Seata")
    if enabled == "false":
        return None
    value = c.get("RW_SEATA_PORT", "18991")
    need(bool(re.fullmatch("[0-9]{4,5}", value)), "Invalid RW_SEATA_PORT")
    port = int(value)
    need(1024 <= port <= 65535 and port not in ports.values() and
         (not demo or port not in (11800, 12800, 18080)), "Conflicting or invalid RW_SEATA_PORT")
    return port

def check(c, ports, demo):
    for key in ("DB", "CONTENT_DB", "PROFILE_DB"):
        for part in ("_USERNAME", "_PASSWORD"):
            need(c.get(key + part), "Missing " + key + part)
    need(len(c.get("JWT_SECRET", "").encode()) >= 32 and c.get("INTERNAL_API_KEY"),
         "Provide JWT_SECRET (32+ UTF-8 bytes) and INTERNAL_API_KEY")
    need(shutil.which("java") and shutil.which("node"), "JDK 17 and Node.js must be on PATH")
    need((ROOT / "frontend/node_modules/vite/bin/vite.js").is_file(), "Run npm --prefix frontend ci")
    dbport, schemas = db_settings(c)
    for port in ports.values():
        require_port_free(port)
    tc = archive_port(c, ports, demo)
    if tc:
        require_port_free(tc)
        need(bool(c.get("RW_SEATA_HOME")), "Set RW_SEATA_HOME to a verified local kit")
    mysql_check(c, "learning", schemas["learning"], dbport,
                "SELECT GROUP_CONCAT(version ORDER BY version),(SELECT COUNT(*) FROM training_case WHERE active AND diagnosis_eligible) "
                "FROM rentwise_schema_history", "2,3,4,5\t10")
    mysql_check(c, "profile", schemas["profile"], dbport,
                "SELECT GROUP_CONCAT(version ORDER BY version),(SELECT COUNT(*) FROM information_schema.tables "
                "WHERE table_schema=DATABASE() AND table_name IN "
                "('user_mastery','profile_sync_checkpoint','assessment_snapshot','undo_log')) "
                "FROM rentwise_schema_history", "1,2\t4")
    mysql_check(c, "content", schemas["content"], dbport,
                "SELECT COUNT(*),(SELECT COUNT(*) FROM metric) FROM city", "8\t6")
    jars = applications(runtime_home(c))
    if demo:
        kit = Path(c.get("RW_SKYWALKING_KIT", ""))
        need((kit / "apache-skywalking-apm-bin/oap-libs/server-starter-10.1.0.jar").is_file()
             and (kit / "apache-skywalking-apm-bin/webapp/skywalking-webapp.jar").is_file()
             and (kit / "skywalking-agent/skywalking-agent.jar").is_file(), "Set RW_SKYWALKING_KIT (OAP/UI 10.1.0, Agent 9.6.0)")
        for port in (11800, 12800, 18080):
            require_port_free(port)
        for name in NAMES.values():
            need(not nacos_hosts(c, name), "Configured Nacos demo group already contains instances")
    return jars

def role_config(c, role, ports, demo):
    # Only named settings reach the service that consumes them; Vite and OAP receive no DB/JWT credentials.
    env = {"NACOS_ENABLED": str(demo).lower(), "SENTINEL_ENABLED": str(demo).lower(),
           "NACOS_SERVER_ADDR": "127.0.0.1:" + str(c.get("RW_NACOS_PORT", 8848)),
           "NACOS_GROUP": c.get("RW_NACOS_GROUP", "RENTWISE_LOCAL_DEMO")}
    if role in DB_KEYS:
        port, schemas = db_settings(c)
        key = DB_KEYS[role][0]
        env.update({key + "_URL": f"jdbc:mysql://127.0.0.1:{port}/{schemas[role]}"
                    "?serverTimezone=Asia/Shanghai&allowPublicKeyRetrieval=true&useSSL=false",
                    key + "_USERNAME": c[key + "_USERNAME"], key + "_PASSWORD": c[key + "_PASSWORD"]})
    if role in ("gateway", "learning"):
        env["JWT_SECRET"] = c["JWT_SECRET"]
    if role in ("profile", "learning"):
        env["INTERNAL_API_KEY"] = c["INTERNAL_API_KEY"]
        tc = archive_port(c, ports, demo)
        env["RW_SEATA_ENABLED"] = str(bool(tc)).lower()
        if tc:
            env["RW_SEATA_PORT"] = str(tc)
    args = []
    if role == "learning":
        env.update(PROFILE_CLIENT_MODE="discovery" if demo else "fixed", PROFILE_SYNC_WORKER_ENABLED="true",
                   PROFILE_SERVICE_URL=f"http://127.0.0.1:{ports['profile']}")
    if role == "gateway":
        env.update(NACOS_CONFIG_ENABLED=str(demo).lower(), CORS_ALLOWED_ORIGINS=f"http://127.0.0.1:{ports['frontend']}")
        if not demo:
            for target in ("content", "learning"):
                args.append(f"--spring.cloud.discovery.client.simple.instances.{NAMES[target]}[0].uri=http://127.0.0.1:{ports[target]}")
    return env, args

class Stopped(Exception):
    pass

def supervise(c, mode, run_id, home):
    with ownership(home) as acquired:
        need(acquired, "Supervisor already running")
        work = home / run_id
        work.mkdir(mode=0o700)
        record = {"run":run_id, "supervisorPid":os.getpid(), "mode":mode, "status":"starting",
                  "phase":"preflight", "logs":str(work), "children":{}}
        def save(phase=None):
            if phase:
                record["phase"] = phase
            write_state(home, record)
        def continuing():
            if (work / "stop.request").exists():
                raise Stopped()
        def wait(predicate, seconds):
            deadline = time.monotonic() + seconds
            while True:
                continuing()
                for name, proc in children.items():
                    need(proc.poll() is None, f"{name} exited; inspect {name}.log")
                if predicate():
                    return
                need(time.monotonic() < deadline, "Timed out during " + record["phase"])
                time.sleep(.25)
        children = {}
        def track(name, proc):
            record["children"][name] = proc.pid
            children[name] = proc
            save()
        save()
        try:
            ports = configured_ports(c)
            jars = check(c, ports, mode == "demo")
            record["ports"] = ports
            record["dbSuffix"] = c["RW_DB_SUFFIX"]
            record["dbPort"] = int(c.get("RW_DB_PORT",3306))
            with ExitStack() as stack:
                started = datetime.now(timezone.utc)
                tc_port = archive_port(c, ports, mode == "demo")
                record["seataPort"] = tc_port
                if tc_port:
                    save("Seata TC startup")
                    tc = stack.enter_context(coordinator(tc_port, work, Path(c["RW_SEATA_HOME"])))
                    track("seata", tc)
                if mode == "demo":
                    save("SkyWalking startup")
                    kit = Path(c["RW_SKYWALKING_KIT"]).resolve()
                    oap = kit / "apache-skywalking-apm-bin"
                    collector = stack.enter_context(sky.collector(oap, work, LOCAL))
                    track("oap", collector)
                    stack.enter_context(sky.ui(oap / "webapp/skywalking-webapp.jar"))
                for role, service in NAMES.items():
                    continuing()
                    save(role + " startup")
                    env, spring = role_config(c, role, ports, mode == "demo")
                    # Tomcat request timing only. Never collect paths, IPs, headers or bodies.
                    if mode == "demo" and role in ("profile", "content"):
                        spring.extend(["--server.tomcat.accesslog.enabled=true",
                                       f"--server.tomcat.accesslog.directory={work.resolve()}",
                                       f"--server.tomcat.accesslog.prefix={role}-status",
                                       "--server.tomcat.accesslog.suffix=.txt",
                                       "--server.tomcat.accesslog.rotate=false",
                                       "--server.tomcat.accesslog.buffered=false",
                                       "--server.tomcat.accesslog.pattern=%{begin:msec}t %m %s"])
                    agent = sky.agent_args(kit / "skywalking-agent", work, service, run_id) if mode == "demo" else []
                    proc = stack.enter_context(sky.java(role, ["-Xmx384m", f"-Dcsp.sentinel.log.dir={work / role}",
                        *agent, "-jar", str(jars[role]), "--server.address=127.0.0.1", f"--server.port={ports[role]}",
                        "--spring.jpa.hibernate.ddl-auto=validate", "--spring.sql.init.mode=never", *spring], work, LOCAL, env))
                    track(role, proc)
                    def booted():
                        log = (work / (role + ".log")).read_bytes()
                        need(b"Unable to establish loopback" not in log and b"Invalid argument: connect" not in log,
                             "Java loopback blocked; run in a local terminal")
                        return re.search(rb"Started \S+ in [\d.]+ seconds", log)
                    wait(booted, 90)
                continuing()
                save("map proxy startup")
                proxy_env = map_environment(c, ports)
                configured = all(proxy_env.get(k) for k in ("AMAP_WEB_KEY","AMAP_SECURITY_JS_CODE"))
                proxy = stack.enter_context(node_service(["tools/map-proxy.mjs"], proxy_env, work / "map.log"))
                track("map", proxy)
                def map_health(base):
                    try:
                        status, body = probes.call(base + "/map-local/health")
                        return status == 200 and json.loads(body) == {"configured":configured}
                    except (OSError, ValueError):
                        return False
                wait(lambda: map_health(f"http://127.0.0.1:{ports['map']}"), 10)
                record["mapConfigured"] = configured
                save("frontend startup")
                front = stack.enter_context(node_service(["node_modules/vite/bin/vite.js", "--host", "127.0.0.1",
                    "--port", str(ports["frontend"]), "--strictPort"],
                    {**LOCAL, "RENTWISE_API_PROXY":f"http://127.0.0.1:{ports['gateway']}",
                     "RW_MAP_PORT":str(ports["map"])}, work / "frontend.log"))
                track("frontend", front)
                save("public page and Gateway probes")
                origin = f"http://127.0.0.1:{ports['frontend']}"
                def smoke():
                    try:
                        status, body = probes.call(origin + "/")
                        if status != 200 or b"/src/main.ts" not in body:
                            return False
                        status, body = probes.call(origin + "/api/content/cities")
                        if status != 200:
                            return False
                        need(len(json.loads(body)) == 8, "Expected eight cities through the Gateway")
                        status, _ = probes.call(origin + "/api/users/me")
                        need(status == 401, "Expected 401 on protected API")
                        return map_health(origin)
                    except OSError:
                        return False
                wait(smoke, 35)
                if mode == "demo":
                    save("Nacos registration and SkyWalking agents")
                    for role, service in NAMES.items():
                        wait(lambda: [(h["ip"], h["port"]) for h in nacos_hosts(c, service)
                                      if h["healthy"] and h["enabled"]] == [("127.0.0.1", ports[role])], 30)
                    probes.wait_for_agents(run_id, started)
                record["status"] = "ready"
                save("serving")
                while True:
                    continuing()
                    for name, proc in children.items():
                        need(proc.poll() is None, name + " exited after startup")
                    time.sleep(.5)
        except (Stopped, KeyboardInterrupt):
            record.update(status="stopped", phase="owned child processes closed")
        except Exception as e:
            record["status"] = "failed"
            record["error"] = str(e) if type(e) is RuntimeError else type(e).__name__
        finally:
            save()
        return int(record["status"] == "failed")

def control(action, mode, c):
    home = runtime_home(c)
    if action == "build":
        return build(home)
    if action == "run":
        return supervise(c, mode, uuid4().hex, home)
    with ownership(home) as acquired:
        live = not acquired
        record = state(home)
        if action == "status":
            if not live and record.get("status") in ("starting", "ready"):
                record.update(status="offline", phase="Supervisor absent; check recorded log and process ownership")
            print(json.dumps({**record, "supervisorRunning":live}, indent=2))
            return int(record.get("status") in ("failed", "offline"))
        if action == "stop":
            if not live:
                print("Supervisor offline; no process signalled. Last recorded:", record.get("status", "no run"))
                return int(record.get("status") not in (None, "stopped"))
            need(record.get("run"), "Supervisor still starting; inspect status")
            (home / record["run"] / "stop.request").touch()
        else:
            need(not live, "Already managed; use status or stop")
    if action == "stop":
        until = time.monotonic() + 120
        while time.monotonic() < until:
            with ownership(home) as acquired:
                if acquired:
                    end = state(home)
                    print("Supervisor exited. Last status:", end.get("status"), "; no external service signalled.")
                    return int(end.get("run") != record.get("run") or end.get("status") != "stopped")
            time.sleep(.3)
        raise RuntimeError("Shutdown pending; inspect status. No unrelated PID was signalled.")
    run_id = uuid4().hex
    cmd = [sys.executable, "-B", str(Path(__file__).resolve()), "_serve", "--mode", mode, "--run-id", run_id]
    kwargs = {"creationflags":getattr(subprocess, "CREATE_NO_WINDOW", 0)} if os.name == "nt" else {"start_new_session":True}
    proc = subprocess.Popen(cmd, cwd=ROOT, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, **kwargs)
    until = time.monotonic() + 8
    while time.monotonic() < until:
        record = state(home)
        if record.get("run") == run_id:
            print(f"{record['status']}: {record['logs']} (use status to confirm ready)")
            return int(record["status"] == "failed")
        need(proc.poll() is None, "Supervisor failed before acknowledgement; inspect status or use run")
        time.sleep(.15)
    raise RuntimeError("Startup acknowledgement timed out; inspect status before retrying")

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("build","start","run","status","stop","_serve"))
    parser.add_argument("--mode", choices=("business","demo"), default="business")
    parser.add_argument("--run-id", help=argparse.SUPPRESS)
    args = parser.parse_args()
    try:
        c = settings()
        if args.action == "_serve":
            need(args.run_id and re.fullmatch("[a-f0-9]{32}",args.run_id), "Invalid supervisor run ID")
            return supervise(c, args.mode, args.run_id, runtime_home(c))
        return control(args.action, args.mode, c)
    except RuntimeError as e:
        print(e, file=sys.stderr)
        return 1

if __name__ == "__main__":
    sys.exit(main())
