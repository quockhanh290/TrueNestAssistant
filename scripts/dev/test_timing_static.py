"""Phan nhom tinh 950 tep theo thoi gian VPS 15/11 (CHI DOC)."""
import csv
import re
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_timing_report as r  # noqa: E402

RES = r"D:\TrueNest\TrueNestAssistant\backups\vps-test-results-2026-11-15\res_pkg.txt"
out = Path(".coord/test-timing-2026-11-15")
out.mkdir(parents=True, exist_ok=True)
rows = []
for l in open(RES, encoding="utf-8", errors="replace"):
    m = re.match(r"^(\S+)\s+(\S+\.py)\s+(\d+)s :: (.*)", l)
    if m:
        t = re.search(r" in ([0-9.]+)s", m.group(4))
        rows.append((m.group(2), int(m.group(3)), float(t.group(1)) if t else None))
agg = defaultdict(lambda: [0, 0.0, 0.0])
fl = defaultdict(lambda: [0, 0.0])
w = csv.writer(open(out / "static_flags_baseline.csv", "w", newline="", encoding="utf-8"))
w.writerow(["file", "baseline_wall_s", "baseline_pytest_s", "group", "flags"])
for f, s, p in rows:
    c = r.classify(".", f)
    g = r.group_of(c)
    agg[g][0] += 1
    agg[g][1] += s
    agg[g][2] += p or 0
    for k, v in c.items():
        if v:
            fl[k][0] += 1
            fl[k][1] += s
    w.writerow([f, s, p, g, "|".join(k for k, v in c.items() if v)])
tot = sum(s for _, s, _ in rows)
print("tong h", round(tot / 3600, 2))
for g, (n, s, p) in sorted(agg.items(), key=lambda x: -x[1][1]):
    print("NHOM", g, n, "tep", round(s / 3600, 2), "h", round(100 * s / tot, 1), "%")
for k, (n, s) in fl.items():
    print("CO(chong lan)", k, n, "tep", round(s / 3600, 2), "h", round(100 * s / tot, 1), "%")
