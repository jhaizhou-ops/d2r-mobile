"""测试从用户资源生成私人资源包。 | Test private bundle creation from user resources."""

import hashlib
from pathlib import Path
import sys
import tempfile
import unittest
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import d2rm_private_bundle as bundle


class PrivateBundleTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        root = Path(self.tmp.name)
        self.data, self.runtime, self.output = root / "data", root / "runtime", root / "bundle.zip"
        self.data.mkdir()
        self.runtime.mkdir()
        (self.data / ".build.config").write_bytes(b"config")
        for name in bundle.PHONE_ARCHIVES:
            (self.data / name).write_bytes(name.encode())
        for name in ("out", "shaders", "overlay"):
            (self.runtime / name).mkdir()
            (self.runtime / name / "example").write_bytes(b"payload")
        (self.runtime / "derived.tsv").write_text("derived")
        (self.runtime / "pack_info.txt").write_text("PRODUCT=test\n")

    def test_build_records_hashes_and_selected_files(self):
        holes = bundle.PHONE_ARCHIVES[0] + ".holes"
        (self.data / holes).write_bytes(b"extent table")
        count, _ = bundle.build(self.data, self.runtime, self.output, "test")
        with zipfile.ZipFile(self.output) as z:
            self.assertEqual(z.read("data/" + holes), b"extent table")
            lines = z.read("manifest.tsv").decode().splitlines()
            self.assertEqual(lines[0], "D2R-BUNDLE\t1\ttest")
            self.assertEqual(len(lines) - 1, count)
            for line in lines[1:]:
                path, size, digest = line.split("\t")
                content = z.read(path)
                self.assertEqual(int(size), len(content))
                self.assertEqual(digest, hashlib.sha256(content).hexdigest())

    def test_rejects_wrong_product_and_missing_resources(self):
        with self.assertRaisesRegex(ValueError, "product"):
            bundle.build(self.data, self.runtime, self.output, "wrong")
        (self.data / bundle.PHONE_ARCHIVES[0]).unlink()
        with self.assertRaisesRegex(ValueError, "missing"):
            bundle.build(self.data, self.runtime, self.output, "test")
        self.assertFalse(self.output.exists())

    def test_rejects_secrets_and_symlinks(self):
        (self.runtime / "out" / "prod.keys").write_text("not a real key")
        with self.assertRaisesRegex(ValueError, "disallowed"):
            bundle.build(self.data, self.runtime, self.output, "test")
        (self.runtime / "out" / "prod.keys").unlink()
        (self.runtime / "out" / "link").symlink_to(self.data / ".build.config")
        with self.assertRaisesRegex(ValueError, "symlink"):
            bundle.build(self.data, self.runtime, self.output, "test")


if __name__ == "__main__":
    unittest.main()
