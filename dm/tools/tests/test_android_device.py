#!/usr/bin/env python3
"""测试安卓设备预检及暂存。 | Test Android device preflight and staging."""
from pathlib import Path
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import android_device


class DeviceTests(unittest.TestCase):
    def test_device_selection_rejects_unauthorized_network_and_ambiguity(self):
        samples = (
            "List of devices attached\nserial unauthorized usb:1\n",
            "List of devices attached\nserial device product:p\n",
            "List of devices attached\none device usb:1\ntwo device usb:2\n",
        )
        for sample in samples:
            with self.subTest(sample=sample), mock.patch.object(android_device, "command", return_value=sample):
                with self.assertRaises(ValueError):
                    android_device.select_device("adb")
        with mock.patch.object(android_device, "command", return_value="List of devices attached\nabc device usb:3\n"):
            self.assertEqual(android_device.select_device("adb"), "abc")

    def test_preflight_rejects_existing_data_and_insufficient_space(self):
        def replies(exists, available):
            return ["33", "arm64-v8a", "feature:android.hardware.vulkan.version=4198400\n",
                    "", "usage: mv [-finTv] SOURCE DEST", exists, "Filesystem 1K-blocks Used Available Use%% Mounted on\n"
                    "/dev/test 1000 2 %d 1%% /data\n" % available]
        with mock.patch.object(android_device, "shell", side_effect=replies("exists", 10 ** 9)):
            with self.assertRaises(FileExistsError):
                android_device.preflight("adb", "serial", 1, 1, 1)
        with mock.patch.object(android_device, "shell", side_effect=replies("absent", 1)):
            with self.assertRaises(OSError):
                android_device.preflight("adb", "serial", 1, 1, 1)

    def test_manifest_includes_dotfiles_and_rejects_symlinks(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            pack, data = root / "android", root / ".build.config"
            pack.mkdir()
            (pack / "pack_info.txt").write_text("info")
            data.write_text("config")
            files = android_device.manifest_files(pack, [data])
            self.assertEqual([name for _, name in files], ["android/pack_info.txt", "data/.build.config"])
            try:
                (pack / "link").symlink_to(data)
            except OSError:
                self.skipTest("symlinks unavailable")
            with self.assertRaisesRegex(ValueError, "Symlinks"):
                android_device.manifest_files(pack, [data])

    def test_failed_transfer_preserves_owned_staging_path(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            pack, data, apk = root / "android", root / "data", root / "app.apk"
            pack.mkdir()
            (pack / "pack_info.txt").write_text("info")
            data.write_text("data")
            apk.touch()
            state = {}
            with mock.patch.object(android_device.secrets, "token_hex", return_value="abc"), \
                 mock.patch.object(android_device, "shell") as shell, \
                 mock.patch.object(android_device, "command", side_effect=RuntimeError("push failed")):
                with self.assertRaisesRegex(RuntimeError, "push failed"):
                    android_device.stage_and_install("adb", "serial", pack, [data], apk, root, state)
            self.assertEqual(state["stage"], android_device.PARENT + "/.d2r-install-abc")
            self.assertFalse(any("rm " in call.args[2] for call in shell.call_args_list))


if __name__ == "__main__":
    unittest.main()
