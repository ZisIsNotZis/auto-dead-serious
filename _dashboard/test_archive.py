from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

try:
    from . import archive
except ImportError:
    import archive


class ArchiveTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        entries = self.root / "_local" / "portfolio" / "entries"
        entries.mkdir(parents=True)
        (self.root / "_local" / "map.json").write_text(json.dumps({"alpha": {"path": "gone"}, "comp-secret": {}}), encoding="utf-8")
        # The worktree is intentionally absent, simulating a withdrawn project.
        (entries / "alpha.md").write_text(
            "# alpha\n\n**中文目标** 研究一个明确问题并保留可复验结果。\n\n"
            "## 代表成果\n- 成果：alpha\n- 入口：https://example.org/alpha\n\n"
            "## 验收与证据\n- 核心结果：复测通过，边界清楚。\n- 证据边界：未测长期运行。\n",
            encoding="utf-8",
        )

    def tearDown(self):
        self.temp.cleanup()

    def test_recovers_missing_goal_material_and_evidence_after_worktree_removed(self):
        projects = [{"name": "alpha", "goal": "目标待补充", "artifact": None, "assessment": {"verdict": ""}}]
        self.assertIs(archive.enrich(self.root, projects), projects)
        self.assertEqual(projects[0]["goal"], "研究一个明确问题并保留可复验结果。")
        self.assertEqual(projects[0]["artifact"]["url"], "https://example.org/alpha")
        self.assertIn("复测通过", projects[0]["assessment"]["evidence"])

    def test_populated_current_fields_win_and_comp_names_are_ignored(self):
        projects = [
            {"name": "alpha", "goal": "当前目标", "artifact": {"url": "https://current.example/item"}, "assessment": {"evidence": "当前证据"}},
            {"name": "comp-secret", "goal": "", "artifact": None},
            {"name": "not-registered", "goal": "", "artifact": None},
        ]
        archive.enrich(self.root, projects)
        self.assertEqual(projects[0]["goal"], "当前目标")
        self.assertEqual(projects[0]["artifact"]["url"], "https://current.example/item")
        self.assertEqual(projects[0]["assessment"]["evidence"], "当前证据")
        self.assertEqual(projects[1]["goal"], "")
        self.assertIsNone(projects[1]["artifact"])
        self.assertEqual(projects[2]["goal"], "")
        self.assertIsNone(projects[2]["artifact"])

    def test_symlinked_entry_is_not_read(self):
        entries = self.root / "_local" / "portfolio" / "entries"
        outside = self.root / "outside.md"
        outside.write_text("**中文目标** secret-derived target\n", encoding="utf-8")
        (entries / "alpha.md").unlink()
        (entries / "alpha.md").symlink_to(outside)
        projects = [{"name": "alpha", "goal": "", "artifact": None}]
        archive.enrich(self.root, projects)
        self.assertEqual(projects[0]["goal"], "")
        self.assertIsNone(projects[0]["artifact"])


if __name__ == "__main__":
    unittest.main()
