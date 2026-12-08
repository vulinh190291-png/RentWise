import json
import tempfile
import unittest
from pathlib import Path

import release_images as release


class ImageEvidenceTests(unittest.TestCase):
    sha = '1' * 40
    image_id = 'sha256:' + '2' * 64

    def inspect(self, revision=None, external=False):
        return (self.image_id + '\nlinux/amd64\n' + json.dumps(None if external else revision)
                + '\n' + json.dumps(['mysql@sha256:' + '3' * 64] if external else []))

    def test_local_labels_and_identity(self):
        info = release.identity(self.inspect(self.sha), self.sha)
        self.assertEqual(info['id'], self.image_id)
        self.assertEqual(info['platform'], 'linux/amd64')
        with self.assertRaises(ValueError):
            release.identity(self.inspect('unknown'), self.sha)
        with self.assertRaises(ValueError):
            release.identity(self.inspect(external=True).replace(self.image_id, 'mysql:8'), None)

    def test_external_digest_required(self):
        self.assertEqual(len(release.identity(self.inspect(external=True), None)['digests']), 1)
        with self.assertRaises(ValueError):
            release.identity(self.inspect(self.sha), None)

    def test_manifest_not_overwritten_and_drift_refused(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / 'manifest.json'
            release.save(p, {'a': 1})
            with self.assertRaises(FileExistsError):
                release.save(p, {'a': 2})
            self.assertTrue(release.matches(p, {'a': 1}))
            self.assertFalse(release.matches(p, {'a': 3}))

    def test_reject_missing_or_wrong_application_tag(self):
        expected = release.app_refs('rw', self.sha, True)
        self.assertIn('rw-learning:' + self.sha + '-tracing', expected)
        self.assertIn('rw-frontend:' + self.sha, expected)
        with self.assertRaises(ValueError):
            release.validate_refs(expected - {'rw-frontend:' + self.sha}, expected)
        with self.assertRaises(ValueError):
            release.validate_refs(expected | {'mysql:latest'}, expected)
