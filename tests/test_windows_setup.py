import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from package_release import package, update

class WindowsSetupTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="cambridge setup test ")
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.v = update.installed_version(ROOT / "fusion/CAMBridge")
        self.native = package(self.root, "v" + self.v)
        self.setup = self.root / ("CAMBridge-v" + self.v + "-windows-setup.zip")
        self.extracted = self.root / "extracted package"
        with zipfile.ZipFile(self.setup) as z:
            z.extractall(self.extracted)
        self.appdata = self.root / "fake appdata"
        self.appdata.mkdir()
        self.target = self.appdata / "Autodesk/Autodesk Fusion 360/API/AddIns/CAMBridge"

    def test_setup_package_is_separate_and_matches_updater(self):
        with zipfile.ZipFile(self.setup) as setup, zipfile.ZipFile(self.native) as native:
            self.assertEqual(set(setup.namelist()), set(native.namelist()) | {"Install-CAMBridge.cmd", "START-HERE.txt"})
            for name in native.namelist():
                self.assertEqual(setup.read(name), native.read(name))
            cmd = setup.read("Install-CAMBridge.cmd").decode("ascii")
            self.assertNotIn("-ExecutionPolicy", cmd)
            self.assertNotIn("python.exe", cmd)
            self.assertIn("Type INSTALL", cmd)
            self.assertIn("CAMBridge-backups", cmd)
            self.assertIn("Get-FileHash", cmd)
        expected = Path(str(self.setup) + ".sha256").read_text().split()[0]
        self.assertEqual(expected, hashlib.sha256(self.setup.read_bytes()).hexdigest())

    def test_tag_must_match(self):
        with self.assertRaises(ValueError):
            package(self.root, "v999.0.0")

    def run_installer(self, response):
        env = dict(os.environ, APPDATA=str(self.appdata))
        return subprocess.run(["cmd.exe", "/d", "/c", "Install-CAMBridge.cmd"],
                              cwd=self.extracted, env=env, input=response + "\n\n",
                              text=True, capture_output=True, timeout=60)

    @unittest.skipUnless(sys.platform == "win32", "Windows launcher execution required")
    def test_windows_first_install_and_backup(self):
        cancelled = self.run_installer("NO")
        self.assertEqual(cancelled.returncode, 0, cancelled.stdout + cancelled.stderr)
        self.assertFalse(self.target.exists())
        first = self.run_installer("INSTALL")
        self.assertEqual(first.returncode, 0, first.stdout + first.stderr)
        self.assertEqual(update.installed_version(self.target), self.v)
        (self.target / "local.txt").write_text("retained")
        second = self.run_installer("INSTALL")
        self.assertEqual(second.returncode, 0, second.stdout + second.stderr)
        backups = list((self.target.parent.parent / "CAMBridge-backups").glob("CAMBridge-*"))
        self.assertEqual(len(backups), 1)
        self.assertEqual((backups[0] / "local.txt").read_text(), "retained")

    @unittest.skipUnless(sys.platform == "win32", "Windows launcher execution required")
    def test_windows_tamper_rejected(self):
        (self.extracted / "CAMBridge/CAMBridge.py").write_text("tampered")
        result = self.run_installer("INSTALL")
        self.assertNotEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertFalse(self.target.exists())

if __name__ == "__main__":
    unittest.main()
