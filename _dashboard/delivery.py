"""Legacy record and protocol tests only. The Studio transport is permanently disabled."""
from __future__ import annotations

import json
import hashlib
import os
import re
import sqlite3
import time
import uuid
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path

_HOME = Path.home() / ".codex"
_AGENT = re.compile(r"/root(?:/[a-zA-Z0-9_-]+)*")
_DEADLINE = 4.0


def _allowed(root: Path, project: str, target: str) -> bool:
    if not _AGENT.fullmatch(target) or len(target) > 300:
        return False
    if not project or project.casefold().startswith("comp") or len(project) > 160:
        return False
    wave = root / "_local" / "wave.json"
    if wave.parent.is_symlink() or wave.is_symlink():
        return False
    projects = json.loads(wave.read_text(encoding="utf-8"))["projects"]
    if project not in projects:
        if __package__:
            from . import routing
        else:
            import routing
        if target == routing.slot(project) and routing.registered(root, project):
            return True
    if target == "/root":
        return project == "Dashboard" and project in projects
    matches = set()
    for name, item in projects.items():
        owners = item.get("owners", [])
        for alias in [item.get("owner"), *(owners if isinstance(owners, list) else [])]:
            if not isinstance(alias, str) or not alias:
                continue
            base = alias if alias.startswith("/") else "/root/" + alias
            if base != "/root" and _AGENT.fullmatch(base) and (
                target == base or target.startswith(base + "/")
            ):
                matches.add(name)
    return matches == {project}


def _project_cwds(root: Path, project: str) -> set[str]:
    """Exact roots registered for this project, never arbitrary Home paths."""
    candidates = {root}
    if project != "Dashboard" and Path(project).name == project:
        try:
            child = (root / project).resolve(strict=False)
            if not (root / project).is_symlink() and (root == child or root in child.parents):
                candidates.add(child)
        except OSError:
            pass
    wave = root / "_local" / "wave.json"
    try:
        item = json.loads(wave.read_text(encoding="utf-8"))["projects"].get(project, {})
        explicit = item.get("path") if isinstance(item, dict) else None
        if isinstance(explicit, str):
            path = Path(explicit)
            if not path.is_absolute():
                path = root / path
            path = path.resolve(strict=True)
            if path == root or root in path.parents:
                candidates.add(path)
    except (OSError, ValueError, TypeError, KeyError):
        pass
    return {str(path.resolve(strict=False)) for path in candidates}


def _read(file: str):
    return sqlite3.connect((_HOME / file).as_uri() + "?mode=ro", uri=True, timeout=0.2)


def _selection(root: Path, project: str, target: str, started: str, *, idle=False):
    if not _allowed(root, project, target):
        return None
    parent = os.environ.get("CODEX_THREAD_ID", "")
    if str(uuid.UUID(parent)) != parent:
        return None
    # Walk only descendants with an open edge at each exact path segment.
    selected = parent
    allowed_cwds = sorted(_project_cwds(root, project))
    with closing(_read("state_5.sqlite")) as db:
        db.execute("BEGIN")
        if not db.execute(
            "SELECT 1 FROM threads WHERE id=? AND cwd IN (" + ",".join("?" for _ in allowed_cwds) + ") AND archived=0 "
            "AND COALESCE(agent_path,'') IN ('','/root') "
            "AND NOT EXISTS (SELECT 1 FROM thread_spawn_edges WHERE child_thread_id=?)",
            (parent, *allowed_cwds, parent),
        ).fetchone():
            return None
        path = "/root"
        for segment in target.split("/")[2:]:
            path += "/" + segment
            rows = db.execute(
                "SELECT t.id FROM threads t JOIN thread_spawn_edges e ON e.child_thread_id=t.id "
                "WHERE e.parent_thread_id=? AND e.status='open' AND t.agent_path=? "
                "AND t.cwd IN (" + ",".join("?" for _ in allowed_cwds) + ") AND t.archived=0 LIMIT 2",
                (selected, path, *allowed_cwds)
            ).fetchall()
            if len(rows) != 1:
                return None
            selected = rows[0][0]
    with closing(_read("thread_history_1.sqlite")) as db:
        rows = db.execute(
            "SELECT turn_id,status,started_at,completed_at FROM thread_turns "
            "WHERE thread_id=? ORDER BY rollout_ordinal DESC LIMIT 2", (selected,)
        ).fetchall()
    if not rows:
        return None
    turn, status, stamp, end = rows[0]
    if idle:
        if status != "completed" or not end or not turn or not stamp:
            return None
    elif status != "inProgress" or end is not None or not turn or not stamp:
        return None
    # UI timestamps have second precision. Never guess between two such turns.
    def iso(value):
        seconds = value / 1000 if value > 100_000_000_000 else value
        return datetime.fromtimestamp(seconds, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    if idle:
        return parent, selected, turn, iso(stamp)
    if started != iso(stamp) or (len(rows) > 1 and rows[1][2] and iso(rows[1][2]) == started):
        return None
    return parent, selected, turn


def _connect():
    raise ConnectionError("Studio accepts local notes only")


def _receive(ws, expected, until):
    for _ in range(64):
        remain = until - time.monotonic()
        if remain <= 0:
            raise TimeoutError
        ws.settimeout(remain)
        item = json.loads(ws.recv())
        if item.get("id") == expected and "method" not in item:
            return item
    raise TimeoutError


def send(root, project, target, started, message):
    """Only a matching turn/steer response is accepted. Never retry on ambiguity."""
    submitted = False
    try:
        if not all(isinstance(x, str) for x in (project, target, started, message)):
            return "rejected"
        if not message.strip() or len(message) > 4000 or "\0" in message:
            return "rejected"
        root = Path(root).resolve(strict=True)
        selection = _selection(root, project, target, started)
        if not selection:
            return "rejected"
        parent, thread, turn = selection
        ws = _connect()
        try:
            until = time.monotonic() + _DEADLINE
            ws.send(json.dumps({"id": 1, "method": "initialize",
                                "params": {"clientInfo": {"name": "vibe_dashboard", "version": "1"}}}))
            if "result" not in _receive(ws, 1, until):
                return "rejected"
            ws.send('{"method":"initialized","params":{}}')
            ws.send('{"id":2,"method":"thread/loaded/list","params":{"limit":500}}')
            loaded = _receive(ws, 2, until)["result"]["data"]
            if not isinstance(loaded, list) or parent not in loaded or thread not in loaded:
                return "rejected"
            if _selection(root, project, target, started) != selection:
                return "rejected"
            request = json.dumps({"id": 3, "method": "turn/steer", "params": {
                "threadId": thread, "expectedTurnId": turn,
                "clientUserMessageId": str(uuid.uuid4()),
                "input": [{"type": "text", "text": message}],
            }})
            if time.monotonic() >= until:
                return "rejected"
            submitted = True
            ws.send(request)
            response = _receive(ws, 3, until)
            if "error" in response:
                return "rejected"
            return "accepted" if response.get("result", {}).get("turnId") == turn else "unknown"
        finally:
            try:
                ws.close(timeout=0.2)
            except Exception:
                pass
    except Exception:
        # No exception strings, message text, credentials or thread IDs in logs.
        return "unknown" if submitted else "rejected"


def _wake_selection(root, name):
    if __package__:
        from . import phases
    else:
        import phases
    if name == "Dashboard" or not isinstance(name, str):
        return None
    project = {"name": name, "activity": {"status": "stopped"}}
    phases.enrich(root, [project], {})
    if not project.get("feedbackVersion"):
        return None
    wave = root / "_local" / "wave.json"
    if wave.is_symlink() or wave.parent.is_symlink():
        return None
    projects = json.loads(wave.read_text())["projects"]
    if name not in projects:
        if __package__:
            from . import routing
        else:
            import routing
        route = routing.fallback(root, name)
        if not route:
            return None
        target, selected = route
    else:
        entry = projects[name]
        alias = entry["owner"]
        target = alias if alias.startswith("/") else "/root/" + alias
        if not re.fullmatch(r"/root/[a-zA-Z0-9_-]+", target) or target == "/root/studio_relay":
            return None
        owners = entry.get("owners", [])
        if not isinstance(owners, list) or any(x not in (target, target[6:]) for x in owners):
            return None
        selected = _selection(root, name, target, "", idle=True)
    if not selected:
        return None
    token = hashlib.sha256(json.dumps([name, target, selected, project["feedbackVersion"]]).encode()).hexdigest()
    return selected, {"target": target, "round": selected[3], "wake": token,
                      "version": project["feedbackVersion"]}


def wake(root, name, *, intent=None, message=None, receipt=None):
    """Read-only unless the HTTP handler provides a reserved, version-bound intent."""
    submitted = False
    ws = None
    def refuse(reason):
        return {"status": "rejected", "reason": reason}
    try:
        selection = _wake_selection(root, name)
        if not selection:
            return refuse("没有唯一、未归档且已正常结束上一轮的直属负责人，或项目已归档。")
        (parent, thread, previous, _), offer = selection
        if intent is not None and (intent != offer or not message or len(message) > 4000):
            return refuse("负责人、轮次或项目版本已变更，请重新核对。")
        if __package__:
            from . import bridge
        else:
            import bridge
        if intent is None and bridge.reserved(root, offer["wake"]):
            return refuse("本轮已有唤醒记录，请先核对反馈历史，不要重发。")
        if bridge.online(root, parent):
            if intent is None:
                return {"status":"ready", **offer}
            if not receipt:
                return refuse("缺少本机收件编号。")
            submitted = True
            if bridge.dispatch(root, parent, receipt):
                return {"status":"relayed","reason":"请在反馈历史中查看负责人回复。"}
            return refuse("未能转交，已保存在本机。")
        if offer["target"].startswith("/root/studio_relay"):
            return refuse("转交程序离线，未投递。")
        ws = _connect()
        until = time.monotonic() + _DEADLINE
        def rpc(i, method, params):
            ws.send(json.dumps(dict(id=i, method=method, params=params)))
            return _receive(ws, i, until)["result"]
        rpc(1, "initialize", {"clientInfo":{"name":"vibe_dashboard","version":"1"}})
        ws.send('{"method":"initialized","params":{}}')
        loaded = rpc(2, "thread/loaded/list", {"limit":500})["data"]
        if not isinstance(loaded, list) or parent not in loaded or thread not in loaded:
            return refuse("Studio 可连接的本机服务未同时加载当前 VIBE 对话和负责人，无法直接唤醒。")
        live = rpc(3, "thread/read", {"threadId":thread, "includeTurns":False})["thread"]
        if live.get("id") != thread or live.get("status", {}).get("type") != "idle":
            return refuse("无法确认负责人当前空闲。")
        if _wake_selection(root, name) != selection or time.monotonic() >= until:
            return refuse("状态已变化或核对超时。")
        if intent is None:
            return {"status":"ready", **offer}
        request = json.dumps({"id":4,"method":"turn/start","params":{
            "threadId":thread,"input":[{"type":"text","text":message}]}})
        submitted = True
        ws.send(request)
        response = _receive(ws, 4, until)
        if "error" in response:
            return refuse("本机服务拒绝启动新轮次。")
        turn = response["result"]["turn"]
        if not isinstance(turn.get("id"), str) or turn["id"] in ("", previous):
            raise ValueError
        return {"status":"accepted","reason":"服务已受理新轮次，尚未确认负责人阅读。"}
    except Exception:
        if submitted:
            return {"status":"unknown","reason":"未取得可靠回执，请先核对历史，不要重发。"}
        return refuse("无法核实本机服务或负责人的当前状态。")
    finally:
        if ws is not None:
            try:
                ws.close(timeout=0.2)
            except Exception:
                pass
