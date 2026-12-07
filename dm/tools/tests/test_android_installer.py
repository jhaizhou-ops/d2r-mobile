#!/usr/bin/env python3
"""测试安卓安装器流程。 | Test Android installer orchestration."""
import hashlib
import io
import contextlib
import json
import os
from pathlib import Path
import sys
import tarfile
import tempfile
from types import SimpleNamespace
import unittest
from unittest import mock
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import android_installer


class InstallerTests(unittest.TestCase):
    def test_adb_install_verifies_digest_and_rejects_archive_traversal(self):
        def archive_with(name):
            output = io.BytesIO()
            with zipfile.ZipFile(output, "w") as archive:
                archive.writestr(name, b"adb")
            return output.getvalue()

        executable = "platform-tools/adb.exe" if os.name == "nt" else "platform-tools/adb"
        for name, valid in ((executable, True), ("platform-tools/../outside", False)):
            data = archive_with(name)
            digest = hashlib.sha256(data).hexdigest()
            with self.subTest(name=name), tempfile.TemporaryDirectory() as temp, \
                 mock.patch.object(android_installer.sys, "platform", "darwin"), \
                 mock.patch.dict(android_installer.PLATFORM_TOOLS, {"darwin": ("darwin", digest)}), \
                 mock.patch.object(android_installer.shutil, "which", return_value=None), \
                 mock.patch.object(android_installer, "ask", return_value=True), \
                 mock.patch.object(android_installer.urllib.request, "urlopen", return_value=io.BytesIO(data)):
                if valid:
                    self.assertTrue(Path(android_installer.adb_path(None, Path(temp))).is_file())
                else:
                    with self.assertRaisesRegex(ValueError, "Unsafe"):
                        android_installer.adb_path(None, Path(temp))
                    self.assertFalse((Path(temp) / "outside").exists())

    def test_release_pin_rejects_replaced_release(self):
        assets = {"D2RMobile-android.apk": "sha256:" + "a" * 64,
                  "D2RMobile-shell-build-input.zip": "sha256:" + "b" * 64}
        release = {"id": 10, "tag_name": "v1", "draft": False, "prerelease": False,
                   "assets": [{"name": name, "digest": digest} for name, digest in assets.items()]}
        pin = {"tag": "v1", "release_id": 10, "assets": assets}
        with mock.patch.object(android_installer, "api_json", return_value=release):
            self.assertEqual(android_installer.resolve_release(pin), release)
            with self.assertRaisesRegex(ValueError, "pinned"):
                android_installer.resolve_release(dict(pin, release_id=11))
            release["assets"][0]["digest"] = "sha256:" + "c" * 64
            with self.assertRaisesRegex(ValueError, "asset changed"):
                android_installer.resolve_release(pin)

    def test_release_tag_resolves_annotated_commit(self):
        sha = "a" * 40
        replies = [{"object": {"type": "tag", "sha": "b" * 40}},
                   {"object": {"type": "commit", "sha": sha}}]
        with mock.patch.object(android_installer, "api_json", side_effect=replies):
            self.assertEqual(android_installer.release_commit("v1"), sha)

    def test_local_release_asset_must_match_github_digest(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "asset"
            path.write_bytes(b"release data")
            digest = hashlib.sha256(path.read_bytes()).hexdigest()
            release = {"assets": [{"name": "D2RMobile-android.apk", "digest": "sha256:" + digest}]}
            result = android_installer.release_asset(release, "D2RMobile-android.apk", path, Path(temp))
            self.assertEqual(result, path.resolve())
            path.write_bytes(b"different")
            with self.assertRaisesRegex(ValueError, "SHA-256 mismatch"):
                android_installer.release_asset(release, "D2RMobile-android.apk", path, Path(temp))
            release["assets"][0]["digest"] = None
            with self.assertRaisesRegex(ValueError, "does not provide"):
                android_installer.release_asset(release, "D2RMobile-android.apk", path, Path(temp))

    def test_resources_require_all_archives_and_hidden_config(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            for i in range(1, 7):
                (root / ("00-%08d.data" % i)).touch()
            for group in (1, 2, 3, 4, 5, 17):
                for i in (1, 2):
                    (root / ("%02d-%08d.data" % (group, i))).touch()
            with self.assertRaisesRegex(ValueError, "build.config"):
                android_installer.resource_files(root)
            (root / ".build.config").touch()
            self.assertEqual(len(android_installer.resource_files(root)), 19)

    def test_apk_must_contain_source_product(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "dm").mkdir()
            (root / "dm/PRODUCT").write_text("product-r1\n")
            apk = root / "app.apk"
            with zipfile.ZipFile(apk, "w") as archive:
                archive.writestr("classes.dex", b"prefix product-r1\0 suffix")
            android_installer.verify_apk_product(apk, root)
            (root / "dm/PRODUCT").write_text("product-r2\n")
            with self.assertRaisesRegex(ValueError, "product code"):
                android_installer.verify_apk_product(apk, root)

    def test_local_bundle_rejects_changed_or_added_source(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "dm").mkdir()
            files = {"dm/PRODUCT": b"product-r1\n", "dm/source.py": b"source",
                     "D2RMobile-adaptive-debug.apk": b"apk",
                     "D2RMobile-shell-build-input.zip": b"shell"}
            for name, value in files.items():
                (root / name).write_bytes(value)
            manifest = {"format": 1, "product": "product-r1",
                        "files": {name: hashlib.sha256(value).hexdigest() for name, value in files.items()}}
            (root / "bundle-manifest.json").write_text(json.dumps(manifest))
            self.assertEqual(android_installer.verify_bundle(root)[0].name, "D2RMobile-adaptive-debug.apk")
            (root / "dm/extra.py").write_text("extra")
            with self.assertRaisesRegex(ValueError, "inventory changed"):
                android_installer.verify_bundle(root)
            (root / "dm/extra.py").unlink()
            (root / "D2RMobile-adaptive-debug.apk").write_bytes(b"other apk")
            with self.assertRaisesRegex(ValueError, "missing or changed"):
                android_installer.verify_bundle(root)

    def test_host_space_threshold_is_enforced(self):
        with mock.patch.object(android_installer.shutil, "disk_usage", return_value=mock.Mock(free=100)):
            android_installer.check_space("/", 100, "Host")
            with self.assertRaises(OSError):
                android_installer.check_space("/", 101, "Host")

    def test_device_cleanup_failure_reports_retained_folder(self):
        errors = io.StringIO()
        stage = "/sdcard/Download/S2X/.d2r-install-test"
        with mock.patch.object(android_installer.android_device, "shell", side_effect=RuntimeError("disconnected")), \
             contextlib.redirect_stderr(errors):
            android_installer.cleanup_device_stage("adb", "serial", stage)
        self.assertIn("disconnected", errors.getvalue())
        self.assertIn(stage, errors.getvalue())

    def test_dotnet_uses_matching_installed_sdk(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            project = root / "dm/gfx/tools/dmsh_xlate/dmsh_xlate.csproj"
            project.parent.mkdir(parents=True)
            project.write_text("<TargetFramework>net10.0</TargetFramework>")
            with mock.patch.object(android_installer.shutil, "which", return_value="/tools/dotnet"), \
                 mock.patch.object(android_installer.subprocess, "run",
                                   return_value=SimpleNamespace(stdout=b"10.0.201 [/tools/sdk]\n")), \
                 mock.patch.object(android_installer, "ask") as ask:
                self.assertEqual(android_installer.dotnet_path(root, "macos-arm64", root), "/tools/dotnet")
                ask.assert_not_called()

    def test_dotnet_download_checks_sha512_and_extracts_sdk(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            project = root / "dm/gfx/tools/dmsh_xlate/dmsh_xlate.csproj"
            project.parent.mkdir(parents=True)
            project.write_text("<TargetFramework>net10.0</TargetFramework>")
            data = io.BytesIO()
            with tarfile.open(fileobj=data, mode="w:gz") as archive:
                item = tarfile.TarInfo("./dotnet")
                item.size = len(b"test")
                item.mode = 0o755
                archive.addfile(item, io.BytesIO(b"test"))
            contents = data.getvalue()
            with mock.patch.object(android_installer.shutil, "which", return_value=None), \
                 mock.patch.object(android_installer, "ask", return_value=True), \
                 mock.patch.object(android_installer.urllib.request, "urlopen", return_value=io.BytesIO(contents)), \
                 mock.patch.dict(android_installer.DOTNET_SHA512, {"linux-x64": hashlib.sha512(contents).hexdigest()}):
                result = android_installer.dotnet_path(root, "linux-x64", root)
                self.assertEqual(Path(result).read_bytes(), b"test")
                self.assertTrue(os.access(result, os.X_OK))

    def test_dotnet_tar_rejects_traversal_and_links(self):
        for name, kind in (("../outside", tarfile.REGTYPE), ("link", tarfile.SYMTYPE)):
            with self.subTest(name=name), tempfile.TemporaryDirectory() as temp:
                root = Path(temp) / "workspace"
                root.mkdir()
                path = root / "sdk.tar.gz"
                with tarfile.open(path, "w:gz") as archive:
                    item = tarfile.TarInfo(name)
                    item.type = kind
                    item.linkname = "../outside"
                    archive.addfile(item)
                with self.assertRaisesRegex(ValueError, "Unsafe"):
                    android_installer.extract_tar(path, root)
                self.assertFalse((root.parent / "outside").exists())

    def test_sdk_missing_packages_are_requested_and_rechecked(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            repo = root / "repo"
            build = repo / "dm/android/app/build.gradle"
            build.parent.mkdir(parents=True)
            build.write_text("compileSdk 36\nndkVersion '29.0.1'\ncmake { version '3.31.6' }\n")
            sdk = root / "sdk"
            manager = sdk / "cmdline-tools/latest/bin" / ("sdkmanager.bat" if os.name == "nt" else "sdkmanager")
            manager.parent.mkdir(parents=True)
            manager.touch()
            paths = [sdk / "platforms/android-36/android.jar", sdk / "ndk/29.0.1/source.properties",
                     sdk / "cmake/3.31.6/source.properties"]

            def install(args):
                self.assertEqual(args[-3:], ["platforms;android-36", "ndk;29.0.1", "cmake;3.31.6"])
                for path in paths:
                    path.parent.mkdir(parents=True, exist_ok=True)
                    path.touch()

            with mock.patch.dict(android_installer.os.environ, {"ANDROID_HOME": str(sdk)}, clear=True), \
                 mock.patch.object(android_installer, "ask", return_value=True), \
                 mock.patch.object(android_installer, "run", side_effect=install):
                self.assertEqual(android_installer.android_sdk(repo), sdk.resolve())

    def test_source_orchestration_preflights_before_transfer(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            workspace, repo = root / "work", root / "repo"
            workspace.mkdir()
            repo.mkdir()
            (repo / ".gitignore").touch()
            package, keys = root / "game.nsp", root / "prod.keys"
            package.touch()
            keys.touch()
            args = SimpleNamespace(packages=[str(package)], keys=str(keys), shell=None, adb=None,
                                   serial=None, hactool=None, gradle=None)
            events = []

            def extraction(packages, keys, game, staging, hactool):
                events.append("extract")
                data = game / "RomFS/data"
                data.mkdir(parents=True)
                for i in range(1, 7):
                    (data / ("00-%08d.data" % i)).touch()
                for group in (1, 2, 3, 4, 5, 17):
                    for i in (1, 2):
                        (data / ("%02d-%08d.data" % (group, i))).touch()
                (data / ".build.config").touch()

            def run(args, **kwargs):
                if str(args[1]).endswith("d2rm_android.py"):
                    events.append("pack")
                    pack = workspace / "pack/android"
                    pack.mkdir(parents=True)
                    (pack / "pack_info.txt").write_text("product")
                elif str(args[1]).endswith("shell_apk.py"):
                    events.append("build")
                    build = workspace / "apk-build/android-shell-test"
                    build.mkdir(parents=True)
                    (build / "D2RMobile-android-debug.apk").write_bytes(b"apk")

            def preflight(*args):
                events.append("preflight")

            def deploy(*args):
                events.append("deploy")

            def copy_source(repo, source):
                source.mkdir()

            with mock.patch.object(android_installer, "ask", side_effect=[True, True, False]), \
                 mock.patch.object(android_installer, "check_space"), \
                 mock.patch.object(android_installer, "adb_path", return_value="adb"), \
                 mock.patch.object(android_installer.android_device, "select_device", return_value="serial"), \
                 mock.patch.object(android_installer.android_device, "preflight", side_effect=preflight), \
                 mock.patch.object(android_installer.android_device, "stage_and_install", side_effect=deploy), \
                 mock.patch.object(android_installer, "ensure_tools", return_value=("hactool", "macos-arm64", False, "gradle", root, None)), \
                 mock.patch.object(android_installer, "python_environment", return_value=sys.executable), \
                 mock.patch.object(android_installer, "copy_source", side_effect=copy_source), \
                 mock.patch.object(android_installer, "shell_prebuilt", return_value=("macos-arm64", True, False)), \
                 mock.patch.object(android_installer, "verify_apk_product"), \
                 mock.patch.object(android_installer.extract_game, "extract", side_effect=extraction), \
                 mock.patch.object(android_installer.Path, "home", return_value=root), \
                 mock.patch.object(android_installer, "run", side_effect=run):
                android_installer.install("source", repo, args, workspace)
            self.assertEqual(events, ["preflight", "extract", "pack", "build", "preflight", "deploy"])

    def test_bundle_orchestration_uses_bundled_apk_without_github(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            workspace, repo = root / "work", root / "bundle"
            workspace.mkdir()
            (repo / "dm").mkdir(parents=True)
            package, keys, apk, shell = (root / name for name in ("game.nsp", "prod.keys", "app.apk", "shell.zip"))
            for path in (package, keys, apk, shell):
                path.touch()
            args = SimpleNamespace(packages=[str(package)], keys=str(keys), adb=None,
                                   serial=None, hactool=None)

            def run(command, **kwargs):
                self.assertIn(str(shell), list(map(str, command)))
                (workspace / "pack/android").mkdir(parents=True)
                (workspace / "pack/android/pack_info.txt").touch()

            with mock.patch.object(android_installer, "verify_bundle", return_value=(apk, shell)), \
                 mock.patch.object(android_installer, "ask", side_effect=[True, False]), \
                 mock.patch.object(android_installer, "check_space"), \
                 mock.patch.object(android_installer, "adb_path", return_value="adb"), \
                 mock.patch.object(android_installer.android_device, "select_device", return_value="serial"), \
                 mock.patch.object(android_installer.android_device, "preflight"), \
                 mock.patch.object(android_installer.android_device, "stage_and_install") as deploy, \
                 mock.patch.object(android_installer, "resolve_release", side_effect=AssertionError("GitHub used")), \
                 mock.patch.object(android_installer, "ensure_tools", return_value=("hactool", "macos-arm64", True, None, None, None)), \
                 mock.patch.object(android_installer, "python_environment", return_value=sys.executable), \
                 mock.patch.object(android_installer, "shell_prebuilt", return_value=("macos-arm64", True, True)), \
                 mock.patch.object(android_installer, "verify_apk_product"), \
                 mock.patch.object(android_installer.extract_game, "extract"), \
                 mock.patch.object(android_installer, "resource_files", return_value=[package]), \
                 mock.patch.object(android_installer, "run", side_effect=run):
                android_installer.install("bundle", repo, args, workspace)
            self.assertEqual(deploy.call_args.args[4], apk)


if __name__ == "__main__":
    unittest.main()
