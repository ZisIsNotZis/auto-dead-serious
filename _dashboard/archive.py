"""Restore a small set of project facts from private portfolio snapshots.

Snapshots are a recovery source for a project whose original worktree has
gone away. They never replace populated Studio fields.
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

try:
    from . import server, studio_data
except ImportError:  # direct script imports
    import server
    import studio_data


_MAX_FILE = 64_000
_GOAL_PLACEHOLDERS = re.compile(r"^(?:目标待补充|目标缺失|暂无目标|未记录目标|待补充|未填写|unknown|n/?a|—|-)$", re.I)


def _read_entry(root: Path, name: str) -> dict[str, Any]:
    """Read only the direct, non-link entry for this exact registered name."""
    if Path(name).name != name or "/" in name or "\\" in name or name in {".", ".."}:
        return {}
    local = root / "_local"
    portfolio = local / "portfolio"
    entries = portfolio / "entries"
    if any(p.is_symlink() for p in (local, portfolio, entries)) or not entries.is_dir():
        return {}
    path = entries / (name + ".md")
    if path.is_symlink() or not path.is_file():
        return {}
    try:
        if path.stat().st_size > _MAX_FILE:
            return {}
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeError):
        return {}

    # Snapshots have stable, generated headings. Extract only the small fields
    # needed for recovery, leaving owner notes, commands, and arbitrary prose out.
    sections: dict[str, list[str]] = {}
    current = ""
    for line in text.splitlines():
        heading = re.match(r"^##\s+(.+?)\s*$", line)
        if heading:
            current = heading.group(1).strip()
            sections.setdefault(current, [])
            continue
        if current and line.strip() and len(sections[current]) < 16:
            sections[current].append(line.strip())

    goal = ""
    for line in text.splitlines()[:30]:
        m = re.match(r"^\*\*中文目标\*\*\s+(.+?)\s*$", line)
        if m:
            goal = studio_data._safe_doc_text(m.group(1), studio_data.MAX_TEXT)
            break
    if _GOAL_PLACEHOLDERS.fullmatch(goal):
        goal = ""

    artifact: dict[str, str] = {}
    for line in sections.get("代表成果", []):
        m = re.match(r"^-\s*入口：\s*(\S+)\s*$", line)
        if m:
            url = studio_data._url(m.group(1))
            if url.startswith("https://"):
                artifact = {"title": "", "type": "project", "url": url, "preview": "", "caption": "归档的代表成果入口"}
                break
    if not artifact:
        for line in sections.get("版本与成果入口", []):
            m = re.match(r"^-\s*\[([^\]]{1,160})\]\(([^)\s]+)\)", line)
            if m:
                url = studio_data._url(m.group(2))
                title = studio_data._text(m.group(1), 160)
                if url.startswith("https://"):
                    artifact = {"title": title, "type": "project", "url": url, "preview": "", "caption": "归档的成果入口"}
                    break
    evidence = ""
    for line in sections.get("验收与证据", []):
        m = re.match(r"^-\s*(?:核心结果|证据入口|证据边界)：\s*(.+)$", line)
        if m:
            value = studio_data._safe_doc_text(m.group(1), 500)
            if value:
                evidence = (evidence + " " + value).strip()
                if len(evidence) >= 900:
                    break
    return {"goal": goal, "artifact": artifact, "evidence": evidence[:900]}


def enrich(root: Path, projects: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Fill missing project goals, artifact links, and evidence from snapshots."""
    root = Path(root)
    try:
        root = root.resolve(strict=True)
    except OSError:
        return projects
    local = root / "_local"
    map_path = local / "map.json"
    registered: set[str] = set()
    if not local.is_symlink() and not map_path.is_symlink() and map_path.is_file():
        try:
            data = json.loads(map_path.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                registered = {name for name in data if isinstance(name, str) and name and not server._is_comp_name(name)}
        except (OSError, UnicodeError, json.JSONDecodeError):
            pass
    for item in projects:
        if not isinstance(item, dict):
            continue
        name = item.get("name")
        if not isinstance(name, str) or not name or server._is_comp_name(name) or name not in registered:
            continue
        row = _read_entry(root, name)
        goal = row.get("goal", "")
        existing_goal = studio_data._text(item.get("goal"))
        if goal and (not existing_goal or _GOAL_PLACEHOLDERS.fullmatch(existing_goal)):
            item["goal"] = goal
        saved_artifact = row.get("artifact")
        existing_artifact = item.get("artifact") if isinstance(item.get("artifact"), dict) else {}
        if saved_artifact and not studio_data._url(existing_artifact.get("url")):
            item["artifact"] = {**saved_artifact, **existing_artifact, "url": saved_artifact["url"],
                                "title": studio_data._text(existing_artifact.get("title"), 160) or saved_artifact.get("title") or name}
        evidence = row.get("evidence", "")
        assessment = item.get("assessment") if isinstance(item.get("assessment"), dict) else {}
        if evidence and not studio_data._text(assessment.get("evidence")):
            item["assessment"] = {**assessment, "evidence": evidence}
    return projects
