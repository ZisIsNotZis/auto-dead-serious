#!/usr/bin/env python3
"""Append a local owner status report or reply to dashboard feedback."""

from __future__ import annotations

import argparse
import fcntl
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import server
import quality
from phases import gpu_evidence
from comments import SECRET_RE, _delivery_statuses, _read_jsonl, _safe_round, _stable_id


STATUSES = {"running", "waiting", "stopped", "unknown"}
PHASES = {"unconfirmed", "ready", "gpu", "done"}
QUALITY_FIELDS = quality.FIELDS


def clean_text(value: str, label: str, limit: int) -> str:
    value = value.strip()
    if not value or len(value) > limit:
        raise ValueError(f"{label} is empty or exceeds {limit} characters")
    if any(ord(ch) < 32 and ch not in "\r\n\t" for ch in value):
        raise ValueError(f"{label} contains control characters")
    if SECRET_RE.search(value):
        raise ValueError(f"{label} appears to contain credential material; remove it before reporting")
    return value


def project_names() -> set[str]:
    local = server.ROOT / "_local"
    names: set[str] = set()
    try:
        names.update(p["name"] for p in server.parse_projects((server.ROOT / "PROJECTS.md").read_text(encoding="utf-8")))
    except (OSError, UnicodeError):
        pass
    map_path = local / "map.json"
    if not map_path.is_symlink():
        names.update(server._load_map(map_path).keys())
    return names


def check_project(value: str) -> str:
    value = clean_text(value, "project", server.MAX_PROJECT)
    if value not in project_names() or server._is_comp_name(value):
        raise ValueError("project does not match a known local project")
    return value


def check_local() -> None:
    local = server.ROOT / "_local"
    if local.is_symlink() or (local.exists() and not local.is_dir()):
        raise ValueError("unsafe _local directory")
    local.mkdir(parents=True, exist_ok=True)


def append_record(filename: str, record: dict[str, Any]) -> None:
    check_local()
    target = server.ROOT / "_local" / filename
    if target.is_symlink() or (target.exists() and not target.is_file()):
        raise ValueError(f"unsafe {filename}")
    data = (json.dumps(record, ensure_ascii=False, separators=(",", ":")) + "\n").encode("utf-8")
    fd = target.open("ab")
    try:
        fcntl.flock(fd.fileno(), fcntl.LOCK_EX)
        fd.write(data)
        fd.flush()
    finally:
        fcntl.flock(fd.fileno(), fcntl.LOCK_UN)
        fd.close()


def load_feedback() -> list[dict[str, Any]]:
    check_local()
    inbox_path = server.ROOT / "_local" / "inbox.jsonl"
    if inbox_path.is_symlink() or (inbox_path.exists() and not inbox_path.is_file()):
        raise ValueError("unsafe inbox file")
    records = []
    seen: set[tuple[str, str]] = set()
    deliveries = _delivery_statuses(server.ROOT / "_local")
    for item in _read_jsonl(inbox_path):
        project, message = item.get("project"), item.get("message")
        if not isinstance(project, str) or project not in project_names() or not isinstance(message, str):
            continue
        ident = item.get("id")
        ident = ident if isinstance(ident, str) and ident.strip() else _stable_id(item)
        key = (project, ident)
        if key in seen:
            continue
        seen.add(key)
        target = item.get("target", "")
        target = clean_text(target, "target", 160) if isinstance(target, str) and target.strip() else ""
        base_status = item.get("status") if item.get("status") in {"local", "unknown"} else "local"
        context = item.get("context", "")
        context = clean_text(context, "context", 500) if isinstance(context, str) and context.strip() else ""
        records.append({"id": ident, "project": project, "message": clean_text(message, "message", server.MAX_MESSAGE),
                        "context": context,
                        "at": item.get("at") or item.get("received") or "", "target": target,
                        "round": _safe_round(item.get("round")),
                        "status": deliveries.get(key, base_status)})
    return records


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project")
    parser.add_argument("--owner")
    parser.add_argument("--parent")
    parser.add_argument("--status", choices=sorted(STATUSES))
    parser.add_argument("--phase", choices=sorted(PHASES))
    parser.add_argument("--gpu-holder", help="verified local GPU occupant")
    parser.add_argument("--resume-trigger", help="observable GPU release condition")
    parser.add_argument("--resume-mechanism", help="already arranged automatic resumption")
    parser.add_argument("--task")
    parser.add_argument("--outcome", help="the answer to the project's original goal")
    parser.add_argument("--ask", help="optional question for the user")
    parser.add_argument("--untested", help="conditions not yet tested")
    parser.add_argument("--proof", help="evidence entry point for a done report")
    parser.add_argument("--limits", help="remaining limits and why they do not change the conclusion")
    parser.add_argument("--reply-to")
    parser.add_argument("--message")
    parser.add_argument("--inbox", action="store_true")
    parser.add_argument("--target")
    parser.add_argument("--studio-json", help="write the project's concise studio card JSON")
    for field in QUALITY_FIELDS:
        parser.add_argument(f"--{field}")
    args = parser.parse_args(argv)
    try:
        project = check_project(args.project) if args.project else None
        gpu = dict(gpuHolder=args.gpu_holder, resumeTrigger=args.resume_trigger, resumeMechanism=args.resume_mechanism)
        if args.phase == "gpu":
            gpu = gpu_evidence(gpu)
            if args.status != "waiting" or not gpu:
                raise ValueError("gpu requires --status waiting, --gpu-holder, --resume-trigger and --resume-mechanism")
        elif args.status == "waiting" or any(v is not None for v in gpu.values()):
            raise ValueError("waiting and GPU fields require --phase gpu")
        extra = {key: clean_text(value, key, 500) for key, value in
                 (("ask", args.ask), ("untested", args.untested)) if value is not None}
        if extra and not args.phase:
            raise ValueError("--ask and --untested require a project phase")
        quality_values = {field: getattr(args, field) for field in QUALITY_FIELDS if getattr(args, field) is not None}
        closure_values = (args.outcome, args.proof, args.limits)
        if args.studio_json is not None:
            if not project or not args.owner or any((args.parent, args.status, args.phase, args.task, args.reply_to, args.message, args.inbox, args.target, *quality_values.values(), *closure_values)):
                raise ValueError("studio update requires --project, --owner, and --studio-json only")
            if len(args.studio_json) > 16000:
                raise ValueError("studio JSON exceeds 16000 characters")
            try:
                data = json.loads(args.studio_json)
            except json.JSONDecodeError as exc:
                raise ValueError("--studio-json must be a JSON object") from exc
            allowed = {"category", "lastActivity", "artifact", "criteria", "assessment", "attention", "research"}
            if not isinstance(data, dict) or set(data) - allowed:
                raise ValueError("studio JSON has unsupported fields")
            studio_dir = server.ROOT / "_local" / "studio"
            check_local()
            if studio_dir.is_symlink() or (studio_dir.exists() and not studio_dir.is_dir()):
                raise ValueError("unsafe studio directory")
            studio_dir.mkdir(parents=True, exist_ok=True)
            destination = studio_dir / (re.sub(r"[^\w.-]+", "_", project, flags=re.UNICODE) + ".json")
            if destination.is_symlink() or (destination.exists() and not destination.is_file()):
                raise ValueError("unsafe studio file")
            payload = {"name": project, **data}
            destination.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            print(f"studio card recorded for {project}")
            return 0
        if args.inbox:
            if not project or any((args.owner, args.parent, args.status, args.phase, args.task, args.reply_to, args.message, *quality_values.values(), *closure_values)):
                raise ValueError("--inbox requires --project and allows only optional --target")
            target = clean_text(args.target, "target", 160) if args.target else None
            rows = [x for x in load_feedback() if x["project"] == project and (target is None or x["target"] == target)]
            print(json.dumps(rows, ensure_ascii=False, indent=2))
            return 0
        if args.reply_to:
            if not project or not args.owner or not args.message or any((args.parent, args.status, args.phase, args.task, args.target, *quality_values.values(), *closure_values)):
                raise ValueError("reply requires --project, --owner, --reply-to, and --message")
            ident = clean_text(args.reply_to, "reply id", 120)
            parent = next((x for x in load_feedback() if x["id"] == ident), None)
            if parent is None or parent["project"] != project:
                raise ValueError("reply id does not match a known feedback item")
            message = clean_text(args.message, "message", server.MAX_MESSAGE)
            owner = clean_text(args.owner, "owner", 160)
            now = datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")
            append_record("replies.jsonl", {"project": parent["project"], "reply_to": ident,
                                              "owner": owner, "message": message, "at": now})
            print(f"reply recorded for {parent['project']} ({ident})")
            return 0
        if quality_values:
            if not project or not args.owner or any((args.parent, args.status, args.phase, args.task, args.target, args.reply_to, args.message, *closure_values)):
                raise ValueError("quality update requires --project, --owner, and one or more quality dimensions")
            checked_values = {}
            for field, raw_value in quality_values.items():
                value = clean_text(raw_value, field, quality.MAX_TEXT)
                if quality._text(value) is None:
                    raise ValueError(f"{field} must be a single line of plain text without URLs")
                checked_values[field] = value
            owner = clean_text(args.owner, "owner", 160)
            now = datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")
            for field, value in checked_values.items():
                append_record("quality.jsonl", {"project": project, "dimension": field, "text": value, "owner": owner, "at": now})
            print(f"{', '.join(checked_values)} recorded for {project}")
            return 0
        if not project or not args.owner or not args.status or not args.task:
            raise ValueError("report requires --project, --owner, --status, and --task")
        if args.phase == "done":
            if args.status != "stopped":
                raise ValueError("phase done requires --status stopped")
            if not all(closure_values):
                raise ValueError("phase done requires --outcome, --proof, and --limits. If any conclusion is still missing, continue the project with a non-done phase and report the next step")
        elif any(value is not None for value in closure_values):
            raise ValueError("--outcome, --proof, and --limits are only allowed with --phase done")
        owner = clean_text(args.owner, "owner", 160)
        parent = clean_text(args.parent, "parent", 160) if args.parent else ""
        task = clean_text(args.task, "task", server.MAX_MESSAGE)
        now = datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")
        record: dict[str, Any] = {"project": project, "owner": owner, "parent": parent,
                                  "task": task, "status": args.status, "at": now}
        if args.phase:
            record["phase"] = args.phase
            record.update(extra)
        if args.phase == "gpu":
            record.update(gpu)
        if args.phase == "done":
            record["outcome"] = clean_text(args.outcome, "outcome", server.MAX_MESSAGE)
            record["evidence"] = clean_text(args.proof, "evidence", server.MAX_MESSAGE)
            record["limits"] = clean_text(args.limits, "limits", server.MAX_MESSAGE)
        append_record("reports.jsonl", record)
        print(f"report recorded for {project}")
        return 0
    except (ValueError, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
