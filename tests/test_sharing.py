import hashlib
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from scripts.share_demo import isolated_environment, verify_download


class DemoSharing(unittest.TestCase):
    def test_sharing_uses_separate_database_and_strips_provider_configuration(self):
        original = {'GRITFIT_DB': 'personal.sqlite', 'GRITFIT_ENABLE_EXTERNAL': 'true',
                    'GRITFIT_ADMIN_USER_IDS': 'private-admin', 'GNANI_API_KEY': 'secret',
                    'TWILIO_AUTH_TOKEN': 'secret', 'OLLAMA_MODEL': 'private-model',
                    'TUNNEL_TOKEN': 'private-tunnel', 'PATH': 'keep'}
        with tempfile.TemporaryDirectory() as directory, patch.dict(os.environ, original, clear=True):
            env = isolated_environment(directory)
            self.assertEqual(env['GRITFIT_DB'], str(Path(directory) / 'demo.sqlite'))
            self.assertEqual(env['GRITFIT_ENABLE_EXTERNAL'], 'false')
            self.assertEqual(env['PATH'], 'keep')
            self.assertNotIn('GRITFIT_ADMIN_USER_IDS', env)
            self.assertNotIn('GNANI_API_KEY', env)
            self.assertNotIn('TWILIO_AUTH_TOKEN', env)
            self.assertNotIn('OLLAMA_MODEL', env)
            self.assertNotIn('TUNNEL_TOKEN', env)
        self.assertEqual(original['GRITFIT_DB'], 'personal.sqlite')

    def test_download_requires_matching_official_sha256(self):
        content = b'official binary fixture'
        verify_download(content, 'sha256:' + hashlib.sha256(content).hexdigest())
        with self.assertRaises(RuntimeError):
            verify_download(content + b'tampered', 'sha256:' + hashlib.sha256(content).hexdigest())
        with self.assertRaises(RuntimeError):
            verify_download(content, None)


if __name__ == '__main__':
    unittest.main()
