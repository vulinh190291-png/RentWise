"""F4 operator boundaries. No servers, ports or external credentials needed."""
import unittest
from pathlib import Path
from unittest.mock import patch

import nacos_lab as lab


class LocalNacosTests(unittest.TestCase):
    def setUp(self):
        self.run = lab.Lab(18848, 'RENTWISE_T09_0123456789ab', 100, Path('unused'))
        self.record = dict(status='ready', mode='demo', ports={'gateway': 8780}, children={'gateway': 101})
        self.current = None
        self.writes = []

    def test_no_reserved_or_invalid_targets(self):
        for port in (8848, 9000, 65000):
            with self.assertRaises(RuntimeError):
                lab.validate(port, self.run.group)
        for name in ('DEFAULT_GROUP', 'RENTWISE_LOCAL_DEMO', '../other', self.run.group + '\n'):
            with self.assertRaises(RuntimeError):
                lab.validate(18848, name)

    def test_listener_owner_and_loopback_only(self):
        rows = b'TCP 127.0.0.1:18848 0.0.0.0:0 LISTENING 100\nTCP 127.0.0.1:10000 127.0.0.1:123 ESTABLISHED 100\n'
        self.assertEqual(lab.parse_listeners(rows, 100), {18848})
        for bad in (b'0.0.0.0:18848', b'[::]:18848'):
            with self.assertRaises(RuntimeError):
                lab.parse_listeners(rows.replace(b'127.0.0.1:18848', bad), 100)

    def config(self, run, method):
        if method == 'GET':
            return self.current
        self.writes.append(method)
        self.current = '37' if method == 'POST' else None

    def check(self, observed):
        with (patch.object(lab, 'validate_owner'), patch.object(lab, 'validate_live'), patch.object(lab, 'directory', side_effect=observed),
              patch.object(lab, 'config', side_effect=self.config), patch.object(lab.time, 'sleep')):
            return lab.verify_refresh(self.run, self.record)

    def test_new_group_only(self):
        self.current = '37'
        with self.assertRaisesRegex(RuntimeError, 'already exists'):
            self.check([])
        self.assertFalse(self.writes)

    def test_cleanup_and_same_pid(self):
        data = self.check([(0, 'a'), (37, 'a'), (0, 'a')])
        self.assertEqual(data['maxAge'], [0, 37, 0])
        self.assertEqual(data['gatewayPid'], 101)
        self.assertEqual(self.writes, ['POST', 'DELETE'])

    def test_business_response_changed_cleanup_still_runs(self):
        with self.assertRaisesRegex(RuntimeError, 'changed'):
            self.check([(0, 'a'), (37, 'b')])
        self.assertEqual(self.writes, ['POST', 'DELETE'])

    def test_unexpected_configuration_not_deleted(self):
        self.current = '123'
        with patch.object(lab, 'config', side_effect=self.config):
            with self.assertRaisesRegex(RuntimeError, 'unexpected'):
                lab.restore_config(self.run)
        self.assertFalse(self.writes)


if __name__ == '__main__':
    unittest.main()
