"""Project activity enrichment from bounded local metadata and process signals.

Only session index and report headers are read. Conversation/rollout bodies and
credentials are never opened or returned.
"""
from __future__ import annotations

import json
import hashlib
import os
import sqlite3
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

if __package__:
    from .phases import gpu_evidence
else:
    from phases import gpu_evidence

REPORT_TTL_SECONDS = 30 * 60
MAX_REPORT_BYTES = 2 * 1024 * 1024
CODEX_DIR = Path.home() / ".codex"


def _inside(path: str | os.PathLike[str], root: Path) -> bool:
    try:
        normalized = Path(os.path.abspath(os.path.normpath(os.fspath(path))))
        normalized.relative_to(root)
        return not any(part.casefold().startswith("comp") for part in normalized.parts)
    except (OSError, RuntimeError, ValueError, TypeError):
        return False


def _safe_project_path(path: str | os.PathLike[str], root: Path) -> bool:
    """Accept VIBE descendants and explicit personal-project paths under Home."""
    if _inside(path, root):
        return True
    try:
        p = Path(os.path.abspath(os.path.normpath(os.fspath(path))))
        home = Path(os.path.abspath(os.path.normpath(str(Path.home()))))
        p.relative_to(home)
        return not any(part.casefold().startswith("comp") for part in p.parts)
    except (OSError, RuntimeError, ValueError, TypeError):
        return False


def _clean(value: Any, limit: int = 180) -> str:
    if not isinstance(value, str):
        return ""
    return " ".join(value.split())[:limit]


def _owner_key(value: str) -> str:
    value = value.strip().strip("/")
    return value[5:] if value.startswith("root/") else value


def _name_key(value: str) -> str:
    return "".join(ch for ch in value.casefold() if ch.isalnum())


def _owner_matches(agent_path: str, owner: str) -> bool:
    agent, target = _owner_key(agent_path), _owner_key(owner)
    return bool(target and (agent == target or agent.startswith(target + "/")))


def _timestamp(value: Any) -> float | None:
    if isinstance(value, (int, float)):
        return float(value)
    if isinstance(value, str) and value:
        try:
            return datetime.fromisoformat(value.replace("Z", "+00:00")).timestamp()
        except (ValueError, OverflowError):
            return None
    return None


def _project_paths(root: Path, project: dict[str, Any]) -> list[Path]:
    paths: list[Path] = []
    overlay = project.get("overlay") if isinstance(project.get("overlay"), dict) else {}
    explicit = project.get("path") or overlay.get("path")
    if explicit and _safe_project_path(explicit, root):
        paths.append(Path(os.path.abspath(os.path.normpath(os.fspath(explicit)))))
    name = _clean(project.get("name"), 160)
    if name and Path(name).name == name and not name.casefold().startswith("comp"):
        candidate = Path(os.path.abspath(os.path.normpath(str(root / name))))
        if _inside(candidate, root):
            paths.append(candidate)
        aliases = project.get("aliases", [])
        if isinstance(aliases, list):
            for alias in aliases:
                alias = _clean(alias, 160)
                if alias and Path(alias).name == alias and not alias.casefold().startswith("comp"):
                    candidate = Path(os.path.abspath(os.path.normpath(str(root / alias))))
                    if _inside(candidate, root):
                        paths.append(candidate)
    return list(dict.fromkeys(paths))


def _belongs(cwd: str, paths: list[Path]) -> bool:
    try:
        actual = os.path.abspath(os.path.normpath(cwd))
        roots = paths if isinstance(paths, (set, frozenset)) else {str(p) for p in paths}
        while actual:
            if actual in roots:
                return True
            parent = os.path.dirname(actual)
            if parent == actual:
                break
            actual = parent
        return False
    except (OSError, RuntimeError, TypeError):
        return False


def _running_cwds(proc_root: str | os.PathLike[str] = "/proc") -> list[tuple[str, str]]:
    found: list[tuple[str, str]] = []
    try:
        entries = os.listdir(proc_root)
    except OSError:
        return found
    for entry in entries:
        if not entry.isdigit():
            continue
        base = Path(proc_root) / entry
        try:
            comm = (base / "comm").read_text(encoding="utf-8").strip().casefold()
            cwd = os.readlink(base / "cwd")
            if comm == "codex":
                found.append((comm, cwd))
        except OSError:
            continue
    return found


def _ro_rows(path: Path, sql: str, params: tuple[Any, ...] = ()) -> list[sqlite3.Row]:
    if not path.is_file():
        return []
    try:
        uri = path.resolve().as_uri() + "?mode=ro"
        db = sqlite3.connect(uri, uri=True, timeout=0.15)
        try:
            db.row_factory = sqlite3.Row
            return db.execute(sql, params).fetchall()
        finally:
            db.close()
    except (sqlite3.Error, OSError, ValueError):
        return []


def _codex_data(root: Path, project_paths: list[Path], current_thread_id: str = "") -> tuple[list[dict[str, Any]], dict[str, str]]:
    db = CODEX_DIR / "state_5.sqlite"
    cols = {r[1] for r in _ro_rows(db, "PRAGMA table_info(threads)")}
    needed = {"id", "cwd", "updated_at", "agent_nickname", "agent_role", "agent_path", "archived"}
    if not needed <= cols:
        return [], {}
    # Restrict at SQL level to confirmed project roots. Never scan or select
    # metadata for unrelated VIBE, home, or company threads.
    paths = [p for p in project_paths if _safe_project_path(p, root)]
    if not paths:
        return [], {}
    threads: list[dict[str, Any]] = []
    # Collapse only registered descendants. Broader directory prefixes could
    # pull unregistered projects into the query.
    scopes = [root]
    registered_prefixes: set[str] = set()
    for path in sorted(set(paths), key=lambda item: len(str(item))):
        actual = str(path)
        parent = os.path.dirname(actual)
        covered = False
        while parent and parent != actual:
            if parent in registered_prefixes:
                covered = True
                break
            next_parent = os.path.dirname(parent)
            if next_parent == parent:
                break
            parent = next_parent
        if not covered:
            scopes.append(path)
            registered_prefixes.add(actual)
    scope_sql = " OR ".join("(t.cwd=? OR (substr(t.cwd,1,length(?)+1)=? || '/'))" for _ in scopes)
    scope_params = tuple(value for path in scopes for value in (str(path), str(path), str(path)))
    family_rows = _ro_rows(db,
            "WITH RECURSIVE family(id) AS (SELECT ? WHERE ? <> '' UNION "
            "SELECT e.child_thread_id FROM thread_spawn_edges e JOIN family f ON e.parent_thread_id=f.id UNION "
            "SELECT e.parent_thread_id FROM thread_spawn_edges e JOIN family f ON e.child_thread_id=f.id) "
            "SELECT t.id,t.cwd,t.rollout_path,t.updated_at,t.agent_nickname,t.agent_role,t.agent_path,t.archived "
        "FROM threads t WHERE (" + scope_sql + ") OR t.id IN (SELECT id FROM family) "
        "ORDER BY t.updated_at DESC LIMIT 1500",
        (current_thread_id, current_thread_id, *scope_params))
    registered_roots = {str(path) for path in paths}
    threads = [dict(row) for row in family_rows if isinstance(row["cwd"], str)
               and (os.path.abspath(os.path.normpath(row["cwd"])) == str(root)
                    or _belongs(row["cwd"], registered_roots))]
    # Read only parent IDs for already-scoped threads to verify which selected
    # thread really is the native root. No parent thread content is accessed.
    scoped_ids = {t["id"] for t in threads}
    parents: dict[str, str] = {}
    ids = list(scoped_ids)
    if not ids:
        return threads, parents
    placeholders = ",".join("?" for _ in ids)
    edge_sql = ("SELECT parent_thread_id,child_thread_id FROM thread_spawn_edges "
                f"WHERE child_thread_id IN ({placeholders})")
    for edge in _ro_rows(db, edge_sql, tuple(ids)):
        if edge["child_thread_id"] in scoped_ids:
            parents[edge["child_thread_id"]] = edge["parent_thread_id"]
    return threads, parents


def _session_start(root: Path, threads, parents, proc=Path("/proc"), current_thread_id: str = "",
                   project_paths: list[Path] | None = None) -> float:
    """Only a Codex holding this tree's root rollout can vouch for its turns."""
    paths = {t["rollout_path"]:t for t in threads if t.get("rollout_path") and
             Path(t["rollout_path"]).is_relative_to(CODEX_DIR / "sessions")}
    root_candidates = {key for key,t in paths.items() if t["id"] not in parents and
                       (t["cwd"] == str(root) or (t["id"] == current_thread_id and _belongs(t["cwd"], project_paths or []))) and
                       t.get("agent_path") in (None, "", "/root")}
    current_roots = {key for key in root_candidates if paths[key]["id"] == current_thread_id}
    roots = current_roots or root_candidates
    if len(roots) != 1:
        return float("inf")
    starts = []
    try:
        boot = time.time() - float((proc / "uptime").read_text().split()[0])
        ticks = os.sysconf("SC_CLK_TCK")
        for path in proc.glob("[0-9]*"):
            try:
                if path.stat().st_uid != os.getuid() or (path / "comm").read_text().strip() != "codex":
                    continue
                if Path(os.readlink(path / "exe")).name != "codex":
                    continue
                start = boot + int((path / "stat").read_text().rsplit(")", 1)[1].split()[19]) / ticks - 2
                held = set()
                for fd in (path / "fd").iterdir():
                    try:
                        key = os.readlink(fd)
                    except OSError:
                        continue
                    if key in paths:
                        held.add(key)
                if not roots.intersection(held):
                    continue
                starts.append(start)
                for key in held:
                    paths[key].setdefault("_holders", {})[int(path.name)] = start
            except (OSError, ValueError, IndexError):
                continue
    except (OSError, ValueError):
        pass
    return min(starts, default=float("inf"))


def _daemon_holders(threads):
    """Only the validated local control socket owner can accept live steering."""
    endpoint = CODEX_DIR / "app-server-control" / "app-server-control.sock"
    try:
        path = endpoint.resolve(strict=True)
        if path.parent != Path(f"/tmp/codex-daemon-{os.getuid()}") or path.stat().st_uid != os.getuid():
            return set()
        if not any(t.get("_holders") for t in threads):
            return set()
        # Match the listening Unix socket without opening a connection.
        with open("/proc/net/unix") as table:
            sockets = {"socket:[" + f[6] + "]" for line in table if
                       len(f := line.split()) == 8 and f[7] == str(path) and f[3] == "00010000"}
        holders = set()
        for pid in {pid for t in threads for pid in t.get("_holders", {})}:
            for fd in Path(f"/proc/{pid}/fd").iterdir():
                try:
                    if os.readlink(fd) in sockets:
                        holders.add(pid)
                        break
                except OSError:
                    continue
        return holders
    except OSError:
        return set()


def _iso_time(value: Any) -> str:
    if not isinstance(value, (int, float)) or value <= 0:
        return ""
    seconds = value / 1000 if value > 100_000_000_000 else value
    try:
        return datetime.fromtimestamp(seconds, timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")
    except (OverflowError, OSError, ValueError):
        return ""


def _turn_states(threads: list[dict[str, Any]], since: float = 0,
                 round_sink: dict[str, list[dict[str, str]]] | None = None) -> dict[str, str]:
    ids = [t["id"] for t in threads]
    limits = {t["id"]: min(t.get("_holders", {}).values(), default=float("inf")) if t.get("rollout_path") else since for t in threads}
    if not ids:
        return {}
    db = CODEX_DIR / "thread_history_1.sqlite"
    # Use bounded parameter batches; thread IDs are from the read-only thread index.
    out: dict[str, str] = {}
    for start in range(0, len(ids), 400):
        batch = ids[start:start + 400]
        placeholders = ",".join("?" for _ in batch)
        rows = _ro_rows(db, f"SELECT thread_id,turn_id,status,started_at,completed_at,rollout_ordinal FROM ("
                         f"SELECT thread_id,turn_id,status,started_at,completed_at,rollout_ordinal,"
                         f"ROW_NUMBER() OVER (PARTITION BY thread_id ORDER BY rollout_ordinal DESC) AS recent "
                         f"FROM thread_turns WHERE thread_id IN ({placeholders})) WHERE recent<=20 "
                         f"ORDER BY thread_id,rollout_ordinal", tuple(batch))
        for row in rows:
            status = str(row["status"]).casefold()
            aborted = status in {"aborted", "cancelled", "canceled"}
            if aborted:
                state = "aborted"
            elif row["completed_at"] is not None or status in {"completed", "complete", "success", "failed"}:
                state = "stopped"
            elif status in {"inprogress", "in_progress", "running", "started"}:
                state = "running" if (_timestamp(_iso_time(row["started_at"])) or 0) >= limits[row["thread_id"]] else "unknown"
            else:
                state = "unknown"
            if state == "stopped" or state == "aborted":
                out[row["thread_id"]] = "stopped"
            else:
                out[row["thread_id"]] = state
            if round_sink is not None:
                prior = round_sink.setdefault(row["thread_id"], [])
                if prior and prior[-1]["status"] == "running":
                    prior[-1]["status"] = "unknown"
                prior.append({
                    "_turn_id": row["turn_id"],
                    "status": state,
                    "started": _iso_time(row["started_at"]),
                    "ended": _iso_time(row["completed_at"]),
                })
    return out


SAFE_ACTIONS = {
    "commandexecution": "命令执行",
    "filechange": "文件变更",
    "subagentactivity": "协作调度",
    "collabagenttoolcall": "协作调度",
    "mcptoolcall": "工具调用",
    "websearch": "网页检索",
    "imageview": "图像查看",
}


def _round_action_summaries(rounds: list[dict[str, Any]]) -> dict[tuple[str, str], str]:
    """Aggregate safe item-type counts for already selected thread/turn pairs."""
    pairs = [(row["_thread_id"], row["_turn_id"]) for row in rounds if row.get("_turn_id")]
    if not pairs:
        return {}
    clauses = " OR ".join("(thread_id=? AND turn_id=?)" for _ in pairs)
    params = tuple(value for pair in pairs for value in pair)
    rows = _ro_rows(CODEX_DIR / "thread_history_1.sqlite",
                    "SELECT thread_id,turn_id,item_type,COUNT(*) AS action_count,MAX(created_at_ms) AS last_at "
                    f"FROM thread_items WHERE {clauses} GROUP BY thread_id,turn_id,item_type", params)
    grouped: dict[tuple[str, str], list[tuple[str, int, int]]] = {}
    for row in rows:
        try:
            item_type = row["item_type"]
        except (KeyError, IndexError):
            continue
        label = SAFE_ACTIONS.get(str(item_type).casefold())
        if label:
            grouped.setdefault((row["thread_id"], row["turn_id"]), []).append(
                (label, int(row["action_count"]), int(row["last_at"] or 0)))
    summaries: dict[tuple[str, str], str] = {}
    for key, actions in grouped.items():
        counts: dict[str, int] = {}
        for label, count, _ in actions:
            counts[label] = counts.get(label, 0) + count
        latest = max(actions, key=lambda action: action[2])[0]
        summary = "、".join(f"{label}{count}次" for label, count in sorted(counts.items()))
        summaries[key] = f"{summary}；最近{latest}"[:120]
    return summaries


def _report_round_summary(owner: str, started: str, ended: str, reports: list[dict[str, str]], now: float) -> str:
    start_at = _timestamp(started)
    end_at = _timestamp(ended) or now
    if start_at is None:
        return ""
    owner_key = _owner_key(owner)
    for report in reports:
        report_key = _owner_key(report.get("owner", ""))
        if not report_key or not (owner_key == report_key or owner_key.endswith("/" + report_key)):
            continue
        at = _timestamp(report.get("updated", ""))
        if at is None or not start_at <= at <= end_at:
            continue
        status = report.get("status", "").casefold()
        if any(word in status for word in ("aborted", "cancelled", "canceled", "中止")):
            return "负责人报告本轮已中止"
        if any(word in status for word in ("complete", "stopped", "已完成", "已结束")):
            return "负责人报告本轮已结束"
        if any(word in status for word in ("running", "in_progress", "start", "执行中")):
            return "负责人报告仍在推进"
        if any(word in status for word in ("waiting", "blocked", "paused", "等待")):
            return "负责人报告正在等待"
        return "负责人本轮有进展"
    return ""


def _reports(path: Path, now: float) -> dict[str, list[dict[str, str]]]:
    latest: dict[tuple[str, str], tuple[float, dict[str, str]]] = {}
    try:
        if path.parent.is_symlink() or path.is_symlink() or not path.is_file() or path.stat().st_size > MAX_REPORT_BYTES:
            return {}
        lines = path.read_text(encoding="utf-8").splitlines()
    except (OSError, UnicodeError):
        return {}
    for line in lines:
        try:
            item = json.loads(line)
        except json.JSONDecodeError:
            continue
        if not isinstance(item, dict):
            continue
        name, at = _clean(item.get("project"), 160), _timestamp(item.get("at"))
        if not name or at is None or not (0 < at < float("inf")) or now - at > REPORT_TTL_SECONDS or at > now + 300:
            continue
        row = {key: _clean(item.get(key)) for key in ("owner", "parent", "task", "status")}
        if any(word in row["status"].casefold() for word in ("waiting", "blocked", "paused", "等待")):
            row["status"] = ("waiting" if row["status"] == "waiting" and item.get("phase") == "gpu"
                             and gpu_evidence(item) else "stopped")
        row["updated"] = datetime.fromtimestamp(at, timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")
        key = (name.casefold(), _owner_key(row["owner"]))
        if key not in latest or at >= latest[key][0]:
            latest[key] = (at, row)
    result: dict[str, list[dict[str, str]]] = {}
    for (project, _), (_, item) in latest.items():
        result.setdefault(project, []).append(item)
    return result


def activity_revision(root: str | os.PathLike[str], projects: list[dict[str, Any]] | None = None) -> tuple[Any, ...]:
    """Scoped change token for registered Codex threads and local reports."""
    root = Path(root)
    current = os.environ.get("CODEX_THREAD_ID", "")
    registered = projects or []
    if not registered:
        map_file = root / "_local" / "map.json"
        try:
            if map_file.stat().st_size <= 8 * 1024 * 1024:
                index = json.loads(map_file.read_text(encoding="utf-8"))
                registered = [dict(name=name, path=item.get("path")) for name, item in index.items()
                              if isinstance(name, str) and isinstance(item, dict)]
        except (OSError, UnicodeError, json.JSONDecodeError):
            registered = []
    paths = list(dict.fromkeys(path for project in registered for path in _project_paths(root, project)))
    threads, _ = _codex_data(root, paths, current)
    ids = [thread["id"] for thread in threads]
    latest_turns: list[tuple[Any, ...]] = []
    history = CODEX_DIR / "thread_history_1.sqlite"
    for start in range(0, len(ids), 400):
        batch = ids[start:start + 400]
        marks = ",".join("?" for _ in batch)
        latest_turns.extend(tuple(row) for row in _ro_rows(
            history,
            "SELECT h.thread_id,h.turn_id,h.status,h.started_at,h.completed_at,h.rollout_ordinal "
            "FROM thread_turns h JOIN (SELECT thread_id,MAX(rollout_ordinal) AS latest "
            f"FROM thread_turns WHERE thread_id IN ({marks}) GROUP BY thread_id) x "
            "ON x.thread_id=h.thread_id AND x.latest=h.rollout_ordinal", tuple(batch)))
    digest = hashlib.sha256(repr(([(t.get("id"), t.get("cwd"), t.get("updated_at"), t.get("archived"),
                                   t.get("agent_path")) for t in threads], latest_turns)).encode()).hexdigest()
    result: list[Any] = [current, digest]
    candidates = [root / "_local" / "map.json", root / "_local" / "wave.json",
                  root / "_local" / "reports.jsonl"]
    for path in candidates:
        try:
            info = path.stat()
            result.append((str(path), info.st_mtime_ns, info.st_size, info.st_ino))
        except OSError:
            result.append((str(path), None))
    return tuple(result)


def enrich(root: str | os.PathLike[str], projects: list[dict[str, Any]], wave: dict[str, Any]) -> None:
    """Mutate project entries in place with best-effort local activity evidence."""
    base, now = Path(root).resolve(strict=False), time.time()
    live = _running_cwds()
    all_paths = list(dict.fromkeys(path for project in projects for path in _project_paths(base, project)))
    threads, parent_ids = _codex_data(base, all_paths, os.environ.get("CODEX_THREAD_ID", ""))
    since = _session_start(base, threads, parent_ids, current_thread_id=os.environ.get("CODEX_THREAD_ID", ""),
                           project_paths=all_paths)
    daemons = _daemon_holders(threads)
    round_rows: dict[str, list[dict[str, str]]] = {}
    turns = _turn_states(threads, since, round_rows)
    reports = _reports(base / "_local" / "reports.jsonl", now)
    by_id = {t["id"]: t for t in threads}
    project_keys: dict[str, int] = {}
    for candidate in projects:
        names = [_clean(candidate.get("name"), 160)]
        aliases = candidate.get("aliases", [])
        if isinstance(aliases, list):
            names.extend(_clean(alias, 160) for alias in aliases)
        for key in {_name_key(value) for value in names if value}:
            project_keys[key] = project_keys.get(key, 0) + 1
    for project in projects:
        name = _clean(project.get("name"), 160)
        wave_projects = wave.get("projects", {}) if isinstance(wave, dict) else {}
        wave_item = next((v for k, v in wave_projects.items() if isinstance(k, str) and k.casefold() == name.casefold() and isinstance(v, dict)), {}) if isinstance(wave_projects, dict) else {}
        wave_owner = _clean(wave_item.get("owner"))
        raw_owners = wave_item.get("owners", [])
        wave_owners = [wave_owner] if wave_owner else []
        if isinstance(raw_owners, list):
            wave_owners.extend(_clean(owner, 300) for owner in raw_owners if _clean(owner, 300))
        wave_owners = list(dict.fromkeys(wave_owners))
        wave_task = _clean(wave_item.get("task"))
        is_dashboard = _name_key(name) == "dashboard"
        paths = _project_paths(base, project)
        path_set = {str(path) for path in paths}
        tree: list[dict[str, str]] = []
        states: list[str] = []
        direct_threads: list[dict[str, Any]] = []
        if paths or wave_owners or reports.get(name.casefold()):
            for source, cwd in live:
                if _belongs(cwd, path_set):
                    tree.append({"owner": source, "parent": "", "task": "", "status": "running", "updated": ""})
                    states.append("running")
            for thread in threads:
                agent_path = _clean(thread.get("agent_path"), 300)
                path_match = _belongs(thread.get("cwd", ""), path_set)
                owner_match = any(_owner_matches(agent_path, owner) for owner in wave_owners)
                project_key = _name_key(name)
                normalized_agent = _owner_key(agent_path)
                natural_match = bool(not wave_owners and project_key and project_keys.get(project_key) == 1 and
                                     (normalized_agent == project_key or normalized_agent.startswith(project_key + "/")))
                if path_match or owner_match or natural_match:
                    direct_threads.append(thread)
            selected_ids = {thread["id"] for thread in direct_threads}
            for child_id in list(selected_ids):
                parent_id = parent_ids.get(child_id)
                while parent_id and parent_id not in selected_ids:
                    parent_thread = by_id.get(parent_id)
                    if parent_thread and parent_thread.get("agent_path") == "/root/studio_relay":
                        break
                    if (parent_thread and not _clean(parent_thread.get("agent_path"))
                            and parent_id not in parent_ids and not is_dashboard):
                        break
                    selected_ids.add(parent_id)
                    parent_id = parent_ids.get(parent_id)
            seen = set()
            rendered_thread_ids = set()
            for thread in threads:
                if thread["id"] not in selected_ids:
                    continue
                if (not is_dashboard and not _clean(thread.get("agent_path"))
                        and thread["id"] not in parent_ids
                        and thread["id"] not in {candidate["id"] for candidate in direct_threads}):
                    continue
                agent_path = _clean(thread.get("agent_path"), 300)
                owner = agent_path or ("/root" if thread["id"] not in parent_ids else "") or _clean(thread.get("agent_nickname")) or _clean(thread.get("agent_role")) or "codex"
                owner_key = _owner_key(owner)
                if owner_key in seen:
                    continue
                seen.add(owner_key)
                rendered_thread_ids.add(thread["id"])
                updated = thread.get("updated_at")
                updated_iso = datetime.fromtimestamp(updated, timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z") if isinstance(updated, (int, float)) and updated > 0 else ""
                parent = by_id.get(parent_ids.get(thread["id"], ""), {})
                parent_name = _clean(parent.get("agent_path")) or ("/root" if parent and parent["id"] not in parent_ids else "") or _clean(parent.get("agent_nickname")) or _clean(parent.get("agent_role")) or ("codex" if parent else "")
                if thread.get("archived"):
                    state = "stopped"
                else:
                    state = turns.get(thread["id"], "unknown")
                assigned = any(_owner_matches(agent_path, candidate) for candidate in wave_owners)
                tree.append({"owner": owner, "parent": parent_name, "task": wave_task if assigned else "", "status": state, "updated": updated_iso})
                if set(thread.get("_holders", {})) & daemons:
                    tree[-1]["_daemon"] = True
                states.append(state)
            for report in reports.get(name.casefold(), []):
                if not is_dashboard and _owner_key(report["owner"]) == "root":
                    continue
                text = report["status"].casefold()
                state = ("running" if any(word in text for word in ("running", "in_progress", "start", "执行中"))
                         else "stopped" if any(word in text for word in ("stopped", "complete", "aborted", "已完成", "已停止"))
                         else "waiting" if any(word in text for word in ("等待", "waiting", "blocked", "paused"))
                         else "unknown")
                if state == "running" and (_timestamp(report["updated"]) or 0) < since:
                    continue
                match = next((r for r in tree if _owner_key(r["owner"]) == _owner_key(report["owner"])), None)
                if match:
                    match["task"] = report["task"]
                    if match["status"] == "unknown" and state != "running":
                        match["status"] = state
                    continue
                # A declaration alone cannot establish that an agent is still running.
                tree.append({**report, "status": "unknown" if state == "running" else state})
        states = [n["status"] for n in tree]
        tree.sort(key=lambda n: (n["owner"].count("/"), n["status"] == "stopped", n["owner"]))
        round_threads = {thread["id"]: thread for thread in threads if thread["id"] in rendered_thread_ids} if paths or wave_owners or reports.get(name.casefold()) else {}
        round_candidates = []
        for thread_id, thread in round_threads.items():
            agent_path = _clean(thread.get("agent_path"), 300)
            owner = agent_path or ("/root" if thread_id not in parent_ids else "") or _clean(thread.get("agent_nickname")) or _clean(thread.get("agent_role")) or "codex"
            for round_row in round_rows.get(thread_id, []):
                round_candidates.append({"_thread_id": thread_id, "owner": owner, **round_row})
        # Active parent turns come before child/history turns, so a busy child
        # cannot push its running parent out of the 20-row window.
        round_candidates.sort(key=lambda row: (row["started"], row["ended"]), reverse=True)
        round_candidates.sort(key=lambda row: (row["status"] != "running", row["owner"].count("/") if row["status"] == "running" else 0))
        round_candidates = round_candidates[:20]
        action_summaries = _round_action_summaries(round_candidates)
        project_reports = reports.get(name.casefold(), [])
        rounds = []
        for candidate in round_candidates:
            key = (candidate["_thread_id"], candidate.get("_turn_id", ""))
            summary = action_summaries.get(key, "")
            if not summary:
                summary = _report_round_summary(candidate["owner"], candidate["started"], candidate["ended"], project_reports, now)
            if not summary:
                summary = "暂无安全动作记录"
            rounds.append({
                "owner": candidate["owner"], "status": candidate["status"],
                "started": candidate["started"], "ended": candidate["ended"],
                "summary": summary,
            })
        status = "running" if "running" in states else "waiting" if "waiting" in states else "stopped" if "stopped" in states else "unknown"
        project["activity"] = {
            "status": status,
            "source": "本机进程、当前会话或负责人近 30 分钟的上报" if tree else "尚无匹配的本机信号",
            "tree": tree,
            "rounds": rounds,
        }
