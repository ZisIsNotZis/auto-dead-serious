"""Check the live portfolio index against the Git index, without cloning projects."""

import configparser
from pathlib import Path
import re
import subprocess
import unittest


ROOT = Path(__file__).resolve().parents[1]
ROW = re.compile(r"^\| \[[^\]]+\]\((https://github\.com/[^)]+)\)(?:（`[^`]+`）)? \| (.*)$", re.MULTILINE)
PIN = re.compile(r"^\[[0-9a-f]+\]\((https://github\.com/[^)]+)/tree/([0-9a-f]{40})\)")
PIN_ANYWHERE = re.compile(r"\[([0-9a-f]{7,40})\]\((https://github\.com/[^)]+)/tree/([0-9a-f]{7,40})\)")

class ProjectIndexTest(unittest.TestCase):
    def test_completed_projects_link_to_their_own_fixed_completion_marker(self):
        text = (ROOT / "PROJECTS.md").read_text(encoding="utf-8")
        completed = text.split("## 已验收完成\n", 1)[1].split("\n## ", 1)[0]
        rows = ROW.findall(completed)
        self.assertTrue(rows, "No completed repositories in PROJECTS.md")
        for url, fields in rows:
            with self.subTest(repo=url):
                marker = re.match(
                    rf"^\[([0-9a-f]{{7,40}})\]\({re.escape(url)}/blob/([0-9a-f]{{40}})/COMPLETION\.md\)",
                    fields,
                )
                self.assertIsNotNone(marker, "Expected this repository's fixed COMPLETION.md")
                abbreviated, full = marker.groups()
                self.assertTrue(full.startswith(abbreviated), "Completion label disagrees with its commit")

    def test_every_pin_label_agrees_with_its_link(self):
        """A bulk sha replacement can leave the visible label behind while the link moves.

        Counting the anchors matters: an earlier version of this check used a regex that
        matched nothing and therefore reported "no mismatches" over zero anchors.
        """
        text = (ROOT / "PROJECTS.md").read_text(encoding="utf-8")
        # Calibrate against the raw substring, not a fixed number: as projects finish, their
        # /tree/ pins legitimately become /blob/.../COMPLETION.md links and the count drops.
        # A hard floor would then red a correct index -- the same "written number expires"
        # defect this repo keeps finding. What must hold is that every `/tree/` in the file
        # is one this pattern actually checked.
        raw = text.count("/tree/")
        anchors = re.findall(PIN_ANYWHERE, text)
        self.assertEqual(
            len(anchors), raw,
            f"{raw} '/tree/' links but only {len(anchors)} were matched and checked",
        )
        for label, _url, full in anchors:
            with self.subTest(label=label, link=full):
                self.assertTrue(full.startswith(label), f"label {label} disagrees with link {full}")

    def test_pin_is_not_older_than_the_row_claims(self):
        """A row can describe a correction its own link predates.

        `pin == gitlink` does not catch this: both can agree on a stale commit while the
        row text describes work that only exists later. This cannot be decided offline —
        it needs the remote — so it is recorded as a known blind spot rather than faked.
        """
        self.skipTest(
            "requires the remote: comparing pin recency against claims needs each "
            "project's history, which an offline index test cannot see. The rule is "
            "manual: re-read a row's pin whenever its text starts describing a newer "
            "correction than the one the pin was taken from."
        )

    def test_every_row_has_the_declared_column_count(self):
        """The tables declare four columns; a stray fifth cell has no heading.

        A row that grows a cell is invisible to a reader scanning headings, and this
        happened five times before anyone noticed. Count it here.
        """
        text = (ROOT / "PROJECTS.md").read_text(encoding="utf-8")
        rows = [l for l in text.split("\n") if l.startswith("| [")]
        self.assertTrue(rows, "expected table rows")
        for row in rows:
            with self.subTest(row=row[:40]):
                self.assertEqual(
                    row.count("|"), 5,
                    f"row has {row.count('|') - 1} cells, table declares 4",
                )

    def test_every_detail_link_resolves(self):
        """A link into the detail file must point at a section that exists.

        This is the same class as a stale pin label: the index is green while a reader
        following it lands nowhere. Nothing checked it before.
        """
        text = (ROOT / "PROJECTS.md").read_text(encoding="utf-8")
        detail_path = ROOT / "docs" / "PROJECTS-DETAIL.md"
        if not detail_path.exists():
            self.skipTest("no detail file")
        detail = detail_path.read_text(encoding="utf-8")
        anchors = set(re.findall(r"^## (.+)$", detail, re.MULTILINE))
        links = set(re.findall(r"\[详情\]\(docs/PROJECTS-DETAIL\.md#([^)]+)\)", text))
        self.assertTrue(links, "expected at least one detail link")
        for name in sorted(links):
            with self.subTest(section=name):
                self.assertIn(name, anchors, f"detail link #{name} has no matching section")

    def test_unfinished_projects_match_submodules_and_pins(self):
        text = (ROOT / "PROJECTS.md").read_text(encoding="utf-8")
        rows = ROW.findall(text)
        self.assertEqual(len(rows), len({url for url, _ in rows}), "Duplicate repository in PROJECTS.md")

        current = text.split("## 进行中与待验收\n", 1)[1]
        unfinished = current.split("## 历史归档与已被替代\n", 1)[0]
        expected = {}
        for url, fields in ROW.findall(unfinished):
            match = PIN.match(fields)
            self.assertIsNotNone(match, f"Missing fixed version for {url}")
            pinned_repo, sha = match.groups()
            self.assertEqual(pinned_repo, url)
            expected[url] = sha

        config = configparser.ConfigParser(interpolation=None)
        config.read(ROOT / ".gitmodules", encoding="utf-8")
        staged = subprocess.check_output(["git", "ls-files", "--stage", "-z"], cwd=ROOT)
        links = {}
        for entry in staged.rstrip(b"\0").split(b"\0"):
            metadata, path = entry.split(b"\t", 1)
            mode, sha, _ = metadata.decode("ascii").split()
            if mode == "160000":
                links[path.decode("utf-8")] = sha

        declared = {}
        for section in config.sections():
            module = config[section]
            url = module["url"].removesuffix(".git")
            path = module["path"]
            self.assertNotIn(url, declared, f"Duplicate submodule URL {url}")
            self.assertIn(path, links, f"Missing gitlink for {path}")
            declared[url] = links.pop(path)
        self.assertEqual(links, {}, "Gitlinks without a .gitmodules declaration")

        # Every *unfinished* project must have a gitlink pinned to the sha its row names.
        for url, sha in expected.items():
            self.assertIn(url, declared, f"No gitlink for unfinished project {url}")
            self.assertEqual(declared[url], sha, f"Gitlink for {url} disagrees with its pin")

        # A project that finishes keeps its gitlink but moves out of the unfinished section.
        # Its row is then checked by the COMPLETION-marker test instead, so what matters here
        # is only that no gitlink belongs to a repository the index does not list at all.
        listed = {url for url, _ in ROW.findall(text)}
        for url in declared:
            self.assertIn(url, listed, f"Gitlink for {url} but no row in PROJECTS.md")


if __name__ == "__main__":
    unittest.main()
