"""Run a disposable loopback-only SkyWalking lab with the actual RentWise JARs."""
import argparse
from contextlib import ExitStack, contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import mimetypes
import os
from pathlib import Path
import secrets
import shutil
import socket
import subprocess
import tempfile
import threading
import time
from urllib.parse import urlsplit
from zipfile import ZipFile

from verify import call, GRAPHQL, verify, G, L, P, C

ROOT = Path(__file__).resolve().parents[2]
PORTS = {G: 8580, L: 8582, P: 8583, C: 8584}
PLUGINS = {
    G: ["optional-plugins/apm-spring-cloud-gateway-4.x-plugin"],
    L: ["plugins/tomcat-10x-plugin", "bootstrap-plugins/apm-jdk-http-plugin"],
    P: ["plugins/tomcat-10x-plugin"], C: ["plugins/tomcat-10x-plugin"],
}


def agent_args(source, work, role, instance):
    home = work / role
    (home / "plugins").mkdir(parents=True)
    shutil.copy2(source / "skywalking-agent.jar", home)
    (home / "config").mkdir()
    # Generate a minimal local config; never inherit optional capture/reporting plugins.
    (home / "config/agent.config").write_text(
        f"agent.service_name={role}\nagent.instance_name={instance}\n"
        "collector.backend_service=127.0.0.1:11800\nplugin.mount=plugins\n"
        "agent.log_limit_per_span=0\nprofile.active=false\nplugin.http.include_http_headers=\n"
        "collector.grpc_channel_check_interval=2\ncollector.heartbeat_period=5\n"
        # Agent 9.6 sends either properties or keepAlive on each tick. Both are needed for OAP metadata.
        "collector.properties_report_period_factor=10\n"
        "plugin.tomcat.collect_http_params=false\nplugin.httpclient.collect_http_params=false\n"
        "correlation.auto_tag_keys=\nplugin.jdbc.trace_sql_parameters=false\n", encoding="ascii")
    for pattern in PLUGINS[role]:
        shutil.copy2(source / (pattern + "-9.6.0.jar"), home / "plugins")
    args = [f"-javaagent:{home / 'skywalking-agent.jar'}"]
    if role == L:
        args.append("--add-exports=java.base/sun.net.www=ALL-UNNAMED")
    return args


@contextmanager
def java(name, args, directory, base_env, extra=None):
    log = directory / (name + ".log")
    # A long Windows TEMP can break JDK 17 Selector.open() before the first TCP request.
    # Use the process's dedicated working directory for transient local sockets only.
    nio = ["-Djdk.net.unixdomain.tmpdir=."] if os.name == "nt" else []
    with log.open("wb") as output:
        process = subprocess.Popen(["java", *nio, "-XX:ActiveProcessorCount=2", "-Xms64m", *args],
                                   cwd=directory, env={**base_env, **(extra or {})},
                                   stdout=output, stderr=subprocess.STDOUT,
                                   creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        try:
            yield process
        finally:
            if process.poll() is None:
                process.terminate()
                try:
                    process.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait()


def ready(name, port, process, directory):
    until = time.monotonic() + 90
    while process.poll() is None and time.monotonic() < until:
        try:
            with socket.create_connection(("127.0.0.1", port), timeout=0.5):
                print(f"{name} listening on {port} (PID {process.pid})", flush=True)
                return
        except OSError:
            time.sleep(0.5)
    log = directory / (name + ".log")
    if name == "oap" and (directory / "skywalking-oap-server.log").is_file():
        log = directory / "skywalking-oap-server.log"
    text = log.read_bytes().lower()
    cause = next((s.decode() for s in (b"unable to establish loopback connection", b"invalid argument: connect",
                                       b"access denied", b"address already in use") if s in text), "see local log")
    raise RuntimeError(f"{name} failed readiness: {cause}; {log}")


@contextmanager
def ui(bundle):
    # Serve the official UI assets on loopback. The upstream 10.1 launcher only configures the port.
    with ZipFile(bundle) as jar:
        assets = {n for n in jar.namelist() if n.startswith("public/") and not n.endswith("/")}
        if "public/index.html" not in assets:
            raise ValueError("Missing official UI assets")

        class Dashboard(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def send(self, status, data, kind):
                self.send_response(status)
                self.send_header("Content-Type", kind)
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)

            def do_GET(self):
                path = urlsplit(self.path).path.lstrip("/")
                entry = "public/" + (path or "index.html")
                if entry not in assets:
                    self.send_error(404)
                    return
                self.send(200, jar.read(entry), mimetypes.guess_type(entry)[0] or "application/octet-stream")

            def do_POST(self):
                if (self.path != "/graphql" or self.headers.get("Host") != "127.0.0.1:18080"
                        or self.headers.get("Origin") not in (None, "http://127.0.0.1:18080")
                        or self.headers.get_content_type() != "application/json"):
                    self.send_error(403)
                    return
                try:
                    size = int(self.headers.get("Content-Length", "0"))
                    if not 0 < size <= 262144:
                        raise ValueError()
                    payload = json.loads(self.rfile.read(size))
                    status, data = call(GRAPHQL, payload)
                except (ValueError, OSError):
                    self.send_error(400)
                    return
                self.send(status, data, "application/json")

        with ThreadingHTTPServer(("127.0.0.1", 18080), Dashboard) as server:
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            try:
                yield
            finally:
                server.shutdown()
                thread.join()


@contextmanager
def collector(oap, directory, system):
    with ExitStack() as stack:
        cp = os.pathsep.join(str(oap / part) for part in ("config", "oap-libs/*"))
        process = stack.enter_context(java("oap", ["-Xmx640m", "-Duser.timezone=UTC", f"-Doap.logDir={directory}", "-cp", cp,
            "org.apache.skywalking.oap.server.starter.OAPServerStartUp"], directory, system,
            {"SW_STORAGE": "h2", "SW_CORE_GRPC_HOST": "127.0.0.1", "SW_CORE_REST_HOST": "127.0.0.1",
             "SW_PROMQL": "-", "SW_LOGQL": "-", "SW_RECEIVER_AWS_FIREHOSE": "-",
             # This lab only receives native Java Agent spans. Avoid bootstrapping
             # the unrelated AWS / Kubernetes / gateway OTel metric models in H2.
             "SW_OTEL_RECEIVER": "-", "SW_CORE_PERSISTENT_PERIOD": "3"}))
        ready("oap", 12800, process, directory)
        yield process


def run(args):
    kit = args.kit.resolve()
    oap, agent = kit / "apache-skywalking-apm-bin", kit / "skywalking-agent"
    if not (oap / "oap-libs/server-starter-10.1.0.jar").is_file():
        raise ValueError(f"SkyWalking APM 10.1.0 missing in {kit}")
    modules = {G: "gateway", L: "learning", C: "content", P: "profile"}
    jars = {}
    for role, module in modules.items():
        default = ROOT / f"{module}-service/target/{module}-service-0.4.0-SNAPSHOT.jar"
        staged = kit / "jars" / (module + ".jar")
        jars[role] = Path(os.environ.get(f"B05_{module.upper()}_JAR", staged if staged.is_file() else default)).resolve()
        with ZipFile(jars[role]) as jar:
            if not any(n.startswith("BOOT-INF/lib/") for n in jar.namelist()):
                raise ValueError(f"{role}: provide the executable Boot JAR")
    credentials = {k: os.environ[k] for k in ("DB_PASSWORD", "PROFILE_DB_PASSWORD")}
    content_password = os.environ.get("CONTENT_DB_PASSWORD")
    if not content_password and os.getenv("CONTENT_DB_USERNAME", "root") == os.getenv("DB_USERNAME", "root"):
        content_password = credentials["DB_PASSWORD"]
    if not content_password:
        raise ValueError("Set CONTENT_DB_PASSWORD for the Content database user")
    credentials["CONTENT_DB_PASSWORD"] = content_password
    system = {k: v for k, v in os.environ.items()
              if k.upper() in {"PATH", "SYSTEMROOT", "WINDIR", "TEMP", "TMP", "USERPROFILE", "HOME",
                               "JAVA_HOME", "LANG", "LOCALAPPDATA", "APPDATA", "LD_LIBRARY_PATH"}}
    for port in (11800, 12800, 18080, *PORTS.values()):
        with socket.socket() as s:
            s.bind(("127.0.0.1", port))
    directory = Path(tempfile.mkdtemp(prefix="rentwise-backend05-"))
    instance = "b05-" + secrets.token_hex(6)
    print(f"Local logs and sanitized evidence: {directory}", flush=True)
    jwt, internal = secrets.token_urlsafe(40), secrets.token_urlsafe(32)
    common = ["--server.address=127.0.0.1", "--spring.cloud.nacos.discovery.enabled=false",
              "--spring.jpa.hibernate.ddl-auto=validate", "--spring.sql.init.mode=never"]
    specific = {
        G: ["--spring.cloud.discovery.client.simple.instances.training-service[0].uri=http://127.0.0.1:8582",
            "--spring.cloud.discovery.client.simple.instances.content-service[0].uri=http://127.0.0.1:8584",
            "--rentwise.config.enabled=false"],
        L: ["--rentwise.profile.mode=fixed", "--rentwise.profile.base-url=http://127.0.0.1:8583",
            "--rentwise.profile.worker-enabled=false"], P: [], C: [],
    }
    child_env = {G: {"JWT_SECRET": jwt}, L: {"JWT_SECRET": jwt, "INTERNAL_API_KEY": internal,
                                             "DB_PASSWORD": credentials["DB_PASSWORD"]},
                 P: {"INTERNAL_API_KEY": internal, "PROFILE_DB_PASSWORD": credentials["PROFILE_DB_PASSWORD"]},
                 C: {"CONTENT_DB_PASSWORD": credentials["CONTENT_DB_PASSWORD"]}}
    for role, key in ((L, "DB_USERNAME"), (P, "PROFILE_DB_USERNAME"), (C, "CONTENT_DB_USERNAME")):
        if key in os.environ:
            child_env[role][key] = os.environ[key]
    with ExitStack() as stack:
        stack.enter_context(collector(oap, directory, system))
        stack.enter_context(ui(next((oap / "webapp").glob("*.jar"))))
        if call("http://127.0.0.1:18080/")[0] != 200:
            raise RuntimeError("Official UI index unavailable")
        for role in (P, C, L, G):
            vm = agent_args(agent, directory, role, instance)
            params = ["-Xmx320m", *vm, "-jar", str(jars[role]), *common,
                      f"--server.port={PORTS[role]}", *specific[role]]
            process = stack.enter_context(java(role, params, directory, system, child_env[role]))
            ready(role, PORTS[role], process, directory)
        report = directory / "evidence.json"
        verify(instance, [jwt, internal, *credentials.values()], report)
        print(report.read_text(encoding="utf-8"))
        if args.keep:
            input("UI: http://127.0.0.1:18080/ — press Enter to end this run. ")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--kit", type=Path, default=Path(tempfile.gettempdir()) / "rentwise-backend05-kit",
                        help="Directory containing apache-skywalking-apm-bin, skywalking-agent and optional jars/")
    parser.add_argument("--keep", action="store_true", help="Keep the verified lab open for local UI review")
    run(parser.parse_args())
