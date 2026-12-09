"""Offline fail-closed checks for isolated deployment orchestration."""
import os
from unittest import TestCase, mock
from types import SimpleNamespace

import verify_deployment as v


class DeploymentChecks(TestCase):
    def test_reject_remote_daemons(self):
        for host in ('tcp://127.0.0.1:2375','ssh://host','npipe:////remote/pipe/docker','unix://host/path',''):
            self.assertFalse(v.local_socket(host),host)
        for host in ('unix:///var/run/docker.sock','npipe:////./pipe/dockerDesktopLinuxEngine'):
            self.assertTrue(v.local_socket(host))

    def test_sensitive_overrides_are_not_inherited(self):
        with mock.patch.dict(os.environ,{'RW_MYSQL_ROOT':'not-for-smoke','COMPOSE_FILE':'elsewhere',
                            'COMPOSE_PROJECT_NAME':'existing','PATH':'tools'},clear=True):
            self.assertEqual(v.clean_env(),{'PATH':'tools'})

    def test_unready_engine_changes_no_resources(self):
        def respond(cmd, **kwargs):
            if cmd[0]=='git':
                return '' if 'status' in cmd else 'a'*40
            if 'context' in cmd:
                return 'default' if 'show' in cmd else 'unix:///var/run/docker.sock'
            if 'info' in cmd:
                raise RuntimeError('Engine unavailable')
            self.fail('Unexpected operation')
        with mock.patch.object(v,'run',side_effect=respond),self.assertRaisesRegex(RuntimeError,'Engine'):
            v.main()

    def test_redacts_command_output(self):
        proc=SimpleNamespace(returncode=1,stdout='',stderr='forbidden-secret')
        with mock.patch.object(v.subprocess,'run',return_value=proc),self.assertRaisesRegex(RuntimeError,'health.*exit 1') as err:
            v.run(['docker','compose','up'],env={},phase='health')
        self.assertNotIn('forbidden',str(err.exception))

    def test_ports_are_distinct(self):
        first, second = v.ports()
        self.assertNotEqual(first,second)
        self.assertTrue(all(0<int(p)<65536 for p in (first,second)))
