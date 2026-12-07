"""安卓安装器的 ADB 预检及非破坏性暂存。 | ADB preflight and non-destructive staging for the Android installer."""

import hashlib
from pathlib import Path
import re
import secrets
import shlex
import subprocess


PACKAGE = "com.xiaoboluo.d2r"
PARENT = "/sdcard/Download/S2X"
DESTINATION = PARENT + "/D2R Mobile"
RESERVE = 1024 ** 3


def command(args):
    result = subprocess.run(args, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if result.returncode:
        detail = (result.stdout + result.stderr).decode("utf-8", "replace").strip()
        raise RuntimeError("%s failed (exit %d): %s" %
                           (args[0], result.returncode, detail[-2000:]))
    return result.stdout.decode("utf-8", "replace")


def select_device(adb, serial=None):
    rows = command([adb, "devices", "-l"]).splitlines()[1:]
    devices = []
    for row in rows:
        parts = row.split()
        if len(parts) >= 2 and (serial is None or parts[0] == serial):
            devices.append(parts)
    if len(devices) != 1:
        raise ValueError("Connect and authorize exactly one USB device, or select one with --serial")
    device = devices[0]
    if device[1] != "device":
        raise ValueError("Device %s is %s; enable USB debugging and accept its authorization prompt" %
                         (device[0], device[1]))
    if not any(item.startswith("usb:") for item in device[2:]):
        raise ValueError("Selected device is not connected over USB")
    return device[0]


def shell(adb, serial, script):
    return command([adb, "-s", serial, "shell", script])


def free_bytes(output):
    lines = output.strip().splitlines()
    if len(lines) < 2:
        raise ValueError("Cannot determine device free space")
    fields = lines[-1].split()
    if len(fields) < 6 or not fields[3].isdigit():
        raise ValueError("Cannot parse device free space")
    return int(fields[3]) * 1024


def preflight(adb, serial, data_size, pack_size, apk_size):
    api = shell(adb, serial, "getprop ro.build.version.sdk").strip()
    abis = shell(adb, serial, "getprop ro.product.cpu.abilist").strip().split(",")
    if not api.isdigit() or int(api) < 31 or "arm64-v8a" not in abis:
        raise ValueError("Device must be ARM64 and run Android 12/API 31 or later")
    features = shell(adb, serial, "cmd package list features")
    match = re.search(r"^feature:android\.hardware\.vulkan\.version=(\d+)$", features, re.M)
    if not match or int(match.group(1)) < ((1 << 22) | (1 << 12)):
        raise ValueError("Device does not report Vulkan 1.1 or later")
    shell(adb, serial, "command -v sha256sum >/dev/null")
    help_text = shell(adb, serial, "mv --help 2>&1")
    if not re.search(r"\busage: mv \[[^]]*n[^]]*T", help_text, re.I):
        raise ValueError("Device mv does not advertise the no-clobber and no-target-directory options")
    if shell(adb, serial, "if [ -e %s ]; then echo exists; else echo absent; fi" %
             shlex.quote(DESTINATION)).strip() != "absent":
        raise FileExistsError("Device game folder already exists; it will not be overwritten: " + DESTINATION)
    # 即使 df 显示不同设备名，/sdcard 通常仍由 /data 支撑。 | /sdcard is commonly backed by /data even when df shows different device names.
    required = data_size + 2 * pack_size + 2 * apk_size + RESERVE
    for path in ("/data", "/sdcard"):
        available = free_bytes(shell(adb, serial, "df -k " + path))
        print("Device %s: %d bytes available, %d bytes required" % (path, available, required), flush=True)
        if available < required:
            raise OSError("Insufficient device storage on %s" % path)
    print("Vulkan version is reported as compatible; individual GPU features and gameplay are not guaranteed.")


def file_hash(path):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def manifest_files(pack, resources):
    files = []
    for path in sorted(pack.rglob("*")):
        if path.is_symlink():
            raise ValueError("Symlinks are not supported in the import pack")
        if path.is_file():
            files.append((path, "android/" + path.relative_to(pack).as_posix()))
    for path in resources:
        if path.is_symlink() or not path.is_file():
            raise ValueError("Invalid resource file: " + str(path))
        files.append((path, "data/" + path.name))
    for _, relative in files:
        if "\n" in relative or "\r" in relative or "\\" in relative:
            raise ValueError("Unsupported filename in import pack")
    return files


def stage_files(adb, serial, pack, resources, workspace, state):
    files = manifest_files(pack, resources)
    if not files:
        raise ValueError("No files to transfer")
    stage = PARENT + "/.d2r-install-" + secrets.token_hex(12)
    shell(adb, serial, "mkdir -p %s && mkdir %s" %
          tuple(shlex.quote(s) for s in (PARENT, stage)))
    state["stage"] = stage
    shell(adb, serial, "mkdir %s" % shlex.quote(stage + "/data"))
    print("Device staging folder:", stage, flush=True)
    manifest = workspace / "device-sha256.txt"
    with manifest.open("x", encoding="utf-8", newline="\n") as out:
        for path, relative in files:
            out.write("%s  %s\n" % (file_hash(path), relative))
    command([adb, "-s", serial, "push", str(pack), stage + "/"])
    for path in resources:
        command([adb, "-s", serial, "push", str(path), stage + "/data/"])
    command([adb, "-s", serial, "push", str(manifest), stage + "/.installer-sha256"])
    shell(adb, serial, "cd %s && sha256sum -c .installer-sha256 >/dev/null" % shlex.quote(stage))
    return stage


def stage_and_install(adb, serial, pack, resources, apk, workspace, state):
    stage = stage_files(adb, serial, pack, resources, workspace, state)
    command([adb, "-s", serial, "install", "-r", str(apk)])
    # -T 避免将暂存目录移入并发创建的目标目录。 | -T avoids moving the staging directory inside a concurrently created destination.
    shell(adb, serial, "mv -T -n %s %s && test ! -e %s" %
          tuple(shlex.quote(s) for s in (stage, DESTINATION, stage)))
    state.pop("stage")
    print("Transfer verified and APK installed. Open the app, grant all-files access, and wait for import.")
    return DESTINATION
