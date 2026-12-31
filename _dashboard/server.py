#!/usr/bin/env python3
"""Small standard-library dashboard backend for the Vibe workspace."""

from __future__ import annotations

import json
import hashlib
if __package__:
    from . import handoff
else:
    import handoff
import os
import re
import threading
import uuid
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit


ROOT = Path(__file__).resolve().parent.parent
INDEX_FILE = ROOT / "PROJECTS.md"
MAP_FILE = ROOT / "_local" / "map.json"
INBOX_FILE = ROOT / "_local" / "inbox.jsonl"
MAX_BODY = 16 * 1024
MAX_PROJECT = 160
MAX_MESSAGE = 4000
CLIENT_SOCKET_TIMEOUT = 3.0
ARCADE_MAX_BYTES = 5 * 1024 * 1024
ARCADE_SHA256 = "76fca348f7796d7c4dd6185d409f0796eb0800e59576c9e6a819c99a62bbdac9"
TRIAL_FILES = {
    "/downloads/monoploy11.zip": (Path("_local/ledger-read/monoploy11.zip"), "5091a9df17f2b8503938b2e3f254aaf82aeb5c0378c01ddd47c651b8c4a0a449"),
    "/downloads/crossing-offline.zip": (Path("_local/sys-gal-work/crossing-offline.zip"), "e84b70a2d755c885fc13f02d02f82a8a53690c9f9b64d5c427eda3760d32faa3"),
    "/downloads/iba-check.zip": (Path("_local/iba-analyzer-kit/iba-check.zip"), "5fc2bfa9f6d05e6489aa9fd8fa8158d8294212c18d42cf385d2777d349ffc2af"),
    "/downloads/iba_py-0.2.0.dev0-py3-none-any.whl": (Path("_local/iba-delivery/wheelhouse/iba_py-0.2.0.dev0-py3-none-any.whl"), "b9cad2171e65932fc64d87f0e446f39611846bfcc22cbaed7508bd1d1c194d65"),
    "/downloads/cross-atlas.zip": (Path("cross-atlas-46de8e2.zip"), "e56956a6a5240fc7dfb72df2bb67e7efe16f4cb942d50556e0bda11947aa460d"),
    "/downloads/cross-atlas-symmetry.zip": (Path("cross-atlas-symmetry-checks.zip"), "e545e63fe23c02065559055530f72e4180ac92e523d2b4f35dc098f074fb6cf8"),
    "/downloads/backseat-r10-light.zip": (Path("backseat/dist/2026-12-30-r10-light/backseat-windows-preview.zip"), "10a84eaa0515a46d5bb7054092710501f87e282b26f61057cf13614e71dd83a8"),
    "/downloads/atlas.html": (Path("_local/atlas-mobile/atlas.html"), "035a10ef523270a0c7809d38bb4cab0c35c1c626754525554872e4a074867c21"),
    "/downloads/monopoly12.html": (Path("_local/settlement-read/merged/game/viewport.html"), "bad98a0b6d41481dff439ebb3c1b81d8b29e50e7d629b51b5c9ef98eeec59b29"),
    "/downloads/cross-atlas-0cd7db2.zip": (Path("cross-atlas-0cd7db2.zip"), "65eeffe38770e58d7924fc994b50a78ac7b402c779d02770092405c56d2dafc7"),
    "/downloads/vibeos-tea-desktop.zip": (Path("_local/vibeos-tea-desktop.zip"), "3b1a9e179b598e131ee4b4713ee4aee14c2aa90bac4512cee308e344ec0cfff7"),
    "/downloads/exhibits-exact.zip": (Path("autofe/benchmarks/effort/reference-pair/exact/exhibits.zip"), "0d22c3e431543a44ba2d746d5b4327f5b8a1945baaec02be27448969910db83e"),
    "/downloads/exhibits.zip": (
        Path("autofe/benchmarks/effort/reference-pair/fresh/exhibits.zip"),
        "305fa52af92f1bdf1df8a2becb28b16ee05e28b73e01da0eb781a5a990707fa8",
    ),
    "/downloads/flashdb-0.1.0-x86_64-unknown-linux-gnu-87f250cfc2a4.zip": (
        Path("_local/flashdb-evidence/native-72c5059/target/native/flashdb-0.1.0-x86_64-unknown-linux-gnu-87f250cfc2a4.zip"),
        "87f250cfc2a4f396d7380c25f4d2214b7d7d62621aa635e27b220dd2d9802c94",
    ),
    "/downloads/delay-review-kit.zip": (
        Path("_local/ergon-evidence/delay-review-kit.zip"),
        "59719f79108f80efda127ef6e6e1f1dea3d05a89454cc9ee179a67f351815de7",
    ),
    "/downloads/delay-review-correction.zip": (
        Path("_local/ergon-use/delay-review-correction.zip"),
        "d8ecfed1aae0e8b7d8af0e8d613ba1fd657837054ba09f71e8d76d1cfd2651f9",
    ),
    "/downloads/starter-candidate.zip": (
        Path("autofe/benchmarks/effort/invite-change/starter-candidate.zip"),
        "7573ad7a46797c808360ebf4a184b2cab5df1b30cdd9e83c019f0d6072e457fd",
    ),
    "/downloads/hypermaker-warnings.zip": (Path("_local/canvas-restore/hypermaker-warnings.zip"), "9172f9f258073c5273e2463f943dc1c08a333aea2e583b01bf5b77e149875ae1"),
    "/downloads/hypermaker-handoff.zip": (
        Path("_local/hypermaker-handoff/hypermaker-handoff.zip"),
        "8fb0def464dad5800171e87a88bb03f8d1fdf7cf93b4dc4d57a16de496c7fd95",
    ),
    "/downloads/play-d114-d112.zip": (Path("shadiaogame/arcade/play-d114-d112.zip"), "020e4e7b9b7706ee77f5b2d5297bc6957a07af6e9d74cb3f6db9638788d0a2bc"),
    "/downloads/play-d88-d94.zip": (Path("shadiaogame/arcade/play-d88-d94.zip"), "0d04ba8c43ce5b3efead79e2d0fecaf186e528c739462acaa99fc5e1b637108b"),
    "/downloads/d71-library.zip": (
        Path("shadiaogame/arcade/d71/library.zip"),
        "2e0c73f3cd7acc7be7ddf1c551b620af55e41c997cfda775de950459c80a289c",
    ),
    "/downloads/d71-abyss.zip": (
        Path("shadiaogame/arcade/d71/abyss.zip"),
        "c1c6bee224ef914db443e1f5b253475da9b4bfb71616a4ebbe031f3f1db9289d",
    ),
    "/downloads/pelicanLab-second.zip": (Path("pelicanLab/second.zip"), "6c8f3158f5aade670f3257123fc52e21953c68dd9a447c451e37b47a69abc12f"),
    "/downloads/pelicanLab.zip": (
        Path("pelicanLab/pelicanLab.zip"),
        "e58f672b6ff8ddc5ba8474e61d4080f3e9712bfdb67d24814d5eb4b09765a63a",
    ),
    "/downloads/praxis2-continuity.zip": (Path("_local/praxis-restore/acceptance/continuity-kit/continuity-kit.zip"), "4b2af8846441ed6e27b7f62933ff18c4c3920e99524e4416cecfa7c19856ba3c"),
    "/downloads/autofe-trial.zip": (Path("autofe/benchmarks/independent-import/authors/trial.zip"), "132e1e7887822135c25bd5a40dfa61275651ed9d9237e5ee84339206d593fad1"),
    "/downloads/praxis2-v5.zip": (Path("_local/praxis-restore/longtrial/autonomous/praxis2-native-workbench-candidate-local-v5.zip"), "f5526b044fb983a7b698839023ee213ccbade7374ad30d81548fc569c99f61d3"),
    "/downloads/lmchk.zip": (
        Path("_local/lmchk-location/reason/lmchk.zip"),
        "60467fc2fcd8ac69e3ed95bda1c0e5cd9304559ba5efe5303c8c1a5e8619b7ee",
    ),
    "/downloads/hypermaker-four-takes.zip": (
        Path("_local/canvas-restore/reader/hypermaker-four-takes.zip"),
        "cf68be182f085a08128822ea9f58b63cc625d1b4e1bdc431ba835e5fb8f83d95",
    ),
    "/downloads/guard.patch": (
        Path("_local/iba/guard.patch"),
        "c5bd136d8971a012349b8f4c8500bce43dd1a2171927d7bc37641411246054a9",
    ),
    "/downloads/iba-stream-guard.patch": (
        Path("_local/iba-stream/guard.patch"),
        "65fa9a810a2aa7abb6adbaea64d8b686556b3cf56ba7fc5ff75f25422620741f",
    ),
    "/downloads/review.patch": (
        Path("_local/lmchk-audit/review.patch"),
        "bf2f535cb00b08ec1bd6c497a2f8ff3df0fedb33d9255334a2461211c9481233",
    ),
    "/downloads/delivery.patch": (Path("_local/lmchk-location/v3/delivery.patch"), "087ef02ba5bbc2b67480b8808084ae2b64db820acc6e696bcb130fee919c9958"),
    "/downloads/review-complete.patch": (
        Path("_local/lmchk-location/combined/review-complete.patch"),
        "d5b7ea06c3a9545b34ae7cd7711c2fa44d8a1971ddc6b48eda5bed4aa50b9893",
    ),
    "/downloads/main.patch": (
        Path("_local/lmchk-audit/main.patch"),
        "ddad6133b9d1ce18411c5f1459725692ec7510ca4f747143483f7ed710e0f7e1",
    ),
    "/downloads/fix.patch": (
        Path("_local/semanticZoom-position/fix.patch"),
        "c105d9f308c1ef5fe93360511f5dddd5e60ee9089b60d696d8dd3df9a79e438d",
    ),
    "/downloads/usvg-repair.patch": (
        Path("_local/usvg-check/repair.patch"),
        "f9c42af0b670e496dba2cfe39225c613562693e1869ccf4f6c0be1aa2cd50705",
    ),
    "/downloads/atlas-candidate.patch": (
        Path("_local/atlas-proof/candidate/CANDIDATE.patch"),
        "a3c35fa5b5bb7801c69b273f1fb09bb810db9e275e249dd077d1dfcd67ac5762",
    ),
    "/downloads/crossing.html": (Path("_local/sys-gal-work/source/docs/crossing.html"), "b10eaa2d8fbe0c141f7882f8c4612b6f5cb8263c67dba0de3b9d34e3087585a1"),
    "/downloads/fusion.html": (Path("_local/type-read/fusion.html"), "ee76504a0a4b501c014183bb7f34c4dfa8614105a5e4ebdf0a216a0ef657bb76"),
    "/downloads/typography-preview.html": (
        Path("_local/type-read/preview/typography.html"),
        "12f1cbab64a2abcc1cf022c7e8c7a28c43ef91416892df8983bd0619475e1790",
    ),
}

def private_downloads(root):
    """Explicit private pins, filename only. No arbitrary source paths."""
    directory = root / "_local" / "studio" / "downloads"
    manifest = directory / "pins.json"
    try:
        if any(p.is_symlink() for p in [root / "_local", directory.parent, directory, manifest]):
            return {}
        raw = json.loads(manifest.read_text(encoding="utf-8"))
        if not isinstance(raw, dict):
            return {}
    except (ValueError, OSError):
        return {}
    return {"/downloads/" + name: (Path("_local/studio/downloads") / name, digest)
            for name, digest in raw.items()
            if re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,116}\.(html|zip|patch|whl)", name)
            and not name.lower().startswith("comp") and isinstance(digest, str)
            and re.fullmatch("[a-f0-9]{64}", digest)}


MEDIA_FILES = {
    "/media/quota.mp4": ("agentic-animation-evidence/6a4bcab414665b72/quota.mp4", "video/mp4"),
    "/media/fare.mp4": ("agentic-animation-evidence/da016906e997678f/fare.mp4", "video/mp4"),
}
MAP_FIELDS = {"path", "url", "entryUrl", "entryLabel", "reviewedAt", "goal", "result", "gap", "state", "category"}
WAVE_PROJECT_FIELDS = {"owner", "task", "status"}
PROJECT_FIELDS = {"name", "url", "section", "result", "gap", "links", "running"}


def _is_comp_name(name: str) -> bool:
    """Whether a project/path component is in the excluded comp* namespace."""
    return name.casefold().startswith("comp")


def _is_comp_path(path: str) -> bool:
    try:
        parts = Path(path).parts
    except (TypeError, ValueError):
        return True
    return any(_is_comp_name(part) for part in parts)


def _split_table_row(line: str) -> list[str]:
    text = line.strip()
    if text.startswith("|"):
        text = text[1:]
    if text.endswith("|"):
        text = text[:-1]
    cells: list[str] = []
    buf: list[str] = []
    escaped = False
    ticks = 0
    i = 0
    while i < len(text):
        ch = text[i]
        if escaped:
            buf.append(ch)
            escaped = False
        elif ch == "\\":
            escaped = True
        elif ch == "`":
            # Markdown code spans can contain literal pipes.
            j = i
            while j < len(text) and text[j] == "`":
                j += 1
            run = j - i
            ticks = 0 if ticks == run else (run if ticks == 0 else ticks)
            buf.extend("`" * run)
            i = j - 1
        elif ch == "|" and ticks == 0:
            cells.append("".join(buf).strip())
            buf = []
        else:
            buf.append(ch)
        i += 1
    if escaped:
        buf.append("\\")
    cells.append("".join(buf).strip())
    return cells


_LINK_RE = re.compile(r"\[([^\]]+)\]\((<[^>]+>|[^)]+)\)")


def _plain_markdown(value: str) -> str:
    value = _LINK_RE.sub(lambda m: m.group(1), value)
    value = re.sub(r"`+([^`]*?)`+", r"\1", value)
    value = re.sub(r"\*\*(.*?)\*\*|__(.*?)__", lambda m: m.group(1) or m.group(2), value)
    value = re.sub(r"(?<!\w)\*([^*]+)\*", r"\1", value)
    value = re.sub(r"(?<!\w)_([^_]+)_", r"\1", value)
    return re.sub(r"\s+", " ", value).strip()


def _links(value: str) -> list[dict[str, str]]:
    result: list[dict[str, str]] = []
    for match in _LINK_RE.finditer(value):
        title = _plain_markdown(match.group(1))
        target = match.group(2).strip()
        if target.startswith("<") and target.endswith(">"):
            target = target[1:-1]
        if title and target:
            result.append({"title": title, "url": target})
    return result


def _name_and_aliases(first_cell: str) -> tuple[str, str, list[str]]:
    match = _LINK_RE.search(first_cell)
    if match:
        name = _plain_markdown(match.group(1))
        url = match.group(2).strip().strip("<>")
        remainder = first_cell[:match.start()] + " " + first_cell[match.end():]
    else:
        name = _plain_markdown(first_cell)
        url = ""
        remainder = ""
    aliases: list[str] = []
    for group in re.findall(r"[（(]([^）)]*)[）)]", remainder):
        alias = _plain_markdown(group)
        if alias and alias != name:
            aliases.extend(x.strip() for x in re.split(r"[,，/、]", alias) if x.strip())
    return name, url, list(dict.fromkeys(aliases))


def parse_projects(markdown: str) -> list[dict[str, Any]]:
    """Parse all Markdown tables in PROJECTS.md without opening project trees."""
    projects: list[dict[str, Any]] = []
    section = ""
    for line in markdown.splitlines():
        heading = re.match(r"^\s*#{1,6}\s+(.+?)\s*#*\s*$", line)
        if heading:
            section = _plain_markdown(heading.group(1))
            continue
        stripped = line.strip()
        if not (stripped.startswith("|") and stripped.endswith("|")):
            continue
        cells = _split_table_row(stripped)
        if len(cells) < 2:
            continue
        if all(re.fullmatch(r":?-{3,}:?", cell.replace(" ", "")) for cell in cells):
            continue
        header0 = _plain_markdown(cells[0]).casefold()
        if header0 in {"仓库", "项目", "project", "repository", "repo"}:
            continue
        name, url, aliases = _name_and_aliases(cells[0])
        if not name or name == "---" or _is_comp_name(name):
            continue
        all_links: list[dict[str, str]] = []
        for cell in cells:
            all_links.extend(_links(cell))
        deduped_links: list[dict[str, str]] = []
        seen: set[tuple[str, str]] = set()
        for link in all_links:
            key = (link["title"], link["url"])
            if key not in seen:
                seen.add(key)
                deduped_links.append(link)
        if not url:
            url = next((x["url"] for x in deduped_links if x["url"].startswith(("http://", "https://"))), "")
        projects.append({
            "name": name,
            "url": url,
            "section": section,
            "result": _plain_markdown(cells[2]) if len(cells) > 2 else "",
            "gap": _plain_markdown(cells[3]) if len(cells) > 3 else "",
            "links": deduped_links,
            "aliases": aliases,
        })
    return projects


def _load_map(path: Path) -> dict[str, dict[str, Any]]:
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError):
        return {}
    if not isinstance(raw, dict):
        return {}
    result: dict[str, dict[str, Any]] = {}
    for key, value in raw.items():
        if not isinstance(key, str) or not key.strip() or _is_comp_name(key.strip()) or not isinstance(value, dict):
            continue
        cleaned: dict[str, Any] = {}
        for field in MAP_FIELDS:
            item = value.get(field)
            if not isinstance(item, str):
                continue
            item = item.strip()
            if field == "path":
                if not item or not Path(item).is_absolute() or _is_comp_path(item):
                    continue
            elif field in {"url", "entryUrl"}:
                try:
                    parsed = urlsplit(item)
                    valid_url = (parsed.scheme.casefold() == "https" and bool(parsed.hostname)
                                 and parsed.username is None and parsed.password is None
                                 and len(item) <= 2000)
                    # Accessing port validates malformed numeric ports and IPv6 forms.
                    _ = parsed.port
                except (ValueError, UnicodeError):
                    valid_url = False
                if not valid_url:
                    continue
            elif field == "entryLabel":
                if not item or len(item) > 120 or any(ord(ch) < 32 for ch in item):
                    continue
            elif field == "reviewedAt":
                if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", item):
                    continue
                try:
                    datetime.strptime(item, "%Y-%m-%d")
                except ValueError:
                    continue
            elif len(item) > 4000:
                item = item[:4000]
            cleaned[field] = item
        result[key.strip()] = cleaned
    return result


def _load_wave(path: Path) -> dict[str, Any]:
    """Load only the small public wave summary; missing or malformed data is empty."""
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError):
        return {"updated": "", "projects": {}}
    if not isinstance(raw, dict):
        return {"updated": "", "projects": {}}
    updated = raw.get("updated", "")
    if not isinstance(updated, str) or len(updated) > 64:
        updated = ""
    elif updated:
        try:
            datetime.fromisoformat(updated.replace("Z", "+00:00"))
        except ValueError:
            updated = ""
    raw_projects = raw.get("projects")
    projects: dict[str, dict[str, Any]] = {}
    if isinstance(raw_projects, dict):
        for name, value in raw_projects.items():
            if not isinstance(name, str) or not name.strip() or _is_comp_name(name.strip()) or not isinstance(value, dict):
                continue
            cleaned = {
                field: item.strip()[:4000]
                for field in WAVE_PROJECT_FIELDS
                if isinstance((item := value.get(field)), str) and item.strip()
            }
            owners = value.get("owners")
            if isinstance(owners, list):
                cleaned["owners"] = [v.strip() for v in owners[:64] if isinstance(v, str)
                                     and re.fullmatch(r"(?:/root/)?[a-zA-Z0-9_.-]+(?:/[a-zA-Z0-9_.-]+)*", v.strip())]
            projects[name.strip()] = cleaned
    return {"updated": updated, "projects": projects}


def build_payload(root: Path = ROOT, *, running_cwds: list[str] | None = None) -> dict[str, Any]:
    index = root / "PROJECTS.md"
    try:
        projects = parse_projects(index.read_text(encoding="utf-8"))
    except (OSError, UnicodeError):
        projects = []
    overlays = _load_map(root / "_local" / "map.json")
    # The private catalogue is keyed by stable project name. Markdown may
    # instead label a link by the renamed repository, never create a second card.
    if overlays and (root / "_local/studio-archive.json").is_file():
        projects = list({p["name"]: p for p in projects if p["name"] in overlays}.values())
    by_name = {p["name"]: p for p in projects}
    for key, overlay in overlays.items():
        if key in by_name:
            by_name[key].update(overlay)
            by_name[key]["overlay"] = dict(overlay)
        else:
            new_project: dict[str, Any] = {
                "name": key, "url": "", "section": "本地项目", "result": "", "gap": "",
                "links": [], "aliases": [], **overlay, "overlay": dict(overlay),
            }
            projects.append(new_project)
            by_name[key] = new_project
    normalized_cwds = {os.path.normpath(cwd) for cwd in (running_cwds or []) if not _is_comp_path(cwd)}
    for project in projects:
        overlay = project.get("overlay", {})
        explicit_path = overlay.get("path") if isinstance(overlay, dict) else None
        name = project["name"]
        candidates = set()
        if explicit_path:
            candidates.add(os.path.normpath(explicit_path))
        else:
            candidates.update({
                os.path.normpath(str(root / name)),
                os.path.normpath(str(Path.home() / name)),
            })
            for alias in project.get("aliases", []):
                if alias and not _is_comp_name(alias):
                    candidates.update({os.path.normpath(str(root / alias)), os.path.normpath(str(Path.home() / alias))})
        project["running"] = any(
            cwd == candidate or cwd.startswith(candidate.rstrip(os.sep) + os.sep)
            for cwd in normalized_cwds for candidate in candidates
        )
    if __package__:
        from . import comments, phases, reviews, quality
    else:
        import comments, phases, reviews, quality
    wave = {"updated": "", "projects": {}}
    if __package__:
        from . import archive
    else:
        import archive
    handoff.prepare(root, projects)
    comments.enrich(root, projects)
    phases.enrich(root, projects, wave)
    reviews.enrich(root, projects)
    quality.enrich(root, projects)
    try:
        if __package__:
            from . import studio_data
        else:
            import studio_data
        studio_data.enrich(root, projects)
        archive.enrich(root, projects)
    except ImportError:
        pass
    for project in projects:
        # Map and matrix notes predate closure and are not an active work queue.
        # Keep private sources intact for substantive audits and reopened projects.
        if project.get("stageLabel") == "已完成":
            project["gap"] = ""
            for key in ("overlay", "quality", "qualitySources"):
                project.get(key, {}).pop("gap", None)
        handoff.finish(project)

    return {
        "projects": projects,
        "wave": wave,
        "updated": datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z"),
    }


def validate_feedback(host: str | None, origin: str | None, content_type: str | None,
                      body: bytes, *, expected_host: str, expected_origin: str) -> tuple[str, str]:
    if host != expected_host:
        raise ValueError("invalid host")
    if origin != expected_origin:
        raise ValueError("invalid origin")
    if content_type is None or content_type.split(";", 1)[0].strip().casefold() != "application/json":
        raise ValueError("content type must be application/json")
    if len(body) > MAX_BODY:
        raise ValueError("body too large")
    try:
        payload = json.loads(body.decode("utf-8"))
    except (UnicodeError, json.JSONDecodeError) as exc:
        raise ValueError("invalid JSON") from exc
    if not isinstance(payload, dict) or not {"project", "message"} <= set(payload) <= {"project", "message", "target", "round", "deliver", "requestId", "context", "wake", "version"}:
        raise ValueError("expected project and message")
    project, message = payload["project"], payload["message"]
    if not isinstance(project, str) or not project.strip() or len(project) > MAX_PROJECT or _is_comp_name(project.strip()):
        raise ValueError("invalid project")
    if not isinstance(message, str) or not message.strip() or len(message) > MAX_MESSAGE:
        raise ValueError("invalid message")
    if any(ord(ch) < 32 and ch not in "\r\n\t" for ch in project + message):
        raise ValueError("control characters are not allowed")
    context = payload.get("context", "")
    if not isinstance(context, str) or len(context) > 500 or any(ord(ch) < 32 and ch not in "\r\n\t" for ch in context):
        raise ValueError("invalid context")
    return project.strip(), message.strip()


class DashboardHTTPServer(ThreadingHTTPServer):
    daemon_threads = True

    def __init__(self, server_address: tuple[str, int], root: Path = ROOT, home: Path | None = None):
        super().__init__(server_address, DashboardHandler)
        self.root = Path(root)
        self.home = Path.home() if home is None else Path(home)
        bound_host, bound_port = self.server_address[:2]
        self.expected_host = f"127.0.0.1:{bound_port}"
        self.expected_origin = f"http://127.0.0.1:{bound_port}"
        self._feedback_lock = threading.Lock()
        if __package__:
            from . import studio_api
        else:
            import studio_api
        self._snapshot = studio_api.SnapshotCache()

    def get_request(self):
        request, client_address = super().get_request()
        request.settimeout(CLIENT_SOCKET_TIMEOUT)
        return request, client_address


class DashboardHandler(BaseHTTPRequestHandler):
    server_version = "VibeDashboard/1"
    sys_version = ""

    def log_message(self, fmt: str, *args: Any) -> None:
        # Avoid writing user feedback or request content to stdout/stderr.
        return

    def _json(self, status: int, value: Any) -> None:
        data = json.dumps(value, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def _host_ok(self) -> bool:
        return self.headers.get("Host") == self.server.expected_host

    def do_GET(self) -> None:
        if not self._host_ok():
            self._json(400, {"error": "invalid host"})
            return
        path = urlsplit(self.path).path
        if path in MEDIA_FILES:
            self._media(path)
            return
        if path == "/downloads/arcade.zip" and path not in TRIAL_FILES and not (self.server.root / "_local/studio-archive.json").is_file():
            self._download(self.server.home, Path("shadiaogame/arcade/default/arcade.zip"), ARCADE_SHA256)
            return
        if path in TRIAL_FILES:
            relative, digest = TRIAL_FILES[path]
            retained = Path("_local/studio/downloads") / path.split("/")[-1]
            if (self.server.root / retained).is_file():
                self._download(self.server.root, retained, digest)
                return
            base = self.server.root
            if path in {"/downloads/play-d114-d112.zip", "/downloads/play-d88-d94.zip", "/downloads/cross-atlas-symmetry.zip", "/downloads/cross-atlas.zip", "/downloads/cross-atlas-0cd7db2.zip", "/downloads/d71-library.zip", "/downloads/d71-abyss.zip"} and base == ROOT:
                base = Path.home()
            self._download(base, *TRIAL_FILES[path], exact=path == "/downloads/exhibits-exact.zip")
            return
        if path in {"/api", "/portfolio", "/project"}:
            payload, rev = self.server._snapshot.get(self.server.root, lambda: build_payload(self.server.root), fresh=not self.server._snapshot.monitoring and path in {"/api", "/project"})
            if path == "/api":
                self._json(200, payload)
            elif path == "/portfolio":
                if __package__:
                    from . import studio_api
                else:
                    import studio_api
                self._json(200, studio_api.portfolio(payload["projects"], rev))
            else:
                from urllib.parse import parse_qs
                name = parse_qs(urlsplit(self.path).query, keep_blank_values=True).get("name", [""])[0]
                if not name or len(name) > MAX_PROJECT or _is_comp_name(name):
                    self._json(400, {"error": "invalid project name"})
                else:
                    item = next((p for p in payload["projects"] if p.get("name") == name), None)
                    self._json(200, {"project": item, "revision": rev} if item else {"error": "not found"})
            return
        if path == "/events":
            if __package__:
                from . import studio_api
            else:
                import studio_api
            from urllib.parse import parse_qs
            query_revision = parse_qs(urlsplit(self.path).query).get("revision", [""])[0]
            initial = (self.headers.get("Last-Event-ID", "") or query_revision)[:64]
            studio_api.stream_events(self, self.server.root, initial, self.server._snapshot,
                                     lambda: build_payload(self.server.root))
            return
        if path == "/showcase.jpg":
            image = self.server.root / "_docs" / "media" / "showcase.jpg"
            expected = self.server.root.resolve() / "_docs" / "media" / "showcase.jpg"
            if image.is_symlink() or image.resolve() != expected:
                self._json(404, {"error": "showcase not found"})
                return
            try:
                content = image.read_bytes()
            except OSError:
                self._json(404, {"error": "showcase not found"})
                return
            self.send_response(200)
            self.send_header("Content-Type", "image/jpeg")
            self.send_header("Content-Length", str(len(content)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(content)
            return
        if path.startswith("/art/") or path.startswith("/studio-art/"):
            self._art(path)
            return
        static_files = {"/review.js": "review.js", "/matrix.js": "matrix.js",
                        "/studio.js": "studio.js", "/studio.css": "studio.css",
                        "/home.js": "home.js", "/home.css": "home.css",
                        "/detail.js": "detail.js", "/detail.css": "detail.css",
                        "/research.js": "research.js", "/research.css": "research.css",
                        "/feedback.js": "feedback.js", "/feedback.css": "feedback.css"}
        if path == "/" or path in static_files:
            index = self.server.root / "_dashboard" / ("index.html" if path == "/" else static_files[path])
            if index.is_symlink():
                self._json(404, {"error": "dashboard not found"})
                return
            try:
                content = index.read_bytes()
            except OSError:
                self._json(404, {"error": "dashboard not found"})
                return
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8" if path == "/" else ("text/css; charset=utf-8" if path.endswith(".css") else "text/javascript; charset=utf-8"))
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Content-Length", str(len(content)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(content)
            return
        self._json(404, {"error": "not found"})

    def _art(self, route: str) -> None:
        prefix = "/studio-art/" if route.startswith("/studio-art/") else "/art/"
        rel = route[len(prefix):]
        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,119}\.(?:png|jpe?g|webp|gif)", rel, re.IGNORECASE):
            self._json(404, {"error": "art not found"}); return
        suffix = Path(rel).suffix.casefold()
        content_types = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".webp": "image/webp", ".gif": "image/gif"}
        if suffix not in content_types:
            self._json(404, {"error": "art not found"}); return
        base = self.server.root / "_local" / "studio" / "art"
        file = base / rel
        try:
            current = base
            for part in Path(rel).parts:
                current = current / part
                if current.is_symlink(): raise OSError("symlink")
            if not file.is_file() or file.resolve(strict=True) != base.resolve(strict=True) / rel: raise OSError("path")
            data = file.read_bytes()
            if len(data) > 12 * 1024 * 1024: raise OSError("size")
        except OSError:
            self._json(404, {"error": "art not found"}); return
        self.send_response(200); self.send_header("Content-Type", content_types[suffix]); self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Length", str(len(data))); self.send_header("Cache-Control", "no-store"); self.end_headers(); self.wfile.write(data)

    def _download(self, base: Path, relative: Path, digest: str, *, exact: bool = False) -> None:
        file = base / relative
        try:
            current = base
            for component in relative.parts:
                current = current / component
                if current.is_symlink():
                    raise OSError("unsafe download path")
            expected = base.resolve(strict=True) / relative
            if file.resolve(strict=True) != expected:
                raise OSError("unsafe download path")
            size = file.stat().st_size
            limit = {"second.zip": 5275604, "hypermaker-four-takes.zip": 10 << 20, "cross-atlas-symmetry-checks.zip": 16 << 20, "cross-atlas-0cd7db2.zip": 16 << 20, "cross-atlas-46de8e2.zip": 16 << 20, "backseat-windows-preview.zip": 40 << 20}.get(relative.name, ARCADE_MAX_BYTES)
            if relative.parent == Path("_local/studio/downloads"):
                limit = 48 << 20
            if size <= 0 or size > limit:
                raise OSError("download size rejected")
            content = file.read_bytes()
            if len(content) != size or hashlib.sha256(content).hexdigest() != digest:
                raise OSError("download integrity check failed")
        except OSError:
            self._json(404, {"error": "download unavailable"})
            return
        self.send_response(200)
        self.send_header("Content-Type", "application/zip" if relative.suffix == ".zip" else "application/octet-stream")
        if relative.suffix == ".html":
            self.send_header("Content-Security-Policy", "sandbox; default-src 'none'")
        filename = "exhibits-exact.zip" if exact else "monopoly12.html" if relative.name == "viewport.html" else relative.name
        self.send_header("Content-Disposition", f'attachment; filename="{filename}"')
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Length", str(len(content)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(content)

    def _media(self, route: str) -> None:
        relative, content_type = MEDIA_FILES[route]
        retained = Path("_local/studio/media") / Path(route).name
        if (self.server.root / retained).is_file() or (self.server.root / "_local/studio-archive.json").is_file():
            relative = retained
        file = self.server.root / relative
        try:
            current = self.server.root
            for component in Path(relative).parts:
                current = current / component
                if current.is_symlink():
                    raise OSError("unsafe media path")
            if file.resolve(strict=True) != (self.server.root.resolve(strict=True) / relative):
                raise OSError("unsafe media path")
            size = file.stat().st_size
        except OSError:
            self._json(404, {"error": "media not found"})
            return
        start, end = 0, size - 1
        status = 200
        range_header = self.headers.get("Range")
        if range_header:
            match = re.fullmatch(r"bytes=(\d*)-(\d*)", range_header.strip())
            if not match or (not match.group(1) and not match.group(2)) or size == 0:
                self.send_response(416)
                self.send_header("Content-Range", f"bytes */{size}")
                self.send_header("Content-Length", "0")
                self.send_header("Cache-Control", "no-store")
                self.end_headers()
                return
            first, last = match.groups()
            if not first:
                # A suffix longer than the file is equivalent to the whole file.
                suffix = min(int(last[:20] or "0"), size) if len(last) <= 20 else size
                if suffix <= 0:
                    start = size
                else:
                    start = max(0, size - suffix)
            else:
                # Reject a huge start without converting an unbounded decimal string.
                if len(first) > 20:
                    start = size
                else:
                    start = int(first)
                if last and len(last) > 20:
                    end = size - 1
                else:
                    end = min(int(last), size - 1) if last else size - 1
            if start >= size or end < start:
                self.send_response(416)
                self.send_header("Content-Range", f"bytes */{size}")
                self.send_header("Content-Length", "0")
                self.send_header("Cache-Control", "no-store")
                self.end_headers()
                return
            status = 206
        length = end - start + 1
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Content-Length", str(length))
        self.send_header("Cache-Control", "no-store")
        if status == 206:
            self.send_header("Content-Range", f"bytes {start}-{end}/{size}")
        self.end_headers()
        try:
            with file.open("rb") as handle:
                handle.seek(start)
                remaining = length
                while remaining:
                    chunk = handle.read(min(64 * 1024, remaining))
                    if not chunk:
                        break
                    self.wfile.write(chunk)
                    remaining -= len(chunk)
        except (OSError, BrokenPipeError, ConnectionResetError):
            return

    def do_POST(self) -> None:
        if not self._host_ok():
            self._json(400, {"error": "invalid host"})
            return
        route = urlsplit(self.path).path
        if route not in {"/feedback", "/review"}:
            self._json(404, {"error": "not found"})
            return
        length_text = self.headers.get("Content-Length", "")
        if not length_text.isdigit():
            self._json(411, {"error": "content length required"})
            return
        length = int(length_text)
        if length > MAX_BODY:
            self.close_connection = True
            self._json(413, {"error": "body too large"})
            return
        body = self.rfile.read(length)
        if route == "/review":
            if (self.headers.get("Origin") != self.server.expected_origin or
                    self.headers.get_content_type() != "application/json"):
                self._json(400, {"error": "invalid review origin or content type"})
                return
            if __package__:
                from . import reviews
            else:
                import reviews
            try:
                with self.server._feedback_lock:
                    status, response = reviews.decide(self.server.root, body)
                    if 200 <= status < 300: self.server._snapshot.invalidate()
            except OSError:
                status, response = 500, {"error": "review storage unavailable"}
            self._json(status, response)
            return
        try:
            project, message = validate_feedback(
                self.headers.get("Host"), self.headers.get("Origin"), self.headers.get("Content-Type"), body,
                expected_host=self.server.expected_host, expected_origin=self.server.expected_origin,
            )
        except ValueError as exc:
            self._json(400, {"error": str(exc)})
            return
        if __package__:
            from .comments import SECRET_RE
        else:
            from comments import SECRET_RE
        fields_for_secret = json.loads(body)
        if SECRET_RE.search(message) or SECRET_RE.search(fields_for_secret.get("context", "")):
            self._json(400, {"error": "remove credentials from feedback"})
            return
        fields = json.loads(body)
        context = fields.get("context", "").strip()
        if (fields.get("deliver", False) is not False or fields.get("target") or fields.get("round")
                or "wake" in fields or "version" in fields or fields.get("requestId")):
            self._json(400, {"error": "Studio only accepts local feedback"})
            return
        local_dir = self.server.root / "_local"
        try:
            index = (self.server.root / "PROJECTS.md").read_text(encoding="utf-8")
        except (OSError, UnicodeError):
            index = ""
        if project not in _load_map(local_dir / "map.json") and not any(
                p["name"] == project for p in parse_projects(index)):
            self._json(400, {"error": "unknown project"})
            return
        try:
            local_dir.mkdir(parents=True, exist_ok=True)
            if local_dir.is_symlink():
                raise OSError("unsafe inbox directory")
            inbox = local_dir / "inbox.jsonl"
            if inbox.is_symlink():
                raise OSError("unsafe inbox file")
            receipt = uuid.uuid4().hex
            record = json.dumps({
                "id": receipt, "target": "", "round": "", "status": "local",
                "project": project,
                "message": message,
                **({"context": context} if context else {}),
                "received": datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z"),
            }, ensure_ascii=False, separators=(",", ":")) + "\n"
            with self.server._feedback_lock:
                with os.fdopen(os.open(inbox, os.O_APPEND | os.O_CREAT | os.O_WRONLY | os.O_NOFOLLOW | os.O_NONBLOCK, 0o600), "a", encoding="utf-8") as handle:
                    handle.write(record)
                    handle.flush()
                    os.fsync(handle.fileno())
            self.server._snapshot.invalidate()
        except OSError:
            self._json(500, {"error": "feedback storage unavailable"})
            return
        self._json(201, {"ok": True, "id": receipt, "status": "local"})


def main() -> None:
    pins = private_downloads(ROOT)
    if (ROOT / "_local/studio-archive.json").is_file():
        # A transferred dashboard can only serve assets under its own private root.
        TRIAL_FILES.clear()
    TRIAL_FILES.update(pins)
    server = DashboardHTTPServer(("127.0.0.1", 18765), ROOT)
    loader = lambda: build_payload(server.root)
    server._snapshot.warm(server.root, loader)
    server._snapshot.start_monitor(server.root, loader)
    print("Dashboard listening at http://127.0.0.1:18765", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    # Review keys and HTTP delivery must bind to the very same private pins.
    import sys
    sys.modules.setdefault("server", sys.modules[__name__])
    main()
