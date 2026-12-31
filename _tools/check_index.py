#!/usr/bin/env python3
"""VIBE INDEX 自检：覆盖 112 个项目对象、状态计数与分组一致、锚点可解析。

用法：
  python3 -B _tools/check_index.py         只读检查
  python3 -B _tools/check_index.py --fix   先按各项目行的状态重写「按状态看」表，再检查

「按状态看」表（数量 + 项目列表）由各项目行的状态列生成，不是独立事实：
改完某行的状态后跑一次 --fix 即可，不需要手改计数。
只读 INDEX.md（以及本机存在时的 FACT.md），不改其他文件。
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
            keys = [] if m.group(3) == "—" else [k.strip() for k in m.group(3).split("、")]
            out[m.group(1)] = (int(m.group(2)), keys)
    return out


def render_summary(rows) -> str:
    lines = ["| 状态 | 数量 | 项目 |", "|---|---:|---|"]
    for s in STATUSES:
        keys = [k for _, k, st in rows if st == s]
        lines.append(f"| {s} | {len(keys)} | {'、'.join(keys) if keys else '—'} |")
    return "\n".join(lines)


def fix(text: str, rows) -> str:
    table = render_summary(rows)
    pat = re.compile(r"(## 按状态看\n\n)(\| 状态 \| 数量 \| 项目 \|\n\|---\|---:\|---\|\n.*?)(\n\n合计)", re.S)
    if not pat.search(text):
        raise SystemExit("cannot locate 按状态看 table")
    return pat.sub(lambda m: m.group(1) + table + m.group(3), text, count=1)


def main() -> int:
    do_fix = "--fix" in sys.argv[1:]
    text = INDEX.read_text(encoding="utf-8")
    rows = parse_rows(text)
    if do_fix:
        new = fix(text, rows)
        if new != text:
            INDEX.write_text(new, encoding="utf-8")
            text = new
            print("fixed 按状态看 table")
    errors = []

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
