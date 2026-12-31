"""Check the downloadable contents of a model release through the CLI."""

import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
LICENSE = "DreamVault-Asset-License-1.0.md"


class PackageTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.home = Path(temp.name)
        self.repo = self.home / "checkout"
        self.repo.mkdir()
        shutil.copy(ROOT / "vault.py", self.repo)
        shutil.copytree(ROOT / "licenses", self.repo / "licenses")
        self.source = self.home / "reviewed"
        (self.source / "textures").mkdir(parents=True)
        self.files = {"lantern.blend": b"source", "lantern.glb": b"export",
                      "textures/brass.png": b"material"}
        for name, data in self.files.items():
            (self.source / name).write_bytes(data)
        (self.source / "asset.md").write_text("private notes")
        self.archive = self.repo / "published/lantern-v1.zip"

    def package(self, *files, name="lantern-v1", status=0):
        result = subprocess.run(
            [sys.executable, self.repo / "vault.py", "package", name, "./reviewed", *files],
            cwd=self.home, env=dict(os.environ, DREAMVAULT_HOME=str(self.home / "external"),
                                    PYTHONIOENCODING="ascii"),
            encoding="utf-8", capture_output=True,
        )
        self.assertEqual(result.returncode, status, result.stdout + result.stderr)
        return result.stderr if status else result.stdout

    def test_downloads_are_independently_licensed(self):
        os.utime(self.source / "lantern.glb", (0, 0))
        for version, files in [("lantern-v1", self.files), ("glb-only", ["lantern.glb"])]:
            output = self.package(*files, name=version)
            with ZipFile(self.archive.with_name(version + ".zip")) as archive:
                self.assertEqual(sorted(archive.namelist()), sorted([*files, LICENSE, "NOTICE.txt"]))
                for name in files:
                    self.assertEqual(archive.read(name), self.files[name])
                    self.assertEqual((self.source / name).read_bytes(), self.files[name])
                self.assertEqual(archive.read(LICENSE), (ROOT / "licenses" / LICENSE).read_bytes())
                notice = archive.read("NOTICE.txt").decode()
                self.assertIn("Models by MachineDreamsTV — DreamVault — https://github.com/DevGuyRash/dreamvault", notice)
                self.assertIn("DreamVault Asset License 1.0", notice)
                self.assertEqual(notice.splitlines()[4:], ["- " + path for path in files])
                self.assertIn(notice, output)

    def test_refuses_to_replace_a_release(self):
        self.package("lantern.glb")
        before = self.archive.read_bytes()
        self.package("lantern.blend", status=1)
        self.assertEqual(before, self.archive.read_bytes())

    def test_refuses_incomplete_attribution(self):
        license_file = self.repo / "licenses" / LICENSE
        license_file.write_text("> Models by MachineDreamsTV — DreamVault\n", encoding="utf-8")
        self.assertIn("credit", self.package("lantern.glb", status=1))
        self.assertFalse(self.archive.exists())

    def test_refuses_unsafe_or_incomplete_packages(self):
        (self.source / "notice.TXT").touch()
        (self.source / "alias").symlink_to(self.source / "textures")
        (self.source / "pointer.glb").write_text("version https://git-lfs.github.com/spec/v1\n")
        for name in ["notice.TXT", "../checkout/vault.py", "alias/brass.png",
                     "pointer.glb", "lantern.glb", "missing.glb", "textures"]:
            with self.subTest(name=name):
                self.package("lantern.glb", name, status=1)
                self.assertFalse(self.archive.exists())
        self.package("lantern.glb", name="../escape", status=1)
        self.assertFalse((self.repo / "escape.zip").exists())
        (self.repo / "licenses" / LICENSE).unlink()
        self.package("lantern.glb", status=1)
        self.assertFalse(self.archive.exists())
