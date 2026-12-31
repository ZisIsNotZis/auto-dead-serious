import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

from retention import RetentionError, recovery_metadata, restore


def git(*args, cwd=None):
    return subprocess.run(["git", *args], cwd=cwd, check=True, text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE).stdout.strip()


class RetentionTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        local = self.root / "_local"
        local.mkdir(mode=0o700)
        self.project = "sample_project"
        self.owner = "sample_owner"
        self.commit = ""
        self.source = self.root / "source"
        self.source.mkdir(mode=0o700)
        git("init", "-q", cwd=self.source)
        git("config", "user.name", "fixture", cwd=self.source)
        git("config", "user.email", "fixture@example.invalid", cwd=self.source)
        (self.source / "sample.txt").write_text("verified payload\n", encoding="utf-8")
        git("add", "sample.txt", cwd=self.source)
        git("commit", "-qm", "fixture", cwd=self.source)
        self.commit = git("rev-parse", "HEAD", cwd=self.source)
        base_url = f"https://github.com/example/{self.project}"
        git("remote", "add", "origin", base_url + ".git", cwd=self.source)
        (local / "git-retained.json").write_text(json.dumps({"retained_worktrees": [self.project], "account": "example"}), encoding="utf-8")
        (local / f"git-verified-{self.project}.json").write_text(json.dumps({
            "project": self.project, "commit": self.commit, "branch": "archive/verified",
            "url": f"{base_url}/tree/{self.commit}",
        }), encoding="utf-8")
        (local / "wave.json").write_text(json.dumps({"projects": {self.project: {"owner": self.owner}}}), encoding="utf-8")
        (local / "map.json").write_text("{}", encoding="utf-8")
        self.home = self.root / "home"
        self.home.mkdir(mode=0o700)

    def tearDown(self):
        self.temp.cleanup()

    def test_offline_restore_and_repeat_rejected(self):
        metadata = recovery_metadata(self.project, self.owner, self.root)
        self.assertTrue(metadata["eligible"], metadata)
        target = self.home / ".local" / "share" / "vibe-studio" / self.project
        result = restore(self.project, self.owner, self.source, self.root, self.home)
        self.assertTrue(result["offline"])
        self.assertEqual(result["commit"], self.commit)
        self.assertEqual((target / "sample.txt").read_text(encoding="utf-8"), "verified payload\n")
        self.assertEqual(git("rev-parse", "HEAD", cwd=self.source), self.commit)
        with self.assertRaisesRegex(RetentionError, "already exists"):
            restore(self.project, self.owner, self.source, self.root, self.home)

    def test_owner_mismatch_and_source_identity_rejected(self):
        self.assertFalse(recovery_metadata(self.project, "someone_else", self.root)["eligible"])
        with self.assertRaises(RetentionError):
            restore(self.project, "someone_else", self.source, self.root, self.home)
        wrong = self.root / "wrong"
        wrong.mkdir(mode=0o700)
        git("init", "-q", cwd=wrong)
        git("remote", "add", "origin", "https://github.com/example/other.git", cwd=wrong)
        with self.assertRaisesRegex(RetentionError, "origin"):
            restore(self.project, self.owner, wrong, self.root, self.home)

    def test_symlink_destination_rejected(self):
        base = self.home / ".local" / "share" / "vibe-studio"
        base.mkdir(mode=0o700, parents=True)
        link = base / self.project
        link.symlink_to(self.root / "source", target_is_directory=True)
        with self.assertRaisesRegex(RetentionError, "symbolic link"):
            restore(self.project, self.owner, self.source, self.root, self.home)

    def test_existing_mapped_worktree_rejected(self):
        other = self.root / "already-there"
        other.mkdir()
        (self.root / "_local" / "map.json").write_text(json.dumps({self.project: {"path": str(other)}}), encoding="utf-8")
        with self.assertRaisesRegex(RetentionError, "worktree already exists"):
            restore(self.project, self.owner, self.source, self.root, self.home)


if __name__ == "__main__":
    unittest.main()
