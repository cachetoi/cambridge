import hashlib
import importlib.util
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import MagicMock, patch
import sys
import types
import runpy
import urllib.error
import zipfile

ROOT = Path(__file__).resolve().parents[1]
NATIVE = ROOT / "fusion/CAMBridge"
spec = importlib.util.spec_from_file_location("cb_update", NATIVE / "update.py")
u = importlib.util.module_from_spec(spec)
spec.loader.exec_module(u)

def make_package(v="0.1.2", change=None):
    files = {"CAMBridge/" + name: (NATIVE / name).read_bytes() for name in u.FILES}
    data = json.loads(files["CAMBridge/CAMBridge.manifest"])
    data["version"] = v
    files["CAMBridge/CAMBridge.manifest"] = json.dumps(data).encode()
    if change:
        change(files)
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        for name, raw in files.items():
            z.writestr(name, raw)
    raw = buf.getvalue()
    return raw, hashlib.sha256(raw).hexdigest()

def release(v="0.1.2"):
    name = u.asset_name(v)
    base = u.RELEASES + "/download/v" + v + "/"
    return {"tag_name": "v" + v, "draft": False, "prerelease": False, "assets": [
        {"name": n, "browser_download_url": base + n} for n in (name, name + ".sha256")
    ]}

class UpdateTests(unittest.TestCase):
    def test_versions(self):
        self.assertGreater(u.version("0.10.0"), u.version("0.9.9"))
        for v in ("v0.1.1-rc1", "0.1", "v0.01.0"):
            with self.assertRaises(ValueError):
                u.version(v)

    def test_no_update(self):
        for version in ("0.1.1", "0.1.0"):
            r = u.latest_release("0.1.1", lambda *_: json.dumps(release(version)).encode())
            self.assertEqual(r["state"], "current")

    def test_not_published(self):
        def missing(*_):
            raise urllib.error.HTTPError(u.API, 404, "not found", None, None)
        self.assertEqual(u.latest_release("0.1.1", missing)["state"], "unavailable")

    def test_release_download(self):
        r = u.latest_release("0.1.1", lambda *_: json.dumps(release()).encode())
        raw, digest = make_package()
        files = {r["zip_url"]: raw, r["hash_url"]: (digest + "  " + r["name"]).encode()}
        v, contents = u.download_release(r, lambda url, _: files[url])
        self.assertEqual(v, "0.1.2")
        self.assertEqual(set(contents), u.FILES)

    def test_bad_release(self):
        for mutate in (
            lambda r: r.update(prerelease=True),
            lambda r: r["assets"].pop(),
            lambda r: r["assets"][0].update(browser_download_url="https://example.org/payload.zip"),
            lambda r: r["assets"].append(r["assets"][0]),
        ):
            r = release()
            mutate(r)
            with self.assertRaises(ValueError):
                u.latest_release("0.1.1", lambda *_: json.dumps(r).encode())

    def test_checksum_and_version(self):
        raw, digest = make_package()
        with self.assertRaises(ValueError):
            u.validate_package(raw, "0" * 64)
        with self.assertRaises(ValueError):
            u.validate_package(raw, digest, "0.1.3")
        with self.assertRaises(ValueError):
            u.parse_checksum((digest + "  other.zip").encode(), "expected.zip")

    def test_traversal_and_extra_file(self):
        for malicious in ("../escape.py", "CAMBridge/../escape.py", "CAMBridge/unknown.exe", "CAMBridge/CAMBRIDGE.PY"):
            def mutate(files):
                files[malicious] = files.pop("CAMBridge/CAMBridge.py")
            raw, digest = make_package(change=mutate)
            with self.assertRaises(ValueError):
                u.validate_package(raw, digest)

    def test_symlink_archive(self):
        raw, _ = make_package()
        buf = io.BytesIO()
        with zipfile.ZipFile(io.BytesIO(raw)) as src, zipfile.ZipFile(buf, "w") as dst:
            for name in src.namelist():
                info = zipfile.ZipInfo(name)
                if name.endswith("CAMBridge.py"):
                    info.external_attr = (0o120777 << 16)
                dst.writestr(info, src.read(name))
        raw = buf.getvalue()
        with self.assertRaises(ValueError):
            u.validate_package(raw, hashlib.sha256(raw).hexdigest())

    def test_duplicate_archive(self):
        raw, _ = make_package()
        buf = io.BytesIO()
        names = list(u.FILES)
        from warnings import catch_warnings, simplefilter
        with catch_warnings():
            simplefilter("ignore")
            with zipfile.ZipFile(buf, "w") as dst, zipfile.ZipFile(io.BytesIO(raw)) as src:
                for name in [*names[:-1], names[0]]:
                    full = "CAMBridge/" + name
                    dst.writestr(full, src.read(full))
        raw = buf.getvalue()
        with self.assertRaises(ValueError):
            u.validate_package(raw, hashlib.sha256(raw).hexdigest())

    def test_untrusted_redirect(self):
        for url in ("http://github.com/file", "https://github.com.evil.com/file",
                    "https://x@github.com/file", "https://github.com:123/file"):
            with self.assertRaises(ValueError):
                u.trusted_url(url)

    def installation(self, base):
        target = base / "CAMBridge"
        target.mkdir()
        v, files = u.validate_package(*make_package("0.1.1"))
        for name, content in files.items():
            (target / name).write_bytes(content)
        (target / "local-note.txt").write_text("keep my backup")
        return target

    def test_install_and_rollback(self):
        with tempfile.TemporaryDirectory() as temp:
            target = self.installation(Path(temp))
            package = u.validate_package(*make_package())
            previous = u.install(target, package, check_closed=lambda: None)
            self.assertEqual(u.installed_version(target), "0.1.2")
            self.assertEqual(u.installed_version(previous), "0.1.1")
            self.assertTrue((previous / "local-note.txt").exists())
            displaced = u.rollback(target, check_closed=lambda: None)
            self.assertEqual(u.installed_version(target), "0.1.1")
            self.assertEqual(u.installed_version(displaced), "0.1.2")

    def test_rollback_on_install_failure(self):
        with tempfile.TemporaryDirectory() as temp:
            target = self.installation(Path(temp))
            count = 0
            def rename(src, dst):
                nonlocal count
                count += 1
                if count == 2:
                    raise OSError("simulated lock")
                src.rename(dst)
            with self.assertRaises(OSError):
                u.install(target, u.validate_package(*make_package()), check_closed=lambda: None, rename=rename)
            self.assertEqual(u.installed_version(target), "0.1.1")
            self.assertTrue((target / "local-note.txt").exists())

    def test_running_and_git_guards(self):
        with tempfile.TemporaryDirectory() as temp:
            target = self.installation(Path(temp))
            def running():
                raise RuntimeError("Fusion running")
            with self.assertRaises(RuntimeError):
                u.install(target, u.validate_package(*make_package()), check_closed=running)
            (target.parent / ".git").mkdir()
            with self.assertRaises(ValueError):
                u.validate_target(target)
            self.assertEqual(u.installed_version(target), "0.1.1")

    def test_downgrade_refused(self):
        with tempfile.TemporaryDirectory() as temp:
            target = self.installation(Path(temp))
            with self.assertRaises(ValueError):
                u.install(target, u.validate_package(*make_package("0.1.0")), check_closed=lambda: None)

    def test_lock_refuses_concurrent_update(self):
        with tempfile.TemporaryDirectory() as temp:
            target = self.installation(Path(temp))
            with u.update_lock(target):
                with self.assertRaises(RuntimeError):
                    u.install(target, u.validate_package(*make_package()), check_closed=lambda: None)

    def test_palette_startup_without_toolbar(self):
        core = MagicMock()
        core.HTMLEventHandler = object
        modules = {"adsk": types.SimpleNamespace(core=core), "adsk.core": core}
        with patch.dict(sys.modules, modules):
            m = runpy.run_path(str(NATIVE / "CAMBridge.py"))
            ui = core.Application.get().userInterface
            ui.palettes.itemById.return_value = None
            m["run"](None)
            ui.palettes.add.assert_called_once()
            ui.messageBox.assert_not_called()
            ui.workspaces.itemById.assert_not_called()
            m["stop"](None)
            ui.palettes.add.return_value.deleteMe.assert_called_once()

if __name__ == "__main__":
    unittest.main()
