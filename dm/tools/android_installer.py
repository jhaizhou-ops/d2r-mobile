#!/usr/bin/env python3
"""安卓安装器共用的流程编排。 | Shared Android installer orchestration."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import tarfile
import urllib.error
import urllib.parse
import urllib.request
import zipfile

import android_device
import extract_game


REPOSITORY = "jhaizhou-ops/d2r-mobile"
API = "https://api.github.com/repos/" + REPOSITORY
GIB = 1024 ** 3
REQUIREMENTS = ("pillow==12.1.1", "numpy==2.4.4", "lz4==4.4.5", "capstone==5.0.9")
HACTOOL_COMMIT = "1d64a83450e025622f3468c28fc4164dad2c5ef6"
PLATFORM_TOOLS = {
    "linux": ("linux", "214548146cadb2ca3508143d8a1d4be4c59de5bb837253e3ede89ed74cf450d1"),
    "darwin": ("darwin", "df21339b9371fef9b19264404338dc686f59a88a1dce634b963da344909001d6"),
    "win32": ("win", "89d108360a3bf2924d3bea837239edaccc22fd6ff5befd3787c4348a9fe4f09d"),
}
GRADLE_VERSION = "9.8.1"
GRADLE_SHA256 = "dce76f55f8e251a3a1f130eb120f30b3d271de2b76c9b0729d316b5a1b6dc01f"
DOTNET_SDK = "10.0.404"
DOTNET_SHA512 = {
    "linux-x64": "577d0eb17fec33d029104c5c63a1ab0accc3e28776274abef2218dbac5af18d2109b5406d26b31d76f5c245215e3ba0926a94c20246c672c41847c9e1eb1dc50",
    "linux-arm64": "3533a3869da219cac45c567aadac3d8e96cdf1c6a04fe1c1d5fdeefea5d45af8424488f0144730d11b4a751f7ad546fb11e4c2b2725cd8401efee726711f8f11",
    "osx-x64": "88ca5dac50562b619f852b1b9845f85243f00434be52d2149db18ab4dc05f527f3fca8e1dac82e87b9eeb46a98de1ba4a6d612714caf2222f37b95aeebb611b6",
    "osx-arm64": "1c9a13f625d0c08f08ef5a53597bababe3d2473527e98db2199210940c69dd5fc599a39a4d7c30ebf297ca2334a81b2f64b9bf05ff99585de9af4a5d85215e96",
    "win-x64": "330ddd2665b43cd2e428216a0d8ea1ac7bb19b5434fdc530e62010dc3b52823a620bf95489d628e1ed6f5122401793ee4887cca4a019122361a1231497f632ee",
    "win-arm64": "55c041098c709c898d416eaea9a56ab1d17ee884167b2093a5b3d68935a283d15ea796a880b9cf281baccdab56eae1537fae91627f480a68dec081734f535cf5",
}


def ask(message):
    try:
        return input(message + " [y/N] ").strip().lower() in ("y", "yes")
    except EOFError:
        return False


def run(args, **kwargs):
    print("+", " ".join(str(a) for a in args), flush=True)
    subprocess.run([str(a) for a in args], check=True, **kwargs)


def api_json(url):
    request = urllib.request.Request(url, headers={"Accept": "application/vnd.github+json",
                                                   "User-Agent": "d2r-android-installer"})
    with urllib.request.urlopen(request, timeout=60) as response:
        return json.load(response)


def resolve_release(pin):
    if pin:
        tag = pin["tag"]
        release = api_json(API + "/releases/tags/" + urllib.parse.quote(tag, safe=""))
        if release.get("id") != pin["release_id"] or release.get("tag_name") != tag:
            raise ValueError("The pinned release no longer matches GitHub's release record")
    else:
        release = api_json(API + "/releases/latest")
    if release.get("draft") or release.get("prerelease") or not release.get("tag_name"):
        raise ValueError("The selected release is not a published stable release")
    if pin:
        if set(pin["assets"]) != {"D2RMobile-android.apk", "D2RMobile-shell-build-input.zip"}:
            raise ValueError("The release pin has an incomplete asset list")
        for name, digest in pin["assets"].items():
            assets = [asset for asset in release.get("assets", []) if asset.get("name") == name]
            if len(assets) != 1 or assets[0].get("digest") != digest:
                raise ValueError("Pinned release asset changed: " + name)
    print("Selected release:", release["tag_name"], "(ID %s)" % release["id"], flush=True)
    return release


def release_commit(tag):
    reference = api_json(API + "/git/ref/tags/" + urllib.parse.quote(tag, safe=""))
    obj = reference["object"]
    for _ in range(5):
        sha, kind = obj["sha"], obj["type"]
        if len(sha) != 40 or any(c not in "0123456789abcdef" for c in sha):
            raise ValueError("Invalid release commit identifier")
        if kind == "commit":
            return sha
        if kind != "tag":
            raise ValueError("Release tag does not point to a commit")
        obj = api_json(API + "/git/tags/" + sha)["object"]
    raise ValueError("Release tag nesting is too deep")


def release_asset(release, name, local, destination):
    matches = [asset for asset in release.get("assets", []) if asset.get("name") == name]
    if len(matches) != 1:
        raise ValueError("Release must contain exactly one " + name)
    asset = matches[0]
    value = asset.get("digest") or ""
    if not value.startswith("sha256:") or len(value) != 71:
        raise ValueError("GitHub does not provide a SHA-256 digest for " + name)
    expected = value[7:].lower()
    if local:
        path = Path(local).resolve()
        if not path.is_file():
            raise ValueError("Asset not found: " + str(path))
    else:
        if not ask("Download %s (%d bytes) from the selected official release?" %
                   (name, asset["size"])):
            raise ValueError("Release asset download declined: " + name)
        url = asset.get("browser_download_url", "")
        prefix = "https://github.com/" + REPOSITORY + "/releases/download/"
        if not url.startswith(prefix):
            raise ValueError("Unexpected release asset URL")
        path = destination / name
        request = urllib.request.Request(url, headers={"User-Agent": "d2r-android-installer"})
        with urllib.request.urlopen(request, timeout=120) as response, path.open("xb") as target:
            shutil.copyfileobj(response, target, 1024 * 1024)
    actual = extract_game.digest(path)
    if actual != expected:
        raise ValueError("SHA-256 mismatch for " + name)
    print("%s: sha256:%s" % (name, actual), flush=True)
    return path


def check_space(path, required, label):
    available = shutil.disk_usage(path).free
    print("%s: %d bytes available, %d bytes required" % (label, available, required), flush=True)
    if available < required:
        raise OSError("Insufficient free space on " + str(path))


def executable(value, name, hint):
    found = shutil.which(value or name)
    if not found:
        raise ValueError("Missing %s. %s" % (name, hint))
    return found


def download_checked(url, path, digest, algorithm="sha256"):
    request = urllib.request.Request(url, headers={"User-Agent": "d2r-android-installer"})
    with urllib.request.urlopen(request, timeout=120) as response, path.open("xb") as target:
        shutil.copyfileobj(response, target, 1024 * 1024)
    hasher = hashlib.new(algorithm)
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            hasher.update(chunk)
    if hasher.hexdigest() != digest:
        raise ValueError("%s mismatch for %s" % (algorithm.upper(), path.name))


def extract_zip(path, workspace, root_name=None):
    with zipfile.ZipFile(path) as archive:
        for item in archive.infolist():
            parts = item.filename.split("/")
            if (not parts or (root_name is not None and parts[0] != root_name) or
                    item.filename.startswith("/") or
                    any(part in ("..", ".") for part in parts) or "\\" in item.filename or ":" in item.filename or
                    stat.S_ISLNK(item.external_attr >> 16)):
                raise ValueError("Unsafe path in downloaded archive")
        archive.extractall(workspace)


def extract_tar(path, destination):
    with tarfile.open(path, "r:gz") as archive:
        for item in archive.getmembers():
            parts = item.name.split("/")
            if (item.name.startswith("/") or any(part == ".." for part in parts) or
                    "\\" in item.name or ":" in item.name or not (item.isfile() or item.isdir())):
                raise ValueError("Unsafe path or link in downloaded archive")
        archive.extractall(destination)


def adb_path(value, workspace):
    found = shutil.which(value or "adb")
    if found:
        return found
    if value:
        raise ValueError("The specified adb executable was not found: " + value)
    if sys.platform not in PLATFORM_TOOLS or (
            sys.platform == "linux" and platform.machine().lower() not in ("x86_64", "amd64")):
        raise ValueError("No bundled ADB for this host; install platform-tools and provide --adb")
    host, expected = PLATFORM_TOOLS[sys.platform]
    if not ask("Download Google Android Platform Tools 37.0.3 into the workspace? "
               "Review https://developer.android.com/studio/terms first."):
        raise ValueError("ADB is required")
    name = "platform-tools_r37.0.3-%s.zip" % host
    path = workspace / name
    download_checked("https://dl.google.com/android/repository/" + name, path, expected)
    extract_zip(path, workspace, "platform-tools")
    adb = workspace / "platform-tools" / ("adb.exe" if os.name == "nt" else "adb")
    if not adb.is_file():
        raise ValueError("Android Platform Tools archive contains no adb executable")
    if os.name != "nt":
        adb.chmod(0o700)
    return str(adb)


def gradle_path(value, workspace):
    found = shutil.which(value or "gradle")
    if found:
        return found
    if value:
        raise ValueError("The specified Gradle executable was not found: " + value)
    if not ask("Download Gradle %s into the workspace? License: https://gradle.org/license/" % GRADLE_VERSION):
        raise ValueError("Gradle is required for a source build")
    name = "gradle-%s-bin.zip" % GRADLE_VERSION
    path = workspace / name
    download_checked("https://services.gradle.org/distributions/" + name, path, GRADLE_SHA256)
    folder = "gradle-" + GRADLE_VERSION
    extract_zip(path, workspace, folder)
    gradle = workspace / folder / "bin" / ("gradle.bat" if os.name == "nt" else "gradle")
    if not gradle.is_file():
        raise ValueError("Gradle archive contains no executable")
    if os.name != "nt":
        gradle.chmod(0o700)
    return str(gradle)


def dotnet_path(source, host, workspace):
    project = (source / "dm/gfx/tools/dmsh_xlate/dmsh_xlate.csproj").read_text(encoding="utf-8")
    target = re.search(r"<TargetFramework>net(\d+\.\d+)</TargetFramework>", project)
    if not target:
        raise ValueError("Cannot determine the shader translator's .NET SDK requirement")
    required = target.group(1)
    candidate = shutil.which("dotnet")
    if candidate:
        result = subprocess.run([candidate, "--list-sdks"], stdout=subprocess.PIPE,
                                stderr=subprocess.STDOUT, check=True)
        if re.search(rb"^" + re.escape(required.encode()) + rb"\.\d+", result.stdout, re.M):
            return candidate
    if required != ".".join(DOTNET_SDK.split(".")[:2]):
        raise ValueError("Install the .NET %s SDK required by this release" % required)
    rid = host.replace("macos-", "osx-")
    if rid not in DOTNET_SHA512:
        raise ValueError("No pinned .NET SDK for host " + host)
    if not ask("Download .NET SDK %s into the workspace? License: https://dotnet.microsoft.com/platform/terms" %
               DOTNET_SDK):
        raise ValueError("A matching .NET SDK is required")
    extension = ".zip" if rid.startswith("win-") else ".tar.gz"
    name = "dotnet-sdk-%s-%s%s" % (DOTNET_SDK, rid, extension)
    path = workspace / name
    download_checked("https://builds.dotnet.microsoft.com/dotnet/Sdk/%s/%s" %
                     (DOTNET_SDK, name), path, DOTNET_SHA512[rid], "sha512")
    destination = workspace / "dotnet-sdk"
    destination.mkdir()
    if extension == ".zip":
        extract_zip(path, destination)
    else:
        extract_tar(path, destination)
    executable_path = destination / ("dotnet.exe" if os.name == "nt" else "dotnet")
    if not executable_path.is_file():
        raise ValueError(".NET SDK archive contains no executable")
    return str(executable_path)


def hactool_path(value, workspace):
    found = shutil.which(value or "hactool")
    if found:
        return found
    if value:
        raise ValueError("The specified hactool executable was not found: " + value)
    git = executable(None, "git", "Install Git to build hactool.")
    make = shutil.which("make") or shutil.which("mingw32-make")
    if not make or not shutil.which("gcc"):
        raise ValueError("Building hactool requires make and gcc. Install them or pass --hactool.")
    if not ask("Download and build hactool at commit %s in the run workspace?" % HACTOOL_COMMIT):
        raise ValueError("hactool is required")
    source = workspace / "hactool-source"
    run([git, "init", "-q", source])
    run([git, "-C", source, "fetch", "--depth", "1",
         "https://github.com/SciresM/hactool.git", HACTOOL_COMMIT])
    run([git, "-C", source, "checkout", "--detach", "FETCH_HEAD"])
    commit = subprocess.run([git, "-C", str(source), "rev-parse", "HEAD"], check=True,
                            stdout=subprocess.PIPE).stdout.decode("ascii").strip()
    if commit != HACTOOL_COMMIT:
        raise ValueError("hactool source commit mismatch")
    shutil.copyfile(source / "config.mk.template", source / "config.mk")
    run([make], cwd=source)
    result = source / ("hactool.exe" if os.name == "nt" else "hactool")
    if not result.is_file():
        raise ValueError("hactool build produced no executable")
    return str(result)


def shell_prebuilt(shell_zip):
    machine = platform.machine().lower()
    if sys.platform not in ("win32", "darwin", "linux"):
        raise ValueError("Unsupported host platform: " + sys.platform)
    architecture = "arm64" if machine in ("arm64", "aarch64") else "x64" if machine in ("x86_64", "amd64") else None
    if architecture is None:
        raise ValueError("Unsupported host architecture: " + machine)
    host = ("win" if os.name == "nt" else "macos" if sys.platform == "darwin" else "linux") + "-" + architecture
    translator = "dmsh_xlate.exe" if os.name == "nt" else "dmsh_xlate"
    library = "deswizzle.dll" if os.name == "nt" else "deswizzle.dylib" if sys.platform == "darwin" else "deswizzle.so"
    if not shell_zip:
        return host, False, False
    with zipfile.ZipFile(shell_zip) as archive:
        names = set(archive.namelist())
    return (host, "Tools/dmsh_xlate/%s/%s" % (host, translator) in names,
            "Tools/deswizzle/%s/%s" % (host, library) in names)


def python_environment(workspace):
    # 先检查是否已有指定版本，再安装。 | Install only after checking whether the exact required versions are present.
    code = ("import importlib.metadata as m; "
            "expected=" + repr(REQUIREMENTS) + "; "
            "assert all(m.version(s.split('==')[0]) == s.split('==')[1] for s in expected)")
    check = subprocess.run([sys.executable, "-c", code], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    if not check.returncode:
        return sys.executable
    if not ask("Install pinned Python packages (%s) into this run's isolated workspace?" %
               ", ".join(REQUIREMENTS)):
        raise ValueError("Required Python packages are not installed")
    envdir = workspace / "venv"
    run([sys.executable, "-m", "venv", envdir])
    python = envdir / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    env = dict(os.environ, PIP_CACHE_DIR=str(workspace / "pip-cache"),
               TMPDIR=str(workspace), TEMP=str(workspace), TMP=str(workspace))
    run([python, "-m", "pip", "install", "--only-binary=:all:"] + list(REQUIREMENTS), env=env)
    return str(python)


def resource_files(data):
    names = (["00-%08d.data" % i for i in range(1, 7)] +
             ["%02d-%08d.data" % (group, i) for group in (1, 2, 3, 4, 5, 17) for i in (1, 2)])
    result = [data / name for name in names]
    config = data / ".build.config"
    if not config.is_file():
        config = data / "build.config"
    result.append(config)
    missing = [p.name for p in result if not p.is_file()]
    if missing:
        raise ValueError("Missing game resources: " + ", ".join(missing))
    result.extend(sorted(data.glob("*.data.holes")))
    return result


def tree_size(root):
    return sum(p.stat().st_size for p in root.rglob("*") if p.is_file())


def verify_apk_product(apk, source):
    product = (source / "dm" / "PRODUCT").read_text(encoding="utf-8").splitlines()[0].strip()
    if not product:
        raise ValueError("Source product code is empty")
    marker = product.encode("utf-8") + b"\0"
    with zipfile.ZipFile(apk) as archive:
        names = [name for name in archive.namelist() if re.fullmatch(r"classes\d*\.dex", name)]
        if not names or not any(marker in archive.read(name) for name in names):
            raise ValueError("APK does not contain the source product code; use a matching APK and source")


def verify_bundle(repo):
    manifest = json.loads((repo / "bundle-manifest.json").read_text(encoding="utf-8"))
    if manifest.get("format") != 1 or not isinstance(manifest.get("files"), dict):
        raise ValueError("Invalid local test bundle manifest")
    expected = manifest["files"]
    required = {"D2RMobile-adaptive-debug.apk", "D2RMobile-shell-build-input.zip", "dm/PRODUCT"}
    if not required.issubset(expected):
        raise ValueError("Local test bundle manifest is incomplete")
    for name, digest in expected.items():
        path = Path(name)
        if (path.is_absolute() or ".." in path.parts or "\\" in name or ":" in name or
                not isinstance(digest, str) or not re.fullmatch(r"[0-9a-f]{64}", digest)):
            raise ValueError("Invalid local test bundle manifest entry")
        current = repo
        for part in path.parts:
            current = current / part
            if current.is_symlink():
                raise ValueError("Symlinks are not allowed in a local test bundle")
        if not current.is_file() or extract_game.digest(current) != digest:
            raise ValueError("Local test bundle file missing or changed: " + name)
    source_files = set()
    for path in (repo / "dm").rglob("*"):
        if path.is_symlink():
            raise ValueError("Symlinks are not allowed in a local test bundle")
        if path.is_file() and "__pycache__" not in path.parts and path.suffix != ".pyc":
            source_files.add(path.relative_to(repo).as_posix())
    if source_files != {name for name in expected if name.startswith("dm/")}:
        raise ValueError("Local test bundle source inventory changed")
    products = (repo / "dm/PRODUCT").read_text(encoding="utf-8").splitlines()
    product = products[0].strip() if products else ""
    if product != manifest.get("product"):
        raise ValueError("Local test bundle product code mismatch")
    print("Local test bundle: %s; APK sha256:%s" %
          (manifest.get("label", "custom build"), expected["D2RMobile-adaptive-debug.apk"]), flush=True)
    return repo / "D2RMobile-adaptive-debug.apk", repo / "D2RMobile-shell-build-input.zip"


def copy_source(repo, destination):
    import importlib.util
    path = repo / "dm" / "android" / "tools" / "shell_apk.py"
    spec = importlib.util.spec_from_file_location("d2r_shell_builder", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    module.copy_source(repo, destination)


def android_sdk(repo):
    home, root = os.environ.get("ANDROID_HOME"), os.environ.get("ANDROID_SDK_ROOT")
    if home and root and Path(home).resolve() != Path(root).resolve():
        raise ValueError("ANDROID_HOME and ANDROID_SDK_ROOT point to different SDKs")
    sdk = home or root
    if not sdk or not Path(sdk).is_dir():
        raise ValueError("Set ANDROID_HOME to an Android SDK containing the required SDK, NDK and CMake.")
    sdk = Path(sdk).resolve()
    gradle = (repo / "dm/android/app/build.gradle").read_text(encoding="utf-8")
    api = re.search(r"\bcompileSdk\s+(\d+)", gradle)
    ndk = re.search(r"\bndkVersion\s+['\"]([^'\"]+)['\"]", gradle)
    cmake = re.search(r"\bversion\s+['\"]([0-9.]+)['\"]\s*}", gradle)
    if not api or not ndk or not cmake:
        raise ValueError("Cannot determine Android SDK, NDK and CMake versions from the source build configuration")
    packages = [("platforms;android-" + api.group(1), sdk / "platforms" / ("android-" + api.group(1)) / "android.jar"),
                ("ndk;" + ndk.group(1), sdk / "ndk" / ndk.group(1) / "source.properties"),
                ("cmake;" + cmake.group(1), sdk / "cmake" / cmake.group(1) / "source.properties")]
    missing = [name for name, path in packages if not path.is_file()]
    if missing:
        manager = sdk / "cmdline-tools" / "latest" / "bin" / ("sdkmanager.bat" if os.name == "nt" else "sdkmanager")
        if not manager.is_file():
            raise ValueError("Android SDK packages missing (%s); install SDK command-line tools first" %
                             ", ".join(missing))
        if not ask("Install Android SDK packages %s into %s? The SDK manager may ask you to accept licenses." %
                   (", ".join(missing), sdk)):
            raise ValueError("Required Android SDK packages are missing")
        run([manager, "--sdk_root=" + str(sdk), "--install"] + missing)
        if any(not path.is_file() for _, path in packages):
            raise ValueError("Android SDK manager did not install all required packages")
    return sdk


def ensure_tools(mode, repo, shell_zip, args, workspace):
    hactool = hactool_path(args.hactool, workspace)
    for tool in ("spirv-opt", "spirv-val", "glslc"):
        executable(os.environ.get("GLSLC") if tool == "glslc" else None, tool,
                   "Install the Vulkan SDK or SPIR-V Tools and shaderc.")
    help_text = subprocess.run(["spirv-opt", "--help"], stdout=subprocess.PIPE,
                               stderr=subprocess.STDOUT, check=True).stdout
    if b"--trim-capabilities" not in help_text:
        raise ValueError("spirv-opt is too old; install a version with --trim-capabilities")
    host, translator, texture = shell_prebuilt(shell_zip)
    dotnet = None
    if not translator and not os.environ.get("DM_XLATE_PREBUILT"):
        dotnet = dotnet_path(repo, host, workspace)
    if not texture and not os.environ.get("DM_DESWIZZLE_LIB"):
        executable(None, "clang", "Install clang for the texture helper.")
    if mode == "source":
        executable(None, "git", "Install Git.")
        gradle = gradle_path(args.gradle, workspace)
        java_home = os.environ.get("JAVA_HOME")
        java = str(Path(java_home) / "bin" / ("java.exe" if os.name == "nt" else "java")) if java_home else None
        java = executable(java, "java", "Install JDK 17 or newer and configure JAVA_HOME.")
        result = subprocess.run([java, "-version"], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, check=True)
        match = re.search(rb'(?:openjdk|java) version "(?:1\.)?(\d+)', result.stdout)
        if not match or int(match.group(1)) < 17:
            raise ValueError("Android source build requires JDK 17 or newer")
        result = subprocess.run([gradle, "--version"], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, check=True)
        required = re.search(r"\bGradle ([0-9]+(?:\.[0-9]+)+)", (repo / "dm/android/README.md").read_text(encoding="utf-8"))
        actual = re.search(rb"\bGradle ([0-9]+(?:\.[0-9]+)+)", result.stdout)
        if not required or not actual or actual.group(1).decode() != required.group(1):
            raise ValueError("Gradle version does not match dm/android/README.md")
        sdk = android_sdk(repo)
    else:
        gradle, sdk = None, None
    return hactool, host, texture, gradle, sdk, dotnet


def cleanup_device_stage(adb, serial, stage):
    import shlex
    try:
        android_device.shell(adb, serial, "rm -rf -- " + shlex.quote(stage))
    except (OSError, RuntimeError) as error:
        print("Device staging cleanup failed: %s. The folder may remain at %s; "
              "reconnect the device and remove only that folder if desired." % (error, stage),
              file=sys.stderr, flush=True)


def install(mode, repo, args, workspace):
    bundle_assets = verify_bundle(repo) if mode == "bundle" else None
    pin_path = repo / "release-pin.json"
    pin = json.loads(pin_path.read_text(encoding="utf-8")) if mode == "release" and pin_path.is_file() else None
    packages = [Path(p).resolve() for p in args.packages] if args.packages else sorted(
        p.resolve() for p in Path.cwd().iterdir() if p.is_file() and p.suffix.lower() in (".nsp", ".xci"))
    keys = Path(args.keys).resolve() if args.keys else Path.cwd() / "prod.keys"
    if not packages or not keys.is_file():
        raise ValueError("Place game packages and prod.keys in the current folder, or provide --packages and --keys")
    print("Game packages:", ", ".join(str(p) for p in packages), flush=True)
    if not ask("Use these user-owned game packages and keys?"):
        raise ValueError("Input selection declined")
    total_packages = sum(p.stat().st_size for p in packages)
    # 提取时同时保留 NCA 与 RomFS；构建和导入需要额外空间。 | Extraction keeps unpacked NCAs and extracted RomFS at once; build and import use additional space.
    check_space(workspace, 2 * total_packages + (11 if mode == "source" else 7) * GIB, "Host preflight")
    adb = adb_path(args.adb, workspace)
    serial = android_device.select_device(adb, args.serial)
    android_device.preflight(adb, serial, 6 * GIB, GIB, 128 * 1024 ** 2)
    release = resolve_release(pin) if mode == "release" else None
    expected_commit = release_commit(release["tag_name"]) if release else None
    if pin and pin["commit"] != expected_commit:
        raise ValueError("The release tag no longer points to the pinned source commit")
    shell_zip = Path(args.shell).resolve() if mode != "bundle" and args.shell else None
    if mode == "release":
        shell_zip = release_asset(release, "D2RMobile-shell-build-input.zip", args.shell, workspace)
        apk = release_asset(release, "D2RMobile-android.apk", args.apk, workspace)
    source = workspace / "source"
    if mode == "bundle":
        apk, shell_zip = bundle_assets
        shutil.copytree(repo / "dm", source / "dm")
    elif mode == "source":
        copy_source(repo, source)
        shutil.copyfile(repo / ".gitignore", source / ".gitignore")
        run(["git", "init", "-q", source])
        run(["git", "-C", source, "add", "--", "dm"])
    elif pin:
        if (repo / "dm" / "PRODUCT").read_text(encoding="utf-8").splitlines()[0].strip() != pin["product"]:
            raise ValueError("Bundled source product does not match the release pin")
        shutil.copytree(repo / "dm", source / "dm")
    else:
        executable(None, "git", "Install Git to obtain the source matching the release.")
        if not ask("Clone the source for release %s from GitHub?" % release["tag_name"]):
            raise ValueError("Source download declined")
        run(["git", "clone", "--depth", "1", "--branch", release["tag_name"],
             "https://github.com/" + REPOSITORY + ".git", source])
        commit = subprocess.run(["git", "-C", str(source), "rev-parse", "HEAD"],
                                stdout=subprocess.PIPE, check=True).stdout.decode().strip()
        if commit != expected_commit:
            raise ValueError("Downloaded source does not match the selected release commit")
        print("Release source commit:", commit, flush=True)
    if mode in ("release", "bundle"):
        verify_apk_product(apk, source)
    hactool, host, texture, gradle, sdk, dotnet = ensure_tools(mode, source, shell_zip, args, workspace)
    python = python_environment(workspace)
    game = workspace / "game"
    extract_game.extract(packages, keys, game, workspace / "extraction", hactool)
    resources = resource_files(game / "RomFS" / "data")
    env = dict(os.environ, DM_ROOT=str(workspace / "dm-work"), PYTHONUTF8="1",
               TMPDIR=str(workspace), TEMP=str(workspace), TMP=str(workspace),
               GRADLE_USER_HOME=str(workspace / "gradle"), DOTNET_CLI_HOME=str(workspace / "dotnet"),
               NUGET_PACKAGES=str(workspace / "nuget"))
    if sdk:
        env["ANDROID_HOME"] = env["ANDROID_SDK_ROOT"] = str(sdk)
    if dotnet:
        env["DOTNET_ROOT"] = str(Path(dotnet).resolve().parent)
        env["PATH"] = str(Path(dotnet).resolve().parent) + os.pathsep + env.get("PATH", "")
    if not shell_prebuilt(shell_zip)[1] and not env.get("DM_XLATE_PREBUILT"):
        if not ask("The shader translator build may download .NET dependencies into the workspace. Continue?"):
            raise ValueError("Shader translator build declined")
    command = [python, source / "dm/tools/d2rm_android.py"]
    if shell_zip:
        command += ["--shell", shell_zip]
    command += [game, workspace / "pack"]
    check_space(workspace, 3 * GIB, "Host import-pack preflight")
    run(command, cwd=source, env=env)
    if mode == "source":
        if texture and not env.get("DM_DESWIZZLE_LIB"):
            library = "deswizzle.dll" if os.name == "nt" else "deswizzle.dylib" if sys.platform == "darwin" else "deswizzle.so"
            env["DM_DESWIZZLE_LIB"] = str(Path(env["DM_ROOT"]) / "build" / "tools" / "deswizzle" / host / library)
        check_space(workspace, 5 * GIB, "Host APK-build preflight")
        signing_home = Path.home() / ".d2r-mobile" / "android"
        signing_home.mkdir(parents=True, exist_ok=True, mode=0o700)
        env["ANDROID_USER_HOME"] = str(signing_home)
        print("Persistent debug signing directory:", signing_home, flush=True)
        if not ask("Build the APK? Gradle may download Android build dependencies into the workspace."):
            raise ValueError("APK build declined")
        run([python, source / "dm/android/tools/shell_apk.py", game / "RomFS",
             workspace / "apk-build", "--gradle", gradle], env=env)
        found = list((workspace / "apk-build").glob("android-shell-*/D2RMobile-android-debug.apk"))
        if len(found) != 1:
            raise ValueError("Expected exactly one generated APK")
        apk = found[0]
        verify_apk_product(apk, source)
    pack = workspace / "pack" / "android"
    data_size = sum(p.stat().st_size for p in resources)
    pack_size = tree_size(pack)
    android_device.preflight(adb, serial, data_size, pack_size, apk.stat().st_size)
    state = {}
    try:
        android_device.stage_and_install(adb, serial, pack, resources, apk, workspace, state)
    except (OSError, ValueError, RuntimeError, subprocess.CalledProcessError, KeyboardInterrupt):
        if state.get("stage") and ask("Delete this run's incomplete device staging folder (%s)?" % state["stage"]):
            cleanup_device_stage(adb, serial, state["stage"])
        raise
    if ask("Has the app finished importing successfully, and should its staged import pack be deleted?"):
        import shlex
        path = android_device.DESTINATION + "/android"
        android_device.shell(adb, serial, "rm -rf -- " + shlex.quote(path))
        print("Removed staged import pack; game resources remain on the device.")


def main(mode, repo):
    parser = argparse.ArgumentParser(description="Install D2R Mobile on an Android device using your own game files.")
    parser.add_argument("--packages", nargs="+", help="user-owned base and update packages")
    parser.add_argument("--keys", help="user-owned prod.keys")
    parser.add_argument("--workdir", default=".d2r-installer-work", help="parent for a private run directory")
    parser.add_argument("--serial", help="ADB USB device serial")
    parser.add_argument("--adb", help="path to adb")
    parser.add_argument("--hactool", help="path to hactool")
    if mode != "bundle":
        parser.add_argument("--shell", help="matching release shell zip, or prebuilt tools for source mode")
    if mode == "source":
        parser.add_argument("--gradle", help="path to Gradle")
    if mode == "release":
        parser.add_argument("--apk", help="matching official release APK")
    args = parser.parse_args()
    if sys.version_info < (3, 11):
        parser.error("Python 3.11 or later is required")
    parent = Path(args.workdir).resolve()
    parent.mkdir(parents=True, exist_ok=True)
    workspace = Path(tempfile.mkdtemp(prefix="run-", dir=parent))
    print("Private working directory:", workspace, flush=True)
    try:
        install(mode, Path(repo).resolve(), args, workspace)
    except (OSError, ValueError, RuntimeError, subprocess.CalledProcessError, urllib.error.URLError, KeyError, zipfile.BadZipFile) as error:
        print("Installation failed:", error, file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("\nInstallation interrupted.", file=sys.stderr)
        return 130
    finally:
        if ask("Delete this run's local working directory (%s)?" % workspace):
            shutil.rmtree(workspace)
        else:
            print("Working directory retained:", workspace)
    return 0
