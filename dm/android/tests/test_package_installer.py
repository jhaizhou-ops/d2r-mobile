#!/usr/bin/env python3
"""测试发布安装器打包。 | Test release installer packaging."""
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import zipfile


SCRIPT = Path(__file__).resolve().parents[1] / "tools" / "package_installer.py"
spec = importlib.util.spec_from_file_location("package_installer", SCRIPT)
package_installer = importlib.util.module_from_spec(spec)
spec.loader.exec_module(package_installer)


class PackagingTests(unittest.TestCase):
    def test_bundle_uses_committed_source_and_pins_release(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            repo = root / "repo"
            repo.mkdir()
            subprocess.run(["git", "init", "-q", str(repo)], check=True)
            for name, value in (("dm/PRODUCT", "test-product\n"),):
                path = repo / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(value)
            source = SCRIPT.parents[3]
            for name in ("dm/tools/android_installer.py", "dm/tools/android_device.py",
                         "dm/tools/extract_game.py", "install-android-release.py"):
                path = repo / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes((source / name).read_bytes())
            subprocess.run(["git", "-C", str(repo), "add", "."], check=True)
            subprocess.run(["git", "-C", str(repo), "-c", "user.name=Test",
                            "-c", "user.email=test@example.invalid", "commit", "-q", "-m", "test",
                            "-m", "Co-authored-by: Copilot <223556219+Copilot@users.noreply.github.com>"], check=True)
            (repo / "dm/PRODUCT").write_text("uncommitted\n")
            one, two = root / "one.zip", root / "two.zip"
            release = {"id": 42, "tag_name": "v1",
                       "assets": [{"name": name, "digest": "sha256:" + "a" * 64}
                                  for name in ("D2RMobile-android.apk", "D2RMobile-shell-build-input.zip")]}
            package_installer.package(repo, one, "v1", "42", release)
            package_installer.package(repo, two, "v1", "42", release)
            self.assertEqual(one.read_bytes(), two.read_bytes())
            with zipfile.ZipFile(one) as archive:
                pin = json.loads(archive.read("release-pin.json"))
                self.assertEqual(pin["tag"], "v1")
                self.assertEqual(pin["release_id"], 42)
                self.assertEqual(pin["product"], "test-product")
                self.assertEqual(archive.read("dm/PRODUCT"), b"test-product\n")
                archive.extractall(root / "unpacked")
            run = subprocess.run([sys.executable, str(root / "unpacked/install-android-release.py"), "--help"],
                                 stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            self.assertEqual(run.returncode, 0, run.stderr.decode())
            with self.assertRaises(FileExistsError):
                package_installer.package(repo, one, "v1", "42", release)


if __name__ == "__main__":
    unittest.main()
