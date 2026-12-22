"""Check the rendered deployment model offline. Never reads a private env file or calls the Engine."""
import json
import hashlib
import os
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PROJECT = "rw-config-check"
REVISION = "1" * 40
APPS = ("frontend", "gateway", "learning", "profile", "content", "map-proxy")
SECRETS = ("MYSQL_ROOT", "TRAINING_PASSWORD", "PROFILE_PASSWORD", "CONTENT_PASSWORD",
           "JWT_SECRET", "INTERNAL_KEY", "NACOS_PASSWORD", "NACOS_IDENTITY", "NACOS_TOKEN")


def rendered(tracing, versioned, overlay=None):
    # Discard inherited Compose overrides. All interpolated inputs use synthetic values.
    env = {k: v for k, v in os.environ.items() if not k.startswith(("RW_", "COMPOSE_", "AMAP_"))}
    if versioned:
        env.update(AMAP_WEB_KEY='test-map-web', AMAP_SECURITY_JS_CODE='test-map-server')
    env.update({"RW_" + k: "check-only-" + k.lower() for k in SECRETS})
    if versioned:
        env.update(RW_BUILD_REVISION=REVISION, RW_IMAGE_TAG=REVISION,
                   RW_WEB_ORIGIN="https://review.invalid")
    args = ["docker", "compose", "--env-file", os.devnull, "-p", PROJECT, "-f", "compose.yaml"]
    if tracing:
        args += ["-f", "compose.tracing.yaml"]
    if overlay:
        args += ["-f", str(overlay)]
    data = subprocess.run(args + ["config", "--format", "json"], env=env, cwd=ROOT,
                          capture_output=True, timeout=30)
    if data.returncode:
        raise SystemExit("Compose model could not be resolved; check Docker Compose availability/version.")
    return json.loads(data.stdout)["services"]


def check(tracing, versioned=True):
    services = rendered(tracing, versioned)
    assert 'map-proxy' in services, 'Same-origin map backend missing'
    proxy = services['map-proxy']
    assert not proxy.get('ports') and proxy['healthcheck']['test']
    assert services['frontend']['depends_on']['map-proxy']['condition'] == 'service_healthy'
    assert proxy['environment']['AMAP_SECURITY_JS_CODE'] == ('test-map-server' if versioned else '')
    for service, model in services.items():
        if service != 'map-proxy':
            assert 'test-map-server' not in json.dumps(model), service
    assert 'test-map-server' not in json.dumps(proxy['build'])
    nginx = (ROOT / 'deploy/compose/nginx.conf').read_text(encoding='utf-8')
    for route in ('/map-local/', '/_AMapService/'):
        block = nginx.split('location '+route+' {', 1)[1].split('}',1)[0]
        assert 'proxy_pass' in block and 'map-proxy:5175' in block and 'return 503' not in block
    allowed = {"frontend": [8080], "nacos": [8080]}
    if tracing:
        allowed["skywalking-ui"] = [8080]
    for name, service in services.items():
        ports = service.get("ports", [])
        assert [int(p["target"]) for p in ports] == allowed.get(name, []), name + " published ports"
        assert all(p["host_ip"] == "127.0.0.1" for p in ports), name + " host address"
        assert service["logging"]["driver"] == "local", name + " rotated logs"
    for name in APPS:
        svc = services[name]
        java = name not in ("frontend", "map-proxy")
        observed = tracing and java
        tag = (REVISION if versioned else ("v0.4" if observed else "v0.4-local")) + ("-tracing" if observed else "")
        assert svc["image"] == f"{PROJECT}-{name}:{tag}", name + " versioned image"
        assert svc["build"]["args"]["RW_BUILD_REVISION"] == (REVISION if versioned else "unknown")
        assert svc["healthcheck"]["test"], name + " healthcheck"
        assert svc["pull_policy"] == "never", name + " must use the selected application image"
        if java:
            assert svc["build"]["target"] == ("observed" if tracing else "service")
            assert svc["environment"]["SPRING_CLOUD_NACOS_DISCOVERY_PASSWORD"] == "check-only-nacos_password"
        if observed:
            assert svc["depends_on"]["oap"]["condition"] == "service_healthy"
    assert services["gateway"]["environment"]["CORS_ALLOWED_ORIGINS"] == (
        "https://review.invalid" if versioned else "http://localhost:18081,http://127.0.0.1:18081")
    assert services["nacos"]["environment"]["NACOS_AUTH_ENABLE"] == "true"
    for service, dependency, condition in (
            ("profile", "mysql", "service_healthy"), ("learning", "profile", "service_healthy"),
            ("content", "mysql", "service_healthy"), ("gateway", "content", "service_healthy"),
            ("gateway", "learning", "service_healthy"), ("frontend", "gateway", "service_healthy"),
            ("profile", "nacos-login", "service_completed_successfully")):
        assert services[service]["depends_on"][dependency]["condition"] == condition
    for name, target in (("mysql", "/var/lib/mysql"), ("nacos", "/home/nacos/data")):
        assert any(v["type"] == "volume" and v["target"] == target for v in services[name]["volumes"])
    init = (ROOT / "deploy/compose/init-mysql.sh").read_text(encoding="utf-8")
    grants = [line.replace(chr(92), "") for line in init.splitlines() if line.startswith("GRANT ")]
    assert len(grants) == 3
    for name in ("training", "profile", "content"):
        privileges = "SELECT" if name == "content" else "SELECT,INSERT,UPDATE,DELETE"
        assert f"GRANT {privileges} ON `rentwise_{name}_test_compose`.* TO 'rw_{name}'@'%';" in grants
    print(f"{'Tracing' if tracing else 'Base'} model with {'release' if versioned else 'default'} tags passed (static).")


def check_env_creation():
    with tempfile.TemporaryDirectory() as temp:
        target = Path(temp) / "isolated.env"
        cmd = [sys.executable, "-B", str(ROOT / "deploy/compose/create-env.py"), "--output", str(target)]
        first = subprocess.run(cmd, capture_output=True, check=True)
        before = target.read_bytes()
        items = dict(line.split("=", 1) for line in before.decode("ascii").splitlines())
        assert set(items) == {"RW_" + key for key in SECRETS}
        assert all(value.encode() not in first.stdout + first.stderr for value in items.values())
        assert os.name != "posix" or target.stat().st_mode & 0o077 == 0
        again = subprocess.run(cmd, capture_output=True)
        assert again.returncode and target.read_bytes() == before, "existing secrets overwritten"
    print("Private env creation and no-overwrite check passed.")


def check_restored():
    script = str(ROOT / "deploy/compose/restored-model.py")
    with tempfile.TemporaryDirectory() as temp:
        override = Path(temp) / "restored.json"
        cmd = [sys.executable, "-B", script, "--output", str(override), "--suffix"]
        for invalid in ["", "compose", "bad-name", "a" * 33, "demo;SELECT", "a\n"]:
            assert subprocess.run(cmd + [invalid], capture_output=True).returncode and not override.exists()
        suffix = "restore_20261208"
        subprocess.run(cmd + [suffix], capture_output=True, check=True)
        assert subprocess.run(cmd + [suffix], capture_output=True).returncode, "would overwrite existing overlay"
        tag = hashlib.sha256(suffix.encode()).hexdigest()[:16]
        for tracing in (False, True):
            before = rendered(tracing, True)
            after = rendered(tracing, True, override)
            for svc, role, code, prefix in [("learning", "training", "t", ""), ("profile", "profile", "p", "PROFILE_"),
                                            ("content", "content", "c", "CONTENT_")]:
                db = f"rentwise_{role}_test_{suffix}"
                user = f"rw_r_{code}_{tag}"
                env = after[svc]["environment"]
                assert env[prefix+"DB_USERNAME"] == user and env[prefix+"DB_URL"].split("?")[0] == "jdbc:mysql://mysql:3306/"+db
                # Only these two keys per service and the MySQL health command may change.
                for key in ("DB_USERNAME", "DB_URL"):
                    env[prefix+key] = before[svc]["environment"][prefix+key]
            test = after["mysql"]["healthcheck"]["test"]
            assert test[0] == "CMD-SHELL" and f"-u{user} {db} " in test[1]
            after["mysql"]["healthcheck"]["test"] = before["mysql"]["healthcheck"]["test"]
            assert before == after
    print("Isolated restored DB overlays passed for both modes; default project and volumes unchanged.")


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run without Python optimization; assertions are required.")
    check_env_creation()
    check_restored()
    for mode in (False, True):
        check(mode, versioned=False)
        check(mode, versioned=True)
