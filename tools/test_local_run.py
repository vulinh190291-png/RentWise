"""Isolated tests for config, port preflight, and ownership of the local launcher."""
import os
import threading
import time
from contextlib import ExitStack, contextmanager
from unittest.mock import patch
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import unittest

import local_run as run

class LocalRunTest(unittest.TestCase):
    def setUp(self):
        self.c = {"RW_DB_SUFFIX":"delivery", "DB_PASSWORD":"fixture-learning", "PROFILE_DB_PASSWORD":"fixture-profile",
                  "CONTENT_DB_PASSWORD":"fixture-content", "INTERNAL_API_KEY":"fixture-internal", "JWT_SECRET":"j" * 32,
                  **{k + "_USERNAME":"fixture" for k, _ in run.DB_KEYS.values()}}
        self.ports = run.configured_ports(self.c)

    def test_collector_uses_native_agent_without_otel_infrastructure_rules(self):
        with patch.object(run.sky, "java") as java, patch.object(run.sky, "ready") as ready:
            with run.sky.collector(Path("oap"), Path("work"), {}):
                env = java.call_args.args[-1]
                self.assertEqual(env.get("SW_OTEL_RECEIVER"), "-")
                self.assertNotEqual(env.get("SW_RECEIVER_TRACE"), "-")
                self.assertNotEqual(env.get("SW_RECEIVER_REGISTER"), "-")
                self.assertEqual(ready.call_args.args[1], 12800)

    def test_business_uses_existing_routes_and_separates_secrets(self):
        p, _ = run.role_config(self.c, "profile", self.ports, False)
        g, args = run.role_config(self.c, "gateway", self.ports, False)
        learn, _ = run.role_config(self.c, "learning", self.ports, False)
        self.assertIn("/rentwise_profile_test_delivery?", p["PROFILE_DB_URL"])
        self.assertNotIn("DB_PASSWORD", p)
        self.assertNotIn("JWT_SECRET", p)
        self.assertNotIn("INTERNAL_API_KEY", g)
        self.assertEqual(g["NACOS_ENABLED"], "false")
        self.assertEqual(learn["PROFILE_CLIENT_MODE"], "fixed")
        self.assertIn(f"instances.training-service[0].uri=http://127.0.0.1:{self.ports['learning']}", args[1])

    def test_map_proxy_isolated_and_bound_to_selected_frontend(self):
        c = dict(self.c, AMAP_WEB_KEY=' public ', AMAP_SECURITY_JS_CODE=' private ', RW_FRONTEND_PORT='5317')
        env = run.map_environment(c, run.configured_ports(c))
        self.assertEqual(env['AMAP_SECURITY_JS_CODE'], 'private')
        self.assertEqual(env['AMAP_WEB_KEY'], 'public')
        self.assertEqual(env['RW_MAP_ORIGINS'], 'http://127.0.0.1:5317')
        self.assertNotIn('JWT_SECRET', env)
        self.assertNotIn('DB_PASSWORD', env)
        self.assertNotIn('AMAP_SECURITY_JS_CODE', run.role_config(c, 'learning', self.ports, False)[0])
        self.assertNotIn('AMAP_SECURITY_JS_CODE', run.map_environment(self.c, self.ports))
        self.assertEqual(run.configured_ports(c)['map'], 5175)
        with self.assertRaises(RuntimeError):
            run.configured_ports(dict(c, RW_MAP_PORT='5317'))

    def test_demo_discovery_and_config(self):
        g, args = run.role_config(self.c, "gateway", self.ports, True)
        l, _ = run.role_config(self.c, "learning", self.ports, True)
        self.assertEqual(args, [])
        self.assertEqual(g["NACOS_CONFIG_ENABLED"], "true")
        self.assertEqual(l["SENTINEL_ENABLED"], "true")
        self.assertEqual(l["PROFILE_CLIENT_MODE"], "discovery")

    def test_archive_is_explicit_and_only_the_two_participants_receive_it(self):
        self.assertFalse(run.archive_port(self.c, self.ports, False))
        self.assertEqual(run.archive_port(self.c, self.ports, True), 18991)
        for value in ('invalid', '80899', '5179', '0'):
            with self.assertRaises(RuntimeError):
                run.archive_port(dict(self.c, RW_SEATA_PORT=value), self.ports, True)
        c = dict(self.c, RW_SEATA_ENABLED='true', RW_SEATA_PORT='19127')
        for role in run.NAMES:
            env, _ = run.role_config(c, role, self.ports, False)
            if role in ('learning', 'profile'):
                self.assertEqual(env['RW_SEATA_PORT'], '19127')
                self.assertEqual(env['RW_SEATA_ENABLED'], 'true')
            else:
                self.assertNotIn('RW_SEATA_PORT', env)
                self.assertNotIn('RW_SEATA_ENABLED', env)
        with self.assertRaises(RuntimeError):
            run.archive_port(dict(c, RW_SEATA_ENABLED='false'), self.ports, True)

    def test_checks_new_schema_on_both_participants(self):
        # Schema preflight is exercised before npm ci on a fresh checkout.
        with tempfile.TemporaryDirectory() as tmp, patch.object(run, "ROOT", Path(tmp)), \
                patch.object(run.shutil, "which", return_value="fixture"), \
                patch.object(run, "require_port_free"), patch.object(run, "mysql_check") as db, \
                patch.object(run, "applications"):
            vite = Path(tmp) / "frontend/node_modules/vite/bin/vite.js"
            vite.parent.mkdir(parents=True)
            vite.touch()
            run.check(self.c, self.ports, False)
        self.assertIn("2,3,4,5", db.call_args_list[0].args[-1])
        self.assertIn("1,2", db.call_args_list[1].args[-1])

    def test_invalid_schema_and_ports_fail_closed(self):
        with self.assertRaises(RuntimeError):
            run.db_settings({"RW_DB_SUFFIX":"legacy/schema"})
        with self.assertRaises(RuntimeError):
            run.configured_ports({"RW_CONTENT_PORT":str(self.ports["gateway"])})
        with socket.socket() as listener:
            listener.bind(("127.0.0.1", 0))
            listener.listen()
            with self.assertRaises(RuntimeError):
                run.require_port_free(listener.getsockname()[1])

    def test_separate_process_lock_and_offline_stop(self):
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp)
            cmd = [sys.executable, "-B", "-c",
                   "from pathlib import Path; import sys,local_run as r;"
                   "\nwith r.ownership(Path(sys.argv[1])) as acquired: print(int(acquired))", tmp]
            with run.ownership(home) as acquired:
                self.assertTrue(acquired)
                self.assertEqual(subprocess.check_output(cmd, cwd=Path(run.__file__).parent, text=True).strip(), "0")
            self.assertEqual(subprocess.check_output(cmd, cwd=Path(run.__file__).parent, text=True).strip(), "1")
            # Historic PIDs are evidence only. No signal, terminate or kill by PID on stop.
            run.write_state(home, {"run":"historic", "supervisorPid":os.getpid(), "status":"ready"})
            self.assertEqual(run.control("stop", "business", {"RW_RUN_DIR":tmp}), 1)
            self.assertFalse((home / "historic/stop.request").exists())

    def test_status_during_atomic_replace_never_invents_an_offline_state(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(run.time, "sleep"):
            home = Path(tmp)
            self.assertEqual(run.state(home), {})
            run.write_state(home, {"status":"ready"})
            with patch.object(Path, "read_text", side_effect=[PermissionError(), '{"status":"ready"}']):
                self.assertEqual(run.state(home), {"status":"ready"})
            with patch.object(Path, "read_text", side_effect=PermissionError()) as read:
                with self.assertRaises(PermissionError):
                    run.state(home)
                self.assertEqual(read.call_count, 4)
            with patch.object(Path, "read_text", return_value="invalid"):
                with self.assertRaises(ValueError):
                    run.state(home)

    def test_supervisor_stops_only_its_owned_children(self):
        # Real child process handles, fixture readiness; no Java, database or network.
        with tempfile.TemporaryDirectory() as tmp, ExitStack() as stack:
            home = Path(tmp)
            c = {**self.c, "RW_RUN_DIR":tmp}
            spawn = subprocess.Popen
            def sleeper():
                return spawn([sys.executable, "-c", "import time; time.sleep(60)"])
            unrelated = sleeper()
            stack.callback(unrelated.wait)
            stack.callback(unrelated.terminate)
            owned = []
            @contextmanager
            def fixture_java(name, args, directory, env, extra):
                (directory / (name + ".log")).write_bytes(b"Started Fixture in 1 seconds")
                proc = sleeper()
                owned.append(proc)
                try:
                    yield proc
                finally:
                    proc.terminate()
                    proc.wait(timeout=5)
            def fixture_front(*args, **kwargs):
                self.assertEqual(args[0][0], "node")
                proc = sleeper()
                owned.append(proc)
                return proc
            def page(url):
                if url.endswith("/map-local/health"):
                    return 200, b'{"configured":false}'
                if url.endswith("/api/content/cities"):
                    return 200, b"[1,2,3,4,5,6,7,8]"
                return (401, b"") if url.endswith("/api/users/me") else (200, b"/src/main.ts")
            stack.enter_context(patch.object(run, "check", return_value={k:k for k in run.NAMES}))
            stack.enter_context(patch.object(run.sky, "java", side_effect=fixture_java))
            stack.enter_context(patch.object(run.probes, "call", side_effect=page))
            stack.enter_context(patch.object(run.subprocess, "Popen", side_effect=fixture_front))
            thread = threading.Thread(target=run.supervise, args=(c, "business", "fixture", home))
            thread.start()
            try:
                deadline = time.monotonic() + 10
                while run.state(home).get("status") != "ready" and thread.is_alive() and time.monotonic() < deadline:
                    time.sleep(.05)
                self.assertEqual(run.state(home)["status"], "ready")
                self.assertEqual(run.control("stop", "business", c), 0)
                self.assertEqual(len(owned), 6)
                self.assertFalse(run.state(home)["mapConfigured"])
                self.assertEqual(run.state(home)["dbSuffix"], "delivery")
                self.assertTrue(all(p.poll() is not None for p in owned))
                self.assertIsNone(unrelated.poll())
                self.assertEqual(run.state(home)["status"], "stopped")
            finally:
                (home / "fixture/stop.request").touch()
                thread.join(8)

if __name__ == "__main__":
    unittest.main()
