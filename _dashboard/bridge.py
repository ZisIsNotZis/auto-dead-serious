"""Retired relay. Only legacy receipt checks remain."""
import hashlib
import json
import os
import uuid
from contextlib import closing
from pathlib import Path

if __package__:
    from . import delivery, comments
else:
    import delivery, comments


def online(root, parent):
    return False


def dispatch(root, parent, receipt):
    return False


def reserved(root, token):
    return any(row.get("wake") == token for row in comments._read_jsonl(root / "_local" / "inbox.jsonl"))


def claim(root, receipt):
    local = root / "_local"
    if local.is_symlink() or str(uuid.UUID(receipt)) != receipt:
        return None
    rows = [r for r in comments._read_jsonl(local / "inbox.jsonl") if r.get("id") == receipt]
    if len(rows) != 1 or rows[0].get("status") != "unknown":
        return None
    row = rows[0]
    name = row["project"]
    if row.get("wake"):
        selected = delivery._wake_selection(root, name)
        if not selected or any(selected[1][k] != row.get(k) for k in ("target", "round", "wake")):
            return None
    elif not row.get("target") or not row.get("round") or not delivery._selection(
            root, name, row["target"], row["round"]):
        return None
    if (name, receipt) in comments._delivery_statuses(local):
        return None
    event = dict(project=name, id=receipt, target=row["target"])
    if not row.get("wake"):
        event["live"] = True
    elif event["target"] == "/root/studio_relay":
        if __package__:
            from . import routing
        else:
            import routing
        event["assign"] = routing.slot(name).split("/")[-1]
    # Fsync before releasing an event. An interrupted handoff never re-enters the queue.
    fd = os.open(local / "delivery.jsonl", os.O_APPEND | os.O_CREAT | os.O_WRONLY | os.O_NOFOLLOW | os.O_NONBLOCK, 0o600)
    with os.fdopen(fd, "a") as out:
        print(json.dumps(dict(event, status="relayed")), file=out)
        out.flush()
        os.fsync(out.fileno())
    return event


def failure(root, receipt, reason):
    """Record a failed handoff without retrying."""
    local = root / "_local"
    if local.is_symlink() or str(uuid.UUID(receipt)) != receipt:
        raise ValueError("invalid receipt")
    matches = [key for key,status in comments._delivery_statuses(local).items()
               if key[1] == receipt and status == "relayed"]
    if len(matches) != 1 or reason not in {"conflict","unavailable","uncertain"}:
        raise ValueError("unknown delivery or reason")
    fd = os.open(local / "delivery.jsonl", os.O_APPEND | os.O_WRONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, "a") as out:
        print(json.dumps(dict(id=receipt, project=matches[0][0], status=reason)), file=out)
        out.flush()
        os.fsync(out.fileno())


if __name__ == "__main__":
    raise SystemExit("Studio feedback is local only. The relay has been retired.")
