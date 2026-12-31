"""Tests for project comment enrichment and owner reporting."""

import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import comments
import report


class EnrichTests(unittest.TestCase):
    def test_legacy_and_id_feedback_receive_project_scoped_replies(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            local = root / "_local"
            local.mkdir()
            legacy = {"project": "demo", "message": "old feedback", "received": "then"}
            (local / "inbox.jsonl").write_text(
                json.dumps(legacy) + "\n" +
                json.dumps({"id": "fb-2", "project": "demo", "message": "new feedback", "at": "now",
                            "target": "Ada", "round": "2026-12-30T09:10:00Z", "status": "ignored"}) + "\n" +
                json.dumps({"id": "other", "project": "unknown", "message": "ignored"}) + "\n",
                encoding="utf-8",
            )
            old_id = comments._stable_id(legacy)
            (local / "replies.jsonl").write_text(json.dumps({
                "project": "demo", "reply_to": old_id, "owner": "Ada", "message": "reviewed", "at": "later"
            }) + "\n" + json.dumps({
                "project": "wrong", "reply_to": "fb-2", "owner": "Mallory", "message": "misrouted", "at": "later"
            }) + "\n", encoding="utf-8")
            projects = [{"name": "demo"}, {"name": "elsewhere"}]
            self.assertIs(comments.enrich(root, projects), projects)
            entries = projects[0]["comments"]
            self.assertEqual([x["id"] for x in entries], [old_id, "fb-2"])
            self.assertEqual(entries[0]["replies"], [{"owner": "Ada", "message": "reviewed", "at": "later"}])
            self.assertEqual(entries[1]["replies"], [])
            self.assertEqual(set(entries[0]), {"id", "message", "at", "target", "round", "status", "replies"})
            self.assertEqual((entries[0]["target"], entries[0]["round"], entries[0]["status"]), ("", "", "local"))
            self.assertEqual((entries[1]["target"], entries[1]["round"], entries[1]["status"]),
                             ("Ada", "2026-12-30T09:10:00Z", "local"))
            self.assertEqual(projects[1]["comments"], [])

    def test_bad_lines_and_oversize_content_are_ignored(self):
        with tempfile.TemporaryDirectory() as temp:
            local = Path(temp) / "_local"
            local.mkdir()
            (local / "inbox.jsonl").write_text(
                "{bad}\n" + json.dumps({"id": "large", "project": "demo", "message": "x" * 4001}) + "\n",
                encoding="utf-8",
            )
            projects = [{"name": "demo"}]
            comments.enrich(Path(temp), projects)
            self.assertEqual(projects[0]["comments"], [])

    def test_delivery_status_is_bound_to_project_and_feedback_id(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            local = root / "_local"
            local.mkdir()
            (local / "inbox.jsonl").write_text("\n".join(json.dumps(row) for row in [
                {"id": "a", "project": "demo", "message": "first"},
                {"id": "b", "project": "demo", "message": "pending", "status": "unknown"},
                {"id": "a", "project": "elsewhere", "message": "other"},
            ]) + "\n", encoding="utf-8")
            (local / "delivery.jsonl").write_text("\n".join(json.dumps(row) for row in [
                {"id": "a", "project": "demo", "status": "accepted", "at": "t"},
                {"id": "a", "project": "elsewhere", "status": "rejected", "at": "t"},
                {"id": "b", "project": "wrong-project", "status": "rejected", "at": "t"},
                {"id": "missing", "project": "demo", "status": "rejected", "at": "t"},
            ]) + "\n", encoding="utf-8")
            projects = [{"name": "demo"}, {"name": "elsewhere"}]
            comments.enrich(root, projects)
            self.assertEqual([x["status"] for x in projects[0]["comments"]], ["accepted", "unknown"])
            self.assertEqual(projects[1]["comments"][0]["status"], "rejected")


class ReportTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        (self.root / "PROJECTS.md").write_text(
            "# Active\n| Repo | Pin | Result | Gap |\n|---|---|---|---|\n| [demo](https://example.test) | x | ok | — |\n",
            encoding="utf-8",
        )
        self.local = self.root / "_local"
        self.local.mkdir()
        self.patcher = mock.patch.object(report.server, "ROOT", self.root)
        self.patcher.start()
        self.addCleanup(self.patcher.stop)
        self.addCleanup(self.temp.cleanup)

    def test_report_reply_and_inbox(self):
        (self.local / "inbox.jsonl").write_text(json.dumps({
            "id": "fb-1", "project": "demo", "message": "please review", "received": "t",
            "target": "Ada", "round": "2026-12-30T09:10:00Z", "status": "local"
        }) + "\n" + json.dumps({
            "id": "fb-2", "project": "demo", "message": "other", "target": "Bo"
        }) + "\n", encoding="utf-8")
        with mock.patch("sys.stdout.write"):
            self.assertEqual(report.main(["--project", "demo", "--owner", "Ada", "--parent", "Root",
                                          "--status", "running", "--phase", "ready", "--task", "review it"]), 0)
            self.assertEqual(report.main(["--project", "demo", "--owner", "Ada", "--reply-to", "fb-1", "--message", "working"]), 0)
            self.assertEqual(report.main(["--project", "demo", "--inbox"]), 0)
            self.assertEqual(report.main(["--project", "demo", "--inbox", "--target", "Ada"]), 0)
        report_row = json.loads((self.local / "reports.jsonl").read_text())
        self.assertEqual((report_row["owner"], report_row["phase"]), ("Ada", "ready"))
        rows = report.load_feedback()
        self.assertEqual([(row["id"], row["target"], row["round"], row["status"]) for row in rows], [
            ("fb-1", "Ada", "2026-12-30T09:10:00Z", "local"), ("fb-2", "Bo", "", "local")
        ])
        reply = json.loads((self.local / "replies.jsonl").read_text())
        self.assertEqual((reply["project"], reply["reply_to"], reply["owner"]), ("demo", "fb-1", "Ada"))

    def test_rejects_unknown_project_secret_message_bad_id_and_symlink(self):
        with mock.patch("sys.stderr.write"):
            self.assertEqual(report.main(["--project", "missing", "--owner", "Ada", "--status", "waiting", "--task", "x"]), 2)
            self.assertEqual(report.main(["--project", "demo", "--owner", "Ada", "--status", "waiting", "--task", "api_key=secretsecret"]), 2)
            self.assertEqual(report.main(["--reply-to", "unknown", "--message", "hello"]), 2)
        self.assertFalse((self.local / "reports.jsonl").exists())
        outside = self.root / "outside"
        outside.write_text("", encoding="utf-8")
        (self.local / "reports.jsonl").symlink_to(outside)
        with mock.patch("sys.stderr.write"):
            self.assertEqual(report.main(["--project", "demo", "--owner", "Ada", "--status", "waiting", "--task", "x"]), 2)
        self.assertEqual(outside.read_text(encoding="utf-8"), "")

    def test_inbox_uses_project_scoped_delivery_status(self):
        (self.local / "inbox.jsonl").write_text(json.dumps({
            "id": "fb-1", "project": "demo", "message": "review", "status": "unknown"
        }) + "\n", encoding="utf-8")
        (self.local / "delivery.jsonl").write_text(json.dumps({
            "id": "fb-1", "project": "elsewhere", "status": "accepted"
        }) + "\n", encoding="utf-8")
        self.assertEqual(report.load_feedback()[0]["status"], "unknown")
        (self.local / "delivery.jsonl").write_text(json.dumps({
            "id": "fb-1", "project": "demo", "status": "accepted"
        }) + "\n", encoding="utf-8")
        self.assertEqual(report.load_feedback()[0]["status"], "accepted")


if __name__ == "__main__":
    unittest.main()
