"""Read local transfer receipts by exact identity. Never run or clone a project."""
import json
import re
from pathlib import Path

TRANSFER = Path.home() / ".local/state/vibe/transfer"


def read(path):
    try:
        if path.is_symlink() or not path.is_file() or path.resolve(strict=True) != path.absolute():
            return {}
        data = json.loads(path.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError, RuntimeError):
        return {}


def safe_name(value):
    return (isinstance(value, str) and not value.lower().startswith("comp")
            and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,159}", value))


def receipt(name):
    if not safe_name(name):
        return {}
    data = read(TRANSFER / (name + ".json"))
    repo = data.get("repo")
    if data.get("name") != name or not safe_name(repo):
        return {}
    # Old source paths, free text and private URLs never become navigation targets.
    info = {"repo": repo}
    commit = data.get("commit")
    if isinstance(commit, str) and re.fullmatch("[a-fA-F0-9]{40,64}", commit):
        info["commit"] = commit
    url = data.get("url")
    if (str(data.get("visibility")).lower() == "public" and isinstance(url, str)
            and re.fullmatch(r"https://github\.com/[\w.-]+/" + re.escape(repo) + r"(?:\.git)?/?", url, re.I)):
        info["url"] = url
    return info


def workspace(root, name, record):
    if name == "Dashboard":
        return root / "_dashboard"
    if not record:
        return None
    candidate = root.parent / record["repo"]
    try:
        if candidate != root and candidate.resolve(strict=True) == candidate and candidate.is_dir():
            return candidate
    except (RuntimeError, OSError):
        pass
    return None


def prepare(root, projects):
    archive = read(root / "_local/studio-archive.json")
    for p in projects:
        name = p["name"]
        record = receipt(name)
        folder = workspace(root, name, record)
        if folder:
            record["available"] = True
            for doc in ("HANDOFF.md", "AGENTS.md"):
                try:
                    target = (folder / doc).resolve(strict=True)
                except (OSError, RuntimeError):
                    continue
                if target.is_relative_to(folder) and target.is_file():
                    record["document"] = doc
                    break
        p["handoff"] = record
        saved = archive.get(name)
        if isinstance(saved, dict):
            for k in ("goal", "comparison", "criteria", "artifact", "assessment", "links", "url", "result"):
                if saved.get(k) and (not p.get(k) or k == "goal"):
                    p[k] = saved[k]
        if record.get("url"):
            p["url"] = record["url"]
        for obj in (p, p.get("overlay", {})):
            obj.pop("path", None)
        p["activity"] = {"status": "unknown", "tree": [], "rounds": []}


def finish(p):
    for key in ("gpuWait", "feedbackVersion", "owner", "phase", "state"):
        p.pop(key, None)
    p["schedulingIssue"] = False
    if p["stageLabel"] in {"待调查", "待执行", "执行中", "等待 GPU"}:
        p.update(stageLabel="未完成", lifecycle="unfinished")
        p["phaseReason"] = "保留上次进展，后续由你在独立项目中接手。"
