"""Pure F6 tests. No services or databases are used."""
from contextlib import nullcontext
import json
import os
from pathlib import Path
import tempfile
import time
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import verify_profile_recovery as recovery


class RecoveryTests(unittest.TestCase):
    def setUp(self):
        self.relay = SimpleNamespace(blocked_path=None, blocked=1)

    def simulated(self, statuses, extra_visit=False):
        responses = iter(statuses)
        observed = []

        def get(port, path, token):
            status = next(responses)
            observed.append(status)
            if status != 503 or extra_visit:
                self.relay.reads += 1
                if self.relay.blocked_path:
                    self.relay.blocked += 1
            msg = {404: "Profile not initialized for user 9", 502: "Profile Service request failed: Test",
                   503: "Profile Service circuit is open"}[status]
            return status, {}, {"success": False, "data": None, "message": msg}

        with patch.object(recovery, "get", get), patch.object(recovery.time, "sleep"):
            result = recovery.read_circuit(self.relay, 1234, 9, "fixture")
        self.assertEqual(observed, statuses)
        return result

    def test_real_downstream_attempts_required(self):
        replies = [404] * 3 + [502, 502, 503, 404, 404]
        result = self.simulated(replies)
        self.assertEqual(result["statuses"], replies)
        self.assertEqual(result["relayReads"], [1, 2, 3, 4, 5, 5, 6, 7])
        self.assertEqual(result["interruptedReads"], 2)
        self.assertIsNone(self.relay.blocked_path)
        self.assertIsNone(self.relay.read_path)

    def test_service_503_is_not_an_open_breaker(self):
        with self.assertRaisesRegex(RuntimeError, "relay"):
            self.simulated([404] * 3 + [502, 502, 503, 404, 404], extra_visit=True)
        self.assertIsNone(self.relay.blocked_path)

    def test_mid_check_failure_restores_relay(self):
        with self.assertRaises(RuntimeError):
            self.simulated([404, 404, 404, 502, 503])
        self.assertIsNone(self.relay.blocked_path)
        self.assertIsNone(self.relay.read_path)

    def test_refuses_unowned_supervisor(self):
        with patch.object(recovery.replay, "check_target", return_value={"mode": "business", "supervisorPid": -1}):
            with self.assertRaises(RuntimeError):
                recovery.require_owner(self.relay, {}, {})

    def test_no_seata_or_unspecified_schema_never_installs_relay(self):
        for c in ({"RW_DB_SUFFIX": "fixture"}, {"RW_SEATA_ENABLED": "true"}):
            with patch.object(recovery.replay, "profile_relay") as start:
                with self.assertRaises(RuntimeError), recovery.harness(c):
                    self.fail("Relay enabled")
                start.assert_not_called()

    def test_only_owned_learning_process_receives_ephemeral_settings(self):
        c = dict(RW_DB_SUFFIX="fixture", RW_SEATA_ENABLED="true", DB_USERNAME="fixture",
                 DB_PASSWORD="fixture", INTERNAL_API_KEY="fixture", JWT_SECRET="fixture")
        local = recovery.local_run
        ports = local.configured_ports(c)
        original = local.role_config
        handler = SimpleNamespace(do_GET=None)
        fake = SimpleNamespace(RequestHandlerClass=handler, url="http://127.0.0.1:12345")
        with patch.object(recovery.replay, "profile_relay", return_value=nullcontext(fake)):
            with recovery.harness(c):
                with self.assertRaises(RuntimeError):
                    local.role_config(c, "learning", ports, True)
                self.assertEqual(local.role_config(c, "gateway", ports, False), original(c, "gateway", ports, False))
                env, _ = local.role_config(c, "learning", ports, False)
                self.assertEqual((env["PROFILE_SERVICE_URL"], env["SENTINEL_ENABLED"],
                                  env["SENTINEL_PROFILE_FAILURE_LIMIT"], env["SENTINEL_PROFILE_OPEN_SECONDS"]),
                                 (fake.url, "true", "2", "3"))
                with self.assertRaises(RuntimeError):
                    local.role_config(c, "learning", ports, False)
        self.assertIs(local.role_config, original)
        self.assertIsNone(handler.do_GET)
        self.assertEqual(original(c, "learning", ports, False)[0]["SENTINEL_ENABLED"], "false")


class CommandTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name)
        self.home = self.path / "runtime"
        self.config = dict(RW_DB_SUFFIX="fixture", RW_RUN_DIR=str(self.home), RW_SEATA_HOME="fixture")
        self.evidence = self.path / "result.json"

    def supervise(self, c, mode, run_id, home):
        self.assertEqual((c["RW_SEATA_ENABLED"], mode), ("true", "business"))
        work = home / run_id
        work.mkdir()
        state = dict(run=run_id, status="ready", supervisorPid=os.getpid(), mode=mode)
        recovery.local_run.write_state(home, state)
        deadline = time.monotonic() + 5
        while not (work / "stop.request").exists():
            if time.monotonic() > deadline:
                raise RuntimeError("No stop request")
            time.sleep(.01)
        recovery.local_run.write_state(home, {**state, "status": "stopped"})

    def test_only_own_stop_and_pass_after_stopped(self):
        other = self.home / "unrelated"
        other.mkdir(parents=True)
        with patch.object(recovery, "harness", return_value=nullcontext(None)), \
             patch.object(recovery.local_run, "supervise", self.supervise), \
             patch.object(recovery, "_exercise") as probe:
            report = recovery.run(self.config, self.evidence)
        probe.assert_called_once()
        self.assertEqual(report["status"], "passed")
        self.assertEqual(report["supervisor"], "stopped")
        self.assertFalse((other / "stop.request").exists())
        self.assertEqual(json.loads(self.evidence.read_text()), report)

    def test_failure_preserved_without_credentials_and_owned_children_stopped(self):
        with patch.object(recovery, "harness", return_value=nullcontext(None)), \
             patch.object(recovery.local_run, "supervise", self.supervise), \
             patch.object(recovery, "_exercise", side_effect=RuntimeError("sensitive-test-value")):
            with self.assertRaises(RuntimeError):
                recovery.run(self.config, self.evidence)
        result = self.evidence.read_text()
        self.assertNotIn("sensitive-test-value", result)
        self.assertEqual(json.loads(result)["status"], "incomplete")
        self.assertEqual(json.loads(result)["supervisor"], "stopped")

    def test_reuse_or_busy_supervisor_refused_before_harness(self):
        with patch.object(recovery, "harness") as harness:
            self.evidence.write_text("keep")
            with self.assertRaises(FileExistsError):
                recovery.run(self.config, self.evidence)
            self.assertEqual(self.evidence.read_text(), "keep")
            with patch.object(recovery.local_run, "ownership", return_value=nullcontext(False)):
                with self.assertRaises(RuntimeError):
                    recovery.run(self.config, self.path / "other.json")
            harness.assert_not_called()


if __name__ == "__main__":
    unittest.main()
