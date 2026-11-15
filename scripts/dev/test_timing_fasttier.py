"""Chon tang nhanh (CHI DOC) tu ket qua VPS 15/11 + phan loai tinh: moi mien <= 70 s trong tien trinh pytest."""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_timing_report as r  # noqa: E402

RES = r"D:\TrueNest\TrueNestAssistant\backups\vps-test-results-2026-11-15\res_pkg.txt"
OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(".coord/test-timing-2026-11-15/fast_tier_files.txt")
BUDGET = 70
rows = []
for l in open(RES, encoding="utf-8", errors="replace"):
    m = re.match(r"^(\S+)\s+(\S+\.py)\s+(\d+)s :: (.*)", l)
    if not m or not l.startswith("xanh"):
        continue
    t = re.search(r" in ([0-9.]+)s", m.group(4))
    n = re.search(r"(\d+) passed", m.group(4))
    if t and n:
        rows.append((m.group(2), float(t.group(1)), int(n.group(1))))
DOM = {
    "bot_moi_gioi": r"bot|broker|menu|intake|parser|listing|post|paste|photo|deal|price|forward|dedup|send|reminder|template",
    "bot_khach": r"renter|clientbot|client_bot|sale|shortlist|compare|viewing|cb[23]|request",
    "mini_app": r"webapp|v2|share|static|page|route|auth|hub",
    "api": r"api|server|backend|initdata|health|endpoint",
}
sel = {d: [] for d in DOM}
used = set()
for d, pat in DOM.items():
    c = []
    for f, s, n in rows:
        if f in used or not re.search(pat, f.lower()) or s > 12 or n < 3:
            continue
        fl = r.classify(".", f)
        if fl["browser"] or fl["subproc"]:
            continue
        c.append((f, s, n))
    c.sort(key=lambda x: -(x[2] / max(x[1], 1)))
    tot = 0.0
    for f, s, n in c:
        if tot + s > BUDGET:
            continue
        sel[d].append((f, s, n))
        used.add(f)
        tot += s
    print(d, len(sel[d]), round(tot, 1), sum(x[2] for x in sel[d]))
allsel = [x for d in sel for x in sel[d]]
print("TONG tep", len(allsel), "giay trong tien trinh", round(sum(x[1] for x in allsel), 1), "test", sum(x[2] for x in allsel))
OUT.parent.mkdir(parents=True, exist_ok=True)
with open(OUT, "w", encoding="utf-8") as fh:
    for d in sel:
        for f, s, n in sel[d]:
            fh.write(f"{f}  # {d} {s}s {n}tests\n")
