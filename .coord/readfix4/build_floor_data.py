"""READFIX4: freeze the real posts that carry a floor word (tầng/lầu/tang/lau + digit) with the floor_number
parse_listing gives on <tree> (floor_main) and the floor the spec wants
(floor_expected, from ref_floor.ref_floor: spec 2 + 2.5, Khanh 12/11).  usage: python build_floor_data.py <tree> <out.json>"""
import json, os, re, sys, tempfile
os.environ["LISTING_AI"] = "0"; os.environ["BOT_DB_PATH"] = os.path.join(tempfile.mkdtemp(), "b.db")
TREE, OUT = sys.argv[1], sys.argv[2]
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import corpora, ref_floor
sys.path.insert(0, TREE); os.chdir(TREE)
import parser as P
W = re.compile(r"(?i)(?<!\w)(tầng|lầu|tang|lau)\s*\d")
rows, seen = [], set()
for src, t in corpora.load():
    if t in seen or not W.search(P._norm(t)):
        continue
    seen.add(t)
    try:
        fl = P._parse_listing_uncached(t)["fields"].get("floor_number")
    except Exception as e:      # DT45-style crash: no baseline value
        fl = "ERR"
    rows.append({"src": src, "floor_main": fl, "floor_expected": ref_floor.ref_floor(P._norm(t)), "text": t})
json.dump({"tree_commit": os.popen(f'git -C "{TREE}" rev-parse --short HEAD').read().strip(), "posts": rows},
          open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=0)
print(len(rows), "floor on main", sum(1 for r in rows if r["floor_main"] not in (None, "ERR")),
      "expected", sum(1 for r in rows if r["floor_expected"] is not None),
      "changed", sum(1 for r in rows if r["floor_main"] != r["floor_expected"]))
