"""Check the live portfolio index against the Git index, without cloning projects."""

import sys
from pathlib import Path
import re
import unittest


ROOT = Path(__file__).resolve().parents[1]
ROW = re.compile(r"^\| \[[^\]]+\]\((https://github\.com/[^)]+)\)(?:（`[^`]+`）)? \| (.*)$", re.MULTILINE)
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
        detail_path = ROOT / "_docs" / "PROJECTS-DETAIL.md"
        if not detail_path.exists():
            self.skipTest("no detail file")
        detail = detail_path.read_text(encoding="utf-8")
        anchors = set(re.findall(r"^## (.+)$", detail, re.MULTILINE))
        links = set(re.findall(r"\[详情\]\(_docs/PROJECTS-DETAIL\.md#([^)]+)\)", text))
        self.assertTrue(links, "expected at least one detail link")
        for name in sorted(links):
            with self.subTest(section=name):
                self.assertIn(name, anchors, f"detail link #{name} has no matching section")

    def test_independent_project_repositories(self):
        sys.path.insert(0, str(ROOT / "_tools"))
        try:
            from scope import check
            self.assertEqual(check(ROOT), [])
        finally:
            sys.path.pop(0)
        rows = ROW.findall((ROOT / "PROJECTS.md").read_text(encoding="utf-8"))
        self.assertEqual(len(rows), len({url for url, _ in rows}))
        for url, fields in rows:
            for _, linked_repo, _ in PIN_ANYWHERE.findall(fields):
                self.assertEqual(url, linked_repo)


if __name__ == "__main__":
    unittest.main()
