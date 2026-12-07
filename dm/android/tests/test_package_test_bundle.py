#!/usr/bin/env python3
"""测试本地测试包打包。 | Test local test bundle packaging."""
import importlib.util
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import zipfile


ROOT = Path(__file__).resolve().parents[3]
spec = importlib.util.spec_from_file_location("package_test_bundle",
                                             ROOT / "dm/android/tools/package_test_bundle.py")
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
import android_installer


class TestBundleTests(unittest.TestCase):
    def test_bundle_contains_matching_source_and_starts_without_checkout(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source = root / "source"
            for name in ("dm/tools/android_installer.py", "dm/tools/android_device.py",
                         "dm/tools/extract_game.py", "dm/third_party/README.md"):
                target = source / name
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes((ROOT / name).read_bytes())
            (source / "dm/PRODUCT").write_text("product-r1\n")
            apk = root / "app.apk"
            with zipfile.ZipFile(apk, "w") as archive:
                archive.writestr("classes.dex", b"product-r1\0")
            shell = root / "shell.zip"
            shell.write_bytes(b"shell")
            output = root / "bundle.zip"
            module.package(source, apk, shell, output, "a" * 40)
            with zipfile.ZipFile(output) as archive:
                archive.extractall(root / "unpacked")
                self.assertNotIn("prod.keys", archive.namelist())
            bundle = root / "unpacked"
            android_installer.verify_bundle(bundle)
            result = subprocess.run([sys.executable, str(bundle / "install-android-bundle.py"), "--help"],
                                    stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            self.assertEqual(result.returncode, 0, result.stderr.decode())
            (source / "dm/private.nsp").touch()
            with self.assertRaisesRegex(ValueError, "private or generated"):
                module.package(source, apk, shell, root / "bad.zip", "a" * 40)
            (source / "dm/private.nsp").unlink()
            (source / "dm/local.env").write_text("private configuration")
            with self.assertRaisesRegex(ValueError, "Untracked file"):
                module.package(source, apk, shell, root / "bad-env.zip", "a" * 40)


if __name__ == "__main__":
    unittest.main()
