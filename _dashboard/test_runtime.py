import os
import sqlite3
from pathlib import Path
import tempfile
import time
import unittest
from unittest.mock import patch
import activity


class RuntimeTests(unittest.TestCase):
    def test_root_rollout_binding_without_cwd_and_orphan(self):
        with tempfile.TemporaryDirectory() as tmp:
            proc = Path(tmp)
            (proc / "uptime").write_text("200.0 100")
            rows = [dict(id=k, agent_path="" if k == "root" else "/root/" + k,
                         cwd="/vibe", rollout_path=str(activity.CODEX_DIR / "sessions" / (k + ".jsonl")))
                    for k in ("root","active","orphan","stale")]
            for pid, held in ((17, [0,1,3]), (19, [2])):
                base = proc / str(pid)
                (base / "fd").mkdir(parents=True)
                (base / "comm").write_text("codex")
                (base / "exe").symlink_to("/bin/codex")
                (base / "cwd").symlink_to("/other")
                (base / "stat").write_text("17 (codex) " + "0 " * 19 + str(100 * os.sysconf("SC_CLK_TCK")))
                for k in held:
                    (base / "fd" / str(k)).symlink_to(rows[k]["rollout_path"])
            now = int(time.time())
            since = activity._session_start(Path("/vibe"), rows, {"active":"root","orphan":"root","stale":"root"}, proc)
            turns = [dict(thread_id=row["id"], status="inProgress",started_at=now-(150 if row["id"]=="stale" else 20),completed_at=None) for row in rows]
            with patch.object(activity, "_ro_rows", return_value=turns):
                self.assertEqual(activity._turn_states(rows,since),dict(root="running",active="running",orphan="unknown",stale="unknown"))

    def test_activity_revision_is_metadata_only_and_changes_on_restart_or_index_update(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(activity, "CODEX_DIR", Path(tmp) / ".codex"):
            root = Path(tmp)
            codex = activity.CODEX_DIR
            codex.mkdir()
            (root / "_local").mkdir()
            (root / "_local" / "map.json").write_text("{}")
            first = activity.activity_revision(root)
            (root / "_local" / "reports.jsonl").write_text('{"project":"alpha"}\n')
            second = activity.activity_revision(root)
            self.assertNotEqual(first, second)
            with patch.dict(os.environ, CODEX_THREAD_ID="independent-root"):
                third = activity.activity_revision(root)
            self.assertNotEqual(second, third)

    def test_process_signal_is_codex_only(self):
        with tempfile.TemporaryDirectory() as tmp:
            proc = Path(tmp)
            for pid, comm, cwd in (("10", "codex", "/work/personal"),
                                   ("11", "node", "/work/personal"),
                                   ("12", "pi", "/work/personal")):
                base = proc / pid
                base.mkdir()
                (base / "comm").write_text(comm)
                (base / "cwd").symlink_to(cwd)
            self.assertEqual(activity._running_cwds(proc), [("codex", "/work/personal")])

    def test_codex_threads_are_scoped_by_registered_roots_and_keep_independent_roots(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            alpha = root / "alpha"
            alpha.mkdir()
            db_path = root / "state_5.sqlite"
            db = sqlite3.connect(db_path)
            self.addCleanup(db.close)
            db.executescript("""
                CREATE TABLE threads(id,cwd,rollout_path,updated_at,agent_nickname,agent_role,agent_path,archived);
                CREATE TABLE thread_spawn_edges(parent_thread_id,child_thread_id,status);
            """)
            db.executemany("INSERT INTO threads VALUES(?,?,?,?,?,?,?,?)", [
                ("independent", str(alpha), "/codex/sessions/a.jsonl", 2, "", "", "", 0),
                ("child", str(alpha / "nested"), "/codex/sessions/b.jsonl", 1, "", "", "/root/alpha/worker", 0),
                ("company", "/mnt/d/compPayroll", "/codex/sessions/c.jsonl", 3, "", "", "", 0),
            ])
            db.execute("INSERT INTO thread_spawn_edges VALUES('independent','child','closed')")
            db.commit()
            with patch.object(activity, "CODEX_DIR", root):
                rows, parents = activity._codex_data(root, [alpha], "")
            self.assertEqual({row["id"] for row in rows}, {"independent", "child"})
            self.assertEqual(parents, {"child": "independent"})
