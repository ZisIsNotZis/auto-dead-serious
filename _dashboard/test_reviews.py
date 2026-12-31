import json
import tempfile
import unittest
import uuid
from pathlib import Path

import reviews


class ReviewTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        (self.root / "_local").mkdir()
        self.path = self.root / "_local" / "reviews.json"
        self.review = {"version": "v1", "scope": "Try the artifact", "steps": ["Open it"],
                       "question": "Does it work?", "url": "/downloads/arcade.zip", "label": "Try"}
        self.path.write_text(json.dumps({"demo": self.review}), encoding="utf-8")
        self.addCleanup(self.temp.cleanup)
        from unittest.mock import patch
        def payload(root):
            projects = [{"name": "demo", "lifecycle": "done", "stageLabel": "已完成"}]
            return {"projects": reviews.enrich(root, projects)}
        fixture = patch.object(reviews.server, "build_payload", payload)
        fixture.start()
        self.addCleanup(fixture.stop)

    def payload(self, **updates):
        row = {"project": "demo", "key": reviews._key(self.review), "decision": "accept",
               "message": "Looks good", "requestId": str(uuid.uuid4())}
        row.update(updates)
        return json.dumps(row).encode()

    def test_enrich_decision_withdraw_and_idempotence(self):
        projects = [{"name": "demo", "lifecycle": "done", "stageLabel": "已完成"}]
        reviews.enrich(self.root, projects)
        self.assertEqual(projects[0]["review"]["decision"], "")
        body = self.payload()
        status, result = reviews.decide(self.root, body)
        self.assertEqual(status, 200)
        self.assertEqual(result["review"]["decision"], "accept")
        record = json.loads((self.root / "_local" / "inbox.jsonl").read_text())
        self.assertIn("接受评审版本 v1", record["message"])
        reviews.enrich(self.root, projects)
        self.assertEqual(projects[0]["review"]["decision"], "accept")
        self.assertEqual(reviews.decide(self.root, body)[0], 409)
        self.assertTrue(reviews.decide(self.root, self.payload())[1]["idempotent"])
        self.assertEqual(reviews.decide(self.root, self.payload(decision="withdraw", message=""))[0], 409)
        reviews.enrich(self.root, projects)
        self.assertFalse(projects[0]["review"]["ready"])

    def test_stale_key_and_bad_inputs(self):
        old_key = reviews._key(self.review)
        self.review["scope"] = "changed"
        self.path.write_text(json.dumps({"demo": self.review}), encoding="utf-8")
        self.assertEqual(reviews.decide(self.root, self.payload(key=old_key))[0], 409)
        self.assertEqual(reviews.decide(self.root, b"{} ")[0], 400)
        self.assertEqual(reviews.decide(self.root, self.payload(decision=[]))[0], 400)

    def test_rejects_symlink_review_or_inbox(self):
        outside = self.root / "outside"
        outside.write_text("{}", encoding="utf-8")
        self.path.unlink()
        self.path.symlink_to(outside)
        self.assertNotIn("demo", reviews._load_reviews(self.root))
        self.path.unlink()
        self.path.write_text(json.dumps({"demo": self.review}), encoding="utf-8")
        (self.root / "_local" / "inbox.jsonl").symlink_to(outside)
        self.assertEqual(reviews.decide(self.root, self.payload())[0], 400)


if __name__ == "__main__":
    unittest.main()
