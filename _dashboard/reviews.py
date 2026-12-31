"""Versioned, explicit project review decisions."""

from __future__ import annotations

import hashlib
import json
import os
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

if __package__:
    from . import server
    from .comments import SECRET_RE, _read_jsonl
else:
    import server
    from comments import SECRET_RE, _read_jsonl


DECISIONS = {"accept", "revise", "later", "withdraw"}
FIELDS = {"version", "scope", "steps", "question", "url", "label"}
UUID_RE = re.compile(r"^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$")


def _safe_text(value: Any, limit: int = 2000) -> str:
    if not isinstance(value, str) or not value.strip() or len(value) > limit:
        return ""
    value = value.strip()
    if any(ord(ch) < 32 and ch not in "\r\n\t" for ch in value) or SECRET_RE.search(value):
        return ""
    return value


def _url_allowed(value: str) -> bool:
    if value in server.TRIAL_FILES or value == "/downloads/arcade.zip" or value in server.MEDIA_FILES:
        return True
    try:
        parsed = urlsplit(value)
        return parsed.scheme == "https" and bool(parsed.hostname) and parsed.username is None and parsed.password is None and len(value) <= 2000
    except (ValueError, UnicodeError):
        return False


def _load_reviews(root: Path) -> dict[str, dict[str, Any]]:
    path = root / "_local" / "reviews.json"
    if path.is_symlink():
        return {}
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError):
        return {}
    if not isinstance(raw, dict):
        return {}
    valid: dict[str, dict[str, Any]] = {}
    for project, item in raw.items():
        if not isinstance(project, str) or not isinstance(item, dict) or set(item) - FIELDS:
            continue
        version = _safe_text(item.get("version"), 120)
        scope, question = _safe_text(item.get("scope")), _safe_text(item.get("question"))
        steps = item.get("steps")
        if not version or not scope or not question or not isinstance(steps, list) or not steps or len(steps) > 30:
            continue
        clean_steps = [_safe_text(step, 500) for step in steps]
        if any(not step for step in clean_steps):
            continue
        url = item.get("url", "")
        label = item.get("label", "")
        if url and (not isinstance(url, str) or not _url_allowed(url)):
            continue
        if label and not _safe_text(label, 160):
            continue
        clean = {"version": version, "scope": scope, "steps": clean_steps, "question": question}
        if url:
            clean["url"] = url
        if label:
            clean["label"] = label
        valid[project] = clean
    return valid


def _key(item: dict[str, Any]) -> str:
    pinned = server.TRIAL_FILES.get(item.get("url"))
    material = {**item, "pinnedDigest": pinned[1] if pinned else ""}
    serialized = json.dumps(material, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(serialized.encode("utf-8")).hexdigest()


def _decisions(root: Path) -> dict[tuple[str, str], dict[str, str]]:
    result: dict[tuple[str, str], dict[str, str]] = {}
    path = root / "_local" / "inbox.jsonl"
    if path.is_symlink():
        return result
    for row in _read_jsonl(path):
        if row.get("kind") != "review-decision":
            continue
        project, key, decision, at = row.get("project"), row.get("key"), row.get("decision"), row.get("received")
        if all(isinstance(v, str) for v in (project, key, decision, at)) and decision in DECISIONS:
            result[(project, key)] = {"decision": decision, "at": at, "message": row.get("comment", ""),
                                       "version": _safe_text(row.get("version"), 120), "scope": _safe_text(row.get("scope"))}
    return result


def enrich(root: Path, projects: list[dict[str, Any]]) -> list[dict[str, Any]]:
    root = Path(root)
    local = root / "_local"
    if local.is_symlink() or not local.is_dir():
        return projects
    reviews = _load_reviews(root)
    decisions = _decisions(root)
    for project in projects:
        if not isinstance(project, dict):
            continue
        name = project.get("name")
        item = reviews.get(name) if isinstance(name, str) else None
        project.pop("review", None)
        key = _key(item) if item else None
        project["reviewHistory"] = [
            {k: row[k] for k in ("version", "scope", "decision", "at")}
            for (owner, old_key), row in decisions.items() if owner == name and key != old_key
        ]
        if item:
            current = decisions.get((name, key), {})
            ready = not project.get("leisure") and project.get("lifecycle") == "done" and project.get("stageLabel") == "已完成"
            ready = ready and current.get("decision") not in {"accept", "revise"}
            if not ready and not current:
                continue
            project["review"] = {**item, "ready": ready, "key": key, "decision": current.get("decision", ""), "at": current.get("at", "")}
    return projects


def decide(root: Path, body: bytes) -> tuple[int, dict[str, Any]]:
    root = Path(root)
    try:
        if len(body) > 8192:
            raise ValueError("body too large")
        data = json.loads(body.decode("utf-8"))
        if not isinstance(data, dict) or set(data) != {"project", "key", "decision", "message", "requestId"}:
            raise ValueError("invalid review decision")
        project = _safe_text(data["project"], 160)
        key = data["key"]
        decision = data["decision"]
        comment = data["message"]
        request_id = data["requestId"]
        if not project or not isinstance(key, str) or not re.fullmatch(r"[0-9a-f]{64}", key):
            raise ValueError("invalid project or key")
        if not isinstance(decision, str) or decision not in DECISIONS:
            raise ValueError("invalid decision")
        if not isinstance(comment, str) or len(comment) > 2000 or SECRET_RE.search(comment):
            raise ValueError("invalid message")
        comment = comment.strip()
        if not isinstance(request_id, str) or not UUID_RE.fullmatch(request_id):
            raise ValueError("invalid decision, message, or requestId")
        local = root / "_local"
        if local.is_symlink() or not local.is_dir():
            raise ValueError("review storage unavailable")
        item = _load_reviews(root).get(project)
        if item is None or _key(item) != key:
            return 409, {"error": "review version is stale"}
        inbox = local / "inbox.jsonl"
        if inbox.is_symlink() or (inbox.exists() and not inbox.is_file()):
            raise ValueError("unsafe review storage")
        if inbox.exists():
            for row in _read_jsonl(inbox):
                if row.get("kind") == "review-decision" and row.get("requestId") == request_id:
                    return 409, {"error": "request already recorded"}
        now = datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")
        previous = _decisions(root).get((project, key), {})
        if previous.get("decision") == decision and previous.get("message") == comment:
            return 200, {"ok": True, "decision": decision, "at": previous["at"], "idempotent": True,
                         "review": {**item, "key": key, "decision": decision, "at": previous["at"]}}
        projects = server.build_payload(root)["projects"]
        if not any(p["name"] == project and p.get("review", {}).get("ready")
                   and p["review"]["key"] == key for p in projects):
            return 409, {"error": "project is not ready for review"}
        action_zh = {"accept": "接受", "revise": "要求修改", "later": "稍后再看", "withdraw": "撤回"}[decision]
        message = f"用户{action_zh}评审版本 {item['version']}，范围：{item['scope']}"
        if comment:
            message += f"。备注：{comment}"
        row = {"kind": "review-decision", "id": request_id, "project": project, "key": key,
               "version": item["version"], "scope": item["scope"],
               "decision": decision, "message": message, "comment": comment,
               "target": "", "round": "", "status": "local",
               "received": now, "requestId": request_id}
        fd = os.open(inbox, os.O_APPEND | os.O_CREAT | os.O_WRONLY | os.O_NOFOLLOW, 0o600)
        with os.fdopen(fd, "a", encoding="utf-8") as handle:
            handle.write(json.dumps(row, ensure_ascii=False, separators=(",", ":")) + "\n")
            handle.flush()
            __import__("os").fsync(handle.fileno())
        return 200, {"ok": True, "decision": decision, "at": now,
                     "review": {**item, "key": key, "decision": decision, "at": now}}
    except (ValueError, UnicodeError, json.JSONDecodeError, OSError) as exc:
        return 400, {"error": str(exc)}
