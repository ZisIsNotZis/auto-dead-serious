"""Build the dashboard studio fields from project payloads and local cards.

Owner cards live in ``_local/studio/<short-name>.json``. Keep one JSON object
per project with an exact ``name`` and any of category, lastActivity, artifact,
criteria, assessment, attention, or research. The dashboard validates and
filters values when loading. Unrecorded fields remain empty, never inferred.
"""
from __future__ import annotations

import json
import re
import subprocess
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

try:
    from . import server
    from .comments import SECRET_RE, _read_jsonl
except ImportError:  # direct script imports
    import server
    from comments import SECRET_RE, _read_jsonl

MAX_TEXT = 1200
NODE_TYPES = {"goal", "hypothesis", "experiment", "finding", "deadend", "artifact", "agent"}
_SOURCE_CACHE: dict[str, tuple[float, tuple[Any, ...], dict[str, Any]]] = {}
_SOURCE_CACHE_TTL = 30.0
_SOURCE_CACHE_MAX = 256


def _text(value: Any, limit: int = MAX_TEXT) -> str:
    if not isinstance(value, str):
        return ""
    value = value.strip()
    if not value or len(value) > limit or SECRET_RE.search(value):
        return ""
    if any(ord(c) < 32 and c not in "\r\n\t" for c in value):
        return ""
    return value


def _url(value: Any) -> str:
    value = _text(value, 2000)
    if not value:
        return ""
    if value.startswith("/"):
        p = urlsplit(value)
        if p.netloc or p.scheme or "\\" in value or any(x == ".." for x in p.path.split("/")):
            return ""
        return value
    try:
        p = urlsplit(value)
        if p.scheme == "https" and p.hostname and p.username is None and p.password is None:
            _ = p.port
            return value
    except (ValueError, UnicodeError):
        pass
    return ""


def _iso(value: Any) -> str:
    value = _text(value, 64)
    if not value:
        return ""
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return ""
    return value if parsed.tzinfo is not None else ""


def _local(root: Path) -> Path | None:
    p = root / "_local"
    if p.is_symlink() or (p.exists() and not p.is_dir()):
        return None
    return p


def _project_workspace(root: Path, item: dict[str, Any], trusted_home: dict[str, Path] | None = None) -> Path | None:
    """Return a trusted project directory without traversing links or company paths."""
    base = root if root.is_absolute() else root.resolve(strict=False)
    candidates: list[Path] = []
    name = item.get("name")
    if name == "Dashboard":
        candidates.append(base / "_dashboard")
    elif name == "tiny-llm-eval-factors":
        candidates.append(base / "local_lm_research")
    elif name == "flashdb":
        candidates.append(base / "_local" / "flashdb-layout")
    elif name == "vibeos":
        candidates.append(base / "_local" / "vibeos")
    elif isinstance(name, str) and name and Path(name).name == name:
        candidates.append(base / name)
        candidates.append(base / "_local" / "projects" / name)
    overlay = item.get("overlay") if isinstance(item.get("overlay"), dict) else {}
    explicit = item.get("path") or overlay.get("path")
    if isinstance(explicit, str):
        path = Path(explicit)
        if not path.is_absolute():
            path = base / path
        candidates.append(path)
    # These exact home workspaces are maintained in the private map and are
    # intentionally the only external homes admitted to Studio's source reader.
    mapped_home = trusted_home if trusted_home is not None else {}
    if isinstance(name, str) and name in mapped_home:
        candidates.append(mapped_home[name])
    if isinstance(explicit, str):
        path = Path(explicit)
        if path.is_absolute() and path.is_relative_to(Path.home()):
            candidates.append(path)
    for candidate in candidates:
        try:
            candidate = candidate.absolute()
            # External paths are allowed only through the exact mapping above.
            inside = candidate.is_relative_to(base)
            if not inside and candidate not in mapped_home.values():
                continue
            if not candidate.is_dir():
                continue
            check = candidate
            unsafe_link = False
            while check != base and check != check.parent:
                if check.is_symlink():
                    unsafe_link = True
                    break
                check = check.parent
            if unsafe_link:
                continue
            resolved = candidate.resolve(strict=True)
            if inside:
                relative = resolved.relative_to(base)
            else:
                relative = Path(name)
        except (OSError, ValueError):
            continue
        if (not relative.parts and name != "Dashboard") or server._is_comp_path(str(relative)):
            continue
        if any(part.casefold() in {"_local", ".git"} for part in relative.parts):
            continue
        return resolved
    return None


def _trusted_home_paths(root: Path) -> dict[str, Path]:
    """Exact home paths explicitly registered in the private map."""
    local = _local(root)
    path = local / "map.json" if local else None
    if path is None or path.is_symlink() or not path.is_file():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError):
        return {}
    if not isinstance(data, dict):
        return {}
    trusted: dict[str, Path] = {}
    for name, row in data.items():
        if not isinstance(name, str) or server._is_comp_name(name) or not isinstance(row, dict):
            continue
        raw = row.get("path")
        if not isinstance(raw, str):
            continue
        candidate = Path(raw)
        if candidate.is_absolute() and candidate.is_relative_to(Path.home()):
            trusted[name] = candidate
    return trusted


def _safe_doc_text(value: str, limit: int = 800) -> str:
    value = re.sub(r"https?://\S+|(?:[A-Za-z]:\\|/)(?:[^\s`]+/)*[^\s`]*", "[路径略]", value)
    value = re.sub(r"`[^`]*`", "", value)
    return _text(" ".join(value.split()), limit)


def _agents_notes(project_dir: Path, agents_path: Path | None = None, *, home_limited: bool = False) -> dict[str, Any]:
    """Read the project-owned AGENTS.md only, extracting labelled short sections."""
    path = agents_path or project_dir / "AGENTS.md"
    if path.is_symlink() or not path.is_file():
        return {}
    try:
        if home_limited:
            lines = []
            comparison_level = 0
            with path.open("r", encoding="utf-8") as stream:
                for line in stream:
                    heading = re.match(r"^\s*(#{1,6})\s+(.+?)\s*#*\s*$", line)
                    if heading:
                        level = len(heading.group(1))
                        heading_text = heading.group(2).strip()
                        if comparison_level and level <= comparison_level:
                            comparison_level = 0
                        if re.search(r"外部对照", heading_text, re.I):
                            comparison_level = level
                        if comparison_level:
                            lines.append(line)
                        continue
                    if re.match(r"^\s*(?:\*\*)?目标(?:\*\*)?\s*(?:[：:]\s*)?\S", line) or comparison_level:
                        lines.append(line)
                    if len(lines) > 128:
                        break
            raw = "".join(lines)
        else:
            raw = path.read_text(encoding="utf-8")[:40000]
    except (OSError, UnicodeError):
        return {}
    sections: dict[str, list[str]] = {"intro": []}
    exact_goal = ""
    comparison: list[str] = []
    comparison_size = 0
    comparison_level = 0
    current = "intro"
    for line in raw.splitlines():
        goal_match = re.match(r"^\s*(?:\*\*)?目标(?:\*\*)?\s*(?:[：:]\s*)?(.+?)\s*$", line)
        if goal_match and not exact_goal:
            exact_goal = _text(goal_match.group(1), MAX_TEXT)
        heading = re.match(r"^\s*(#{1,6})\s+(.+?)\s*#*\s*$", line)
        if heading:
            level = len(heading.group(1))
            heading_text = heading.group(2).strip()
            if comparison_level and level <= comparison_level:
                comparison_level = 0
            if re.search(r"外部对照", heading_text, re.I):
                comparison_level = level
            if comparison_level:
                clean = _text(line.strip(), MAX_TEXT)
                if clean and comparison_size + len(clean) + (1 if comparison else 0) <= MAX_TEXT:
                    comparison.append(clean)
                    comparison_size += len(clean) + (1 if len(comparison) > 1 else 0)
            current = "intro" if level == 1 else heading_text
            sections.setdefault(current, [])
            continue
        if current in sections and len(sections[current]) < 8:
            clean = _safe_doc_text(line)
            if clean:
                sections[current].append(clean)
        if comparison_level:
            clean = _text(line.strip(), MAX_TEXT)
            if clean and comparison_size + len(clean) + (1 if comparison else 0) <= MAX_TEXT:
                comparison.append(clean)
                comparison_size += len(clean) + (1 if len(comparison) > 1 else 0)
    def choose(pattern: str) -> str:
        for heading, lines in sections.items():
            if re.search(pattern, heading, re.I) and lines:
                return " ".join(lines[:4])[:MAX_TEXT]
        return ""
    goal = exact_goal or choose(r"目标|愿景|终点|动机|purpose|goal")
    if not goal:
        intro = sections.get("intro", [])
        if intro and not re.search(r"新会话|压缩|恢复|接手|重读", intro[0]):
            goal = intro[0]
    criteria_heading = next((lines for heading, lines in sections.items()
                             if re.search(r"完成标准|验收标准|成功标准|什么算完成|definition of done|acceptance", heading, re.I) and lines), [])
    criteria = " ".join(criteria_heading[:8])[:MAX_TEXT]
    self_assessment = choose(r"当前判断|自评|验收结论|当前状态|现状判断|现在|assessment")
    evidence = choose(r"证据|复现|验证依据|evidence")
    version = choose(r"当前版本|版本指针|版本信息|branch|version")
    nodes: list[dict[str, str]] = []
    for key, pattern, typ in (("hypothesis", r"假设|研究问题|待验证", "hypothesis"),
                              ("experiment", r"实验|验证|测试方案|experiment", "experiment"),
                              ("finding", r"结论|结果|发现|finding", "finding"),
                              ("deadend", r"反例|失败|已排除|dead.?end", "deadend")):
        detail = choose(pattern)
        if detail:
            nodes.append({"id": "agents-" + key, "type": typ, "title": key, "detail": detail,
                          "owner": "", "url": "", "at": ""})
    return {"goal": goal, "comparison": "\n".join(comparison), "criteria": criteria, "criteria_rows": criteria_heading,
            "assessment": self_assessment, "evidence": evidence, "version": version, "nodes": nodes}


def _git_latest(project_dir: Path, root: Path) -> dict[str, str]:
    gitdir = project_dir / ".git"
    if gitdir.is_symlink() or not gitdir.is_dir():
        return {}
    try:
        output = subprocess.run(["git", "-C", str(project_dir), "log", "-1", "--format=%H%x1f%cI"],
                                capture_output=True, text=True, timeout=1.5, check=True).stdout.strip()
    except (OSError, subprocess.SubprocessError, ValueError):
        return {}
    parts = output.split("\x1f", 1)
    if len(parts) != 2 or not re.fullmatch(r"[0-9a-fA-F]{40,64}", parts[0]) or not _iso(parts[1]):
        return {}
    return {"hash": parts[0], "at": _iso(parts[1])}



def _source_token(project_dir: Path) -> tuple[Any, ...]:
    """Cheap invalidation token from project AGENTS.md and direct Git ref metadata."""
    values: list[Any] = []
    agents = project_dir / "AGENTS.md"
    try:
        stat_result = agents.stat(follow_symlinks=False)
        values.extend((stat_result.st_mtime_ns, stat_result.st_size))
    except OSError:
        values.extend((0, 0))
    gitdir = project_dir / ".git"
    head = gitdir / "HEAD"
    try:
        if gitdir.is_symlink() or head.is_symlink() or not head.is_file():
            return tuple(values + ["no-git"])
        head_text = head.read_text(encoding="ascii", errors="ignore")[:256].strip()
        values.append(head_text)
        if head_text.startswith("ref: "):
            ref = head_text[5:]
            if ref.startswith("refs/") and ".." not in Path(ref).parts and re.fullmatch(r"[A-Za-z0-9._/-]+", ref):
                ref_file = gitdir / ref
                if not ref_file.is_symlink() and ref_file.is_file():
                    rs = ref_file.stat(follow_symlinks=False)
                    values.extend((rs.st_mtime_ns, rs.st_size, ref_file.read_text(encoding="ascii", errors="ignore")[:80]))
                else:
                    values.extend((0, 0, ""))
        packed = gitdir / "packed-refs"
        if not packed.is_symlink() and packed.is_file():
            ps = packed.stat(follow_symlinks=False)
            values.extend((ps.st_mtime_ns, ps.st_size))
        else:
            values.extend((0, 0))
    except OSError:
        values.append("git-metadata-unavailable")
    return tuple(values)


def _project_summary(project_dir: Path, root: Path, agents_path: Path | None = None, *, home_limited: bool = False) -> dict[str, Any]:
    key = str(project_dir) + "|" + str(agents_path or project_dir / "AGENTS.md")
    token = () if home_limited else _source_token(project_dir)
    if agents_path is not None:
        try:
            st = agents_path.stat(follow_symlinks=False)
            token += (st.st_mtime_ns, st.st_size)
        except OSError:
            token += (0, 0)
    now = time.monotonic()
    cached = _SOURCE_CACHE.get(key)
    if cached and cached[1] == token and now - cached[0] < _SOURCE_CACHE_TTL:
        return cached[2]
    summary = {"notes": _agents_notes(project_dir, agents_path, home_limited=home_limited),
               "git": {} if home_limited else _git_latest(project_dir, root)}
    if len(_SOURCE_CACHE) >= _SOURCE_CACHE_MAX:
        expired = [k for k, (stamp, _, _) in _SOURCE_CACHE.items() if now - stamp >= _SOURCE_CACHE_TTL]
        for old in expired:
            _SOURCE_CACHE.pop(old, None)
        while len(_SOURCE_CACHE) >= _SOURCE_CACHE_MAX:
            _SOURCE_CACHE.pop(next(iter(_SOURCE_CACHE)))
    _SOURCE_CACHE[key] = (now, token, summary)
    return summary


def _read_studio(root: Path, valid: set[str]) -> dict[str, dict[str, Any]]:
    local = _local(root)
    folder = local / "studio" if local else None
    out: dict[str, dict[str, Any]] = {}
    if folder is None or folder.is_symlink() or not folder.is_dir():
        return out
    # Only inspect direct JSON children. Symlinked files and comp* names are excluded.
    try:
        files = list(folder.glob("*.json"))
    except OSError:
        return out
    for path in files:
        if path.is_symlink() or server._is_comp_name(path.stem):
            continue
        try:
            if path.stat().st_size > 128 * 1024:
                continue
            with path.open("r", encoding="utf-8") as stream:
                data = json.load(stream)
        except (OSError, UnicodeError, json.JSONDecodeError):
            continue
        if not isinstance(data, dict) or data.get("name") not in valid:
            continue
        out[data["name"]] = data
    return out


def _local_preview(root: Path, value: Any) -> str:
    url = _url(value)
    if not url:
        return ""
    parsed = urlsplit(url)
    if parsed.scheme or parsed.netloc or not (parsed.path.startswith("/art/") or parsed.path.startswith("/studio-art/")):
        return ""
    filename = parsed.path.rsplit("/", 1)[-1]
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,119}\.(?:png|jpe?g|webp|gif)", filename, re.I):
        return ""
    base = root / "_local" / "studio" / "art"
    file = base / filename
    try:
        if any(path.is_symlink() for path in (root / "_local", root / "_local" / "studio", base, file)):
            return ""
        if not file.is_file() or file.resolve(strict=True) != base.resolve(strict=True) / filename or file.stat().st_size > 12 * 1024 * 1024:
            return ""
        with file.open("rb") as stream:
            header = stream.read(16)
        suffix = file.suffix.casefold()
        valid_image = ((suffix == ".png" and header.startswith(b"\x89PNG\r\n\x1a\n"))
                       or (suffix in {".jpg", ".jpeg"} and header.startswith(b"\xff\xd8\xff"))
                       or (suffix == ".webp" and len(header) >= 12 and header[:4] == b"RIFF" and header[8:12] == b"WEBP")
                       or (suffix == ".gif" and header.startswith((b"GIF87a", b"GIF89a"))))
        if not valid_image:
            return ""
    except OSError:
        return ""
    return url


def _artifact(root: Path, raw: Any, fallback: dict[str, Any]) -> dict[str, Any] | None:
    raw = raw if isinstance(raw, dict) else {}
    title = _text(raw.get("title"), 160) or _text(fallback.get("name"), 160)
    url = _url(raw.get("url")) or _url(fallback.get("entryUrl")) or _url(fallback.get("url"))
    if not url:
        links = fallback.get("links")
        if isinstance(links, list):
            for link in links:
                if isinstance(link, dict) and (url := _url(link.get("url"))):
                    title = _text(raw.get("title"), 160) or _text(link.get("title"), 160) or title
                    break
    preview = _local_preview(root, raw.get("preview"))
    if not (raw or url):
        return None
    gallery = []
    if isinstance(raw.get("gallery"), list):
        for candidate in raw["gallery"][:6]:
            if isinstance(candidate, dict) and (image := _local_preview(root, candidate.get("preview"))):
                gallery.append({"preview": image, "caption": _text(candidate.get("caption"), 200)})
    return {"title": title, "type": _text(raw.get("type"), 80) or "project", "url": url,
            **({"gallery": gallery} if gallery else {}),
            "preview": preview or (gallery[0]["preview"] if gallery else ""),
            "caption": _text(raw.get("caption"), 300)}


def _criteria(raw: Any) -> list[str]:
    if not isinstance(raw, list):
        return []
    return list(dict.fromkeys(x for item in raw if (x := _text(item, 500))))[:20]


def _research(raw: Any, item: dict[str, Any], artifact: Any) -> dict[str, list]:
    raw = raw if isinstance(raw, dict) else {}
    nodes: list[dict[str, str]] = []
    ids: set[str] = set()
    for index, node in enumerate(raw.get("nodes", []) if isinstance(raw.get("nodes"), list) else []):
        if not isinstance(node, dict):
            continue
        typ, ident, title = node.get("type"), _text(node.get("id"), 80), _text(node.get("title"), 180)
        if typ not in NODE_TYPES or not ident or ident in ids or not title:
            continue
        ids.add(ident)
        nodes.append({"id": ident, "type": typ, "title": title, "detail": _text(node.get("detail")),
                      "owner": _text(node.get("owner"), 160), "url": _url(node.get("url")),
                      "at": _text(node.get("at"), 64)})
    project_goal = _text(item.get("goal"))
    if project_goal:
        for node in nodes:
            if node["type"] == "goal":
                node["title"] = "项目目标"
                node["detail"] = project_goal
    edges = []
    for edge in raw.get("edges", []) if isinstance(raw.get("edges"), list) else []:
        if isinstance(edge, dict) and edge.get("from") in ids and edge.get("to") in ids and edge["from"] != edge["to"]:
            edges.append({"from": edge["from"], "to": edge["to"]})
    # Without explicit research notes, expose only direct, clearly labelled sources.
    if not nodes:
        goal = _text(item.get("goal"))
        if goal:
            nodes.append({"id": "goal", "type": "goal", "title": "目标", "detail": goal, "owner": "", "url": "", "at": ""})
        result = _text(item.get("result"), 4000)
        if result:
            nodes.append({"id": "result", "type": "finding", "title": "已有结果", "detail": result, "owner": "", "url": "", "at": ""})
        if isinstance(artifact, dict) and artifact.get("url"):
            nodes.append({"id": "artifact", "type": "artifact", "title": artifact["title"], "detail": artifact["caption"],
                          "owner": "", "url": artifact["url"], "at": ""})
        if len(nodes) > 1:
            edges = [{"from": nodes[i]["id"], "to": nodes[i + 1]["id"]} for i in range(len(nodes) - 1)]
    elif item.get("resultSource") == "outcome" and "studio-current-result" not in ids:
        nodes.insert(0, {"id":"studio-current-result", "type":"finding", "title":"当前结论",
                         "detail":item["result"], "owner":"", "url":"", "at":""})
    return {"nodes": nodes, "edges": edges}


def enrich(root: Path, projects: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Enrich each existing project record in place, with explicit local overlays taking precedence."""
    root = Path(root)
    try:
        root = root.resolve(strict=True)
    except OSError:
        return projects
    names = {p["name"] for p in projects if isinstance(p, dict) and isinstance(p.get("name"), str)
             and not server._is_comp_name(p["name"])}
    overlays = _read_studio(root, names)
    local = _local(root)
    reports: dict[str, dict[str, Any]] = {}
    report_file = local / "reports.jsonl" if local else None
    if report_file and not report_file.is_symlink() and (not report_file.exists() or report_file.is_file()):
        for row in _read_jsonl(report_file):
            name = row.get("project")
            if name in names and isinstance(row.get("at"), str):
                reports[name] = row

    project_dirs: dict[str, Path] = {}
    agents_paths: dict[str, Path] = {}
    home_limited: dict[str, bool] = {}
    trusted_home = {} if any("handoff" in row for row in projects) else _trusted_home_paths(root)
    for item in projects:
        if isinstance(item, dict) and isinstance(item.get("name"), str) and not server._is_comp_name(item["name"]):
            name = item["name"]
            if "handoff" in item:
                project_dir = server.handoff.workspace(root, name, item["handoff"])
            else:
                project_dir = _project_workspace(root, item, trusted_home)
            if project_dir:
                project_dirs[name] = project_dir
                home_limited[name] = not project_dir.is_relative_to(root.resolve(strict=False))
                agents_paths[name] = project_dir / "AGENTS.md"
            if name == "learn_draw" and "handoff" not in item:
                target = root / "learn_draw" / ".tmp" / "current" / "AGENTS.md"
                chain = (root / "learn_draw", root / "learn_draw" / ".tmp", root / "learn_draw" / ".tmp" / "current", target)
                if not any(path.is_symlink() for path in chain) and target.is_file():
                    if not project_dir:
                        project_dirs[name] = root / "learn_draw"
                    agents_paths[name] = target
            active_agents = agents_paths.get(name)
            if active_agents and not active_agents.is_symlink() and active_agents.is_file():
                continue
            local_candidates = [root / "_local" / "projects" / name]
            if name == "flashdb": local_candidates.append(root / "_local" / "flashdb-layout")
            if name == "vibeos": local_candidates.append(root / "_local" / "vibeos")
            for local_project in local_candidates:
                agents = local_project / "AGENTS.md"
                if not any(path.is_symlink() for path in (root / "_local", local_project.parent, local_project, agents)) and agents.is_file():
                    project_dirs[name] = local_project
                    agents_paths[name] = agents
                    home_limited[name] = False
                    break
    sources = list(dict.fromkeys((project_dirs[name], agents_paths[name]) for name in project_dirs))
    if sources:
        with ThreadPoolExecutor(max_workers=min(4, len(sources))) as pool:
            summaries = dict(zip(sources, pool.map(lambda pair: _project_summary(pair[0], root, pair[1],
                                                                                  home_limited=home_limited.get(next((n for n, d in project_dirs.items() if d == pair[0]), ""), False)), sources)))
    else:
        summaries = {}

    for item in projects:
        if not isinstance(item, dict) or not isinstance(item.get("name"), str):
            continue
        name = item["name"]
        if server._is_comp_name(name):
            continue
        overlay = dict(overlays.get(name, {}))
        for k in ("criteria", "artifact", "assessment"):
            if k in item:
                overlay.setdefault(k, item[k])
        project_dir = project_dirs.get(name)
        source = summaries.get((project_dir, agents_paths.get(name)), {}) if project_dir else {}
        notes = source.get("notes", {})
        git = source.get("git", {})
        item["category"] = _text(overlay.get("category"), 100) or _text(item.get("category"), 100) or _text(item.get("section"), 100)
        if notes.get("goal"):
            item["goal"] = notes["goal"]
        item["comparison"] = notes.get("comparison") or item.get("comparison", "")
        activity_times = [_iso(overlay.get("lastActivity")), _iso(reports.get(name, {}).get("at")), _iso(git.get("at"))]
        activity = item.get("activity")
        if isinstance(activity, dict) and isinstance(activity.get("tree"), list):
            activity_times.extend(_iso(row.get("updated")) for row in activity["tree"] if isinstance(row, dict))
        parsed_times = []
        for value in activity_times:
            if value:
                parsed_times.append((datetime.fromisoformat(value.replace("Z", "+00:00")), value))
        item["lastActivity"] = max(parsed_times, default=(datetime.min.replace(tzinfo=timezone.utc), ""))[1]
        raw_artifact = overlay.get("artifact")
        item["artifact"] = _artifact(root, raw_artifact, item)
        review = item.get("review") if isinstance(item.get("review"), dict) else {}
        item["criteria"] = (_criteria(overlay.get("criteria")) or _criteria(review.get("steps"))
                            or _criteria(notes.get("criteria_rows", [])))
        assessment = overlay.get("assessment") if isinstance(overlay.get("assessment"), dict) else {}
        evidence_parts = [_text(assessment.get("evidence")), _text(notes.get("evidence")), _text(notes.get("version"))]
        if git:
            evidence_parts.append("最近本地提交 " + git["hash"][:12] + "（" + git["at"] + "）")
        item["assessment"] = {"verdict": _text(assessment.get("verdict"), 160) or _text(notes.get("assessment"), 160),
                              "evidence": "; ".join(x for x in evidence_parts if x)[:MAX_TEXT]}
        if not item.get("resultSource") and not item.get("leisure") and item.get("stageLabel") not in {"历史资料", "已退役", "已替代"}:
            # An explicit owner assessment takes precedence over the old index.
            current = _text(assessment.get("verdict"), 160)
            if current:
                item["result"] = item["progress"] = current
                item["resultSource"] = "assessment"
                if isinstance(item.get("overlay"), dict):
                    item["overlay"].pop("result", None)
        attention = overlay.get("attention") if isinstance(overlay.get("attention"), dict) else None
        if attention and not item.get("leisure") and item.get("stageLabel") != "历史资料":
            clean_attention = {key: _text(attention.get(key), 500) for key in ("what", "why", "ask")}
            item["attention"] = clean_attention if clean_attention["what"] and clean_attention["why"] and clean_attention["ask"] else None
        else:
            item["attention"] = None
        item["research"] = _research(overlay.get("research"), item, item["artifact"])
        nodes = item["research"]["nodes"]
        known_ids = {node["id"] for node in nodes}
        for node in notes.get("nodes", []):
            if node["id"] not in known_ids:
                nodes.append(node)
                known_ids.add(node["id"])
        if git and "git-latest" not in known_ids:
            nodes.append({"id": "git-latest", "type": "finding", "title": "最近本地提交 " + git["hash"][:12],
                          "detail": "Git 提交时间 " + git["at"], "owner": "", "url": "", "at": git["at"]})
            known_ids.add("git-latest")
        if isinstance(activity, dict) and isinstance(activity.get("tree"), list):
            for index, row in enumerate(activity["tree"]):
                if not isinstance(row, dict):
                    continue
                owner = _text(row.get("owner"), 160)
                if not owner:
                    continue
                ident = "agent-" + str(index + 1)
                if ident in known_ids:
                    continue
                detail = " · ".join(x for x in (_text(row.get("status"), 80), _text(row.get("task"), 300)) if x)
                nodes.append({"id": ident, "type": "agent", "title": owner, "detail": detail, "owner": owner,
                              "url": "", "at": _iso(row.get("updated"))})
                known_ids.add(ident)
    return projects
