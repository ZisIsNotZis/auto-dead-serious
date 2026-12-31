#!/usr/bin/env python3
"""Read local project feedback and owner reports for dashboard display."""

from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime
from pathlib import Path
from typing import Any


SECRET_RE = re.compile(
    r"(?i)(?:\b(?:api[_-]?key|access[_-]?token|secret|password|passwd|authorization)\b\s*[:=]|"
    r"\bbearer\s+[a-z0-9._~+/=-]{6,}|-----BEGIN [A-Z ]*PRIVATE KEY-----)"
)
ROUND_RE = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d{1,6})?(?:Z|[+-]\d{2}:\d{2})$")
DELIVERY_STATUSES = {"accepted", "rejected", "unknown", "relayed", "conflict", "unavailable", "uncertain"}


def _read_jsonl(path: Path) -> list[dict[str, Any]]:
    try:
        if not path.is_file() or path.is_symlink():
            return []
        lines = path.read_text(encoding="utf-8").splitlines()
    except (OSError, UnicodeError):
        return []
    records = []
    for line in lines:
        if len(line) > 32768:
            continue
        try:
            item = json.loads(line)
        except (ValueError, TypeError):
            continue
        if isinstance(item, dict):
            records.append(item)
    return records


def _text(value: Any, limit: int = 4000) -> str:
    if not isinstance(value, str):
        return ""
    value = value.strip()
    if not value or len(value) > limit or any(ord(ch) < 32 and ch not in "\r\n\t" for ch in value):
        return ""
    return "［敏感内容已隐藏］" if SECRET_RE.search(value) else value


def _stable_id(record: dict[str, Any]) -> str:
    raw = json.dumps(record, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return "legacy-" + hashlib.sha256(raw.encode("utf-8")).hexdigest()[:20]


def _safe_round(value: Any) -> str:
    if not isinstance(value, str) or not value or len(value) > 40 or not ROUND_RE.fullmatch(value):
        return ""
    try:
        datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return ""
    return value


def _delivery_statuses(local: Path) -> dict[tuple[str, str], str]:
    path = local / "delivery.jsonl"
    rows = [] if path.is_symlink() else _read_jsonl(path)
    statuses: dict[tuple[str, str], str] = {}
    for record in rows:
        project = _text(record.get("project"), 160)
        ident = _text(record.get("id"), 120)
        status = record.get("status")
        if project and ident and status in DELIVERY_STATUSES:
            statuses[(project, ident)] = status
    return statuses


def enrich(root: Path, projects: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Add per-project comments in place and return the same project list."""
    root = Path(root)
    local = root / "_local"
    if local.is_symlink() or (local.exists() and not local.is_dir()):
        return projects
    names = {p.get("name") for p in projects if isinstance(p.get("name"), str)}
    comments: dict[str, list[dict[str, Any]]] = {name: [] for name in names}
    deliveries = _delivery_statuses(local)
    inbox_path = local / "inbox.jsonl"
    received = [] if inbox_path.is_symlink() else _read_jsonl(inbox_path)
    for record in received:
        project = _text(record.get("project"), 160)
        message = _text(record.get("message"))
        at = _text(record.get("at") or record.get("received"), 64)
        if project not in comments or not message:
            continue
        ident = _text(record.get("id"), 120) or _stable_id(record)
        target = _text(record.get("target"), 160)
        base_status = record.get("status") if record.get("status") in {"local", "unknown"} else "local"
        context = _text(record.get("context"), 500)
        entry = {"id": ident, "message": message, "at": at, "target": target,
                 "round": _safe_round(record.get("round")),
                 "status": deliveries.get((project, ident), base_status), "replies": []}
        if context:
            entry["context"] = context
        comments[project].append(entry)

    by_id = {(project, entry["id"]): entry
             for project, group in comments.items() for entry in group}
    replies_path = local / "replies.jsonl"
    for record in ([] if replies_path.is_symlink() else _read_jsonl(replies_path)):
        project = _text(record.get("project"), 160)
        parent = by_id.get((project, _text(record.get("reply_to"), 120)))
        owner, message = _text(record.get("owner"), 160), _text(record.get("message"))
        if parent is not None and owner and message:
            parent["replies"].append({"owner": owner, "message": message,
                                      "at": _text(record.get("at"), 64)})
    for project in projects:
        if isinstance(project, dict):
            name = project.get("name")
            project["comments"] = comments.get(name, [])
    return projects
