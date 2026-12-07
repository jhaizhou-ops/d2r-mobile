#!/usr/bin/env python3
"""测试隔离的安卓壳 APK 构建。 | Test isolated Android shell APK builds."""
import importlib.util
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest import mock
import zipfile


SCRIPT = Path(__file__).resolve().parents[1] / "tools" / "shell_apk.py"
spec = importlib.util.spec_from_file_location("shell_apk", SCRIPT)
shell_apk = importlib.util.module_from_spec(spec)
spec.loader.exec_module(shell_apk)


class ShellApkTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)

    def test_copy_source_includes_worktree_and_rejects_generated_headers(self):
        source = self.root / "source"
        target = self.root / "target"
        file = source / "dm" / "android" / "example.txt"
        file.parent.mkdir(parents=True)
        file.write_text("local changes")
        git = subprocess.CompletedProcess([], 0, b"dm/android/example.txt\0")
        with mock.patch.object(shell_apk.subprocess, "run", return_value=git):
            shell_apk.copy_source(source, target)
        self.assertEqual((target / "dm/android/example.txt").read_text(), "local changes")
        generated = source / "dm/host/dm_hud_exp.h"
        generated.parent.mkdir()
        generated.write_text("generated")
        git.stdout = b"dm/host/dm_hud_exp.h\0"
        with mock.patch.object(shell_apk.subprocess, "run", return_value=git):
            with self.assertRaisesRegex(ValueError, "shadow"):
                shell_apk.copy_source(source, self.root / "other")

    def test_apk_rejects_derived_data_and_unexpected_assets(self):
        derived = self.root / "derived.tsv"
        derived.write_text("".join(
            "VTROW\t1\t2\t3\t4\t5\t6\tgame-key-%03d\tgame-icon-%03d\n" % (i, i)
            for i in range(60)
        ))
        apk = self.root / "test.apk"

        def make_apk(library, extra=None):
            with zipfile.ZipFile(apk, "w") as archive:
                archive.writestr("lib/arm64-v8a/libdm.so", library)
                if extra:
                    archive.writestr(extra, b"content")

        missing = subprocess.CompletedProcess([], 1)
        with mock.patch.object(shell_apk.subprocess, "run", return_value=missing):
            make_apk(b"clean binary")
            shell_apk.check_apk(apk, derived, self.root)
            make_apk(b"binary with game-key-000")
            with self.assertRaisesRegex(ValueError, "game-derived"):
                shell_apk.check_apk(apk, derived, self.root)
            make_apk(b"clean binary", "assets/game.data")
            with self.assertRaisesRegex(ValueError, "game content"):
                shell_apk.check_apk(apk, derived, self.root)

    def test_missing_manifest_fails_before_creating_workspace(self):
        workspace = self.root / "workspace"
        with self.assertRaisesRegex(ValueError, "manifest"):
            shell_apk.build(self.root, self.root / "missing", workspace, "gradle")
        self.assertFalse(workspace.exists())

    def test_old_python_fails_before_creating_workspace(self):
        workspace = self.root / "workspace"
        with mock.patch.object(shell_apk.sys, "version_info", (3, 9)):
            with self.assertRaisesRegex(ValueError, "Python 3.10"):
                shell_apk.build(self.root, self.root, workspace, "gradle")
        self.assertFalse(workspace.exists())


if __name__ == "__main__":
    unittest.main()
