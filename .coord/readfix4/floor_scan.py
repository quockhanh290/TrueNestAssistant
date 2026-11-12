"""READFIX4 lỗi 2: fast scan of floor words over all corpora with parse_floor_unit only.
usage: python floor_scan.py <tree> <out.json>"""
import json, os, re, sys, tempfile, collections
os.environ["LISTING_AI"] = "0"; os.environ["BOT_DB_PATH"] = os.path.join(tempfile.mkdtemp(), "f.db")
TREE, OUT = sys.argv[1], sys.argv[2]
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import corpora
sys.path.insert(0, TREE); os.chdir(TREE)
import parser as P
W = re.compile(r"(?<![\w])(tầng|lầu|tang|lau)\s*(\d{1,2})(?!\d)")
res = collections.defaultdict(list)
texts = corpora.load()
for src, t in texts:
    n = P._norm(t)
    floor = P.parse_floor_unit(t)[0]
    for m in W.finditer(n):
        ctx = n[max(0, m.start() - 30): m.end() + 30].replace("\n", " / ")
        res[m.group(1)].append({"src": src, "floor": floor, "num": int(m.group(2)), "ctx": ctx})
json.dump(res, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(len(texts), {k: len(v) for k, v in res.items()},
      {k: sum(1 for x in v if x["floor"] is None) for k, v in res.items()})
