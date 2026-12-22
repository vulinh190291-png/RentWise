"""Supervise only the current local, loopback-only Seata TC process."""
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import socket
import subprocess
import threading
import time
from contextlib import contextmanager

from .prepare import BOOTSTRAP, digest, restrict, validate_home

HERE = Path(__file__).resolve().parent
_ALLOWED = {"PATH", "PATHEXT", "SYSTEMROOT", "WINDIR", "TEMP", "TMP", "TMPDIR",
            "USERPROFILE", "HOME", "COMSPEC", "JAVA_HOME", "LANG", "NUMBER_OF_PROCESSORS"}
_FLAGS = getattr(subprocess, "CREATE_NO_WINDOW", 0)
_EVENTS = {"Begin new global transaction ": "BEGIN",
           "Register branch successfully,": "REGISTER",
           "Commit branch transaction successfully,": "COMMIT_BRANCH",
           "Rollback branch transaction successfully,": "ROLLBACK_BRANCH",
           "Committing global transaction is successfully done,": "COMMITTED",
           "Rollback global transaction successfully,": "ROLLED_BACK"}


def _short(value):
    return hashlib.sha256(value.encode("ascii")).hexdigest()[:16]


def event_from(line):
    """Allow-list the only fields written to disk. Resource URLs and raw XIDs stay private."""
    kind = next((v for k, v in _EVENTS.items() if k in line), None)
    # A TC XID can contain a different local IPv4 address than the TCP bind address.
    xid = re.search(r"\bxid\s*[:=]\s*((?:[0-9]{1,3}\.){3}[0-9]{1,3}:[0-9]{1,5}:[0-9]{1,20})\b", line)
    if not kind or not xid:
        return None
    record = {"event": kind, "xidHash": _short(xid[1])}
    branch = re.search(r"\bbranchId\s*=\s*(\d+)\b", line)
    if branch:
        record["branchHash"] = _short(branch[1])
    role = re.search(r"/rentwise_(training|profile)_", line)
    if role:
        record["role"] = "learning" if role[1] == "training" else "profile"
    return record


def require_listener(hosts, port):
    if hosts != [f"127.0.0.1:{port}"]:
        raise RuntimeError("Unexpected Seata listener set; only the selected loopback RPC port is allowed")


def _listeners(pid):
    if os.name == "nt":
        netstat = Path(os.environ["SYSTEMROOT"]) / "System32" / "netstat.exe"
        data = subprocess.check_output([str(netstat), "-ano"], timeout=10, creationflags=_FLAGS)
        return [r[1] for r in map(str.split, data.decode("ascii", "ignore").splitlines())
                if len(r) == 5 and r[0] == "TCP" and r[-1] == str(pid) and r[3] == "LISTENING"]
    # Read only this process's socket inodes. Linux, no ss/lsof dependency.
    root = Path("/proc") / str(pid)
    sockets = set()
    for f in (root / "fd").iterdir():
        try:
            sockets.add(os.readlink(f))
        except FileNotFoundError:
            continue
    hosts = []
    for name in ("tcp", "tcp6"):
        table = root / "net" / name
        if not table.exists():
            continue
        for row in table.read_text().splitlines()[1:]:
            fields = row.split()
            if fields[3] == "0A" and "socket:[" + fields[9] + "]" in sockets:
                address, port = fields[1].split(":")
                hosts.append(("127.0.0.1" if address == "0100007F" else "other") + ":" + str(int(port, 16)))
    return hosts


class _Coordinator:
    def __init__(self, proc, port):
        self._proc = proc
        self.pid = proc.pid
        self.port = port
        self.events = []
        self._guard = threading.Event()
        self._started = threading.Event()
        self._failed = threading.Event()
        self._loopback_error = False

    def poll(self):
        return self._proc.poll()

    def drain(self, log):
        try:
            for raw in self._proc.stdout:
                line = raw.decode("utf-8", "replace").strip()
                if line == "RentWise loopback guard verified":
                    self._guard.set()
                if "seata server started in " in line:
                    self._started.set()
                if "Unable to establish loopback" in line:
                    self._loopback_error = True
                event = event_from(line)
                if event:
                    self.events.append(event)
                    log.write(json.dumps(event, separators=(",", ":")) + "\n")
                    log.flush()
        except OSError:
            self._failed.set()

    def wait_ready(self, timeout):
        deadline = time.monotonic() + timeout
        while self.poll() is None and not self._failed.is_set():
            if self._guard.is_set() and self._started.is_set():
                require_listener(_listeners(self.pid), self.port)
                return
            if time.monotonic() >= deadline:
                raise RuntimeError("Seata TC timed out before listener verification")
            time.sleep(.2)
        if self._loopback_error:
            raise RuntimeError("Java selector loopback unavailable for Seata TC")
        raise RuntimeError("Seata TC failed during startup; check JDK 17, port and kit")


def _command(home, work, port, env):
    if any(c in str(work) + str(home) for c in (",", ";", "*", "!", "$", "\n", "\r")):
        raise RuntimeError("Unsupported Seata classpath characters")
    source = work / "NettyServerBootstrap.java"
    source.write_text(restrict((home / source.name).read_text(encoding="utf8")), encoding="utf8")
    classes = work / "classes"
    javac, java = shutil.which("javac"), shutil.which("java")
    if not (javac and java):
        raise RuntimeError("Seata requires a JDK 17 with java and javac on PATH")
    rc = subprocess.run([javac, "-encoding", "UTF-8", "-proc:none", "--release", "17",
                         "-cp", str(home / "lib" / "*"), "-d", str(classes),
                         str(source), str(HERE / "LocalServer.java")],
                        env=env, cwd=work, stdin=subprocess.DEVNULL,
                        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                        timeout=90, creationflags=_FLAGS).returncode
    if rc:
        raise RuntimeError("Seata local listener compilation failed; check JDK and filesystem")
    bootstrap = digest(classes / BOOTSTRAP.replace(".java", ".class"))
    log_cfg = work / "coordinator-logging.xml"
    log_cfg.write_text('<configuration><appender name="MEM" class="ch.qos.logback.core.ConsoleAppender">'
                       '<encoder><pattern>%level %logger %msg%n</pattern></encoder></appender>'
                       '<logger name="org.apache.seata.server" level="INFO"/>'
                       '<root level="WARN"><appender-ref ref="MEM"/></root></configuration>', encoding="utf8")
    return [java, "-Xms48m", "-Xmx384m", "-XX:ActiveProcessorCount=2", "-Dfile.encoding=UTF-8",
            "-Djava.net.preferIPv4Stack=true", "-Djdk.net.unixdomain.tmpdir=.",
            f"-Dloader.path={classes},{home / 'lib'}", "-Dloader.main=LocalServer",
            f"-Drw.bootstrap.digest={bootstrap}", "-Dapp.name=seata-server",
            f"-Duser.home={work}", f"-Dapp.home={work}", f"-Dbasedir={work}",
            f"-Dspring.config.location={home / 'application.yml'}", "-Dspring.main.web-application-type=none",
            "-Dseata.metrics.enabled=false", "-Dmetrics.enabled=false", f"-Dlogging.config={log_cfg}",
            f"-Dseata.store.file.dir={work / 'sessions'}", "-jar", str(home / "seata-server.jar"),
            "-h", "127.0.0.1", "-p", str(port), "-m", "file"]


@contextmanager
def coordinator(port, root, home, timeout=75):
    """One fresh, disposable file-mode TC for an isolated local demonstration."""
    if not isinstance(port, int) or not 1024 <= port <= 65535:
        raise RuntimeError("Invalid Seata port")
    try:
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", port))
    except OSError:
        raise RuntimeError("Seata loopback port is unavailable") from None
    home = validate_home(home)
    work = Path(root).resolve() / "seata"
    work.mkdir(parents=True, exist_ok=False, mode=0o700)
    env = {k: v for k, v in os.environ.items() if k.upper() in _ALLOWED}
    cmd = _command(home, work, port, env)
    with (work / "events.jsonl").open("x", encoding="utf8") as log:
        proc = subprocess.Popen(cmd, cwd=work, env=env, creationflags=_FLAGS, stdin=subprocess.DEVNULL,
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        tc = _Coordinator(proc, port)
        reader = threading.Thread(target=tc.drain, args=(log,), daemon=True)
        reader.start()
        try:
            tc.wait_ready(timeout)
            yield tc
        finally:
            if proc.poll() is None:
                proc.terminate()
                try:
                    proc.wait(12)
                except subprocess.TimeoutExpired:
                    proc.kill()
                    proc.wait(10)
            reader.join(5)
            proc.stdout.close()
            if tc._failed.is_set() or reader.is_alive():
                raise RuntimeError("Seata sanitized event capture incomplete")
