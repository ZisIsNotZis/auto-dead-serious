"""Bind one named project to one same-root relay child, only after a user request."""
import hashlib
import json
import os
import re
import sqlite3
from contextlib import closing

if __package__:
    from . import delivery
else:
    import delivery

RELAY = "/root/studio_relay"


def slot(name):
    return RELAY + "/project_" + hashlib.sha256(name.encode()).hexdigest()[:24]


def registered(root, name):
    if not isinstance(name, str) or not re.fullmatch(r"[\w][\w.-]{0,119}", name) or name.casefold().startswith("comp"):
        return False
    path = root / "_local" / "map.json"
    if path.is_symlink() or path.parent.is_symlink():
        return False
    try:
        return isinstance(json.loads(path.read_text(encoding="utf-8")).get(name), dict)
    except (OSError, ValueError, AttributeError):
        return False


def tree(root):
    """Use the existing child slot only. No thread creation or ownership based on activity."""
    parent = os.environ.get("CODEX_THREAD_ID", "")
    with closing(delivery._read("state_5.sqlite")) as db:
        rows = db.execute("""SELECT t.id FROM threads t
            JOIN thread_spawn_edges e ON e.child_thread_id=t.id
            JOIN threads p ON p.id=e.parent_thread_id
            WHERE p.id=? AND p.archived=0 AND p.cwd=? AND COALESCE(p.agent_path,'') IN ('','/root')
            AND NOT EXISTS(SELECT 1 FROM thread_spawn_edges WHERE child_thread_id=p.id)
            AND e.status='open' AND t.cwd=p.cwd AND t.archived=0 AND t.agent_path=? LIMIT 2""",
            (parent, str(root), RELAY)).fetchall()
        if len(rows) != 1:
            return None
        relay = rows[0][0]
        children = db.execute("""SELECT t.agent_path, t.archived, e.status, t.cwd FROM threads t
            JOIN thread_spawn_edges e ON e.child_thread_id=t.id
            WHERE e.parent_thread_id=?""", (relay,)).fetchall()
    return parent, relay, children


def add_owners(root, projects, wave):
    try:
        current = tree(root)
    except (sqlite3.Error, OSError):
        return
    if not current:
        return
    for project in projects:
        name = project["name"]
        path = slot(name)
        if name not in wave and [r[1:] for r in current[2] if r[0] == path] == [(0, "open", str(root))]:
            wave[name] = {"owner":path}


def fallback(root, name):
    """No existing mapping. Never guess from titles, history or loose name similarity."""
    if not registered(root, name):
        return None
    current = tree(root)
    if not current:
        return None
    parent, relay, children = current
    existing = [r for r in children if r[0] == slot(name)]
    if existing:
        if len(existing) != 1 or existing[0][1:] != (0, "open", str(root)):
            return None
        selected = delivery._selection(root, name, slot(name), "", idle=True)
        return (slot(name), selected) if selected else None
    # The round belongs to the routing agent, never to a fictitious project owner.
    from datetime import datetime, timezone
    with closing(delivery._read("thread_history_1.sqlite")) as history:
        row = history.execute("""SELECT turn_id,status,started_at,completed_at FROM thread_turns
            WHERE thread_id=? ORDER BY rollout_ordinal DESC LIMIT 1""", (relay,)).fetchone()
    if not row or row[1] != "inProgress" or row[3] is not None or not row[2]:
        return None
    stamp = datetime.fromtimestamp(row[2]/1000 if row[2]>1e11 else row[2], timezone.utc)
    return RELAY, (parent, relay, row[0], stamp.strftime("%Y-%m-%dT%H:%M:%SZ"))
