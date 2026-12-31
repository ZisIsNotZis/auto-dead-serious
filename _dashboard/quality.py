"""Merge private quality notes into dashboard project records."""

from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

try:  # Support both package imports and direct dashboard scripts.
    from . import server
    from .comments import SECRET_RE, _read_jsonl
except ImportError:  # pragma: no cover - exercised by direct script consumers
    import server
    from comments import SECRET_RE, _read_jsonl


FIELDS = ("core", "quality", "delivery", "evidence", "gap")
MAX_TEXT = 240


def _text(value: Any) -> str | None:
    if not isinstance(value, str):
        return None
    value = value.strip()
    if not value or len(value) > MAX_TEXT or any(ord(ch) < 32 for ch in value) or SECRET_RE.search(value):
        return None
    # Keep values as concise plain text. Markdown/link-like payloads are not useful here.
    if re.search(r"(?:https?://|www\.|\[[^\]]+\]\(|<[^>]+>)", value, re.I):
        return None
    return value


def _local_dir(root: Path) -> Path | None:
    local = root / "_local"
    if local.is_symlink() or (local.exists() and not local.is_dir()):
        return None
    return local


def enrich(root: Path, projects: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Add validated dimension text and provenance to each project in place."""
    local = _local_dir(root)
    if local is None:
        return projects
    valid_names = {
        item.get("name") for item in projects
        if isinstance(item, dict) and isinstance(item.get("name"), str)
        and not server._is_comp_name(item["name"])
    }
    values: dict[str, dict[str, tuple[str, dict[str, str]]]] = {name: {} for name in valid_names}

    baseline = local / "quality.json"
    if not baseline.is_symlink() and baseline.is_file():
        try:
            data = json.loads(baseline.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                stamp = datetime.fromtimestamp(baseline.stat().st_mtime, timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")
                for name, dims in data.items():
                    if not isinstance(name, str) or name not in valid_names or server._is_comp_name(name) or not isinstance(dims, dict):
                        continue
                    for field in FIELDS:
                        text = _text(dims.get(field))
                        if text is not None:
                            values[name][field] = (text, {"owner": "baseline", "at": stamp})
        except (OSError, UnicodeError, json.JSONDecodeError):
            pass

    updates = local / "quality.jsonl"
    if not updates.is_symlink() and (not updates.exists() or updates.is_file()):
        for row in _read_jsonl(updates):
            name, field = row.get("project"), row.get("dimension")
            text = _text(row.get("text"))
            owner, at = row.get("owner"), row.get("at")
            if not isinstance(name, str) or name not in valid_names or server._is_comp_name(name) or field not in FIELDS or text is None:
                continue
            if not isinstance(owner, str) or not owner.strip() or len(owner) > 160 or SECRET_RE.search(owner):
                continue
            if not isinstance(at, str) or len(at) > 64:
                continue
            values[name][field] = (text, {"owner": owner, "at": at})

    for item in projects:
        if not isinstance(item, dict) or not isinstance(item.get("name"), str):
            continue
        dims = values.get(item["name"], {})
        item["quality"] = {field: dims[field][0] for field in FIELDS if field in dims}
        item["qualitySources"] = {field: dims[field][1] for field in FIELDS if field in dims}
    return projects
