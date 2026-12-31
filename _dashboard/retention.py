"""Conservative, offline restoration of explicitly verified Git commits."""
from __future__ import annotations

import json
import os
from pathlib import Path
import re
import shutil
import stat
import subprocess
from typing import Any


_PROJECT = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,79}\Z")
_OWNER = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,79}\Z")
_COMMIT = re.compile(r"(?:[0-9a-f]{40}|[0-9a-f]{64})\Z")


class RetentionError(RuntimeError):
    """A requested restoration did not meet the local safety checks."""


def _read_json(path: Path) -> Any:
    if path.is_symlink() or not path.is_file():
        raise RetentionError(f"Required evidence is missing or unsafe: {path.name}")
    try:
        with path.open("r", encoding="utf-8") as stream:
            return json.load(stream)
    except (OSError, ValueError) as exc:
        raise RetentionError(f"Could not read evidence: {path.name}") from exc


def _safe_component_path(path: Path) -> bool:
    """Reject symlinks in any existing component, including the leaf."""
    absolute = path.expanduser().absolute()
    current = Path(absolute.anchor)
    for part in absolute.parts[1:]:
        current = current / part
        try:
            if current.is_symlink():
                return False
        except OSError:
            return False
    return True


def _canonical_url(value: str) -> str:
    return value[:-4] if value.endswith(".git") else value


def recovery_metadata(project: str, owner: str, local_root: str | os.PathLike[str] | None = None) -> dict[str, Any]:
    """Return evidence and eligibility without touching a Git worktree.

    Metadata alone never authorizes a restore. The caller must also supply an
    existing local repository and a fresh, absent destination to ``restore``.
    """
    root = Path(local_root) if local_root is not None else Path(__file__).resolve().parent.parent
    result: dict[str, Any] = {"project": project, "owner": owner, "eligible": False, "reasons": []}
    if not _PROJECT.fullmatch(project or "") or project.lower().startswith("comp"):
        result["reasons"].append("invalid or excluded project name")
        return result
    if not _OWNER.fullmatch(owner or ""):
        result["reasons"].append("invalid owner name")
        return result
    local = root / "_local"
    if not _safe_component_path(local) or not _safe_component_path(local / "git-retained.json"):
        result["reasons"].append("retention evidence path is unsafe")
        return result
    try:
        retained = _read_json(local / "git-retained.json")
        verified = _read_json(local / f"git-verified-{project}.json")
        wave = _read_json(local / "wave.json")
    except RetentionError as exc:
        result["reasons"].append(str(exc))
        return result
    if not isinstance(retained, dict):
        result["reasons"].append("retention evidence is malformed")
    if not isinstance(verified, dict) or verified.get("project") != project:
        result["reasons"].append("verified record does not identify this project")
        return result
    commit = verified.get("commit")
    url = verified.get("url")
    if not isinstance(commit, str) or not _COMMIT.fullmatch(commit):
        result["reasons"].append("verified commit is malformed")
    account = retained.get("account") if isinstance(retained, dict) else None
    if not isinstance(account, str) or not _OWNER.fullmatch(account):
        result["reasons"].append("retention account is unconfirmed")
    expected_prefix = f"https://github.com/{account}/{project}/tree/"
    if not isinstance(url, str) or not isinstance(commit, str) or url != expected_prefix + commit:
        result["reasons"].append("verified URL does not bind project and commit")
    deliveries = retained.get("deliveries", {}) if isinstance(retained, dict) else {}
    delivery = deliveries.get(project) if isinstance(deliveries, dict) else None
    if delivery is not None and (not isinstance(delivery, dict) or delivery.get("commit") != commit or delivery.get("url") != url or delivery.get("project") != project):
        result["reasons"].append("retained delivery record conflicts with verified record")
    projects = wave.get("projects", {}) if isinstance(wave, dict) else {}
    assignment = projects.get(project) if isinstance(projects, dict) else None
    if not isinstance(assignment, dict) or assignment.get("owner") not in (owner, "/root/"+owner):
        result["reasons"].append("trusted owner assignment does not match")
    elif any(alias not in (owner, "/root/"+owner) for alias in assignment.get("owners", [])):
        result["reasons"].append("conflicting owner assignments")
    result.update({"commit": commit, "url": url, "branch": verified.get("branch"), "evidence": ["git-retained.json", f"git-verified-{project}.json", "wave.json"]})
    result["eligible"] = not result["reasons"]
    return result


def _git(args: list[str], *, cwd: Path | None = None) -> str:
    env = {k:v for k,v in os.environ.items() if not k.startswith("GIT_")}
    env.update(GIT_CONFIG_GLOBAL=os.devnull,GIT_CONFIG_NOSYSTEM="1",GIT_NO_REPLACE_OBJECTS="1")
    env["GIT_CONFIG_COUNT"] = "1"
    env["GIT_CONFIG_KEY_0"] = "core.hooksPath"
    env["GIT_CONFIG_VALUE_0"] = os.devnull
    env["GIT_TERMINAL_PROMPT"] = "0"
    try:
        proc = subprocess.run(["git", *args], cwd=cwd, env=env, text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=60, check=False)
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise RetentionError("Local Git operation failed or timed out") from exc
    if proc.returncode:
        raise RetentionError("Local Git operation failed")
    return proc.stdout.strip()


def restore(project: str, owner: str, source: str | os.PathLike[str], local_root: str | os.PathLike[str] | None = None, home: str | os.PathLike[str] | None = None) -> dict[str, Any]:
    """Restore one verified commit offline into a new private directory.

    ``source`` must already contain the commit and have the matching origin.
    The destination is fixed under ``~/.local/share/vibe-studio``. This
    function never fetches, pushes, or modifies the source repository.
    """
    meta = recovery_metadata(project, owner, local_root)
    if not meta["eligible"]:
        raise RetentionError("Restoration not authorized by current evidence: " + "; ".join(meta["reasons"]))
    src = Path(source).expanduser().absolute()
    if ".." in src.parts or (len(src.parts)>3 and tuple(part.lower() for part in src.parts[1:3]) == ("mnt","d") and src.parts[3].lower().startswith("comp")):
        raise RetentionError("Invalid source path")
    home_dir = Path(home).expanduser().absolute() if home is not None else Path.home()
    dst = home_dir / ".local" / "share" / "vibe-studio" / project
    if not _safe_component_path(src) or not _safe_component_path(dst):
        raise RetentionError("Source or destination path contains a symbolic link")
    if not src.is_dir():
        raise RetentionError("Source must be an existing local repository")
    root = Path(local_root) if local_root is not None else Path(__file__).resolve().parent.parent
    map_path = root / "_local" / "map.json"
    if not _safe_component_path(map_path):
        raise RetentionError("Project map path is unsafe")
    try:
        project_map = _read_json(map_path)
    except RetentionError as exc:
        raise RetentionError("Project map is unavailable") from exc
    mapped = project_map.get(project) if isinstance(project_map, dict) else None
    mapped_path = mapped.get("path") if isinstance(mapped, dict) else None
    if mapped_path and (not isinstance(mapped_path, str) or not Path(mapped_path).is_absolute()
                        or re.match(r"^/mnt/d/comp", mapped_path, re.I)):
        raise RetentionError("Invalid registered worktree")
    if (root / project).exists() or (root / project).is_symlink() or (mapped_path and Path(mapped_path).exists()):
        raise RetentionError("A project worktree already exists")
    base = dst.parent
    if not base.exists():
        base.mkdir(mode=0o700, parents=True)
    if not _safe_component_path(base) or not base.is_dir():
        raise RetentionError("Private restore directory is unsafe")
    if dst.exists():
        raise RetentionError("Destination already exists")
    # A private parent prevents another user from reading or replacing the restored tree.
    parent_mode = stat.S_IMODE(base.stat().st_mode)
    if parent_mode & 0o077:
        raise RetentionError("Destination parent is not private")
    if (src / ".git").is_symlink():
        raise RetentionError("Source Git metadata is a symbolic link")
    top = Path(_git(["-C", str(src), "rev-parse", "--show-toplevel"]))
    if top != src:
        raise RetentionError("Source must name the repository root directly")
    origin = _git(["-C", str(src), "remote", "get-url", "origin"])
    expected = _canonical_url(meta["url"].rsplit("/tree/", 1)[0])
    if _canonical_url(origin) != expected:
        raise RetentionError("Source origin does not match the verified project")
    _git(["-C", str(src), "cat-file", "-e", meta["commit"] + "^{commit}"])
    # Reserve the exact leaf atomically. A simultaneous caller will fail here.
    try:
        dst.mkdir(mode=0o700)
    except FileExistsError as exc:
        raise RetentionError("Destination already exists or was claimed concurrently") from exc
    try:
        _git(["clone", "--local", "--no-hardlinks", "--no-checkout", "--", str(src), str(dst)])
        _git(["remote", "set-url", "origin", expected+".git"], cwd=dst)
        _git(["checkout", "--detach", meta["commit"]], cwd=dst)
        actual = _git(["rev-parse", "HEAD"], cwd=dst)
        if actual != meta["commit"]:
            raise RetentionError("Restored commit did not match verified evidence")
        # Ensure restored files are private even if source defaults were broader.
        os.chmod(dst, 0o700)
    except Exception:
        shutil.rmtree(dst, ignore_errors=True)
        raise
    return {"project": project, "owner": owner, "commit": actual, "destination": str(dst), "offline": True, "source_modified": False}


if __name__ == "__main__":
    raise SystemExit("Studio does not restore workspaces. See WORKSPACE.md for independent checkout.")
