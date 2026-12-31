"""Studio API projections, version stamps, and change notification helpers."""
from __future__ import annotations
import hashlib, json, threading, time, re, logging
from pathlib import Path
from typing import Any
TRACKED = ("_local/studio-archive.json","_local/leisure.json", "_dashboard/AGENTS.md", "PROJECTS.md", "_local/map.json", "_local/wave.json", "_local/phase-evidence.json", "_local/dispositions.json", "_local/reviews.json", "_local/quality.json", "_local/quality.jsonl", "_local/inbox.jsonl", "_local/replies.jsonl", "_local/reports.jsonl", "_local/delivery.jsonl", "_local/studio", "_local/studio/art", "_local/portfolio/entries")
_PROJECT_CACHE: dict[str, tuple[float, list[tuple[Any, ...]]]] = {}
_PROJECT_LOCK = threading.Lock()
_PROJECT_TTL = 1.0

def _project_git_rows(root: Path) -> list[tuple[Any, ...]]:
    rows: list[tuple[Any, ...]] = []
    for marker in (root / "AGENTS.md",):
        try:
            st = marker.lstat()
            if not marker.is_symlink(): rows.append((marker.relative_to(root).as_posix(), st.st_mtime_ns, st.st_size))
        except OSError: pass
    try:
        text = (root / "PROJECTS.md").read_text(encoding="utf-8")
        names = []
        for line in text.splitlines():
            if not line.lstrip().startswith("|"): continue
            m = re.search(r"\[([^]]+)\]\((?:<)?([^)>]+)", line)
            if m:
                name = re.sub(r"[^A-Za-z0-9_.-]", "", m.group(1))
                if name not in {"", ".", ".."} and Path(name).name == name and not name.casefold().startswith("comp"): names.append(name)
        try:
            from . import handoff
        except ImportError:
            import handoff
        names.extend(handoff.read(root / "_local/map.json"))
        for name in dict.fromkeys(names):
            if not handoff.safe_name(name):
                continue
            record = handoff.receipt(name)
            rows.append((name, record))
            local = root / "_local/projects" / name / "AGENTS.md"
            if not local.is_symlink() and not local.parent.is_symlink() and local.is_file():
                st = local.lstat()
                rows.append((name, "local", st.st_mtime_ns, st.st_size))
            folder = handoff.workspace(root, name, record)
            if folder:
                for doc in ("AGENTS.md", "HANDOFF.md"):
                    try:
                        st = (folder / doc).lstat()
                        rows.append((name, doc, st.st_mtime_ns, st.st_size))
                    except OSError:
                        pass
    except OSError:
        pass
    return rows

def _cached_project_git_rows(root: Path) -> list[tuple[Any, ...]]:
    key = str(root.resolve(strict=False)); now = time.monotonic()
    with _PROJECT_LOCK:
        cached = _PROJECT_CACHE.get(key)
        if cached and now - cached[0] < _PROJECT_TTL: return cached[1]
    rows = _project_git_rows(root)
    with _PROJECT_LOCK: _PROJECT_CACHE[key] = (time.monotonic(), rows)
    return rows

def revision(root: Path) -> str:
    rows = []
    for rel in TRACKED:
        path = root / rel
        candidates = sorted(path.iterdir()) if path.is_dir() and not path.is_symlink() else [path]
        for item in candidates:
            try:
                if item.is_file() and not item.is_symlink() and (rel != "_local/studio" or item.suffix.casefold() in {".json", ".png", ".jpg", ".jpeg", ".webp", ".gif"}):
                    st = item.stat(); rows.append((item.relative_to(root).as_posix(), st.st_mtime_ns, st.st_size))
            except OSError: pass
    rows.extend(_cached_project_git_rows(root))

    return hashlib.sha256(json.dumps(rows,separators=(",",":")).encode()).hexdigest()[:20]

def portfolio(projects: list[dict[str, Any]], rev: str) -> dict[str, Any]:
    fields = ("name","handoff","url","section","result","resultSource","progress","gap","links","goal","comparison","state","lifecycle","stageLabel","phaseReason","participation","untested","owner","gpuWait","lastAttempt","schedulingIssue","phase","originLabel","upstream","successor","dispositionReason","dispositionSource","review","reviewHistory","quality","attention","activity","lastActivity","category","artifact","assessment")
    out=[]
    for p in projects:
        row={k:p[k] for k in fields if k in p}; a=row.get("activity")
        if p.get("stageLabel") == "已完成" and p.get("closure"):
            row["progress"] = row["result"] = p["closure"]["outcome"]
        row["lifecycle"] = p.get("lifecycle") or p.get("phase") or p.get("state") or "unknown"
        row["activity"]={"status":a.get("status","unknown")} if isinstance(a,dict) else {"status":"unknown"}
        out.append(row)
    import os, resource
    usage = resource.getrusage(resource.RUSAGE_SELF)
    metrics = {"localLoad": [round(n, 2) for n in os.getloadavg()], "cores": os.cpu_count(),
               "studioCPU": round(usage.ru_utime + usage.ru_stime, 2),
               "peakMiB": round(usage.ru_maxrss / 1024), "sample": int(time.time())}
    return {"projects":out,"revision":rev,"metrics":metrics}
class SnapshotCache:
    """Publish complete snapshots atomically and refresh changed inputs off-thread."""
    def __init__(self):
        self.lock = threading.RLock()
        self.condition = threading.Condition(self.lock)
        self.stamp = ""
        self.payload = None
        self.refreshing = False
        self.generation = 0
        self.monitoring = False
        self._monitor_stop = threading.Event()

    def _load(self, root: Path, loader, generation: int) -> None:
        for _attempt in range(3):
            try:
                stamp = revision(root)
                payload = loader()
                after = revision(root)
            except Exception as exc:
                # Preserve the last complete projection. Never leave refreshing
                # latched if either revision scan fails before/after a load.
                logging.warning("Studio snapshot retry (%s)", type(exc).__name__)
                payload = None
            # A changing Codex turn must not starve the initial project list.
            # Keep the earlier stamp so the monitor schedules a follow-up.
            if payload is not None and (stamp == after or self.monitoring):
                with self.lock:
                    if generation == self.generation:
                        self.payload = payload
                        self.stamp = stamp
                        self.refreshing = False
                        self.condition.notify_all()
                return
            time.sleep(0.05)
        with self.lock:
            if generation == self.generation: self.refreshing = False
            self.condition.notify_all()

    def warm(self, root: Path, loader) -> None:
        with self.lock:
            if self.payload is not None or self.refreshing: return
            self.refreshing = True; self.generation += 1; generation = self.generation
        threading.Thread(target=self._load, args=(root, loader, generation), daemon=True,
                         name="vibe-studio-snapshot-warm").start()

    def start_monitor(self, root: Path, loader, interval: float = 0.5) -> None:
        with self.lock:
            if self.monitoring: return
            self.monitoring = True
            self._monitor_stop.clear()
        def run():
            while not self._monitor_stop.wait(interval):
                try:
                    current = revision(root)
                except Exception as exc:
                    # Transient WSL directory reads must not kill the sole watcher.
                    logging.warning("Studio monitor retry (%s)", type(exc).__name__)
                    continue
                with self.lock:
                    if current == self.stamp or self.refreshing: continue
                    self.refreshing = True; self.generation += 1; generation = self.generation
                # This is already a background worker. Reuse it during memory pressure.
                self._load(root, loader, generation)
        threading.Thread(target=run, daemon=True, name="vibe-studio-snapshot-monitor").start()

    def stop_monitor(self) -> None:
        self._monitor_stop.set()
        with self.lock: self.monitoring = False

    def invalidate(self):
        # Explicit writes clear the published card so the next reader waits for a
        # complete post-write projection instead of seeing stale comments/reviews.
        with self.lock:
            self.payload = None; self.stamp = ""; self.generation += 1; self.refreshing = False
            self.condition.notify_all()

    def get(self, root: Path, loader, *, fresh: bool = False):
        with self.lock:
            if self.monitoring and self.payload is not None and not fresh:
                return self.payload, self.stamp
        current = revision(root)
        with self.lock:
            if self.payload is not None:
                payload, published = self.payload, self.stamp
                if current != self.stamp and not self.refreshing:
                    self.refreshing = True; self.generation += 1; generation = self.generation
                    threading.Thread(target=self._load, args=(root, loader, generation), daemon=True,
                                     name="vibe-studio-snapshot-refresh").start()
                if fresh and current != published:
                    self.condition.wait_for(lambda: self.stamp == current or not self.refreshing, timeout=10.0)
                    if self.payload is not None: return self.payload, self.stamp
                return payload, published
            if not self.refreshing:
                self.refreshing = True; self.generation += 1; generation = self.generation
                cold = True
            else:
                cold = False; generation = self.generation
        if cold:
            self._load(root, loader, generation)
        else:
            # A first snapshot or explicit write is being projected. Wait for an
            # atomic complete card, never return pre-write comments or reviews.
            with self.condition:
                self.condition.wait_for(lambda: self.payload is not None or not self.refreshing, timeout=10.0)
        with self.lock:
            if self.payload is None: return {"projects": [], "wave": {}, "updated": ""}, revision(root)
            return self.payload, self.stamp

def stream_events(handler, root: Path, initial: str, snapshot: SnapshotCache, loader) -> None:
    _, current = snapshot.get(root, loader)
    handler.send_response(200); handler.send_header("Content-Type","text/event-stream; charset=utf-8"); handler.send_header("Cache-Control","no-cache, no-transform"); handler.send_header("X-Accel-Buffering","no"); handler.send_header("Connection","keep-alive"); handler.end_headers()
    sent=initial
    try:
        if sent != current:
            handler.wfile.write(f'id: {current}\nevent: revision\ndata: {{"revision":"{current}"}}\n\n'.encode()); handler.wfile.flush(); sent=current
        while True:
            time.sleep(0.5)
            _, newer = snapshot.get(root, loader)
            if newer != sent:
                handler.wfile.write(f'id: {newer}\nevent: revision\ndata: {{"revision":"{newer}"}}\n\n'.encode()); handler.wfile.flush(); sent=newer
            else: handler.wfile.write(b": keepalive\n\n"); handler.wfile.flush()
    except (BrokenPipeError,ConnectionResetError,OSError): return
