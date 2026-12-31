"""Evidence-based lifecycle, independent from an agent's end of turn."""
import json
import hashlib

if __package__:
    from .comments import _read_jsonl, SECRET_RE
else:
    from comments import _read_jsonl, SECRET_RE

PHASES = {"unconfirmed": "unknown", "ready": "queued", "blocked": "queued", "unmet": "queued", "gpu": "gpu", "decision": "decision",
          "review": "queued", "queued": "queued", "done": "done", "paused": "paused"}
DISPOSITIONS = {"replaced", "historical", "retired", "investigate", "upstream", "impossible"}


def _read_dispositions(root):
    local = root / "_local"
    path = local / "dispositions.json"
    if local.is_symlink() or path.is_symlink() or not path.is_file():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def _safe_text(value, limit=500):
    return value.strip()[:limit] if isinstance(value, str) and not SECRET_RE.search(value) else ""


GPU_FIELDS = ("gpuHolder", "resumeTrigger", "resumeMechanism")


def gpu_evidence(record):
    evidence = {}
    for field in GPU_FIELDS:
        value = _safe_text(record.get(field), 501)
        if (not value or len(value) > 500 or any(ord(c) < 32 for c in value)
                or value.casefold() in {"none", "unknown", "tbd", "n/a", "无", "待定", "未知", "待核实", "未安排", "-"}):
            return {}
        evidence[field] = value
    return evidence


def _closure_is_complete(record):
    if not isinstance(record, dict):
        return False
    for key in ("outcome", "evidence", "limits"):
        value = record.get(key)
        if not isinstance(value, str) or not value.strip() or len(value) > 4000 or SECRET_RE.search(value):
            return False
        if any(ord(ch) < 32 and ch not in "\r\n\t" for ch in value):
            return False
    return True


def enrich(root, projects, wave):
    path = root / "_local" / "phase-evidence.json"
    evidence = {}
    if not path.parent.is_symlink() and not path.is_symlink() and path.is_file():
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                evidence = data
        except (ValueError, OSError):
            pass
    reports, attempts = {}, {}
    for r in [] if path.parent.is_symlink() else _read_jsonl(path.with_name("reports.jsonl")):
        name, phase = r.get("project"), r.get("phase")
        if not isinstance(name, str) or not isinstance(phase, str) or phase not in PHASES:
            continue
        reports[name] = r
        if phase in {"blocked", "unmet"}:
            attempts[name] = r
        elif phase == "done" and _closure_is_complete(r):
            attempts.pop(name, None)
    dispositions = _read_dispositions(root)
    leisure_file = path.with_name("leisure.json")
    leisure = []
    if not path.parent.is_symlink() and not leisure_file.is_symlink() and leisure_file.is_file():
        try:
            raw = json.loads(leisure_file.read_text(encoding="utf-8"))
            leisure = raw if isinstance(raw, list) else []
        except (ValueError, OSError):
            pass
    for project in projects:
        name = project["name"]
        project["leisure"] = name in leisure
        project.pop("closure", None)
        item = evidence.get(name, {})
        if not isinstance(item, dict):
            item = {}
        if name in reports:
            r = reports[name]
            item = {**r, "reason": r.get("task")}
        if item.get("phase") == "done" and not _closure_is_complete(item):
            item = {"phase": "ready", "reason": "结案依据不完整，团队继续推进并补齐目标结论、证据入口或限制说明"}
        phase = PHASES.get(str(item.get("phase")), "unknown")
        reason = _safe_text(item.get("reason"), 4000)
        project.pop("gpuWait", None)
        gpu = gpu_evidence(item) if phase == "gpu" else {}
        if phase == "gpu" and (not gpu or item.get("status", "waiting") != "waiting"):
            phase, reason = "queued", "缺少本机 GPU 占用、释放条件或自动续跑依据。" + reason
        ask = reason if phase == "decision" else _safe_text(item.get("ask"))
        if phase == "decision":
            phase, reason = "queued", "旧报告未单独记录项目结论，需核对交付证据。"
        project.pop("lastAttempt", None)
        attempt = attempts.get(name, item if item.get("phase") in {"blocked", "unmet"} else {})
        if attempt and phase != "done" and not project["leisure"]:
            facts = {k: _safe_text(attempt.get(k), 4000) for k in ("outcome", "evidence", "limits")}
            facts["outcome"] = facts["outcome"] or _safe_text(attempt.get("task") or attempt.get("reason"))
            if any(facts.values()):
                project["lastAttempt"] = facts
        if phase == "paused" and not reason:
            phase, reason = "unknown", "缺少整项停止的依据，需核实。"
        if phase == "paused":
            phase = "historical"
        # A live turn changes the activity badge, not the latest verified answer.
        # Project data, graph generation and the compact portfolio share this value.
        project.pop("resultSource", None)
        project.pop("progress", None)
        if phase == "done":
            project["result"] = project["progress"] = item["outcome"].strip()
            project["resultSource"] = "outcome"
            if isinstance(project.get("overlay"), dict):
                project["overlay"].pop("result", None)
        signal = project["activity"]["status"]
        if project["leisure"] and phase != "done":
            phase, reason = "historical", "按用户指定范围保留成果和历史，不再主动推进。"
        elif signal == "running" and not project["leisure"]:
            phase, reason = "running", ""
        # Agent end-of-turn is not a project review state. No activity and
        # incomplete/legacy review evidence remain queued for team execution.
        project["lifecycle"] = phase
        project["phaseReason"] = reason
        if phase == "gpu":
            project["gpuWait"] = gpu
        if phase == "done":
            project["closure"] = {k:item[k] for k in ("outcome", "evidence", "limits")}
        disposition = dispositions.get(name, {})
        if not isinstance(disposition, dict):
            disposition = {}
        kind = disposition.get("kind")
        if kind not in DISPOSITIONS:
            kind = ""
        successor = _safe_text(disposition.get("successor"), 200)
        upstream = _safe_text(disposition.get("upstream"), 500)
        disposition_reason = _safe_text(disposition.get("reason"))
        disposition_source = _safe_text(disposition.get("source"), 1000)
        project["originLabel"] = "上游派生" if upstream else ""
        project["upstream"] = upstream
        project["successor"] = successor
        project["dispositionReason"] = disposition_reason
        project["dispositionSource"] = disposition_source
        project["stageLabel"] = stage_label(project, kind=kind, successor=successor,
                                             disposition_reason=disposition_reason,
                                             disposition_source=disposition_source)
        project.pop("feedbackVersion", None)
        project.pop("participation", None)
        project.pop("untested", None)
        if project["stageLabel"] == "历史资料" and kind == "historical":
            project["lifecycle"] = "historical"
            project["phaseReason"] = disposition_reason or (reason if phase == "historical" else "历史资料")
            project.pop("gpuWait", None)
            project.pop("lastAttempt", None)
        if not project["leisure"] and project["stageLabel"] not in {"历史资料", "已替代", "已退役", "已证不可行"} and kind not in {"historical", "retired", "replaced", "impossible"}:
            if ask:
                project["participation"] = ask
            if _safe_text(item.get("untested")):
                project["untested"] = _safe_text(item["untested"])
            project["feedbackVersion"] = hashlib.sha256(json.dumps(item, sort_keys=True).encode()).hexdigest()
        project["schedulingIssue"] = project["stageLabel"] in {"待执行", "待调查"}


def stage_label(project, *, kind="", successor="", disposition_reason="", disposition_source=""):
    phase = project["lifecycle"]
    signal = project.get("activity", {}).get("status")
    if not project.get("leisure") and (signal == "running" or phase == "running"):
        return "执行中"
    # Explicit terminal dispositions are separate from runtime progress.
    if kind == "replaced" and successor:
        return "已替代"
    if kind == "retired" and disposition_reason:
        return "已退役"
    if kind == "impossible" and disposition_reason and disposition_source:
        return "已证不可行"
    if kind == "historical" or phase in {"paused", "historical"}:
        return "历史资料"
    if kind == "investigate" and phase in {"unknown", "queued"}:
        return "待调查"
    return {"unknown": "待调查", "review": "待执行", "queued": "待执行",
            "running": "执行中", "unmet": "待执行", "blocked": "待执行", "gpu": "等待 GPU", "decision": "待执行", "done": "已完成"}.get(phase, "待调查")
