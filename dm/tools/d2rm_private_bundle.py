#!/usr/bin/env python3
"""用本地生成的游戏资源制作私人安卓资源包。 | Create a private Android data bundle from locally generated game assets."""

import argparse
import hashlib
import os
from pathlib import Path
import re
import sys
import zipfile

from d2rm_pack import PHONE_ARCHIVES


IMPORT_ITEMS = ("out", "shaders", "overlay", "overlay_variants", "derived.tsv", "pack_info.txt")
REQUIRED_ITEMS = frozenset(IMPORT_ITEMS) - {"overlay_variants"}
SAFE_PATH = re.compile(r"[A-Za-z0-9._+/-]+\Z")
BLOCKED_NAMES = frozenset(("prod.keys", "title.keys", "save", "save.work", "env", "sw_custom.txt"))


def inputs(data, runtime):
    files = [("data/" + name, data / name) for name in (".build.config", *PHONE_ARCHIVES)]
    for name in PHONE_ARCHIVES:
        holes = data / (name + ".holes")
        if holes.exists() or holes.is_symlink():
            files.append(("data/" + holes.name, holes))
    for item in IMPORT_ITEMS:
        root = runtime / item
        if not root.exists():
            if item in REQUIRED_ITEMS:
                raise ValueError(f"missing import item: {item}")
            continue
        if root.is_symlink():
            raise ValueError(f"symlink not allowed: {root}")
        if root.is_dir():
            entries = sorted(root.rglob("*"))
            if any(p.is_symlink() for p in entries):
                raise ValueError(f"symlink in import item: {item}")
            files.extend(("android/" + p.relative_to(runtime).as_posix(), p) for p in entries if p.is_file())
        else:
            files.append(("android/" + item, root))
    for name, path in files:
        if not SAFE_PATH.fullmatch(name) or any(part in (".", "..") or part.lower() in BLOCKED_NAMES
                                                or part.lower().endswith((".key", ".keys", ".pem", ".keystore"))
                                                for part in name.split("/")):
            raise ValueError(f"disallowed bundle path: {name}")
        if path.is_symlink() or not path.is_file():
            raise ValueError(f"missing or invalid source: {path}")
    return files


def build(data, runtime, output, product):
    data, runtime, output = Path(data).resolve(), Path(runtime).resolve(), Path(output).resolve()
    if not SAFE_PATH.fullmatch(product) or "/" in product:
        raise ValueError("invalid product")
    if output.is_relative_to(data) or output.is_relative_to(runtime):
        raise ValueError("output must be outside the input directories")
    if output.exists():
        raise ValueError(f"output already exists: {output}")
    info = (runtime / "pack_info.txt").read_text(encoding="utf-8")
    products = [line[8:].strip() for line in info.splitlines() if line.startswith("PRODUCT=")]
    if products != [product]:
        raise ValueError("import pack product does not match the requested product")
    files = inputs(data, runtime)
    partial = output.with_name(output.name + ".part")
    if partial.exists():
        raise ValueError(f"partial output already exists: {partial}")
    output.parent.mkdir(parents=True, exist_ok=True)
    manifest = [f"D2R-BUNDLE\t1\t{product}\n"]
    try:
        with zipfile.ZipFile(partial, "x", compression=zipfile.ZIP_DEFLATED,
                             compresslevel=1, allowZip64=True) as archive:
            for name, path in files:
                size = path.stat().st_size
                digest = hashlib.sha256()
                count = 0
                with path.open("rb") as src, archive.open(name, "w", force_zip64=True) as dst:
                    while block := src.read(1024 * 1024):
                        dst.write(block)
                        digest.update(block)
                        count += len(block)
                if count != size or path.stat().st_size != size:
                    raise ValueError(f"source changed while packaging: {path}")
                manifest.append(f"{name}\t{size}\t{digest.hexdigest()}\n")
            archive.writestr("manifest.tsv", "".join(manifest).encode("utf-8"))
        os.replace(partial, output)
    except BaseException:
        partial.unlink(missing_ok=True)
        raise
    return len(files), output.stat().st_size


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", required=True, help="owned RomFS data directory")
    parser.add_argument("--runtime", required=True, help="matching generated Android import directory")
    parser.add_argument("--product", required=True, help="matching dm/PRODUCT value")
    parser.add_argument("--output", required=True, help="new ZIP64 bundle path")
    args = parser.parse_args()
    try:
        count, size = build(args.data, args.runtime, args.output, args.product)
    except (OSError, ValueError, zipfile.BadZipFile) as exc:
        print(f"bundle failed: {exc}", file=sys.stderr)
        return 1
    print(f"Private bundle created: {count} files, {size} bytes. Do not distribute.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
