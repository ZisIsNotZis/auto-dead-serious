#!/usr/bin/env python3
"""VIBE INDEX 自检：覆盖 112 个项目对象、状态计数与分组一致、锚点可解析。

用法：python3 -B _tools/check_index.py
只读 INDEX.md（以及本机存在时的 FACT.md），不改任何文件。
"""
from __future__ import annotations

import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
INDEX = ROOT / "INDEX.md"
FACT = ROOT / "FACT.md"
EXPECTED_TOTAL = 112

STATUSES = [
    "Active", "Revisit", "Pending Development", "Ready for Human", "Fair Enough",
    "On Hold", "Research Concluded", "Utility / On Demand", "Historical", "Casual",
    "Private / Reference",
]
GROUP_STATUS = {"F": "Casual", "G": "Historical", "H": "Private / Reference"}


def parse_rows(text: str):
    """(section, key, status) per linked project row."""
    section = None
    rows = []
    for line in text.splitlines():
        m = re.match(r"^## ([A-I]) · ", line)
        if m:
            section = m.group(1)
            continue
        if line.startswith("## "):
            section = None
            continue
        if section and line.startswith("| ["):
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            km = re.search(r"FACT\.md#([^)]+)\)", cells[0])
            if not km:
                raise SystemExit(f"row without FACT link: {line[:60]}")
            key = km.group(1)
            status = next((c for c in cells if c in STATUSES), GROUP_STATUS.get(section))
            rows.append((section, key, status))
    return rows


def parse_summary(text: str):
    """status -> (count, [keys]) from the 按状态看 table."""
    out = {}
    for line in text.splitlines():
        m = re.match(r"^\| ([A-Z][A-Za-z /]+?) \| (\d+) \| (.+) \|$", line)
        if m and m.group(1) in STATUSES:
            keys = [k.strip() for k in m.group(3).split("、")]
            out[m.group(1)] = (int(m.group(2)), keys)
    return out


def main() -> int:
    text = INDEX.read_text(encoding="utf-8")
    errors = []

    rows = parse_rows(text)
    keys = [k for _, k, _ in rows]
    if len(keys) != EXPECTED_TOTAL:
        errors.append(f"rows = {len(keys)}, expected {EXPECTED_TOTAL}")
    dup = [k for k, n in Counter(keys).items() if n > 1]
    if dup:
        errors.append(f"duplicate keys: {dup}")

    summary = parse_summary(text)
    missing_status = [s for s in STATUSES if s not in summary]
    if missing_status:
        errors.append(f"status rows missing: {missing_status}")

    row_status = {}
    for _, k, s in rows:
        if s is None:
            errors.append(f"no status for {k}")
        row_status[k] = s

    for status, (count, skeys) in summary.items():
        if count != len(skeys):
            errors.append(f"{status}: count {count} != listed {len(skeys)}")
        if sorted(skeys) != sorted(set(skeys)):
            errors.append(f"{status}: duplicate keys in summary")
        got = sorted(k for k, s in row_status.items() if s == status)
        if sorted(skeys) != got:
            errors.append(f"{status}: summary != rows: only-summary={sorted(set(skeys)-set(got))} only-rows={sorted(set(got)-set(skeys))}")
    if set(row_status) != set(k for _, ks in summary.values() for k in ks):
        errors.append("summary keys != row keys")

    # 组内计数与标题一致
    for line in text.splitlines():
        m = re.match(r"^## ([A-I]) · .*（(\d+)）", line)
        if m:
            n = sum(1 for s, _, _ in rows if s == m.group(1))
            if n != int(m.group(2)):
                errors.append(f"section {m.group(1)}: heading says {m.group(2)}, rows = {n}")

    if FACT.exists():
        anchors = set(re.findall(r'<a id="([^"]+)"></a>', FACT.read_text(encoding="utf-8")))
        lost = sorted(set(keys) - anchors)
        extra = sorted(anchors - set(keys))
        if lost:
            errors.append(f"FACT.md lacks anchors: {lost}")
        if extra:
            errors.append(f"FACT.md has extra anchors: {extra}")
        fact_note = f"FACT.md anchors ok ({len(anchors)})"
    else:
        fact_note = "FACT.md not present locally (skipped)"

    if errors:
        for e in errors:
            print("FAIL:", e)
        return 1
    counts = " ".join(f"{s}={summary[s][0]}" for s in STATUSES)
    print(f"ok {len(rows)} rows · {counts} · {fact_note}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
