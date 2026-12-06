#!/usr/bin/env python3
"""在隔离工作区构建安卓调试壳 APK。 | Build a debug Android shell APK in an isolated workspace."""

import argparse
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import zipfile


REPO = Path(__file__).resolve().parents[3]
GENERATED = (
    "host/dm_vault_tab.h", "host/dm_hud_exp.h",
    "host/dm_bright_levels.inc", "ios/Sources/dm_touch_native_art.c",
)


def run(args, *, cwd=None, stdout=None):
    subprocess.run(args, cwd=cwd, stdout=stdout, check=True)


def copy_source(repo, dest):
    result = subprocess.run(
        ["git", "-C", str(repo), "ls-files", "-z", "-co", "--exclude-standard", "--", "dm"],
        stdout=subprocess.PIPE, check=True,
    )
    for raw in set(result.stdout.split(b"\0")) - {b""}:
        relative = Path(os.fsdecode(raw))
        if relative.is_absolute() or ".." in relative.parts or relative.parts[0] != "dm":
            raise ValueError("Unexpected path in git file list: " + str(relative))
        source = repo / relative
        if not source.exists() and not source.is_symlink():
            continue
        target = dest / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        if source.is_symlink():
            raise ValueError("Source symlinks are not supported: " + str(relative))
        shutil.copy2(source, target)
    for relative in GENERATED:
        if (dest / "dm" / relative).exists():
            raise ValueError("Generated file would shadow a shell stub: " + relative)


def check_apk(apk, derived, repo):
    with zipfile.ZipFile(apk) as archive:
        names = archive.namelist()
        forbidden = [n for n in names if n.endswith((".xgs", ".patched.bin", ".data", "derived.tsv"))
                     or n.startswith("assets/") or "overlay" in n]
        if forbidden:
            raise ValueError("Unexpected game content in APK: " + ", ".join(forbidden[:3]))
        library = archive.read("lib/arm64-v8a/libdm.so")
        home = str(Path.home()).encode()
        for name in names:
            if name.endswith("/"):
                continue
            data = archive.read(name)
            if home in data or b"/Users/" in data:
                raise ValueError("APK contains a local path in " + name)

    candidates = set()
    for line in derived.read_text(encoding="utf-8").splitlines():
        fields = line.split("\t")
        if fields[0] == "VTROW" and len(fields) >= 9:
            candidates.update(s for s in fields[7:9] if len(s) >= 6)
    checked = 0
    for value in sorted(candidates):
        found = subprocess.run(
            ["git", "-C", str(repo), "grep", "-q", "-F", "--", value, "--", "."],
            stdout=subprocess.DEVNULL, stderr=subprocess.PIPE,
        )
        if found.returncode not in (0, 1):
            raise RuntimeError("git grep failed while checking the APK")
        if found.returncode == 0:
            continue
        checked += 1
        if value.encode("utf-8") in library:
            raise ValueError("APK native library contains game-derived table data")
    if checked < 100:
        raise ValueError("Not enough game-derived strings to verify the APK: %d" % checked)


def build(repo, romfs, workspace, gradle, offline=False):
    if sys.version_info < (3, 10):
        raise ValueError("Android shell build requires Python 3.10 or later")
    if not (romfs / "data" / "build_manifest.psv").is_file():
        raise ValueError("Missing game resource manifest in " + str(romfs))
    workspace.mkdir(parents=True, exist_ok=True)
    run_dir = Path(tempfile.mkdtemp(prefix="android-shell-", dir=workspace))
    tree = run_dir / "tree"
    gen = run_dir / "gen"
    ref = run_dir / "ref"
    gen.mkdir()
    ref.mkdir()
    print("Build workspace:", run_dir, flush=True)
    copy_source(repo, tree)
    ios = repo / "dm" / "ios" / "tools"
    scripts = (
        (ios / "gen_vault_table.py", "dm_vault_tab.h"),
        (ios / "gen_hud_exp.py", "dm_hud_exp.h"),
        (repo / "dm" / "tools" / "gen_bright_levels.py", "dm_bright_levels.inc"),
    )
    for script, output in scripts:
        with (gen / output).open("wb") as stream:
            run([sys.executable, str(script), str(romfs)], stdout=stream)
    run([sys.executable, str(ios / "native_art" / "generate.py"), str(romfs),
         "--output-dir", str(ref / "native_art")])
    shutil.copy2(ref / "native_art" / "dm_touch_native_art.c", gen)
    for name in ("dm_vault_tab.h", "dm_hud_exp.h", "dm_touch_native_art.c"):
        shutil.copy2(gen / name, ref)
    stubs = ios / "shell_stubs.py"
    run([sys.executable, str(stubs), "data-gen", str(gen), str(ref / "derived.tsv")])
    run([sys.executable, str(stubs), "stubs-gen", str(gen)])
    command = [gradle, "--no-daemon"]
    if offline:
        command.append("--offline")
    run(command + ["-p", str(tree / "dm" / "android"), ":app:assembleDebug",
                   "-PdmGenDir=" + str(gen), "-PdmPython=" + sys.executable])
    apk = tree / "dm" / "android" / "app" / "build" / "outputs" / "apk" / "debug" / "app-debug.apk"
    check_apk(apk, ref / "derived.tsv", repo)
    result = run_dir / "D2RMobile-android-debug.apk"
    shutil.copy2(apk, result)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("romfs", type=Path, help="user-owned extracted RomFS directory")
    parser.add_argument("workspace", type=Path, help="directory for an isolated build")
    parser.add_argument("--gradle", default=shutil.which("gradle"), help="Gradle executable")
    parser.add_argument("--offline", action="store_true", help="do not download Gradle dependencies")
    args = parser.parse_args()
    if not args.gradle:
        parser.error("Gradle was not found; supply --gradle")
    try:
        result = build(REPO, args.romfs.resolve(), args.workspace.resolve(), args.gradle, args.offline)
    except (OSError, ValueError, RuntimeError, subprocess.CalledProcessError, zipfile.BadZipFile, KeyError) as error:
        print("Android shell build failed:", error, file=sys.stderr)
        return 1
    print("Debug APK:", result)
    return 0


if __name__ == "__main__":
    sys.exit(main())
