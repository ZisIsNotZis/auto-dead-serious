import json
import subprocess
import tempfile
import unittest
from pathlib import Path

import studio_data


class StudioDataTests(unittest.TestCase):
    def test_overlay_and_research_shape(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            folder = root / "_local" / "studio"
            folder.mkdir(parents=True)
            (folder / "demo.json").write_text(json.dumps({
                "name": "Demo", "category": "research", "lastActivity": "2026-12-30T12:00:00Z",
                "artifact": {"title": "Demo result", "type": "web", "url": "https://example.com/", "preview": "javascript:alert(1)"},
                "criteria": ["Can reproduce", ""],
                "assessment": {"verdict": "partial", "evidence": "One run"},
                "attention": {"what": "Choose scope", "why": "Two valid directions", "ask": "Which matters more?"},
                "research": {"nodes": [
                    {"id": "g", "type": "goal", "title": "Goal", "detail": "Understand X"},
                    {"id": "h", "type": "hypothesis", "title": "Hypothesis", "detail": "Maybe Y"},
                    {"id": "bad", "type": "fabricated", "title": "Nope"}],
                    "edges": [{"from": "g", "to": "h"}, {"from": "h", "to": "missing"}]}
            }), encoding="utf-8")
            item = {"name": "Demo", "url": "https://github.com/demo", "section": "Research", "result": "Known result", "links": []}
            projects = [item]
            self.assertIs(studio_data.enrich(root, projects), projects)
            self.assertEqual(item["category"], "research")
            self.assertEqual(item["artifact"]["url"], "https://example.com/")
            self.assertEqual(item["artifact"]["preview"], "")
            self.assertEqual(item["criteria"], ["Can reproduce"])
            self.assertEqual(item["attention"]["ask"], "Which matters more?")
            self.assertEqual([n["type"] for n in item["research"]["nodes"]], ["goal", "hypothesis"])
            self.assertEqual(item["research"]["edges"], [{"from": "g", "to": "h"}])

    def test_absent_attention_and_existing_evidence(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            folder = root / "_local" / "studio"
            folder.mkdir(parents=True)
            (folder / "other.json").write_text(json.dumps({"name": "Other", "attention": {"what": "x", "why": "y", "ask": "z"}}))
            items = [{"name": "Demo", "section": "Tools", "result": "Known result", "links": []}]
            studio_data.enrich(root, items)
            self.assertIsNone(items[0]["attention"])
            self.assertEqual(items[0]["category"], "Tools")
            self.assertEqual(items[0]["research"]["nodes"][0]["type"], "finding")

    def test_trusted_workspace_agents_and_latest_commit(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            repo = root / "Demo"
            repo.mkdir()
            (repo / "AGENTS.md").write_text("""# Demo

A useful project goal.

## 什么算完成
- Reproduce the result.
- Preserve a counterexample.

## Current assessment
Overall target remains unmet.

## Research hypothesis
The effect may depend on context.
""", encoding="utf-8")
            subprocess.run(["git", "-C", str(repo), "init", "-q"], check=True)
            subprocess.run(["git", "-C", str(repo), "config", "user.email", "studio@example.invalid"], check=True)
            subprocess.run(["git", "-C", str(repo), "config", "user.name", "Studio Test"], check=True)
            subprocess.run(["git", "-C", str(repo), "add", "AGENTS.md"], check=True)
            subprocess.run(["git", "-C", str(repo), "commit", "-qm", "baseline"], check=True)
            items = [{"name": "Demo", "section": "Research", "result": "Existing result", "links": []}]
            studio_data.enrich(root, items)
            self.assertEqual(items[0]["goal"], "A useful project goal.")
            self.assertEqual(items[0]["criteria"], ["- Reproduce the result.", "- Preserve a counterexample."])
            self.assertIn("unmet", items[0]["assessment"]["verdict"])
            self.assertTrue(any(node["id"] == "git-latest" for node in items[0]["research"]["nodes"]))
            self.assertRegex(items[0]["lastActivity"], r"^\d{4}-\d{2}-\d{2}T")

    def test_reports_are_not_research_experiments(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            local = root / "_local"
            local.mkdir()
            (local / "reports.jsonl").write_text(json.dumps({"project": "Demo", "owner": "Astra", "task": "Ordinary status update", "at": "2026-12-30T01:00:00Z"}) + "\n")
            items = [{"name": "Demo", "section": "Research", "links": []}]
            studio_data.enrich(root, items)
            self.assertEqual(items[0]["lastActivity"], "2026-12-30T01:00:00Z")
            self.assertFalse(any(node["type"] == "experiment" for node in items[0]["research"]["nodes"]))

    def test_exact_goal_line_and_external_comparison_from_local_project(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            agents = root / "_local" / "projects" / "Demo" / "AGENTS.md"
            agents.parent.mkdir(parents=True)
            agents.write_text("""# Demo\n\n## 项目目标\n旧目标不应覆盖。\n\n目标：让读者能从陌生例子独立看懂核心结论。\n\n## 外部对照\n- 固定相同输入，比较两种公开方法。\n- 保留负结果。\n\n## 研究问题\n能否迁移到新任务？\n""", encoding="utf-8")
            items = [{"name": "Demo", "goal": "旧地图目标", "section": "研究", "links": []}]
            studio_data.enrich(root, items)
            self.assertEqual(items[0]["goal"], "让读者能从陌生例子独立看懂核心结论。")
            self.assertIn("固定相同输入", items[0]["comparison"])
            self.assertIn("保留负结果", items[0]["comparison"])
            self.assertTrue(any(n["type"] == "hypothesis" and "迁移" in n["detail"] for n in items[0]["research"]["nodes"]))

    def test_symlinked_local_project_is_not_read(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            outside = root / "outside"
            outside.mkdir()
            (outside / "AGENTS.md").write_text("目标：must stay private", encoding="utf-8")
            local = root / "_local"
            local.mkdir()
            (local / "projects").mkdir()
            (local / "projects" / "Demo").symlink_to(outside, target_is_directory=True)
            items = [{"name": "Demo", "goal": "map goal", "section": "Research", "links": []}]
            studio_data.enrich(root, items)
            self.assertEqual(items[0]["goal"], "map goal")
            self.assertEqual(items[0]["comparison"], "")

    def test_markdown_bold_goal_and_nested_external_comparison_keep_links_and_lines(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            repo = root / "Demo"
            repo.mkdir()
            (repo / "AGENTS.md").write_text("""**目标** Test C/C++, DINOv2/v3, YGOPro/ocgcore, and `weights.dat`.\n\n## 外部对照\n### Public baseline\n- [Baseline](https://example.org/method)\n- Keep the negative result.\n\n## Research question\nCan it generalize?\n""", encoding="utf-8")
            items = [{"name": "Demo", "goal": "outdated map", "section": "Research", "links": []}]
            studio_data.enrich(root, items)
            self.assertEqual(items[0]["goal"], "Test C/C++, DINOv2/v3, YGOPro/ocgcore, and `weights.dat`.")
            self.assertIn("[Baseline](https://example.org/method)", items[0]["comparison"])
            self.assertIn("\n", items[0]["comparison"])

    def test_project_goal_sync_updates_goal_node_without_rewriting_question(self):
        item = {"goal": "Current project goal", "research": {"nodes": [
            {"id": "project", "type": "goal", "title": "Old map goal", "detail": "Old map goal"},
            {"id": "question", "type": "hypothesis", "title": "Research question", "detail": "Concrete question stays"},
        ]}}
        graph = studio_data._research(item["research"], item, None)
        self.assertEqual(graph["nodes"][0]["detail"], "Current project goal")
        self.assertEqual(graph["nodes"][1]["detail"], "Concrete question stays")

    def test_local_image_preview_and_card_preservation(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name)
        folder = root / "_local" / "studio"
        (folder / "art").mkdir(parents=True)
        (folder / "art" / "noosphere.png").write_bytes(b"\x89PNG\r\n\x1a\n")
        (folder / "noosphere.json").write_text(json.dumps({
            "name": "noosphere", "artifact": {"preview": "/art/noosphere.png"},
            "assessment": {"verdict": "长期效果未证实"},
        }))
        items = [{"name": "noosphere", "section": "研究", "links": [], "review": {"decision": "accept"}}]
        studio_data.enrich(root, items)
        self.assertEqual(items[0]["artifact"]["preview"], "/art/noosphere.png")
        self.assertEqual(items[0]["assessment"]["verdict"], "长期效果未证实")
        self.assertEqual(items[0]["review"]["decision"], "accept")
        self.assertTrue(any(node["id"] == "git-latest" for node in items[0]["research"]["nodes"]) is False)


if __name__ == "__main__":
    unittest.main()
