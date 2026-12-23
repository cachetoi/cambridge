"""Create the exact installable ZIP and SHA-256 sidecar from a versioned checkout."""
import argparse
import hashlib
import importlib.util
from pathlib import Path
import zipfile
from windows_setup import package_windows

ROOT = Path(__file__).resolve().parents[1]
NATIVE = ROOT / "fusion/CAMBridge"
spec = importlib.util.spec_from_file_location("release_update", NATIVE / "update.py")
update = importlib.util.module_from_spec(spec)
spec.loader.exec_module(update)

def package(output, tag):
    v = update.installed_version(NATIVE)
    if tag != "v" + v:
        raise ValueError("Release tag must match manifest version exactly: v" + v)
    output = Path(output)
    output.mkdir(parents=True, exist_ok=True)
    archive = output / update.asset_name(v)
    with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as z:
        for name in sorted(update.FILES):
            info = zipfile.ZipInfo("CAMBridge/" + name, (2020, 1, 1, 0, 0, 0))
            info.external_attr = (0o100644 << 16)
            z.writestr(info, (NATIVE / name).read_bytes(), compress_type=zipfile.ZIP_DEFLATED)
    data = archive.read_bytes()
    digest = hashlib.sha256(data).hexdigest()
    update.validate_package(data, digest, v)
    Path(str(archive) + ".sha256").write_text(digest + "  " + archive.name + "\n", encoding="ascii")
    print(package_windows(output, v, {name: (NATIVE / name).read_bytes() for name in update.FILES}))
    print(archive)
    return archive

if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--tag", required=True)
    p.add_argument("--out", type=Path, default=ROOT / "dist")
    a = p.parse_args()
    package(a.out, a.tag)
