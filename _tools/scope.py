#!/usr/bin/env python3
"""Check VIBE's own index without opening any sibling projects."""
import argparse
from pathlib import Path
import re
import subprocess

HERE = Path(__file__).resolve().parents[1]
PAGES = ("PROJECTS.md", "README.md", "README.zh-CN.md", "WORKSPACE.md")


def check(root):
    errors = []
    staged = subprocess.check_output(["git", "ls-files", "--stage", "-z"], cwd=root)
    for entry in staged.split(b"\0"):
        if entry.startswith(b"160000 ") or entry.endswith(b"\t.gitmodules"):
            errors.append("Unexpected nested repository entry in VIBE")
    if (root / ".gitmodules").exists():
        errors.append("Unexpected .gitmodules in VIBE")
    for name in PAGES:
        text = (root / name).read_text(encoding="utf-8")
        for target in re.findall(r"\]\(([^)]+)\)", text):
            if target.startswith(("https://", "http://", "#")):
                continue
            path = Path(target.split("#")[0])
            if (path.is_absolute() or ".." in path.parts or not path.parts
                    or path.parts[0].lower().startswith("comp") or path.parts[0] == "_local"
                    or (len(path.parts) > 1 and path.parts[0] not in {"_docs", "_dashboard"})
                    or not (root / path).is_file()):
                errors.append(f"{name}: invalid VIBE link {target}")
    return errors


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    parser.parse_args()
    errors = check(HERE)
    if errors:
        raise SystemExit("\n".join(errors))
    print("OK: independent repositories and local documentation links")
