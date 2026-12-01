"""BRIDGELOG: gather-window stats from `bridge gather ...` log lines (stdin).

Usage: journalctl -u truenest-zalo-bridge -u truenest-wa-bridge --no-pager | python scripts/dev/bridge_gather_stats.py
The share "cut early if silence were S" counts batches whose largest inner gap is > S seconds
(they would have been split in two). Batches that were already split at 15 s are not visible.
"""
from __future__ import annotations

import re
import sys

LINE = re.compile(r"bridge gather ((?:\w+=\S+\s*)+)")


def parse(lines):
    out = []
    for ln in lines:
        m = LINE.search(ln)
        if not m:
            continue
        kv = dict(p.split("=", 1) for p in m.group(1).split())
        gaps = [int(g) for g in kv.get("gaps_ms", "-").split(",") if g.lstrip("-").isdigit()]
        out.append({"channel": kv.get("channel", "?"), "reason": kv.get("reason", "?"),
                    "photo_after_text": kv.get("photo_after_text") == "1", "gaps": gaps,
                    "max_gap": max(gaps) if gaps else 0})
    return out


def pct(sorted_vals, p):
    if not sorted_vals:
        return 0
    return sorted_vals[min(len(sorted_vals) - 1, int(round(p * (len(sorted_vals) - 1))))]


def report(batches) -> str:
    n = len(batches)
    if not n:
        return "batches=0"
    mg = sorted(b["max_gap"] for b in batches)
    res = [f"batches={n}",
           f"max_gap_ms p50={pct(mg, 0.5)} p90={pct(mg, 0.9)}",
           f"photo_after_text={100 * sum(b['photo_after_text'] for b in batches) / n:.1f}%"]
    for s in (8, 10, 12):
        cut = sum(1 for b in batches if b["max_gap"] > s * 1000)
        res.append(f"cut_early_if_silence_{s}s={100 * cut / n:.1f}% ({cut}/{n})")
    return "\n".join(res)


if __name__ == "__main__":
    print(report(parse(sys.stdin)))
