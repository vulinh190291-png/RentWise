"""No application startup, database or credentials required."""
import http.client
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import tempfile
import threading
import unittest
from pathlib import Path
from unittest.mock import patch

import local_run
import verify_learning_replay as replay


class ReplayContracts(unittest.TestCase):
    def test_checks_runtime_identity_before_creating_accounts(self):
        with tempfile.TemporaryDirectory() as home:
            c = {"RW_RUN_DIR": home, "RW_DB_SUFFIX": "review"}
            current = {"status": "ready", "mode": "business", "dbPort": 3306,
                       "dbSuffix": "review", "ports": local_run.configured_ports(c), "run": "isolated"}
            local_run.write_state(Path(home), current)
            (Path(home) / "supervisor.lock").touch()
            with self.assertRaisesRegex(RuntimeError, "supervisor"):
                replay.check_target(c)
            with patch.object(local_run, "ownership") as lock:
                lock.return_value.__enter__.return_value = False
                self.assertEqual(replay.check_target(c)["run"], "isolated")
                for x in ({"RW_DB_SUFFIX": "another"}, {"RW_DB_PORT": "3307"},
                          {"RW_GATEWAY_PORT": "12345"}, {"RW_DB_SUFFIX": ""}):
                    with self.assertRaises(RuntimeError):
                        replay.check_target({**c, **x})

    def test_original_choice_retry_cannot_return_a_different_answer_or_regrade(self):
        answer = {"answerId": 7, "caseId": 1, "correct": True, "difficulty": "EASY", "topic": "DEPOSIT_RETURN"}
        replay.same_answer(answer, answer.copy())
        for change in ({"answerId": 8}, {"correct": False}, {"caseId": 2}, {"topic": "OTHER"}):
            with self.assertRaises(RuntimeError):
                replay.same_answer(answer, {**answer, **change})

    def test_pending_is_never_success_and_synchronized_feedback_must_be_real(self):
        feedback = {"answer": {"answerId": 2, "caseId": 1, "correct": False},
                    "feedback": {"correct": False, "explanation": "test case"},
                    "updatedMastery": None, "nextTraining": None, "syncStatus": "PENDING"}
        replay.check_training(feedback, 1, pending=True)
        with self.assertRaises(RuntimeError):
            replay.check_training(feedback, 1)
        with self.assertRaises(RuntimeError):
            replay.check_training({**feedback, "syncStatus": "SYNCED"}, 1)
        with self.assertRaises(RuntimeError):
            replay.check_training({**feedback, "nextTraining": {"case": 1}}, 1, pending=True)

    def test_stale_profile_duplicate_topic_and_wrong_owner_fail(self):
        topics = [{"topic": t, "masteryScore": 70} for t in sorted(replay.TOPICS)]
        profile = {"snapshotVersion": 16, "userId": 2, "topics": topics}
        replay.check_profile(profile, 2, 16)
        for change in ({"snapshotVersion": 15}, {"userId": 3}, {"topics": topics[:4] + topics[:1]}):
            with self.assertRaises(RuntimeError):
                replay.check_profile({**profile, **change}, 2, 16)

    def test_wrong_sql_state_fails_even_if_http_succeeded(self):
        values = (10, 1, 5, 16, 16, 3, 3, 0, 2, 1, 16)
        replay.check_facts(values, 16)
        for index in range(len(values)):
            changed = list(values)
            changed[index] += 1
            with self.assertRaises(RuntimeError):
                replay.check_facts(tuple(changed), 16)
        replay.check_facts((10, 1, 0, 11, 11, 2, 1, 1, 1, 1, 10), 11, pending=True)

    def test_profile_relay_only_blocks_targeted_sync_and_resumes(self):
        forwarded = []

        class Profile(BaseHTTPRequestHandler):
            def do_POST(self):
                forwarded.append(self.rfile.read(int(self.headers["Content-Length"])))
                self.send_response(200)
                self.end_headers()
                self.wfile.write(b"{}")

            def log_message(self, *args):
                pass

        with ThreadingHTTPServer(("127.0.0.1", 0), Profile) as backend:
            thread = threading.Thread(target=backend.serve_forever, daemon=True)
            thread.start()
            c = {"RW_PROFILE_PORT": backend.server_port, "INTERNAL_API_KEY": "fixture", "RW_DB_SUFFIX": "test"}
            try:
                with replay.profile_relay(c) as relay:
                    def post(path, key="fixture", *, headers_only=False):
                        con = http.client.HTTPConnection("127.0.0.1", relay.port, timeout=4)
                        try:
                            # The relay rejects an invalid path or key before reading any body.
                            # Sending more chunks after the 403 races socket close on Windows.
                            body = None if headers_only else iter([b"{}"])
                            con.request("POST", path, body, {"X-Internal-Key": key}, encode_chunked=not headers_only)
                            with con.getresponse() as res:
                                res.read()
                                return res.status
                        finally:
                            con.close()

                    target = "/internal/profiles/2/sync"
                    self.assertEqual(post(target, "wrong", headers_only=True), 403)
                    self.assertEqual(post("/private", headers_only=True), 403)
                    self.assertEqual(forwarded, [])
                    with relay.outage(2):
                        self.assertEqual(post(target), 503)
                        self.assertEqual(post("/internal/profiles/3/sync"), 200)
                    self.assertEqual(post(target), 200)
                    self.assertEqual(forwarded, [b"{}", b"{}"])
                    self.assertEqual(relay.blocked, 1)
            finally:
                backend.shutdown()
                thread.join(3)
