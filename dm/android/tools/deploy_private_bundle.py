#!/usr/bin/env python3
"""在明确选择的设备上安装私人 APK 和校验的资源包。 | Install a private APK and verified data bundle on one explicitly selected device."""

import argparse
import hashlib
from pathlib import Path
import re
import subprocess
import sys


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--adb", default="adb")
    parser.add_argument("--aapt", required=True, help="Android SDK build-tools aapt executable")
    parser.add_argument("--serial", required=True)
    parser.add_argument("--package", required=True)
    parser.add_argument("--apk", required=True, type=Path)
    parser.add_argument("--bundle", required=True, type=Path)
    args = parser.parse_args()
    if not re.fullmatch(r"[A-Za-z0-9._-]+", args.serial) or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*(\.[A-Za-z][A-Za-z0-9_]*)+", args.package):
        parser.error("invalid serial or package")
    if not args.apk.is_file() or not args.bundle.is_file():
        parser.error("APK and bundle must exist")
    adb = [args.adb, "-s", args.serial]
    target = f"/sdcard/Android/data/{args.package}/files"
    partial, final = f"{target}/d2r-data.zip.part", f"{target}/d2r-data.zip"
    try:
        badging = subprocess.check_output([args.aapt, "dump", "badging", str(args.apk)], text=True)
        match = re.search(r"^package: name='([^']+)'", badging, re.MULTILINE)
        if not match or match.group(1) != args.package:
            raise ValueError("APK application ID does not match --package")
        for path in (partial, final):
            probe = subprocess.run(adb + ["shell", "test", "-e", path], check=False)
            if probe.returncode == 0:
                raise ValueError(f"refusing to overwrite existing device file: {path}")
            if probe.returncode != 1:
                raise ValueError(f"could not check device file: {path}")
        subprocess.run(adb + ["install", "-r", str(args.apk)], check=True)
        subprocess.run(adb + ["shell", "mkdir", "-p", target], check=True)
        digest = hashlib.sha256()
        with args.bundle.open("rb") as src:
            while block := src.read(4 * 1024 * 1024):
                digest.update(block)
        subprocess.run(adb + ["push", str(args.bundle), partial], check=True)
        remote = subprocess.check_output(adb + ["shell", "sha256sum", partial], text=True).split()[0]
        if remote != digest.hexdigest():
            raise ValueError(f"device checksum mismatch; partial file left at {partial}")
        subprocess.run(adb + ["shell", "mv", partial, final], check=True)
        subprocess.run(adb + ["shell", "am", "start", "-n",
                              args.package + "/com.xiaoboluo.d2r.DmActivity"], check=True)
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        print(f"deployment failed: {exc}", file=sys.stderr)
        return 1
    print("Bundle transferred and verified; app is staging it locally.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
