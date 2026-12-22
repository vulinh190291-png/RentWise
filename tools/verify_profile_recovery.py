"""T11 F6 only. Test driver owns a fresh local_run.supervise thread; no HTTP control plane.

In that driver, enter harness(c) before starting the isolated business supervisor with
RW_SEATA_ENABLED=true. Once ready call verify_recovery(relay, record, c, evidence).
Alternatively use python -B tools/verify_profile_recovery.py --evidence <new-external.json>.
The CLI starts and closes its own isolated business supervisor. Requires unused ports,
RW_SEATA_HOME, verified local_run JARs and an isolated test schema suffix. Three synthetic
accounts are retained. No control endpoint, persistent setting or external stop command.
"""
import argparse
from contextlib import contextmanager
import json
import os
from pathlib import Path
import threading
import time
from unittest.mock import patch
from uuid import uuid4

from database_recovery import archive_dir
import local_run
from local_run import need
from verify_defense_demo import get
import verify_learning_replay as replay

OPEN_SECONDS = 3
FAILURES = 2


@contextmanager
def harness(c):
    local_run.db_settings(c)
    ports = local_run.configured_ports(c)
    tc = local_run.archive_port(c, ports, False)
    need(tc, "Require Seata-enabled isolated business run")
    original = local_run.role_config
    with replay.profile_relay(c) as relay:
        relay.read_path = None
        relay.configured = False

        def role_config(settings, role, target, demo):
            need(not demo and target == ports and local_run.db_settings(settings) == local_run.db_settings(c)
                 and local_run.runtime_home(settings) == local_run.runtime_home(c)
                 and local_run.archive_port(settings, target, False) == tc, "Refusing unrelated supervisor")
            env, args = original(settings, role, target, demo)
            if role == "learning":
                need(not relay.configured and env["PROFILE_CLIENT_MODE"] == "fixed"
                     and env["RW_SEATA_ENABLED"] == "true", "Expected a fresh fixed-mode Learning instance")
                env.update(PROFILE_SERVICE_URL=relay.url, SENTINEL_ENABLED="true",
                           SENTINEL_PROFILE_FAILURE_LIMIT=str(FAILURES),
                           SENTINEL_PROFILE_OPEN_SECONDS=str(OPEN_SECONDS))
                relay.configured = True
            return env, args

        # This handler class belongs only to the fresh relay. Count visits separately from client statuses.
        handler = relay.RequestHandlerClass
        forward = handler.do_GET

        def read(request):
            if request.path == relay.read_path:
                relay.reads += 1
            return forward(request)

        with patch.object(handler, "do_GET", read), patch.object(local_run, "role_config", role_config):
            yield relay


def require_owner(relay, record, c):
    state = replay.check_target(c)
    need(state.get("mode") == "business" and state.get("supervisorPid") == os.getpid()
         and state["run"] == record["run"] and state["children"] == record["children"]
         and "seata" in state["children"] and state["seataPort"] == local_run.archive_port(c, state["ports"], False)
         and relay.configured and relay.blocked_path is None and relay.read_path is None,
         "Expected this driver's ready Seata business supervisor and private relay")


def read_circuit(relay, port, uid, token):
    need(relay.blocked_path is None, "Unexpected existing fault")
    relay.reads = 0
    relay.read_path = f"/internal/profiles/{replay.positive(uid)}"
    before = relay.blocked
    statuses, observed = [], []

    def expect(wanted, visits):
        status, _, body = get(port, "/api/profile/me", token)
        need(status == wanted and body["success"] is False and body["data"] is None,
             f"Expected Profile {wanted}, received {status}")
        msg = body["message"]
        need({404: msg == f"Profile not initialized for user {uid}",
              502: msg.startswith("Profile Service request failed: "),
              503: msg == "Profile Service circuit is open"}[wanted], f"Unexpected {wanted} origin")
        need(relay.reads == visits, f"Unexpected relay visits for HTTP {wanted}")
        statuses.append(status)
        observed.append(visits)

    try:
        for visit in (1, 2, 3):
            expect(404, visit)
        relay.blocked_path = relay.read_path
        try:
            expect(502, 4)
            expect(502, 5)
            expect(503, 5)
            need(relay.blocked - before == FAILURES, "Expected only two interrupted GETs")
        finally:
            relay.blocked_path = None
        # Half-open request reaches Profile and returns its genuine business 404.
        time.sleep(OPEN_SECONDS + .3)
        expect(404, 6)
        expect(404, 7)
    finally:
        relay.read_path = None
    return dict(statuses=statuses, relayReads=observed, interruptedReads=relay.blocked - before,
                shortCircuitSkippedRelay=True, afterWindow="business 404 forwarded twice")


def _exercise(relay, record, c, report):
    require_owner(relay, record, c)
    report["phase"] = "Outbox"
    result = replay.verify(c, relay)
    need(result["result"] == "PASS" and result["run"] == record["run"]
         and result["relay"]["workerConvergedBeforeReplay"], "Outbox did not converge")
    report.update(replay=result, phase="new synthetic user")
    require_owner(relay, record, c)
    probe = replay.Probe(c)
    # Let the prior interrupted sync leave Sentinel's ten-second statistical interval.
    time.sleep(10.3)
    require_owner(relay, record, c)
    uid, token = probe.account()
    report["phase"] = "Profile read circuit"
    report["profile"] = read_circuit(relay, record["ports"]["gateway"], uid, token)
    require_owner(relay, record, c)
    need(probe.read("learning", f"SELECT COUNT(*) FROM profile_sync_outbox WHERE user_id={uid}") == (0,),
         "Read-only account unexpectedly enqueued a task")


@contextmanager
def _evidence(evidence):
    report = dict(status="incomplete", phase="ownership", failureLimit=FAILURES, openSeconds=OPEN_SECONDS,
                  profileMode="fixed")
    with archive_dir(Path(evidence)).open("x", encoding="utf-8") as out:
        try:
            yield report
            report.update(status="passed", phase="complete", seata=True, business404CountsAsFailure=False)
        except BaseException as exc:
            report["errorType"] = type(exc).__name__
            raise
        finally:
            json.dump(report, out, indent=2)


def verify_recovery(relay, record, c, evidence):
    with _evidence(evidence) as report:
        _exercise(relay, record, c, report)
    return report


def run(c, evidence):
    c = {**c, "RW_SEATA_ENABLED": "true"}
    home = local_run.runtime_home(c)
    local_run.db_settings(c)
    need(c.get("RW_SEATA_HOME"), "Missing RW_SEATA_HOME")
    need(Path(evidence).resolve() not in (home / name for name in
         ("supervisor.lock", "state.json", "state.next", "active-build")), "Reserved runtime file")
    run_id = uuid4().hex
    work = home / run_id
    need(not work.exists(), "Expected a new supervisor work directory")

    def serve():
        try:
            local_run.supervise(c, "business", run_id, home)
        except Exception:
            # The parent checks ownership, liveness and final state. Never emit process arguments.
            return

    with _evidence(evidence) as report:
        with local_run.ownership(home) as acquired:
            need(acquired, "Supervisor already active")
        report.update(run=run_id, phase="startup")
        with harness(c) as relay:
            thread = threading.Thread(target=serve)
            thread.start()
            try:
                deadline = time.monotonic() + 440
                while True:
                    record = local_run.state(home)
                    if record.get("run") == run_id and record.get("supervisorPid") == os.getpid():
                        if record.get("status") == "ready":
                            break
                        need(record.get("status") == "starting", "F6 startup failed")
                    need(thread.is_alive() and time.monotonic() < deadline, "No ready F6 supervisor")
                    time.sleep(.35)
                report["phase"] = "ownership"
                _exercise(relay, record, c, report)
                report["phase"] = "cleanup"
            finally:
                # An interrupt can arrive before supervise() creates the UUID directory.
                startup = time.monotonic() + 8
                while thread.is_alive() and not work.is_dir() and time.monotonic() < startup:
                    thread.join(.1)
                if thread.is_alive() and work.is_dir() and work.resolve() == work:
                    (work / "stop.request").touch()
                thread.join(90)
                need(not thread.is_alive(), "F6 supervisor cleanup not confirmed")
                final = local_run.state(home)
                need(final.get("run") == run_id and final.get("supervisorPid") == os.getpid(),
                     "F6 supervisor ownership changed")
                report["supervisor"] = final["status"]
                need(final["status"] == "stopped", "F6 supervisor did not stop normally")
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--evidence", type=Path, required=True)
    try:
        result = run(local_run.settings(), parser.parse_args().evidence)
    except Exception as exc:
        raise SystemExit(f"F6 incomplete ({type(exc).__name__}). Check evidence and supervisor status.") from None
    print(result["status"], "F6 Profile recovery, supervisor", result["supervisor"])
