import json
import unittest
import tempfile
import uuid
from pathlib import Path
from unittest.mock import patch
import phases
import test_server


class Integration(unittest.TestCase):
    def test_lifecycle(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "_local").mkdir()
            pairs = [("paused","running"),("done","stopped"),("ready","stopped"),("review","stopped"),("queued","stopped"),("blocked","stopped"),("unconfirmed","running")]
            (root / "_local/phase-evidence.json").write_text(json.dumps({p: {"phase":p} for p,_ in pairs}))
            rows = [{"name":p,"activity":{"status":a}} for p,a in pairs]
            phases.enrich(root,rows,{"projects":{"ready":{"status":"等待内存回落"}}})
            self.assertEqual([p["lifecycle"] for p in rows],["running","queued","queued","queued","queued","queued","running"])

    def test_dispositions_and_progress_are_separate(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            local = root / "_local"
            local.mkdir()
            records = {
                "replace": {"kind": "replaced", "successor": "new-project", "reason": "moved", "source": "https://example.test/evidence"},
                "retire": {"kind": "retired", "reason": "ended", "source": "decision"},
                "retire-weak": {"kind": "retired"},
                "investigate": {"kind": "investigate", "reason": "verify", "source": "notes"},
                "investigate-active": {"kind": "investigate", "reason": "verify", "source": "notes"},
                "upstream-active": {"kind": "upstream", "upstream": "base-project", "reason": "fork"},
                "upstream-idle": {"kind": "upstream", "upstream": "base-project"},
                "impossible-good": {"kind": "impossible", "reason": "counterexample", "source": "https://example.test/proof"},
                "impossible-weak": {"kind": "impossible", "reason": "counterexample"},
                "history": {"kind": "historical", "reason": "snapshot", "source": "archive"},
                "history-active": {"kind": "historical", "reason": "snapshot", "source": "archive"},
            }
            (local / "dispositions.json").write_text(json.dumps(records), encoding="utf-8")
            evidence = {"investigate": {"phase": "paused"}, "investigate-active": {"phase": "paused"},
                        "retire-weak": {"phase": "done"}, "history-active": {"phase": "paused"},
                        "upstream-idle": {"phase": "paused", "reason":"legacy stop"},
                        "upstream-active": {"phase": "ready"}, "history": {"phase": "done"},
                        "impossible-weak": {"phase": "done"}}
            (local / "phase-evidence.json").write_text(json.dumps(evidence), encoding="utf-8")
            names = list(records)
            rows = [{"name": n, "activity": {"status": "running" if n in {"upstream-active", "investigate-active", "history-active"} else "stopped"}}
                    for n in names]
            phases.enrich(root, rows, {})
            by_name = {row["name"]: row for row in rows}
            self.assertEqual(by_name["replace"]["stageLabel"], "已替代")
            self.assertEqual(by_name["replace"]["successor"], "new-project")
            self.assertEqual(by_name["retire"]["stageLabel"], "已退役")
            self.assertEqual(by_name["retire-weak"]["stageLabel"], "待执行")
            self.assertEqual(by_name["investigate"]["stageLabel"], "待调查")
            self.assertEqual(by_name["investigate-active"]["stageLabel"], "执行中")
            self.assertEqual(by_name["upstream-active"]["stageLabel"], "执行中")
            self.assertEqual(by_name["upstream-active"]["originLabel"], "上游派生")
            self.assertEqual(by_name["upstream-idle"]["stageLabel"], "历史资料")
            self.assertEqual(by_name["impossible-good"]["stageLabel"], "已证不可行")
            self.assertEqual(by_name["impossible-weak"]["stageLabel"], "待执行")
            self.assertEqual(by_name["history"]["stageLabel"], "历史资料")
            self.assertEqual(by_name["history-active"]["stageLabel"], "执行中")

    def test_stage_labels_cover_active_phases_and_legacy_pause(self):
        expected = {"unknown": "待调查", "queued": "待执行", "running": "执行中",
                    "review": "待执行", "blocked": "待执行", "unmet": "待执行", "paused": "历史资料", "done": "已完成"}
        for phase, label in expected.items():
            self.assertEqual(phases.stage_label({"lifecycle": phase}), label)
        self.assertEqual(phases.stage_label({"lifecycle": "paused", "section": "历史归档与已被替代"}), "历史资料")

    def test_old_delivery_clients_cannot_send_or_queue(self):
        client = test_server.HTTPTests()
        client.setUp()
        self.addCleanup(client.tearDown)
        for fields in [dict(deliver=True), dict(target="/root/demo"), dict(wake="a"*64, version="b"*64)]:
            body = dict(project="demo",message="test",**fields)
            status, _ = client.request("POST","/feedback",json.dumps(body).encode(),
                {"Host":client.host,"Origin":client.origin,"Content-Type":"application/json"})
            self.assertEqual(status,400)

    def test_review_http_roundtrip(self):
        c = test_server.HTTPTests()
        c.setUp()
        self.addCleanup(c.tearDown)
        local = c.root / "_local"
        local.mkdir(exist_ok=True)
        spec = dict(version="v1",scope="两条试验",steps=["打开页面"],question="能读懂吗？",
                    url="https://example.test/demo",label="查看")
        def write():
            (local / "reviews.json").write_text(json.dumps({"demo":spec}))
        write()
        def project():
            return json.loads(c.request("GET","/api",headers={"Host":c.host})[1])["projects"][0]
        evidence = local / "phase-evidence.json"
        self.assertNotIn("review", project())
        evidence.write_text(json.dumps({"demo":dict(phase="done",outcome="yes",evidence="test",limits="fixture")}))
        initial = project()
        body = dict(project="demo",key=initial["review"]["key"],decision="later",message="OK",
                    requestId=str(uuid.uuid4()))
        def post(**headers):
            h = {"Host":c.host,"Origin":c.origin,"Content-Type":"application/json", **headers}
            return c.request("POST","/review",json.dumps(body).encode(),h)[0]
        self.assertEqual(post(Host="example.invalid"),400)
        self.assertEqual(post(Origin="https://example.invalid"),400)
        self.assertEqual(post(**{"Content-Type":"text/plain"}),400)
        self.assertFalse((local / "inbox.jsonl").exists())
        self.assertIn(post(),(200,201))
        post()
        self.assertEqual(len(project()["comments"]),1)
        self.assertEqual(project()["review"]["decision"],"later")
        self.assertEqual(project()["lifecycle"],initial["lifecycle"])
        for decision in ["withdraw","later","revise"]:
            body.update(decision=decision,requestId=str(uuid.uuid4()))
            self.assertIn(post(),(200,201))
            self.assertEqual(project()["review"]["decision"],decision)
        closed = evidence.read_text()
        evidence.write_text("{}")
        self.assertFalse(project()["review"]["ready"])
        body.update(decision="accept", requestId=str(uuid.uuid4()))
        self.assertEqual(post(),409)
        evidence.write_text(closed)
        spec["version"]="v2"
        write()
        body.update(decision="accept",requestId=str(uuid.uuid4()))
        self.assertEqual(post(),409)
        self.assertFalse(project()["review"]["decision"])
        self.assertEqual(project()["reviewHistory"][0]["version"], "v1")
        body.update(key=project()["review"]["key"])
        evidence.write_text("{}")
        self.assertEqual(post(),409)
        self.assertEqual(len(project()["comments"]),4)
