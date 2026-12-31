from __future__ import annotations

import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import phases
import report
import server


class CompletionGateTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        (self.root / "_local").mkdir()
        (self.root / "_local" / "map.json").write_text('{"demo":{"goal":"useful result"}}', encoding="utf-8")
        self.addCleanup(self.temp.cleanup)

    def call_report(self, *args):
        with patch.object(server, "ROOT", self.root), contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            try:
                return report.main(["--project", "demo", "--owner", "Astra", *args])
            except SystemExit as exc:
                return exc.code

    def test_gpu_wait_and_decision_override_pause(self):
        path = self.root / "_local" / "phase-evidence.json"
        path.write_text(json.dumps({"demo": {"phase": "paused", "reason": "user paused"}}))
        project = {"name": "demo", "activity": {"status": "stopped"}}
        def stage():
            phases.enrich(self.root, [project], {})
            return project["stageLabel"]
        self.assertEqual(stage(), "历史资料")
        self.assertEqual(project["originLabel"], "")
        self.assertEqual(project["phaseReason"], "user paused")
        self.assertNotIn("paused", report.PHASES)
        args = ["--status", "waiting", "--phase", "gpu", "--task", "training"]
        fields = ["--gpu-holder", "local job", "--resume-trigger", "job exits", "--resume-mechanism", "queued worker"]
        for i in (0, 2, 4):
            self.assertEqual(self.call_report(*args, *fields[:i], *fields[i+2:]), 2)
        self.assertEqual(self.call_report(*args, *fields[:-1], "未安排"), 2)
        self.assertEqual(self.call_report("--status", "waiting", "--phase", "unmet", "--task", "no"), 2)
        self.assertEqual(self.call_report(*args, *fields), 0)
        self.assertEqual(stage(), "等待 GPU")
        self.assertEqual(project["gpuWait"]["gpuHolder"], "local job")
        project["activity"]["status"] = "running"
        self.assertEqual(stage(), "执行中")
        self.assertNotIn("gpuWait", project)
        project["activity"]["status"] = "stopped"
        with (path.parent / "reports.jsonl").open("a") as out:
            print(json.dumps({"project": "demo", "phase": "gpu", "task": "no evidence"}), file=out)
        self.assertEqual(stage(), "待执行")
        self.assertTrue(project["schedulingIssue"])
        self.assertNotIn("gpuWait", project)
        self.assertEqual(self.call_report("--status", "stopped", "--phase", "ready", "--task", "working", "--ask", "choose A or B", "--untested", "phone"), 0)
        self.assertEqual(stage(), "待执行")
        self.assertEqual(project["participation"], "choose A or B")
        self.assertEqual(project["untested"], "phone")
        self.assertTrue({"blocked","decision"}.isdisjoint(report.PHASES))
        project["activity"]["status"] = "running"
        self.assertEqual(stage(), "执行中")
        self.assertEqual(project["participation"], "choose A or B")
        project["activity"]["status"] = "stopped"
        self.assertNotIn("review", project)
        self.assertEqual(self.call_report("--status", "stopped", "--phase", "ready", "--task", "resume"), 0)
        self.assertEqual(stage(), "待执行")

    def test_legacy_failed_acceptance_is_only_evidence(self):
        args = ["--status", "stopped", "--phase", "unmet", "--task", "no remaining route"]
        self.assertEqual(self.call_report(*args), 2)
        self.assertEqual(self.call_report(*args, "--outcome", "A and B failed", "--proof", "test log", "--limits", "revisit if constraints change"), 2)
        path=self.root/"_local"/"reports.jsonl"
        path.write_text(json.dumps(dict(project="demo", phase="unmet", status="stopped", outcome="A failed", evidence="test log", limits="sample"))+"\n")
        project = {"name":"demo", "activity":{"status":"stopped"}}
        phases.enrich(self.root, [project], {})
        self.assertEqual(project["stageLabel"], "待执行")
        self.assertTrue(project["schedulingIssue"])
        self.assertNotIn("closure", project)
        self.assertEqual(project["lastAttempt"]["evidence"], "test log")
        self.assertEqual(self.call_report("--phase","ready","--status","running","--task","try B","--ask","choose?"), 0)
        project["activity"]["status"]="running"
        phases.enrich(self.root,[project],{})
        self.assertEqual(project["stageLabel"], "执行中")
        self.assertEqual(project["participation"],"choose?")
        self.assertEqual(project["lastAttempt"]["outcome"],"A failed")
        self.assertEqual(self.call_report("--phase","done","--status","stopped","--task","answered","--outcome","no effect","--proof","all cases","--limits","scope"),0)
        project["activity"]["status"]="stopped"
        phases.enrich(self.root,[project],{})
        self.assertNotIn("lastAttempt",project)
        self.assertEqual(project["stageLabel"], "已完成")

    def test_leisure_preserves_only_verified_outcomes(self):
        local=self.root/"_local"
        (local/"leisure.json").write_text('["demo"]')
        p={"name":"demo","activity":{"status":"running"}}
        self.call_report("--phase","ready","--ask","permission","--status","stopped","--task","old permission")
        phases.enrich(self.root,[p],{})
        self.assertEqual(p["stageLabel"],"历史资料")
        self.assertNotIn("feedbackVersion",p)
        self.call_report("--phase","done","--status","stopped","--task","done","--outcome","result","--proof","file","--limits","offline")
        phases.enrich(self.root,[p],{})
        self.assertEqual(p["closure"]["limits"],"offline")
        self.assertEqual(p["stageLabel"],"已完成")

    def test_done_requires_all_closure_fields_and_stopped_status(self):
        base = ["--status", "stopped", "--phase", "done", "--task", "goal reached"]
        self.assertEqual(self.call_report(*base), 2)
        self.assertEqual(self.call_report(*base, "--outcome", "Answer"), 2)
        self.assertEqual(self.call_report(*base, "--outcome", "Answer", "--proof", "local result"), 2)
        self.assertEqual(self.call_report("--status", "running", "--phase", "done", "--task", "goal", "--outcome", "Answer", "--proof", "result", "--limits", "none affect the conclusion"), 2)
        self.assertFalse((self.root / "_local" / "reports.jsonl").exists())

    def test_valid_done_payload_and_new_record_replaces_old(self):
        args = ["--status", "stopped", "--phase", "done", "--task", "goal reached", "--outcome", "The original goal is met", "--proof", "_local/results.md", "--limits", "One device is untested, which does not alter this result"]
        self.assertEqual(self.call_report(*args), 0)
        record = json.loads((self.root / "_local" / "reports.jsonl").read_text(encoding="utf-8").splitlines()[-1])
        self.assertEqual((record["outcome"], record["evidence"], record["limits"]),
                         ("The original goal is met", "_local/results.md", "One device is untested, which does not alter this result"))
        projects = [{"name": "demo", "activity": {"status": "stopped"}}]
        phases.enrich(self.root, projects, {})
        self.assertEqual(projects[0]["lifecycle"], "done")
        self.assertEqual(projects[0]["stageLabel"], "已完成")

    def test_result_shared_across_live_detail_graph_and_portfolio(self):
        import studio_data, studio_api
        answer = "New verified conclusion " + "answer " * 50 + "END"
        self.assertEqual(self.call_report("--status","stopped","--phase","done","--task","summary",
                                         "--outcome",answer,"--proof","proof","--limits","scope"),0)
        for status in ("running","stopped"):
            p = dict(name="demo", result="old result", overlay={"result":"old result"},activity={"status":status})
            phases.enrich(self.root,[p],{})
            studio_data.enrich(self.root,[p])
            compact=studio_api.portfolio([p],"test")["projects"][0]
            for v in (p, compact):
                self.assertEqual(v["result"],answer)
                self.assertEqual(v["progress"],answer)
            self.assertNotIn("result",p["overlay"])
            self.assertTrue(any(n["detail"]==answer for n in p["research"]["nodes"]))
            self.assertEqual(p["stageLabel"],"执行中" if status=="running" else "已完成")

    def test_phase_evidence_and_reports_with_unsafe_or_missing_fields_need_execution(self):
        (self.root / "_local" / "phase-evidence.json").write_text(json.dumps({"demo": {"phase": "done", "outcome": "", "evidence": "proof", "limits": "clear"}}), encoding="utf-8")
        projects = [{"name": "demo", "activity": {"status": "stopped"}}]
        phases.enrich(self.root, projects, {})
        self.assertEqual(projects[0]["lifecycle"], "queued")
        self.assertIn("结案依据", projects[0]["phaseReason"])

        (self.root / "_local" / "reports.jsonl").write_text(json.dumps({"project": "demo", "phase": "done", "task": "done", "outcome": "finished", "evidence": "access_token=abc1234567890123456789", "limits": "none"}) + "\n", encoding="utf-8")
        projects = [{"name": "demo", "activity": {"status": "stopped"}}]
        phases.enrich(self.root, projects, {})
        self.assertEqual(projects[0]["lifecycle"], "queued")


if __name__ == "__main__":
    unittest.main()
