#!/usr/bin/env python3
"""打包已跟踪的发布源码并将安装器绑定到指定发布版。 | Package the tracked release source and bind its installer to one release."""

import argparse
import json
from pathlib import Path
import re
import subprocess
import zipfile


ROOT = Path(__file__).resolve().parents[3]


def package(repo, output, tag, release_id, release):
    if not tag or not release_id.isdecimal():
        raise ValueError("A release tag and numeric release ID are required")
    if release.get("id") != int(release_id) or release.get("tag_name") != tag:
        raise ValueError("Release metadata does not match the requested release")
    assets = {}
    for name in ("D2RMobile-android.apk", "D2RMobile-shell-build-input.zip"):
        matches = [item for item in release.get("assets", []) if item.get("name") == name]
        if len(matches) != 1 or not re.fullmatch(r"sha256:[0-9a-f]{64}", matches[0].get("digest") or ""):
            raise ValueError("Release must contain one SHA-256-identified asset named " + name)
        assets[name] = matches[0]["digest"]
    if output.exists():
        raise FileExistsError("Refusing to overwrite " + str(output))
    commit = subprocess.run(["git", "-C", str(repo), "rev-parse", "HEAD^{commit}"],
                            check=True, stdout=subprocess.PIPE).stdout.decode("ascii").strip()
    product = subprocess.run(["git", "-C", str(repo), "show", commit + ":dm/PRODUCT"],
                             check=True, stdout=subprocess.PIPE).stdout.decode("utf-8").splitlines()[0].strip()
    if not product:
        raise ValueError("Missing product code")
    run = ["git", "-C", str(repo), "archive", "--format=zip", "--output=" + str(output), commit]
    subprocess.run(run, check=True)
    pin = json.dumps({"tag": tag, "release_id": int(release_id), "commit": commit,
                      "product": product, "assets": assets},
                     sort_keys=True, separators=(",", ":")).encode("utf-8") + b"\n"
    with zipfile.ZipFile(output, "a") as archive:
        names = archive.namelist()
        if "release-pin.json" in names:
            raise ValueError("Source archive already contains release-pin.json")
        for required in ("install-android-release.py", "dm/tools/android_installer.py", "dm/PRODUCT"):
            if required not in names:
                raise ValueError("Release source is missing " + required)
        if any(n.lower().endswith((".nsp", ".xci", ".keys", ".data", ".xgs", ".apk", ".d2s"))
               for n in names):
            raise ValueError("Release source contains private or binary game artifacts")
        info = zipfile.ZipInfo("release-pin.json", (1980, 1, 1, 0, 0, 0))
        info.external_attr = 0o644 << 16
        archive.writestr(info, pin)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tag", required=True)
    parser.add_argument("--release-id", required=True)
    parser.add_argument("--release-metadata", required=True, type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    package(ROOT, args.output.resolve(), args.tag, args.release_id,
            json.loads(args.release_metadata.read_text(encoding="utf-8")))


if __name__ == "__main__":
    main()
