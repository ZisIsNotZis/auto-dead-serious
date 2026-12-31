from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import quality


class QualityTests(unittest.TestCase):
    def test_baseline_exact_names_and_incremental_provenance(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            local = root / "_local"
            local.mkdir()
            (local / "quality.json").write_text(json.dumps({
                "Alpha": {"core": "Useful outcome", "gap": "needs check", "extra": "ignored"},
                "alpha": {"core": "wrong project"},
                "CompHidden": {"core": "private"},
            }), encoding="utf-8")
            (local / "quality.jsonl").write_text(
                json.dumps({"project": "Alpha", "dimension": "core", "text": "Verified result", "owner": "Astra", "at": "2026-12-30T00:00:00Z"}) + "\n"
                + json.dumps({"project": "Alpha", "dimension": "evidence", "text": "https://private.invalid", "owner": "Astra", "at": "x"}) + "\n",
                encoding="utf-8",
            )
            projects = [{"name": "Alpha"}, {"name": "alpha"}, {"name": "CompHidden"}]
            result = quality.enrich(root, projects)
            self.assertEqual(result[0]["quality"]["core"], "Verified result")
            self.assertEqual(result[0]["quality"]["gap"], "needs check")
            self.assertEqual(result[0]["qualitySources"]["core"], {"owner": "Astra", "at": "2026-12-30T00:00:00Z"})
            self.assertNotIn("evidence", result[0]["quality"])
            self.assertEqual(result[1]["quality"], {"core": "wrong project"})
            self.assertEqual(result[2]["quality"], {})

    def test_cli_to_payload(self):
        import contextlib, io, report, server
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as tmp, patch.object(server, "ROOT", Path(tmp)), contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            local = Path(tmp) / "_local"
            local.mkdir()
            (local / "map.json").write_text('{"demo":{"goal":"sample"}}')
            base = ["--project","demo","--owner","owner"]
            self.assertEqual(report.main(base+["--core","first","--gap","boundary"]),0)
            self.assertNotEqual(report.main(base+["--gap","https://example.org"]),0)
            self.assertEqual(report.main(base+["--core","next"]),0)
            record = server.build_payload(Path(tmp), running_cwds=[])["projects"][0]
            self.assertEqual(record["quality"], {"core":"next","gap":"boundary"})
            self.assertEqual(record["qualitySources"]["gap"]["owner"],"owner")

    def test_verified_closure_clears_old_gaps_only_in_current_views(self):
        import server, studio_api
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            local = root / "_local"
            local.mkdir()
            (local / "map.json").write_text('{"demo":{"gap":"old question"}}')
            (local / "quality.json").write_text('{"demo":{"gap":"old check","core":"result"}}')
            report = dict(project="demo", status="stopped", task="reviewed",
                          phase="done", outcome="result", evidence="proof", limits="scope")
            for phase in ("done", "unmet"):
                (local / "reports.jsonl").write_text(json.dumps({**report,"phase":phase}))
                project = server.build_payload(root, running_cwds=[])["projects"][0]
                row = studio_api.portfolio([project], "rev")["projects"][0]
                for item in (project, row):
                    self.assertEqual(item["quality"]["core"], "result")
                    self.assertEqual(item["gap"], "" if phase == "done" else "old question")
                    self.assertEqual("gap" in item["quality"], phase == "unmet")
                for key in ("qualitySources", "overlay"):
                    self.assertEqual("gap" in project[key], phase == "unmet")
                if phase == "done":
                    self.assertEqual(project["closure"]["limits"], "scope")

    def test_symlinked_private_sources_are_ignored(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            outside = root / "outside.json"
            outside.write_text('{"Alpha":{"core":"leak"}}', encoding="utf-8")
            local = root / "_local"
            local.mkdir()
            (local / "quality.json").symlink_to(outside)
            projects = [{"name": "Alpha"}]
            quality.enrich(root, projects)
            self.assertEqual(projects[0]["quality"], {})


if __name__ == "__main__":
    unittest.main()
