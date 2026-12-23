"""CAMBridge release checker and external installer; standard library only.

Run independently of Fusion, after closing it. Never installs from inside Fusion.
"""
import argparse
import ast
import csv
import hashlib
import io
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import sys
import tempfile
import time
import uuid
import urllib.error
import urllib.parse
import urllib.request
import zipfile
from contextlib import contextmanager

REPO = "cachetoi/cambridge"
RELEASES = "https://github.com/" + REPO + "/releases"
API = "https://api.github.com/repos/" + REPO + "/releases/latest"
FILES = frozenset(("CAMBridge.py", "CAMBridge.manifest", "commands.json",
                   "palette.html", "update.py", "Update-CAMBridge.cmd"))
MAX_ZIP = 8 * 1024 * 1024
MAX_UNPACKED = 16 * 1024 * 1024
VERSION_RE = re.compile(r"v?(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\Z")
HEX = re.compile(r"[0-9a-f]{64}\Z")

def version(value):
    match = VERSION_RE.fullmatch(str(value))
    if not match:
        raise ValueError("Expected a stable major.minor.patch version.")
    return tuple(int(x) for x in match.groups())

def version_text(value):
    return ".".join(map(str, version(value)))

def asset_name(v):
    return "CAMBridge-v" + version_text(v) + "-fusion.zip"

def manifest_version(raw):
    manifest = json.loads(raw)
    if manifest.get("autodeskProduct") != "Fusion360" or manifest.get("type") != "addin":
        raise ValueError("Invalid Fusion add-in manifest.")
    return version_text(manifest["version"])

def installed_version(folder):
    return manifest_version((Path(folder) / "CAMBridge.manifest").read_bytes())

def trusted_url(url):
    p = urllib.parse.urlsplit(url)
    if (p.scheme != "https" or p.hostname not in {
        "api.github.com", "github.com", "release-assets.githubusercontent.com",
        "objects.githubusercontent.com", "github-releases.githubusercontent.com"
    } or p.username or p.password or p.port not in (None, 443)):
        raise ValueError("Untrusted release endpoint.")
    return url

class SafeRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return super().redirect_request(req, fp, code, msg, headers, trusted_url(newurl))

def fetch(url, limit):
    req = urllib.request.Request(trusted_url(url), headers={
        "User-Agent": "CAMBridge-Updater", "Accept": "application/vnd.github+json"
    })
    with urllib.request.build_opener(SafeRedirect()).open(req, timeout=8) as response:
        trusted_url(response.geturl())
        data = response.read(limit + 1)
    if len(data) > limit:
        raise ValueError("Release response exceeds size limit.")
    return data

def latest_release(current, get=fetch):
    current = version_text(current)
    try:
        release = json.loads(get(API, 1024 * 1024))
    except urllib.error.HTTPError as exc:
        if exc.code == 404:
            return {"state": "unavailable", "message": "No accessible published release. See " + RELEASES}
        raise
    tag = release.get("tag_name", "")
    v = version_text(tag)
    if tag != "v" + v or release.get("draft") or release.get("prerelease"):
        raise ValueError("Unexpected release tag or channel.")
    if version(v) <= version(current):
        return {"state": "current", "message": "No newer published version. Installed: " + current}
    name = asset_name(v)
    base = RELEASES + "/download/" + tag + "/"
    matches = {}
    for filename in (name, name + ".sha256"):
        candidates = [a for a in release.get("assets", []) if a.get("name") == filename]
        if len(candidates) != 1 or candidates[0].get("browser_download_url") != base + filename:
            raise ValueError("Release is missing a unique official installation asset: " + filename)
        matches[filename] = candidates[0]
    digest = matches[name].get("digest")
    if digest and not re.fullmatch(r"sha256:[0-9a-f]{64}", digest):
        raise ValueError("Unexpected GitHub asset digest.")
    return {"state": "available", "version": v, "name": name,
            "zip_url": base + name, "hash_url": base + name + ".sha256",
            "digest": digest, "message": "CAMBridge " + v + " is available. Close Fusion, then open the newest Windows setup ZIP from GitHub Releases or run Update-CAMBridge.cmd."}

def parse_checksum(raw, filename):
    value = raw.decode("ascii").strip().split()
    if len(value) != 2 or not HEX.fullmatch(value[0]) or value[1] != filename:
        raise ValueError("Invalid SHA-256 checksum file.")
    return value[0]

def validate_package(data, expected_hash, expected_version=None):
    """Return validated member bytes. Never extract archive paths."""
    if len(data) > MAX_ZIP or not HEX.fullmatch(expected_hash):
        raise ValueError("Invalid archive size or checksum.")
    if hashlib.sha256(data).hexdigest() != expected_hash:
        raise ValueError("Download checksum mismatch.")
    result = {}
    total = 0
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        infos = archive.infolist()
        if len(infos) != len(FILES):
            raise ValueError("Unexpected installation package layout.")
        for info in infos:
            prefix = "CAMBridge/"
            name = info.filename[len(prefix):] if info.filename.startswith(prefix) else ""
            mode = (info.external_attr >> 16) & 0xffff
            if name not in FILES or name in result or info.is_dir() or stat.S_IFMT(mode) not in (0, stat.S_IFREG):
                raise ValueError("Unexpected, duplicate or non-regular archive entry.")
            total += info.file_size
            if total > MAX_UNPACKED:
                raise ValueError("Uncompressed package too large.")
            result[name] = archive.read(info)
    v = manifest_version(result["CAMBridge.manifest"])
    if expected_version is not None and version(v) != version(expected_version):
        raise ValueError("Manifest version does not match release.")
    for name in ("CAMBridge.py", "update.py"):
        ast.parse(result[name].decode("utf-8"), filename=name)
    commands = json.loads(result["commands.json"])
    if not isinstance(commands, list) or not commands:
        raise ValueError("Missing command mappings.")
    return v, result

def download_release(release, get=fetch):
    if release.get("state") != "available":
        raise ValueError("No approved release selected.")
    name = asset_name(release["version"])
    base = RELEASES + "/download/v" + release["version"] + "/"
    if release["zip_url"] != base + name or release["hash_url"] != base + name + ".sha256":
        raise ValueError("Unexpected download URL.")
    expected = parse_checksum(get(release["hash_url"], 1024), name)
    if release.get("digest") and release["digest"] != "sha256:" + expected:
        raise ValueError("GitHub asset digest and checksum disagree.")
    return validate_package(get(release["zip_url"], MAX_ZIP), expected, release["version"])

def _is_link(path):
    return path.is_symlink() or bool(getattr(path.lstat(), "st_file_attributes", 0) & 0x400)

def validate_target(target):
    target = Path(os.path.abspath(target))
    if target.name.casefold() != "cambridge" or not target.is_dir() or _is_link(target):
        raise ValueError("Choose the existing CAMBridge add-in directory, not the repository or a linked folder.")
    if any((p / ".git").exists() for p in (target, *target.parents)):
        raise ValueError("Updater will not modify a Git working tree. Install a separate copy first.")
    for name in ("CAMBridge.py", "CAMBridge.manifest", "commands.json", "palette.html"):
        p = target / name
        if not p.is_file() or _is_link(p):
            raise ValueError("Missing or linked CAMBridge installation file: " + name)
    installed_version(target)
    return target

def ensure_fusion_closed():
    if sys.platform != "win32":
        raise RuntimeError("External installation is supported only on Windows in this release.")
    rows = subprocess.check_output(
        ["tasklist.exe", "/FO", "CSV", "/NH"], text=True, errors="replace", timeout=15
    )
    if any(row and ("fusion" in row[0].lower()) and row[0].lower().endswith(".exe")
           for row in csv.reader(io.StringIO(rows))):
        raise RuntimeError("Fusion appears to be running. Close it and retry.")

@contextmanager
def update_lock(target):
    lock = target.parent / ".CAMBridge-update.lock"
    try:
        lock.mkdir()
    except FileExistsError:
        raise RuntimeError("An update lock exists. Finish the other update or read recovery instructions.")
    try:
        yield
    finally:
        lock.rmdir()

def backup_name(target, kind="backup"):
    return target.parent / (".CAMBridge-" + kind + "-" + time.strftime("%Y%m%d-%H%M%S") + "-" + uuid.uuid4().hex[:8])

def _rename(source, destination):
    source.rename(destination)

def install(target, package, check_closed=ensure_fusion_closed, rename=_rename):
    """Caller must validate package and obtain approval first. Restore on swap failure."""
    target = validate_target(target)
    v, files = package
    if set(files) != FILES or manifest_version(files["CAMBridge.manifest"]) != v:
        raise ValueError("Invalid validated package.")
    check_closed()
    with update_lock(target):
        if version(v) <= version(installed_version(target)):
            raise ValueError("Only newer versions may be installed. Use rollback for older versions.")
        backup = backup_name(target)
        with tempfile.TemporaryDirectory(prefix=".CAMBridge-stage-", dir=target.parent) as temp:
            staged = Path(temp) / "CAMBridge"
            staged.mkdir()
            for name, raw in files.items():
                (staged / name).write_bytes(raw)
            if installed_version(staged) != v:
                raise ValueError("Staging verification failed.")
            check_closed()
            rename(target, backup)
            try:
                rename(staged, target)
            except BaseException:
                try:
                    rename(backup, target)
                except Exception as exc:
                    raise RuntimeError("Restore failed; original files remain at " + str(backup)) from exc
                raise
        return backup

def latest_backup(target):
    target = validate_target(target)
    options = sorted(target.parent.glob(".CAMBridge-backup-*"), reverse=True)
    for p in options:
        if p.is_dir() and not _is_link(p) and (p / "CAMBridge.py").is_file():
            installed_version(p)
            return p
    raise ValueError("No CAMBridge backup found.")

def rollback(target, check_closed=ensure_fusion_closed, rename=_rename):
    target = validate_target(target)
    check_closed()
    with update_lock(target):
        old = latest_backup(target)
        displaced = backup_name(target, "displaced")
        check_closed()
        rename(target, displaced)
        try:
            rename(old, target)
        except BaseException:
            try:
                rename(displaced, target)
            except Exception as exc:
                raise RuntimeError("Restore failed; files remain at " + str(displaced)) from exc
            raise
        return displaced

def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--target", type=Path, default=Path(__file__).resolve().parent)
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--rollback", action="store_true")
    parser.add_argument("--zip", type=Path, help="Offline release ZIP; requires adjacent .sha256 file")
    args = parser.parse_args(argv)
    target = validate_target(args.target)
    current = installed_version(target)
    print("Installed CAMBridge", current, "at", target)
    if args.rollback:
        old = latest_backup(target)
        print("Previous version:", installed_version(old))
        if input("Close all Fusion windows. Type ROLLBACK to restore: ").strip() == "ROLLBACK":
            print("Restored previous version. Replaced version retained at", rollback(target))
        return
    if args.zip:
        if args.check:
            parser.error("--check cannot be combined with --zip")
        name = args.zip.name
        expected = parse_checksum(Path(str(args.zip) + ".sha256").read_bytes(), name)
        if args.zip.stat().st_size > MAX_ZIP:
            raise ValueError("Archive exceeds size limit.")
        package = validate_package(args.zip.read_bytes(), expected)
        if name != asset_name(package[0]):
            raise ValueError("Offline ZIP filename does not match its version.")
        v = package[0]
        print("Verified local package:", v)
        if version(v) <= version(current):
            raise ValueError("Package is not newer.")
    else:
        release = latest_release(current)
        print(release["message"])
        if args.check or release["state"] != "available":
            return
        v = release["version"]
        package = None
    ensure_fusion_closed()
    if input("Close Fusion. Install CAMBridge " + v + "? Type UPDATE to approve: ").strip() != "UPDATE":
        print("Cancelled. No files changed.")
        return
    if package is None:
        package = download_release(release)
    print("Updated to", v, ". Previous version saved at", install(target, package))
    print("Reopen Fusion and run CAMBridge.")

if __name__ == "__main__":
    try:
        main()
    except (Exception, KeyboardInterrupt) as exc:
        print("CAMBridge update stopped:", exc, file=sys.stderr)
        sys.exit(1)
