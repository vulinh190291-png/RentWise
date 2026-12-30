"""Offline checks. No downloads, database, Java process or credentials."""
import hashlib
import io
import socket
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from types import SimpleNamespace

from seata import _Coordinator, coordinator, event_from, require_listener, validate_home
from seata.prepare import restrict, verify


class SeataLaunchTest(unittest.TestCase):
    def test_server_startup_message_from_250(self):
        stream = io.BytesIO(b"RentWise loopback guard verified\n"
                            b"INFO org.apache.seata.server.Server seata server started in 321 millSeconds\n")
        tc = _Coordinator(SimpleNamespace(pid=1, stdout=stream, poll=lambda: None), 19091)
        log = io.StringIO()
        tc.drain(log)
        with patch("seata._listeners", return_value=["127.0.0.1:19091"]):
            tc.wait_ready(0)
        self.assertEqual(log.getvalue(), "")

    def test_only_loopback_on_selected_port(self):
        require_listener(["127.0.0.1:18991"], 18991)
        for listeners in ([], ["0.0.0.0:18991"], ["127.0.0.1:18991", "0.0.0.0:9898"],
                          ["[::]:18991"], ["127.0.0.1:18081"]):
            with self.assertRaises(RuntimeError):
                require_listener(listeners, 18991)

    def test_fail_before_launch(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            with patch("subprocess.Popen") as launch:
                for port in (0, 65536, -1):
                    with self.assertRaises(RuntimeError), coordinator(port, root, root):
                        self.fail("Invalid port should not launch")
                with self.assertRaises(RuntimeError):
                    validate_home(root)
                with socket.socket() as sock:
                    sock.bind(("127.0.0.1", 0))
                    with self.assertRaisesRegex(RuntimeError, "port"), coordinator(sock.getsockname()[1], root, root):
                        self.fail("Busy port should not launch")
                launch.assert_not_called()

    def test_authentic_inputs_and_fail_closed_bind_restriction(self):
        with tempfile.TemporaryDirectory() as tmp:
            f = Path(tmp) / "archive"
            f.write_bytes(b"fixture")
            verify(f, hashlib.sha256(b"fixture").hexdigest())
            with self.assertRaisesRegex(RuntimeError, "digest"):
                verify(f, "0"*64)
        original = ".localAddress(new InetSocketAddress(port))\nthis.serverBootstrap.bind(port).sync();"
        self.assertEqual(restrict(original).count('new InetSocketAddress("127.0.0.1", port)'), 2)
        for malformed in ("", original * 2, original.splitlines()[1]):
            with self.assertRaises(RuntimeError):
                restrict(malformed)

    def test_log_selects_only_evidence_fields(self):
        # TC may encode a non-listener interface in an XID. RFC 5737 test address.
        xid = "192.0.2.1:18991:4181610"
        digest = hashlib.sha256(xid.encode()).hexdigest()[:16]
        for msg, kind in [
            ("Begin new global transaction applicationId: demo,timeout:30000,xid:", "BEGIN"),
            ("Committing global transaction is successfully done, xid = ", "COMMITTED"),
            ("Rollback global transaction successfully, xid = ", "ROLLED_BACK"),
            ("Commit branch transaction successfully, xid = ", "COMMIT_BRANCH"),
            ("Rollback branch transaction successfully, xid = ", "ROLLBACK_BRANCH"),
        ]:
            actual = event_from(msg+xid+" branchId = 3939,private")
            self.assertEqual(actual["event"], kind)
            self.assertEqual(actual["xidHash"], digest)
            self.assertNotIn(xid, str(actual))
            self.assertNotIn("private", str(actual))
        self.assertEqual(event_from("Rollback global transaction successfully, xid = "+xid+".")["xidHash"],
                         digest)
        for schema,role in (("training","learning"),("profile","profile")):
            actual = event_from("Register branch successfully, xid = "+xid
                        +", branchId = 199, resourceId = jdbc:mysql://localhost:3306/rentwise_"
                        +schema+"_test_private ,lockKeys = private")
            self.assertEqual(actual,dict(event="REGISTER", xidHash=digest,
                branchHash=hashlib.sha256(b"199").hexdigest()[:16],role=role))
        self.assertIsNone(event_from("Rollback branch transaction fail and will retry, xid = "+xid))
        self.assertIsNone(event_from("Server started, label=private"))
