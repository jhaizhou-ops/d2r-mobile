"""测试私人资源包部署时的覆盖保护。 | Test overwrite protection when deploying private bundles."""

import contextlib
import importlib.util
import io
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

TOOL = Path(__file__).resolve().parents[1] / "tools" / "deploy_private_bundle.py"
spec = importlib.util.spec_from_file_location("deploy_private_bundle", TOOL)
deploy = importlib.util.module_from_spec(spec)
spec.loader.exec_module(deploy)


class DeployTest(unittest.TestCase):
    def test_existing_bundle_is_refused_before_install(self):
        with tempfile.TemporaryDirectory() as tmp:
            apk = Path(tmp) / "app.apk"
            bundle = Path(tmp) / "bundle.zip"
            apk.touch()
            bundle.touch()
            args = ["deploy", "--serial", "device", "--package", "com.example.app",
                    "--aapt", "aapt", "--apk", str(apk), "--bundle", str(bundle)]

            def run(command, **kwargs):
                if command[-1].endswith(".part"):
                    return subprocess.CompletedProcess(command, 1)
                if command[-1].endswith("d2r-data.zip"):
                    return subprocess.CompletedProcess(command, 0)
                self.fail(f"unexpected side effect: {command}")

            with patch.object(sys, "argv", args), \
                 patch.object(deploy.subprocess, "check_output", return_value="package: name='com.example.app'"), \
                 patch.object(deploy.subprocess, "run", side_effect=run), \
                 contextlib.redirect_stderr(io.StringIO()) as errors:
                self.assertEqual(deploy.main(), 1)
            self.assertIn("refusing to overwrite", errors.getvalue())


if __name__ == "__main__":
    unittest.main()
