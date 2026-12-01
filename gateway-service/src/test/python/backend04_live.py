"""One localhost acceptance run. Requires Java 17, Python 3 and the Learning JWT_SECRET."""
import argparse
import json
import os
from pathlib import Path
import secrets
import socket
import subprocess
import tempfile
import time
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import build_opener, ProxyHandler, Request
import uuid

BASE = "http://127.0.0.1:8480"
CONFIG_API = "http://127.0.0.1:8848/nacos/v1/cs/configs"
HTTP = build_opener(ProxyHandler({}))


def request(url, method="GET", body=None, headers=None):
    req = Request(url, method=method, data=body, headers=headers or {})
    try:
        response = HTTP.open(req, timeout=5)
    except HTTPError as error:
        response = error
    with response:
        return response.status, response.headers, response.read()


def check(condition, message):
    if not condition:
        raise RuntimeError(message)


def api(path, expected, **kwargs):
    status, headers, body = request(BASE + path, **kwargs)
    print(f"{kwargs.get('method', 'GET')} {path} -> {status}", flush=True)
    check(status == expected, "Unexpected HTTP status")
    return headers, body


def authentication():
    credentials = json.dumps({"username": "b04_" + uuid.uuid4().hex[:15],
                              "password": secrets.token_urlsafe(24)}).encode()
    payload = dict(method="POST", body=credentials, headers={"Content-Type": "application/json"})
    _, registered = api("/api/auth/register", 200, **payload)
    _, login = api("/api/auth/login", 200, **payload)
    bearer = {"Authorization": "Bearer " + json.loads(login)["data"]["accessToken"]}
    _, me = api("/api/users/me", 200, headers={**bearer, "X-User-Id": "1"})
    user_id = json.loads(registered)["data"]["id"]
    check(json.loads(me)["data"]["id"] == user_id, "Registered and authenticated identities differ")
    api("/api/users/me", 401)
    api("/api/users/me", 401, headers={"Authorization": "Bearer invalid"})
    api(f"/internal/training/users/{user_id}/snapshot", 404, headers=bearer)
    origin = "http://localhost:5173"
    headers, _ = api("/api/users/me", 200, method="OPTIONS",
                     headers={"Origin": origin, "Access-Control-Request-Method": "GET",
                              "Access-Control-Request-Headers": "Authorization"})
    check(headers.get("Access-Control-Allow-Origin") == origin, "Preflight origin mismatch")


def cleanup_config(config):
    url = CONFIG_API + "?" + urlencode(config)
    group = config["group"]
    status, _, body = request(url)
    if status == 404 and body.strip() == b"config data not exist":
        return
    check(status == 200 and body.strip() == b"37",
          f"Unexpected temporary configuration in {group} (GET {status}); leaving it untouched")
    status, _, body = request(url, "DELETE")
    check(status == 200 and body.strip() == b"true", f"Nacos did not acknowledge DELETE in {group} (HTTP {status})")

    # Nacos can acknowledge persistence before its local read cache drops the old value.
    deadline = time.monotonic() + 5
    while True:
        status, _, body = request(url)
        if status == 404 and body.strip() == b"config data not exist":
            return
        check(status == 200 and body.strip() == b"37",
              f"Unexpected cleanup read in {group} (GET {status}); check Nacos")
        check(time.monotonic() < deadline, f"DELETE acknowledged in {group}, previous value still visible")
        time.sleep(0.2)


def observe_refresh(config, process):
    path = "/api/content/cities"
    before, directory = api(path, 200)
    cities = json.loads(directory)
    check(len(cities) == 8 and "max-age=0" in before.get("Cache-Control", ""), "Unexpected initial directory")
    authentication()
    form = urlencode({**config, "content": "37"}).encode()
    try:
        status, _, body = request(CONFIG_API, "POST", form, {"Content-Type": "application/x-www-form-urlencoded"})
        check(status == 200 and body.strip() == b"true", "Nacos did not accept the test configuration")
        for _ in range(25):
            status, headers, body = request(BASE + path)
            if status == 200 and "max-age=37" in headers.get("Cache-Control", ""):
                check(json.loads(body) == cities and process.poll() is None, "Directory or process changed")
                print(f"Gateway PID {process.pid}, eight cities, Cache-Control max-age 0 -> 37")
                return
            time.sleep(1)
        raise RuntimeError("Cache policy did not refresh within 25 observations")
    finally:
        cleanup_config(config)


def run(jar):
    check(jar.is_file() and os.environ.get("JWT_SECRET"), "Executable Gateway JAR and JWT_SECRET required")
    for port in (8282, 8084, 8848, 9848):
        with socket.create_connection(("127.0.0.1", port), timeout=2):
            pass
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 8480))
    config = {"dataId": "city-directory-cache-seconds", "group": "RENTWISE_B04_" + uuid.uuid4().hex[:12]}
    status, _, body = request(CONFIG_API + "?" + urlencode(config))
    check(status == 404 and b"config data not exist" in body, "Expected absent config on local Nacos v1 API")
    args = ["java", "-jar", str(jar.resolve()), "--server.address=127.0.0.1", "--server.port=8480",
            "--rentwise.config.enabled=true", "--rentwise.config.group=" + config["group"],
            "--rentwise.directory-cache-seconds=0", "--spring.cloud.nacos.discovery.enabled=false",
            "--spring.cloud.nacos.discovery.namespace=", "--spring.cloud.nacos.discovery.server-addr=127.0.0.1:8848",
            "--spring.cloud.discovery.client.simple.instances.training-service[0].uri=http://127.0.0.1:8282",
            "--spring.cloud.discovery.client.simple.instances.content-service[0].uri=http://127.0.0.1:8084"]
    log_dir = Path(tempfile.mkdtemp(prefix="rentwise-b04-log-"))
    print(f"Temporary Gateway startup log in {log_dir}", flush=True)
    with (log_dir / "gateway.log").open("wb") as log:
        process = subprocess.Popen(args, cwd=log_dir, stdout=log, stderr=subprocess.STDOUT,
                                   creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        try:
            for _ in range(55):
                check(process.poll() is None, "Temporary Gateway exited during startup")
                try:
                    if request(BASE + "/api/users/me")[0] == 401:
                        break
                except (OSError, URLError):
                    pass
                time.sleep(1)
            else:
                raise RuntimeError("Temporary Gateway did not become ready")
            observe_refresh(config, process)
        finally:
            if process.poll() is None:
                process.terminate()
                process.wait(timeout=15)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("jar", type=Path, help="Repackaged Backend 04 Gateway JAR")
    run(parser.parse_args().jar)
