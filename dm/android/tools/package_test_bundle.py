#!/usr/bin/env python3
"""打包本地非官方安卓测试构建及匹配的源码。 | Package a local, unofficial Android test build with its matching source."""

import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import zipfile


ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "dm/tools"))
from android_installer import verify_apk_product

README = """\
# Unofficial D2R Mobile adaptive test build

This is an unofficial debug-signed test build, not an upstream release. The APK
and included source belong together. Keep the ZIP intact; its manifest detects
accidental changes but is not a publisher signature.

You need your own legally obtained base and update NSP/XCI and prod.keys.
No game files, keys or saves are supplied. Extract this ZIP into its own folder.
Install Python 3.11 or newer, connect and authorize an Android USB-debugging
device, and from the folder containing your game files run:

    python3 /path/to/extracted-bundle/install-android-bundle.py

On Windows use `py -3` instead of `python3`. Run with `--help` for explicit
paths. The installer asks before downloads and local cleanup. It checks free
space and refuses to overwrite an existing Download/S2X/D2R Mobile folder.
Do not uninstall an existing app to bypass a signing mismatch: uninstalling
deletes that app's saves. Back up saves independently before changing builds.

The APK is signed with the build author's debug key. Android cannot update an
official APK or another signing key with it. Future updates require the same
signing key; the key is not included.

Prerequisites: Python 3.11+, Git, hactool or a working make/GCC toolchain,
spirv-opt (with --trim-capabilities), spirv-val and glslc. ADB and pinned Python
packages can be installed after confirmation. The included shell tools cover
Windows x64 and Apple silicon macOS; other hosts also need clang and .NET 10.
Some dependencies require manual setup. macOS source generation and device
deployment have been tested; this bundle's end-to-end workflow and Windows and
Linux execution have not. USB authorization and first-launch all-files access
and import must be completed on the device.

The root LICENSE and dm/third_party license files are included.
"""

FORBIDDEN = (".nsp", ".xci", ".keys", ".data", ".xgs", ".d2s")


def digest(path):
    result = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            result.update(chunk)
    return result.hexdigest()


def package(source, apk, shell, output, base_commit):
    source, apk, shell, output = (Path(p).resolve() for p in (source, apk, shell, output))
    if output.exists():
        raise FileExistsError("Refusing to overwrite " + str(output))
    if not re.fullmatch(r"[0-9a-f]{40}", base_commit):
        raise ValueError("A full base commit identifier is required")
    verify_apk_product(apk, source)
    tracked = subprocess.run(["git", "-C", str(ROOT), "ls-files", "-z", "--cached", "--", "dm"],
                             check=True, stdout=subprocess.PIPE).stdout
    allowed = {name.decode("utf-8") for name in tracked.split(b"\0") if name}
    files = {}
    for path in (source / "dm").rglob("*"):
        if path.is_symlink():
            raise ValueError("Source symlinks are not supported: " + str(path))
        if path.is_file():
            name = path.relative_to(source).as_posix()
            if "__pycache__" in path.parts or path.suffix == ".pyc":
                continue
            if name.lower().endswith(FORBIDDEN + (".apk",)):
                raise ValueError("Unexpected private or generated file in source snapshot: " + name)
            if name not in allowed:
                raise ValueError("Untracked file in source snapshot: " + name)
            files[name] = path
    for required in ("dm/PRODUCT", "dm/tools/android_installer.py", "dm/tools/android_device.py",
                     "dm/tools/extract_game.py", "dm/third_party/README.md"):
        if required not in files:
            raise ValueError("Source snapshot is missing " + required)
    files.update({"D2RMobile-adaptive-debug.apk": apk, "D2RMobile-shell-build-input.zip": shell,
                  "install-android-bundle.py": ROOT / "install-android-bundle.py",
                  "LICENSE": ROOT / "LICENSE"})
    product = (source / "dm/PRODUCT").read_text(encoding="utf-8").splitlines()[0].strip()
    hashes = {name: digest(path) for name, path in sorted(files.items())}
    readme = README.encode("utf-8")
    hashes["README.md"] = hashlib.sha256(readme).hexdigest()
    manifest = {"format": 1, "label": "unofficial adaptive debug test build",
                "base_commit": base_commit, "product": product, "files": hashes}
    with zipfile.ZipFile(output, "x", compression=zipfile.ZIP_DEFLATED, compresslevel=6,
                         allowZip64=True) as archive:
        for name, path in sorted(files.items()):
            archive.write(path, name)
        archive.writestr("README.md", readme)
        archive.writestr("bundle-manifest.json", json.dumps(manifest, sort_keys=True, indent=2) + "\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True, help="exact source snapshot used for the APK")
    parser.add_argument("--apk", type=Path, required=True)
    parser.add_argument("--shell", type=Path, required=True)
    parser.add_argument("--base-commit", required=True)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    package(args.source, args.apk, args.shell, args.output, args.base_commit)


if __name__ == "__main__":
    main()
