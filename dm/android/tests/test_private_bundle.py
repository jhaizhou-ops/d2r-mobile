"""测试安卓私人资源包校验与暂存。 | Test Android private bundle validation and staging."""

import hashlib
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import zipfile

DM = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(DM / "tools"))
import d2rm_private_bundle as bundle


class PrivateBundleTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.classes = tempfile.TemporaryDirectory()
        cls.java = str(Path(os.environ["JAVA_HOME"]) / "bin/java")
        javac = str(Path(os.environ["JAVA_HOME"]) / "bin/javac")
        subprocess.run([javac, "-d", cls.classes.name,
                        str(DM / "android/app/src/main/java/com/xiaoboluo/d2r/PrivateBundle.java"),
                        str(DM / "android/tests/PrivateBundleHarness.java")], check=True)

    @classmethod
    def tearDownClass(cls):
        cls.classes.cleanup()

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        root = Path(self.tmp.name)
        data, runtime = root / "data", root / "runtime"
        data.mkdir()
        runtime.mkdir()
        (data / ".build.config").write_bytes(b"config")
        for name in bundle.PHONE_ARCHIVES:
            (data / name).write_bytes(name.encode())
        for name in ("out", "shaders", "overlay"):
            (runtime / name).mkdir()
            (runtime / name / "example").write_bytes(b"payload")
        (runtime / "derived.tsv").write_text("derived")
        (runtime / "pack_info.txt").write_text("PRODUCT=test\n")
        self.archive, self.storage = root / "bundle.zip", root / "storage"
        self.storage.mkdir()
        bundle.build(data, runtime, self.archive, "test")

    def run_bundle(self, product="test", progress=False):
        return subprocess.run([self.java, "-cp", self.classes.name, "com.xiaoboluo.d2r.PrivateBundleHarness",
                               str(self.archive), str(self.storage), product] + (["progress"] if progress else []),
                              text=True, capture_output=True)

    def rewrite(self, change):
        with zipfile.ZipFile(self.archive) as z:
            entries = {name: z.read(name) for name in z.namelist()}
        change(entries)
        with zipfile.ZipFile(self.archive, "w") as z:
            for name, content in entries.items():
                z.writestr(name, content)

    def test_extract_relaunch_and_detect_same_size_corruption(self):
        first = self.run_bundle()
        self.assertEqual(first.returncode, 0, first.stderr)
        ready = Path(first.stdout.strip())
        second = self.run_bundle(progress=True)
        self.assertEqual(second.returncode, 0, second.stderr)
        self.assertEqual(second.stdout, first.stdout)
        self.assertIn("100", second.stderr.splitlines())
        (ready / "data/.build.config").write_bytes(b"badcfg")
        third = self.run_bundle()
        self.assertNotEqual(third.returncode, 0)
        self.assertIn("damaged", third.stderr)

    def test_wrong_product_and_corrupted_payload_fail(self):
        self.assertNotEqual(self.run_bundle("wrong").returncode, 0)
        self.rewrite(lambda e: e.__setitem__("data/.build.config", b"badcfg"))
        failed = self.run_bundle()
        self.assertNotEqual(failed.returncode, 0)
        self.assertIn("checksum", failed.stderr)
        self.assertFalse(any(p.name == ".complete" for p in self.storage.rglob("*")))

    def test_missing_resource_is_rejected_before_extraction(self):
        def remove_resource(entries):
            name = "data/17-00000002.data"
            del entries[name]
            entries["manifest.tsv"] = b"".join(
                line for line in entries["manifest.tsv"].splitlines(keepends=True)
                if not line.startswith((name + "\t").encode())
            )
        self.rewrite(remove_resource)
        failed = self.run_bundle()
        self.assertNotEqual(failed.returncode, 0)
        self.assertIn("missing required file", failed.stderr)
        self.assertFalse((self.storage / "private-bundles").exists())

    def test_traversal_and_extra_archive_entry_fail(self):
        def attack(entries):
            manifest = entries["manifest.tsv"].decode()
            manifest += "data/../escaped\t1\t" + hashlib.sha256(b"x").hexdigest() + "\n"
            entries["manifest.tsv"] = manifest.encode()
            entries["data/../escaped"] = b"x"
        self.rewrite(attack)
        failed = self.run_bundle()
        self.assertNotEqual(failed.returncode, 0)
        self.assertFalse((self.storage / "escaped").exists())

    def test_refuses_symlinked_bundle_directory(self):
        elsewhere = Path(self.tmp.name) / "elsewhere"
        elsewhere.mkdir()
        (self.storage / "private-bundles").symlink_to(elsewhere)
        failed = self.run_bundle()
        self.assertNotEqual(failed.returncode, 0)
        self.assertIn("symlink", failed.stderr)
        self.assertEqual(list(elsewhere.iterdir()), [])

    def test_rejects_oversized_completion_marker(self):
        first = self.run_bundle()
        self.assertEqual(first.returncode, 0, first.stderr)
        (Path(first.stdout.strip()) / ".complete").write_bytes(b"x" * 4096)
        failed = self.run_bundle()
        self.assertNotEqual(failed.returncode, 0)
        self.assertIn("damaged", failed.stderr)


if __name__ == "__main__":
    unittest.main()
