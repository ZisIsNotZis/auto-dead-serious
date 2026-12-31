"""No external services: synthetic owner tree, private attachment and card inputs."""
import json
import tempfile
import unittest
import uuid
from pathlib import Path
from unittest.mock import patch
import bridge
import comments
import delivery
import routing
import server
import studio_data
import test_delivery


class Routing(unittest.TestCase):
    def setUp(self):
        fixture = test_delivery.DeliveryTest()
        fixture.setUp()
        self.addCleanup(fixture.doCleanups)
        self.f = fixture
        self.local = fixture.wave.parent
        (self.local/'map.json').write_text('{"orphan":{}}')
        fixture.db.execute("UPDATE threads SET agent_path=? WHERE id=?", (routing.RELAY,fixture.child))
        fixture.db.commit()

    def test_no_owner_proposal_then_same_slot_only(self):
        f = self.f
        _, offer = delivery._wake_selection(f.root,'orphan')
        self.assertEqual(offer["target"],routing.RELAY)
        self.assertIsNone(delivery._wake_selection(f.root,'unregistered'))
        receipt = str(uuid.uuid4())
        row = dict(offer, id=receipt, project="orphan", status="unknown", message="synthetic feedback")
        (self.local/"inbox.jsonl").write_text(json.dumps(row))
        self.assertEqual(bridge.claim(f.root,receipt)["assign"],routing.slot("orphan").split("/")[-1])
        self.assertIsNone(bridge.claim(f.root,receipt))
        f.db.execute("UPDATE threads SET agent_path=? WHERE id=?", (routing.slot("orphan"),f.leaf))
        f.db.commit()
        self.assertIsNone(delivery._wake_selection(f.root,"orphan"),"live child prevents another assignment")
        f.history.execute("UPDATE thread_turns SET status='completed',completed_at=1767225620 WHERE thread_id=?", (f.leaf,))
        f.history.commit()
        self.assertEqual(delivery._wake_selection(f.root,"orphan")[1]["target"],routing.slot("orphan"))
        f.db.execute("UPDATE threads SET archived=1 WHERE id=?", (f.leaf,))
        f.db.commit()
        self.assertIsNone(delivery._wake_selection(f.root,"orphan"))
        bridge.failure(f.root,receipt,"conflict")
        self.assertEqual(comments._delivery_statuses(self.local)[("orphan",receipt)],"conflict")
        with self.assertRaises(ValueError):
            bridge.failure(f.root,receipt,"unavailable")

    def test_live_delivery_requires_matching_round(self):
        f = self.f
        f.db.execute("UPDATE threads SET agent_path='/root/a' WHERE id=?", (f.child,))
        f.db.commit()
        receipt=str(uuid.uuid4())
        row=dict(id=receipt, project="P", status="unknown", message="synthetic", target="/root/a", round="old")
        (self.local/"inbox.jsonl").write_text(json.dumps(row))
        self.assertIsNone(bridge.claim(f.root,receipt))
        row["round"]=f.start
        (self.local/"inbox.jsonl").write_text(json.dumps(row))
        self.assertTrue(bridge.claim(f.root,receipt)["live"])
        self.assertIsNone(bridge.claim(f.root,receipt))

    def test_private_pins_and_gallery(self):
        d=self.local/"studio"/"downloads"
        d.mkdir(parents=True)
        (d/"pins.json").write_text(json.dumps({"local.html":"a"*64,"../other.html":"b"*64,"x.zip":"wrong"}))
        self.assertEqual(list(server.private_downloads(self.f.root)),["/downloads/local.html"])
        art=d.parent/"art"
        art.mkdir()
        (art/"one.png").write_bytes(b"\x89PNG\r\n\x1a\n")
        card=studio_data._artifact(self.f.root, {"gallery":[dict(preview="/art/one.png",caption="compare"),
                dict(preview="https://example.invalid/sample.png")]}, {})
        self.assertEqual(card["gallery"],[dict(preview="/art/one.png",caption="compare")])
        self.assertEqual(card["preview"],"/art/one.png")
