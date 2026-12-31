"""Tests use a synthetic thread tree and injected transport, never a live thread."""
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import uuid

if __package__:
    from . import delivery
else:
    import delivery


class FakeSocket:
    def __init__(self, loaded, outcome):
        self.sent = []
        self.events = iter([{"id": 1, "result": {}}, {"method": "other"},
                            {"id": 2, "result": {"data": loaded}}, outcome])
        self.closed = False

    def send(self, data):
        self.sent.append(json.loads(data))

    def recv(self):
        obj = next(self.events)
        if obj is None:
            raise TimeoutError()
        return json.dumps(obj)

    def settimeout(self, timeout):
        pass

    def close(self, timeout=None):
        self.closed = True


class DeliveryTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.parent = str(uuid.uuid4())
        self.child = str(uuid.uuid4())
        self.leaf = str(uuid.uuid4())
        self.start = "2026-01-01T00:00:00Z"
        self.wave = self.root / "_local" / "wave.json"
        self.wave.parent.mkdir()
        (self.root / "P").mkdir()
        self.wave.write_text(json.dumps({"projects": {
            "Dashboard": {"owner": "desk"}, "P": {"owner": "a", "owners": ["a"]}}}))
        self.mock = FakeSocket([self.parent, self.child, self.leaf], {"id": 3, "result": {"turnId": "t"}})
        for guard in [patch.object(delivery, "_HOME", self.root),
                      patch.dict(os.environ, CODEX_THREAD_ID=self.parent),
                      patch.object(delivery, "_connect", side_effect=lambda: self.mock)]:
            guard.start()
            self.addCleanup(guard.stop)
        import sqlite3
        self.db = sqlite3.connect(self.root / "state_5.sqlite")
        self.addCleanup(self.db.close)
        self.db.executescript("""
        CREATE TABLE threads(id,cwd,agent_path,archived);
        CREATE TABLE thread_spawn_edges(parent_thread_id,child_thread_id,status);
        """)
        self.db.executemany("INSERT INTO threads VALUES(?,?,?,0)",
            [(self.parent, str(self.root), None), (self.child, str(self.root), "/root/a"),
             (self.leaf, str(self.root), "/root/a/b")])
        self.db.executemany("INSERT INTO thread_spawn_edges VALUES(?,?,'open')",
                            [(self.parent, self.child),(self.child,self.leaf)])
        self.db.commit()
        self.history = sqlite3.connect(self.root / "thread_history_1.sqlite")
        self.addCleanup(self.history.close)
        self.history.execute("CREATE TABLE thread_turns(thread_id,turn_id,status,started_at,completed_at,rollout_ordinal)")
        self.history.executemany("INSERT INTO thread_turns VALUES(?,'t','inProgress',1767225600,NULL,1)",
                                [(self.parent,), (self.child,), (self.leaf,)])
        self.history.commit()

    def submit(self, project="P", target="/root/a/b", started=None):
        return delivery.send(self.root, project, target, started or self.start, "hello")

    def idle_offer(self, state="idle", response=None):
        self.history.execute("UPDATE thread_turns SET status='completed',completed_at=1767225620 WHERE thread_id=?", (self.child,))
        self.history.commit()
        (self.wave.parent/"reports.jsonl").write_text(json.dumps(dict(project="P",phase="decision",task="choose A or B")))
        self.mock.events = iter([{"id":1,"result":{}},{"id":2,"result":{"data":[self.parent,self.child]}},
            {"id":3,"result":{"thread":{"id":self.child,"status":{"type":state}}}},response])
        return delivery._wake_selection(self.root,"P")[1]

    def test_bridge_claim_guards_and_retains_receipt(self):
        import bridge
        offer = self.idle_offer()
        local = self.wave.parent
        receipt = str(uuid.uuid4())
        row = dict(offer, id=receipt, project="P", status="unknown", message="private")
        for invalid in (dict(status="local"),dict(target="/root/b"),dict(round=""),dict(wake="")):
            (local/"inbox.jsonl").write_text(json.dumps({**row, **invalid}))
            self.assertIsNone(bridge.claim(self.root, receipt))
        (local/"inbox.jsonl").write_text(json.dumps(row))
        self.assertEqual(bridge.claim(self.root, receipt), dict(project="P",id=receipt,target="/root/a"))
        self.assertIsNone(bridge.claim(self.root, receipt))
        self.assertNotIn("private",(local/"delivery.jsonl").read_text())
        self.assertEqual(delivery.wake(self.root,"P")["status"],"rejected")

    def test_relay_only_for_explicit_intent_no_fallback(self):
        import bridge
        offer = self.idle_offer()
        receipt = str(uuid.uuid4())
        with patch.object(bridge, "online",return_value=True), patch.object(bridge, "dispatch",side_effect=TimeoutError) as route:
            self.assertEqual(delivery.wake(self.root,"P")["status"],"ready")
            route.assert_not_called()
            result = delivery.wake(self.root,"P",intent=offer,message="hi",receipt=receipt)
            self.assertEqual(result["status"],"unknown")
            route.assert_called_once_with(self.root,self.parent,receipt)
            self.assertFalse(self.mock.sent)

    def test_wake_checked_read_then_explicit_start(self):
        offer=self.idle_offer()
        self.assertEqual(delivery.wake(self.root,"P"),dict(status="ready",**offer))
        self.assertNotIn("turn/start",[m["method"] for m in self.mock.sent])
        self.idle_offer(response={"id":4,"result":{"turn":{"id":"next"}}})
        result=delivery.wake(self.root,"P",intent=offer,message="A")
        self.assertEqual(result["status"],"accepted")
        self.assertEqual(self.mock.sent[-1]["method"],"turn/start")
        self.assertEqual(self.mock.sent[-1]["params"]["threadId"],self.child)

    def test_wake_guards_and_missing_ack(self):
        offer=self.idle_offer("active")
        def send():
            return delivery.wake(self.root,"P",intent=offer,message="A")["status"]
        self.assertEqual(send(),"rejected")
        self.idle_offer()
        self.history.execute("UPDATE thread_turns SET turn_id='different'")
        self.history.commit()
        self.assertEqual(send(),"rejected")
        offer=self.idle_offer()
        (self.wave.parent/"reports.jsonl").write_text(json.dumps(dict(project="P",phase="decision",task="changed")))
        self.assertEqual(send(),"rejected")
        self.assertFalse(any(m["method"]=="turn/start" for m in self.mock.sent))
        offer=self.idle_offer()
        self.assertEqual(send(),"unknown")
        self.assertEqual(sum(m["method"]=="turn/start" for m in self.mock.sent),1)
        (self.wave.parent/"dispositions.json").write_text(json.dumps({"P":{"kind":"historical","reason":"closed"}}))
        self.assertIsNone(delivery._wake_selection(self.root,"P"))

    def test_steer_once(self):
        self.assertEqual(self.submit(), "accepted")
        self.assertEqual([r["method"] for r in self.mock.sent],
                         ["initialize", "initialized", "thread/loaded/list", "turn/steer"])
        params = self.mock.sent[-1]["params"]
        self.assertEqual((params["expectedTurnId"], params["threadId"]), ("t", self.leaf))
        self.assertEqual(params["input"], [{"type":"text", "text":"hello"}])
        self.assertTrue(self.mock.closed)

    def test_root_dashboard_only(self):
        self.assertEqual(self.submit("P", "/root"), "rejected")
        self.assertEqual(self.submit("Dashboard", "/root"), "accepted")
        self.assertEqual(self.mock.sent[-1]["params"]["threadId"], self.parent)

    def test_independent_project_root_and_root_switch(self):
        self.db.execute("UPDATE threads SET cwd=? WHERE id=?", (str(self.root / "P"), self.parent))
        self.db.execute("UPDATE threads SET cwd=?", (str(self.root / "P"),))
        self.db.commit()
        self.assertEqual(self.submit(), "accepted")
        self.assertEqual(self.mock.sent[-1]["params"]["threadId"], self.leaf)
        self.db.execute("UPDATE threads SET cwd=? WHERE id=?", ("/tmp/unregistered", self.parent))
        self.db.commit()
        self.mock = FakeSocket([self.parent, self.leaf], {"id": 3, "result": {"turnId": "t"}})
        self.assertEqual(self.submit(), "rejected")
        self.assertFalse(self.mock.sent)

    def test_invalid_target_no_calls(self):
        for target in ["/root/ab", "/root/a/../c", "/root/a/b/", "pi", "a", "/root/a/missing"]:
            self.assertEqual(self.submit(target=target), "rejected")
        self.assertEqual(self.submit("Dashboard"), "rejected")
        self.assertEqual(self.submit(started="2025-12-31T23:59:59Z"), "rejected")
        self.assertFalse(self.mock.sent)

    def test_ambiguous_wave(self):
        self.wave.write_text(json.dumps({"projects":{"P":{"owner":"a"},"Q":{"owner":"a/b"}}}))
        self.assertEqual(self.submit(), "rejected")
        self.assertFalse(self.mock.sent)

    def test_closed_or_foreign(self):
        for sql in ["UPDATE threads SET archived=1", "UPDATE threads SET cwd='other'",
                    "UPDATE thread_spawn_edges SET status='closed'", "DELETE FROM thread_spawn_edges",
                    "INSERT INTO thread_spawn_edges SELECT * FROM thread_spawn_edges"]:
            self.db.execute(sql)
            self.db.commit()
            self.assertEqual(self.submit(), "rejected")
            self.assertFalse(self.mock.sent)
            # Restore fixture from a clean copy on next subcase.
            if sql != "INSERT INTO thread_spawn_edges SELECT * FROM thread_spawn_edges":
                self.db.execute("UPDATE threads SET archived=0, cwd=?", (str(self.root),))
                self.db.execute("DELETE FROM thread_spawn_edges")
                self.db.executemany("INSERT INTO thread_spawn_edges VALUES(?,?,'open')",
                                  [(self.parent,self.child),(self.child,self.leaf)])
                self.db.commit()

    def test_prior_turn_same_second(self):
        self.history.execute("INSERT INTO thread_turns VALUES(?,'old','completed',1767225600,1767225600,0)", (self.leaf,))
        self.history.commit()
        self.assertEqual(self.submit(), "rejected")
        self.assertFalse(self.mock.sent)

    def test_turn_stopped_between_checks(self):
        def opened():
            self.history.execute("UPDATE thread_turns SET status='completed'")
            self.history.commit()
            return self.mock
        with patch.object(delivery, "_connect", side_effect=opened):
            self.assertEqual(self.submit(), "rejected")
        self.assertNotIn("turn/steer",[x["method"] for x in self.mock.sent])

    def test_unloaded_never_resumes(self):
        for loaded in ([self.parent],[self.leaf],[]):
            self.mock = FakeSocket(loaded,None)
            self.assertEqual(self.submit(), "rejected")
            self.assertEqual(self.mock.sent[-1]["method"], "thread/loaded/list")

    def test_no_fallback(self):
        for answer, expected in [(None,"unknown"), ({"id":3,"error":{"code":123}},"rejected"),
                                 ({"id":3,"result":{"turnId":"other"}},"unknown")]:
            self.mock = FakeSocket([self.parent,self.leaf],answer)
            self.assertEqual(self.submit(), expected)
            self.assertEqual(sum(r["method"]=="turn/steer" for r in self.mock.sent),1)
