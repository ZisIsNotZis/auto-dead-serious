"""List local, unanswered Studio decisions. No delivery or execution."""
import json
from pathlib import Path
if __package__:
    from . import comments, phases
else:
    import comments, phases

PREFIX = "[Studio 决定] "

def pending(root):
    local = root / "_local"
    if local.is_symlink():
        return []
    names = {r["project"] for r in comments._read_jsonl(local / "inbox.jsonl")
             if isinstance(r.get("project"), str) and not r["project"].casefold().startswith("comp")
             and isinstance(r.get("context"), str) and r["context"].startswith(PREFIX)}
    if not names:
        return []
    leisure = local / "leisure.json"
    excluded = set(json.loads(leisure.read_text())) if leisure.is_file() and not leisure.is_symlink() else set()
    projects = [{"name": n, "activity": {"status":"unknown"}} for n in sorted(names-excluded)]
    comments.enrich(root, projects)
    phases.enrich(root, projects, {})
    result = []
    for project in projects:
        if not project.get("participation"):
            continue
        question = project["participation"].strip()
        expected = (PREFIX + question)[:500].rstrip()
        seen = set()
        answers = []
        for entry in project.get("comments", []):
            if (entry.get("context") != expected or entry["status"] != "local"
                    or entry["target"] or entry["round"] or entry["id"] in seen):
                continue
            seen.add(entry["id"])
            if entry["replies"]:
                answers.clear()
                continue
            answers.append({k:entry[k] for k in ("id","message","at")})
        if answers:
            result.append({"project":project["name"],"question":question,"answers":answers})
    return result

if __name__ == "__main__":
    print(json.dumps(pending(Path(__file__).resolve().parents[1]), ensure_ascii=False, indent=2))
