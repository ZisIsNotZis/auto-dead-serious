from __future__ import annotations

import json
import re
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch

import activity


class ActivityTests(unittest.TestCase):
    def test_synthetic_running_waiting_stopped_and_expired(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "alpha").mkdir()
            (root / "beta").mkdir()
            (root / "gamma").mkdir()
            (root / "_local").mkdir()
            now = time.time()
            (root / "_local" / "reports.jsonl").write_text("\n".join([
                json.dumps({"project": "beta", "owner": "worker", "parent": "lead", "task": "waiting task", "status": "waiting", "phase": "gpu", "gpuHolder":"training", "resumeTrigger":"training exits", "resumeMechanism":"queue worker", "at": now}),
                json.dumps({"project": "gamma", "owner": "old", "parent": "", "task": "expired", "status": "running", "at": now - activity.REPORT_TTL_SECONDS - 10}),
            ]), encoding="utf-8")
            projects = [{"name": n} for n in ("alpha", "beta", "gamma", "compSecret")]
            with patch.object(activity, "_running_cwds", return_value=[("codex", str(root / "alpha" / "work"))]), \
                 patch.object(activity, "_codex_data", return_value=([
                     {"id": "finished", "cwd": str(root / "gamma"), "updated_at": now, "title": "finished task", "agent_nickname": "done", "agent_role": "", "archived": 1},
                 ], {})), \
                 patch.object(activity, "_turn_states", return_value={}):
                activity.enrich(root, projects, {"projects": {"alpha": {"status": "active"}}})
            by_name = {p["name"]: p["activity"] for p in projects}
            self.assertEqual(by_name["alpha"]["status"], "running")
            self.assertEqual(by_name["beta"]["status"], "waiting")
            self.assertEqual(by_name["gamma"]["status"], "stopped")
            self.assertEqual(by_name["compSecret"]["status"], "unknown")
            self.assertEqual(by_name["gamma"]["tree"][0]["task"], "")
            self.assertEqual(set(by_name["alpha"]["tree"][0]), {"owner", "parent", "task", "status", "updated"})

    def test_report_alone_cannot_signal_execution(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "_local").mkdir()
            (root / "_local/reports.jsonl").write_text(json.dumps(dict(project="alpha", owner="worker", status="running", at=time.time())))
            projects = [{"name":"alpha"}]
            with patch.object(activity, "_running_cwds", return_value=[]), patch.object(activity, "_codex_data", return_value=([], {})):
                activity.enrich(root, projects, {})
            self.assertNotEqual(projects[0]["activity"]["status"], "running")

    def test_wave_assignment_does_not_make_activity_running(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "alpha").mkdir()
            projects = [{"name": "alpha"}]
            with patch.object(activity, "_running_cwds", return_value=[]), \
                 patch.object(activity, "_codex_data", return_value=([], {})), \
                 patch.object(activity, "_turn_states", return_value={}):
                activity.enrich(root, projects, {"projects": {"alpha": {"owner": "x", "task": "assigned", "status": "running"}}})
            self.assertEqual(projects[0]["activity"]["status"], "unknown")

    def test_native_owner_boundary_and_restart(self):
        def row(key, path):
            return dict(id=key, cwd="/tmp", agent_path=path, updated_at=time.time())
        threads = [row("root", ""), row("a", "/root/dojo"), row("b", "/root/dojo/capture"),
                   row("c", "/root/dojo_lead"), row("d", "/root/delivery_channel"),
                   row("e", "/root/phase_evidence")]
        turns = [dict(thread_id="a", turn_id=f"a{i}", status="inProgress", started_at=100 + i, completed_at=None) for i in range(24)] + [dict(thread_id="a", turn_id="latest", status="inProgress", started_at=170, completed_at=None)]
        turns += [dict(thread_id="root", turn_id="root-turn", status="inProgress", started_at=180, completed_at=None),
                  dict(thread_id="b", turn_id="b-turn", status="aborted", started_at=200, completed_at=201),
                  dict(thread_id="c", turn_id="c-turn", status="inProgress", started_at=5, completed_at=None),
                  dict(thread_id="d", turn_id="d-turn", status="completed", started_at=198, completed_at=199),
                  dict(thread_id="e", turn_id="e-turn", status="inProgress", started_at=150, completed_at=None)]
        parents = {"a": "root", "b": "a", "d": "root", "e": "root"}
        with patch.object(activity, "_ro_rows", return_value=turns), \
             patch.object(activity, "_session_start", return_value=160), \
             patch.object(activity, "_running_cwds", return_value=[]), \
             patch.object(activity, "_codex_data", return_value=(threads, parents)):
            self.assertEqual(activity._turn_states(threads, 160)["c"], "unknown")
            projects = [dict(name="dojo"), dict(name="Dashboard")]
            activity.enrich(Path("/tmp"), projects, {"projects": {
                "dojo": {"owner": "dojo", "owners": ["/root/delivery_channel", "/root/phase_evidence"], "task": "approved task"},
                "Dashboard": {"owner": "dojo", "task": "dashboard task"},
            }})
            info = projects[0]["activity"]
            owners = {r["owner"] for r in info["tree"]}
            self.assertTrue({"/root/dojo", "/root/dojo/capture", "/root/delivery_channel", "/root/phase_evidence"} <= owners)
            self.assertNotIn("/root", owners)
            self.assertNotIn("/root/dojo_lead", owners)
            self.assertEqual(len(info["rounds"]), 20)
            self.assertNotIn("/root", {r["owner"] for r in info["rounds"]})
            self.assertTrue({"running", "stopped", "aborted", "unknown"} <= {r["status"] for r in info["rounds"]})
            self.assertEqual(set(info["rounds"][0]), {"owner", "status", "started", "ended", "summary"})
            dashboard = projects[1]["activity"]
            self.assertTrue({"/root", "/root/dojo", "/root/dojo/capture"} <= {r["owner"] for r in dashboard["tree"]})
            self.assertIn("/root", {r["owner"] for r in dashboard["rounds"]})
            for round_row in info["rounds"]:
                for field in ("started", "ended"):
                    if round_row[field]:
                        self.assertRegex(round_row[field], r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$")
            self.assertEqual(info["rounds"][0]["status"], "running")
            self.assertEqual([r["started"] for r in info["rounds"][1:]], sorted((r["started"] for r in info["rounds"][1:]), reverse=True))

    def test_safe_action_summary_uses_only_item_types_and_report_window(self):
        seen = {}
        def fake_rows(path, sql, params=()):
            seen["sql"] = sql
            seen["params"] = params
            return [
                {"thread_id": "secret-id", "turn_id": "secret-turn", "item_type": "commandExecution", "action_count": 2, "last_at": 1000},
                {"thread_id": "secret-id", "turn_id": "secret-turn", "item_type": "fileChange", "action_count": 1, "last_at": 2000},
                {"thread_id": "secret-id", "turn_id": "secret-turn", "item_type": "reasoning", "action_count": 9, "last_at": 3000},
            ]
        with patch.object(activity, "_ro_rows", side_effect=fake_rows):
            result = activity._round_action_summaries([{"_thread_id": "secret-id", "_turn_id": "secret-turn"}])
        summary = result[("secret-id", "secret-turn")]
        self.assertIn("命令执行2次", summary)
        self.assertIn("文件变更1次", summary)
        self.assertNotIn("reasoning", summary)
        self.assertNotIn("secret-id", summary)
        self.assertNotIn("item_json", seen["sql"])
        report = {"owner": "review_queue/activity", "status": "running", "updated": "2026-12-30T00:00:05Z", "task": "/private/path should not leak"}
        safe = activity._report_round_summary("/root/review_queue/activity", "2026-12-30T00:00:00Z", "", [report], activity._timestamp("2026-12-30T00:00:10Z"))
        self.assertEqual(safe, "负责人报告仍在推进")
        self.assertNotIn("private", safe)

    def test_current_independent_project_root_is_bound_to_live_codex_process(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            project_root = root / "alpha"
            project_root.mkdir()
            rollout = str(activity.CODEX_DIR / "sessions" / "independent.jsonl")
            rows = [dict(id="independent", agent_path="", cwd=str(project_root), rollout_path=rollout),
                    dict(id="old-root", agent_path="", cwd=str(project_root),
                         rollout_path=str(activity.CODEX_DIR / "sessions" / "old.jsonl"))]
            proc = root / "proc"
            proc.mkdir()
            (proc / "uptime").write_text("200.0 100")
            process = proc / "22"
            (process / "fd").mkdir(parents=True)
            (process / "comm").write_text("codex")
            (process / "exe").symlink_to("/bin/codex")
            (process / "stat").write_text("22 (codex) " + "0 " * 19 + str(100 * __import__("os").sysconf("SC_CLK_TCK")))
            (process / "fd" / "3").symlink_to(rollout)
            since = activity._session_start(root, rows, {}, proc, "independent", [project_root])
            self.assertLess(since, time.time())
            self.assertEqual(activity._session_start(root, rows, {}, proc, project_paths=[project_root]), float("inf"))
            stale = activity._session_start(root, rows, {}, proc, "different-root", [project_root])
            self.assertEqual(stale, float("inf"))

    def test_one_thousand_agents_stay_bounded_and_round_summaries_are_categories(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "alpha").mkdir()
            threads = [dict(id=f"t{i}", cwd=str(root / "alpha"), agent_path=f"/root/alpha/a{i}",
                           updated_at=time.time(), archived=0) for i in range(1000)]
            with patch.object(activity, "_running_cwds", return_value=[]), \
                 patch.object(activity, "_codex_data", return_value=(threads, {})), \
                 patch.object(activity, "_turn_states", return_value={f"t{i}": "unknown" for i in range(1000)}), \
                 patch.object(activity, "_round_action_summaries", return_value={}):
                projects = [{"name": "alpha"}]
                activity.enrich(root, projects, {"projects": {}})
            self.assertEqual(len(projects[0]["activity"]["tree"]), 1000)
            self.assertLessEqual(len(projects[0]["activity"]["rounds"]), 20)
            self.assertTrue(all(row["summary"] == "暂无安全动作记录" for row in projects[0]["activity"]["rounds"]))

    def test_real_workspace_metadata_is_scoped_and_shape_is_stable(self) -> None:
        root = Path(__file__).resolve().parents[1]
        projects = [{"name": "dojo"}, {"name": "Dashboard"}]
        activity.enrich(root, projects, {})
        for project in projects:
            info = project["activity"]
            self.assertIn(info["status"], {"running", "stopped", "waiting", "unknown"})
            self.assertIsInstance(info["source"], str)
            self.assertIsInstance(info["tree"], list)
            self.assertIsInstance(info["rounds"], list)
            self.assertLessEqual(len(info["rounds"]), 20)
            for round_row in info["rounds"]:
                self.assertEqual(set(round_row), {"owner", "status", "started", "ended", "summary"})
                self.assertIn(round_row["status"], {"running", "stopped", "aborted", "unknown"})
                self.assertIsInstance(round_row["summary"], str)
                self.assertLessEqual(len(round_row["summary"]), 120)
                for field in ("started", "ended"):
                    if round_row[field]:
                        self.assertRegex(round_row[field], r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$")
            for row in info["tree"]:
                self.assertEqual(set(row), {"owner", "parent", "task", "status", "updated"})
                self.assertIn(row["status"], {"running", "stopped", "waiting", "unknown"})


if __name__ == "__main__":
    unittest.main()
