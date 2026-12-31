"""Exercise the CLI against real files and an isolated Git repository."""

import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


class VaultTest(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.home = Path(work.name)
        self.holding = self.home / "holding"
        self.library = self.home / "vault/library"
        self.script = self.home / "vault.py"
        shutil.copy(ROOT / "vault.py", self.script)
        self.env = os.environ.copy()
        self.env.pop("DREAMVAULT_HOME", None)
        self.cli("init")

    def cli(self, *args, status=0):
        result = subprocess.run(
            [sys.executable, self.script, *args],
            cwd=self.home, env=self.env,
            capture_output=True, text=True,
        )
        self.assertEqual(result.returncode, status, result.stdout + result.stderr)
        return result.stderr if status else result.stdout

    def test_mixed_drop_preview_apply_reuse_and_discovery(self):
        batch = self.holding / "shoot 1"
        scene = batch / "River rig"
        (scene / "textures").mkdir(parents=True)
        (scene / "textures/Skin.PNG").write_bytes(b"pixels")
        (scene / "rig.gltf").write_text('{"images":[{"uri":"textures/Skin.PNG"}]}')
        for name in ["front.JPG", "back.JPG", "voice.wav", "unknown", ".hidden.JPG"]:
            (batch / name).write_bytes(name.encode())
        (self.holding / "other.JPG").touch()
        sort = ("sort", "--from", "shoot 1",
                "--to", "library/characters/river/references/turnaround", "*.JPG",
                "--to", "library/characters/river/source", "River rig",
                "--to", "projects/youtube/pilot/audio", "voice.wav")
        self.assertIn("Planned 4, held 2", self.cli(*sort))
        self.assertEqual(list(self.library.iterdir()), [])
        self.assertEqual(len(list(batch.iterdir())), 6)
        self.assertIn("Moved 4, held 2", self.cli("apply", *sort[1:]))
        self.assertEqual(sorted(p.name for p in batch.iterdir()), [".hidden.JPG", "unknown"])
        self.assertTrue((self.holding / "other.JPG").is_file())
        river = self.library / "characters/river"
        for name in ["front.JPG", "back.JPG"]:
            self.assertEqual((river / "references/turnaround" / name).read_bytes(), name.encode())
        rig = river / "source/River rig"
        self.assertEqual((rig / "textures/Skin.PNG").read_bytes(), b"pixels")
        self.assertIn("textures/Skin.PNG", (rig / "rig.gltf").read_text())
        pilot = self.home / "vault/projects/youtube/pilot"
        self.assertEqual((pilot / "audio/voice.wav").read_bytes(), b"voice.wav")
        self.assertEqual(self.cli("find").splitlines(), ["library/characters/river", "projects/youtube/pilot"])
        card = river / "asset.md"
        self.assertIn("unknown", card.read_text())
        card.write_text("Narrator for the intro")
        self.cli("apply", "--to", "library/characters/river/references", "*")
        self.assertEqual(card.read_text(), "Narrator for the intro")
        self.assertEqual(self.cli("find", "NARRATOR").strip(), "library/characters/river")
        self.assertEqual(self.cli("find", "pilot").strip(), "projects/youtube/pilot")

    def test_reject_entire_plan_on_conflict(self):
        for name in ["a", "b"]:
            (self.holding / name).write_text("new")
        target = "library/shaders/fog/source"
        folder = self.home / "vault" / target
        folder.mkdir(parents=True)
        (folder / "b").write_text("original")
        for args, error in [
            (["--to", target, "a", "b"], "Already exists"),
            (["--to", target, "a", "a*"], "Overlapping"),
            (["--to", target, "a", "*.gif"], "No matches"),
            (["--to", target, "a", "--to", target + "/a", "b"], "inside another import"),
            (["--to", "library/../bad/path", "a"], "lowercase slugs"),
            (["--from", "..", "--to", target, "*"], "subfolder"),
        ]:
            with self.subTest(args=args):
                self.assertIn(error, self.cli("apply", *args, status=1))
                self.assertFalse((folder / "a").exists())
                self.assertEqual((folder / "b").read_text(), "original")
                self.assertEqual((self.holding / "a").read_text(), "new")
                self.assertEqual((self.holding / "b").read_text(), "new")

    def test_symlinks_in_bundle_or_destination_are_rejected(self):
        bundle = self.holding / "pack"
        bundle.mkdir()
        link = bundle / "bad"
        link.symlink_to(self.home / "outside")
        args = ("apply", "--to", "library/props/tree/source", "*")
        self.assertIn("symbolic link", self.cli(*args, status=1))
        link.unlink()
        (self.library / "props").symlink_to(self.home)
        self.assertIn("real directory", self.cli(*args, status=1))
        self.assertTrue(bundle.is_dir())
        self.assertFalse((self.home / "tree").exists())

    def test_storage_override_boundaries(self):
        for value in ["media", str(self.home / "media")]:
            self.env["DREAMVAULT_HOME"] = value
            self.assertIn("DREAMVAULT_HOME", self.cli("init", status=1))
            self.assertFalse((self.home / "media").exists())
        with tempfile.TemporaryDirectory() as external:
            self.env["DREAMVAULT_HOME"] = external
            self.cli("init")
            (Path(external) / "holding/song.wav").touch()
            self.assertIn("song.wav", self.cli("sort"))
            self.assertEqual(list(self.holding.iterdir()), [])

    def test_preview_cannot_move_even_with_flag_like_filename(self):
        for name in ["one", "--apply"]:
            (self.holding / name).touch()
        args = ("sort", "--to", "library/audio/night/raw", "one")
        self.assertIn("--apply", self.cli(*args, "--apply", status=2))
        self.assertIn("Planned 2", self.cli(*args, "[-]-apply"))
        self.assertEqual(sorted(p.name for p in self.holding.iterdir()), ["--apply", "one"])

    def test_nested_batch_and_literal_brackets(self):
        day = self.holding / "shoot/day1"
        day.mkdir(parents=True)
        for name in ["take 1.wav", "take [1].wav"]:
            (day / name).write_text(name)
        route = ("--to", "library/audio/night/raw", "take [1].wav")
        (self.holding / "alias").symlink_to(self.holding / "shoot")
        for invalid in ["shoot/../shoot/day1", str(day), "alias/day1"]:
            self.cli("apply", "--from", invalid, *route, status=1)
        self.cli("apply", "--from", "shoot/day1", *route)
        self.assertEqual(list(day.iterdir()), [day / "take 1.wav"])
        target = self.library / "audio/night/raw/take [1].wav"
        self.assertEqual(target.read_text(), "take [1].wav")

    def test_git_boundary_and_lfs_storage(self):
        def git(*args):
            return subprocess.check_output(["git", *args], cwd=self.home, text=True)

        git("init", "-q")
        git("lfs", "install", "--local")
        for name in [".gitignore", ".gitattributes"]:
            shutil.copy(ROOT / name, self.home)
        (self.holding / "private.jpg").touch()
        (self.holding / "rough.mov").write_bytes(b"private footage")
        self.cli("apply", "--to", "projects/film/demo/raw", "*.mov")
        public = self.home / "published"
        public.mkdir()
        for ext in ["wav", "mp4", "uasset", "blend", "png", "bin", "gd", "shader", "gltf", "md"]:
            (public / f"demo.{ext}").write_bytes(b"sample\n")
        git("add", ".")
        self.assertEqual(set(git("ls-files").splitlines()),
                         {".gitignore", ".gitattributes", "vault.py"} |
                         {f"published/{file.name}" for file in public.iterdir()})
        self.assertEqual(set(git("lfs", "ls-files", "--name-only").splitlines()),
                         {f"published/demo.{ext}" for ext in ["wav", "mp4", "uasset", "blend", "png", "bin"]})
