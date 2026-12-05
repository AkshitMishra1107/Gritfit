"""Deployment import must select writable storage before constructing the app."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


class DeploymentEntryPoint(unittest.TestCase):
    def test_entrypoint_reuses_app_and_respects_explicit_database(self):
        with tempfile.TemporaryDirectory() as directory:
            database = str(Path(directory) / "deployment.sqlite")
            env = dict(os.environ, VERCEL="1", GRITFIT_DB=database)
            result = subprocess.run(
                [sys.executable, "-c", "import index, backend.app; "
                 "assert index.app is backend.app.app; "
                 "assert str(index.app.state.store.path) == __import__('os').environ['GRITFIT_DB']"],
                cwd=Path(__file__).resolve().parents[1], env=env, capture_output=True, text=True, timeout=20)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertTrue(Path(database).exists())

    def test_vercel_default_database_is_selected_before_app_import(self):
        with tempfile.TemporaryDirectory() as directory:
            env = dict(os.environ, VERCEL="1", TEST_DB=str(Path(directory) / "preview.sqlite"))
            env.pop("GRITFIT_DB", None)
            script = """
import os
from unittest.mock import patch
from backend.store import Store
temporary_store = Store(os.environ['TEST_DB'])
with patch('backend.store.Store', return_value=temporary_store) as construct:
    import index
    construct.assert_called_once_with('/tmp/gritfit.sqlite')
    assert index.app.state.store is temporary_store
"""
            result = subprocess.run([sys.executable, "-c", script],
                                    cwd=Path(__file__).resolve().parents[1], env=env,
                                    capture_output=True, text=True, timeout=20)
            self.assertEqual(result.returncode, 0, result.stderr)


if __name__ == "__main__":
    unittest.main()
