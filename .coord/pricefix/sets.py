"""PRICEFIX gate helper: which RID posts belong to each of the five bug sets, computed on a tree.
  python sets.py <tree> <out.json>        run it on the START tree (before any fix); ids are saved
The sets are defined by the text and the OLD parser only, so they stay fixed while the fix is written.
Read only: rental.db is opened with mode=ro, AI off, no network, no key.
Sets (spec.md): G guard, U usd_over_written_vnd, L under_1_5m, B badge (see questions.md Q4), S street_is_area.
"""
import importlib.util
import json
import os
import re
import sqlite3
import sys
import tempfile

DB = "D:/RentInDanang/rental-leads/rental.db"
tree = os.path.abspath(sys.argv[1])
out = sys.argv[2]
os.environ.update(BOT_DB_PATH=os.path.join(tempfile.mkdtemp(prefix="pfsets_"), "b.db"), LISTING_AI="0",
                  ANTHROPIC_API_KEY="", PYTHONUTF8="1")
sys.path.insert(0, tree)
os.chdir(tree)
sys.stdout.reconfigure(encoding="utf-8")
import parser as P  # noqa: E402

src = open(os.path.join(tree, "parser.py"), encoding="utf-8").read()
GUARD = '    if (re.search(r"(?:/|per\s+)(?:night|day|week)'
assert GUARD in src, "guard line not found: the tree is not the start tree"
ng_path = os.path.join(tempfile.mkdtemp(prefix="pfng_"), "parser_ng.py")
open(ng_path, "w", encoding="utf-8").write(src.replace(GUARD, GUARD.replace("if (", "if False and (", 1), 1))
spec = importlib.util.spec_from_file_location("parser_ng", ng_path)
NG = importlib.util.module_from_spec(spec)
spec.loader.exec_module(NG)

AMT_UNIT = re.compile(r"(?:\d\s*(?:k|tr|m|mil|million|triệu|trieu|vnd|vnđ|đ|₫|usd|\$)?|[$₫]\s*\d[\d.,]*)"
                      r"\s*(?:/|per\s+|a\s+)(?:night|day|week)")
USD = re.compile(r"\$\s*(\d[\d,.]*)|(\d[\d,.]*)\s*usd\b", re.I)
BADGE = re.compile(r"(?:₫|đ|vnd)\s*\d[\d.,]*\s*[-–—]\s*\d[\d.,]*", re.I)
AREA = {"hai chau", "thanh khe", "son tra", "ngu hanh son", "lien chieu", "cam le", "hoa vang", "hoi an"}
EXPLICIT_STREET = re.compile(r"ngu hanh son\s+(?:street|st\b|road|rd\b)|duong\s+ngu hanh son|(?:^|\s)\d+\s+ngu hanh son")

con = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
rows = [(r[0], r[1] or "") for r in con.execute("select id, full_text from listings order by id")]
sets = {k: [] for k in ("G", "U", "L", "B", "S", "S_real")}
for rid, t in rows:
    v = P.parse_price(t)[0]
    n = P._norm(t)
    if v is None:
        w = NG.parse_price(t)[0]
        if w is not None and not AMT_UNIT.search(n):
            sets["G"].append(rid)
    if v is not None:
        usd_vals = []
        for m in USD.finditer(t):
            try:
                usd_vals.append(P._parse_number((m.group(1) or m.group(2)).rstrip(".,")) * 26000)
            except ValueError:
                pass
        if any(abs(v - x) < 1 for x in usd_vals):
            w = P.parse_price(USD.sub(" ", t))[0]
            if w is not None and abs(w - v) >= 1:
                sets["U"].append(rid)
        if v < 1_500_000:
            sets["L"].append(rid)
        if BADGE.search(t) and P.parse_price(BADGE.sub(" ", t))[0] != v:
            sets["B"].append(rid)
    st = P.parse_street(t)
    st = st[0] if st else None
    if st:
        fs = P._strip_accents(P._norm(st)).strip()
        if "hanh son" in fs or fs in AREA:
            (sets["S_real"] if EXPLICIT_STREET.search(P._strip_accents(P._norm(t))) else sets["S"]).append(rid)
json.dump(sets, open(out, "w", encoding="utf-8"))
print({k: len(v) for k, v in sets.items()})
