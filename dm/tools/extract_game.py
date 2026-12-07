#!/usr/bin/env python3
"""从用户自己的 Switch 游戏包中提取支持的更新。 | Extract the supported game update from the user's own Switch packages."""

import hashlib
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile


SUPPORTED = {
    "bfe6f4d733ca56b9ca52fdda108f33284337b63d8490d166acc06d63aa2b4b5a": (1, 0, 35, 0),
    "55fd909bb7230b002357e5b0d8499c11f06888f345c49e69eb4734df44a27d0e": (1, 0, 34, 0),
}
MODULES = {
    "sdk": "1c9f198a91c0bcfee5cf8f5b53fb941895e91334dfb766ce79fc68576797f017",
    "subsdk0": "67a38fcf89cd13e040a021eb3d157072f38ebf6680a907874c35c7b231b5d4e2",
}


def digest(path):
    with path.open("rb") as stream:
        result = hashlib.sha256()
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            result.update(chunk)
    return result.hexdigest()


def ticket_key(data):
    if len(data) < 4:
        raise ValueError("Truncated ticket")
    offset = {0x10000: 0x240, 0x10003: 0x240, 0x10001: 0x140,
              0x10004: 0x140, 0x10002: 0x80, 0x10005: 0x80}.get(
                  int.from_bytes(data[:4], "little"))
    if offset is None:
        return None
    if len(data) < offset + 0x170:
        raise ValueError("Truncated ticket")
    if data[offset + 0x141] != 0:
        return None
    return data[offset + 0x160:offset + 0x170].hex(), data[offset + 0x40:offset + 0x50].hex()


def key_error_hint(output, keys):
    match = re.search(rb"Key \(([0-9a-fA-F]+)\).*must be", output)
    if not match:
        return ""
    value = match.group(1).lower()
    for line in keys.read_bytes().splitlines():
        name, sep, key = line.partition(b"=")
        name = name.strip()
        if sep and key.strip().lower() == value and re.fullmatch(rb"[A-Za-z_][A-Za-z0-9_]*", name):
            return "; invalid key length for %s in prod.keys" % name.decode("ascii")
    return "; a key has an invalid length in prod.keys or title.keys"


def extract(packages, keys, output, workspace, hactool):
    packages = [Path(p).resolve() for p in packages]
    keys, output, workspace = Path(keys).resolve(), Path(output), Path(workspace)
    if not packages or any(not p.is_file() or p.suffix.lower() not in (".nsp", ".xci") for p in packages):
        raise ValueError("Supply existing .nsp or .xci game packages")
    if not keys.is_file():
        raise ValueError("The prod.keys file does not exist")
    if output.exists():
        raise FileExistsError("Refusing to overwrite existing output: " + str(output))
    workspace.mkdir(parents=True, exist_ok=True)
    nca_dir = workspace / "nca"
    nca_dir.mkdir()
    with tempfile.TemporaryDirectory(prefix="keys-", dir=workspace) as home:
        switch = Path(home) / ".switch"
        switch.mkdir(mode=0o700)
        private_keys = switch / "prod.keys"
        with private_keys.open("xb") as target, keys.open("rb") as source:
            os.chmod(private_keys, 0o600)
            shutil.copyfileobj(source, target)
        titles = switch / "title.keys"
        existing_titles = Path.home() / ".switch" / "title.keys"
        with titles.open("xb") as target:
            os.chmod(titles, 0o600)
            if existing_titles.is_file():
                target.write(existing_titles.read_bytes().rstrip(b"\r\n") + b"\n")
        env = dict(os.environ, HOME=home, USERPROFILE=home)

        def ht(args, stage, allow_failure=False):
            result = subprocess.run(
                [str(hactool), "-k", str(private_keys), "--disablekeywarns", "--suppresskeys"] + args,
                env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
            )
            if result.returncode and not allow_failure:
                # 密钥格式错误时 hactool 可能打印密钥值，绝不显示其输出。 | hactool can print key values on malformed keys; never expose its output.
                raise RuntimeError("hactool failed during %s (exit %d); check your keys and package%s" %
                                   (stage, result.returncode, key_error_hint(result.stdout, private_keys)))
            return result

        for package in packages:
            kind = "xci" if package.suffix.lower() == ".xci" else "pfs0"
            outarg = "--securedir=" if kind == "xci" else "--outdir="
            ht(["-t", kind, outarg + str(nca_dir), str(package)], "package extraction")
        with titles.open("ab") as target:
            for ticket in sorted(nca_dir.glob("*.tik")):
                pair = ticket_key(ticket.read_bytes())
                if pair:
                    target.write(("%s = %s\n" % pair).encode("ascii"))
                else:
                    print("Ticket is personalized or has an unknown signature; a local title.keys may be required.")

        bases, updates = [], []
        for nca in sorted(nca_dir.glob("*.nca")):
            if nca.name.endswith(".cnmt.nca"):
                continue
            result = ht(["-t", "nca", str(nca)], "NCA inspection", allow_failure=True)
            if result.returncode:
                continue
            text = result.stdout.decode("utf-8", "replace")
            if re.search(r"Content Type:\s*Program", text) and re.search(r"^Title ID:\s*0100726014352000", text, re.M):
                (updates if "BKTR" in text else bases).append(nca)
        if len(bases) != 1 or not updates:
            raise ValueError("Expected one base game and at least one update; check packages and title keys")
        candidates = []
        for index, update in enumerate(updates):
            exefs = workspace / ("candidate-%d" % index)
            result = ht(["-t", "nca", "--basenca=" + str(bases[0]),
                         "--exefsdir=" + str(exefs), str(update)], "update inspection", allow_failure=True)
            main = exefs / "main"
            if not result.returncode and main.is_file() and digest(main) in SUPPORTED:
                candidates.append((SUPPORTED[digest(main)], update))
        if not candidates:
            raise ValueError("No supported update found (requires 1.0.34.0 or 1.0.35.0)")
        version, update = max(candidates)
        output.mkdir(parents=True, exist_ok=False)
        ht(["-t", "nca", "--basenca=" + str(bases[0]),
            "--exefsdir=" + str(output / "ExeFS"), "--romfsdir=" + str(output / "RomFS"),
            str(update)], "update extraction")
        for name, expected in MODULES.items():
            path = output / "ExeFS" / name
            if not path.is_file() or digest(path) != expected:
                raise ValueError("Extracted %s is missing or does not match the supported release" % name)
        main = output / "ExeFS" / "main"
        if not main.is_file() or SUPPORTED.get(digest(main)) != version:
            raise ValueError("Extracted main does not match the selected update")
        if not (output / "RomFS" / "data" / "build_manifest.psv").is_file():
            raise ValueError("Extracted game resource manifest is missing")
        print("Extracted supported update " + ".".join(map(str, version)), flush=True)
    return output
