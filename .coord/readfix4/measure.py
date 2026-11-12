"""READFIX4 measure: floor words, area crash, parse_listing errors.  usage: python measure.py <tree> <out.json>"""
import json, os, re, sys, tempfile
os.environ["LISTING_AI"] = "0"
os.environ["BOT_DB_PATH"] = os.path.join(tempfile.mkdtemp(), "m.db")
TREE, OUT = sys.argv[1], sys.argv[2]
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import corpora
sys.path.insert(0, TREE); os.chdir(TREE)
import parser as P
texts = corpora.load()
FLOOR_WORD = re.compile(r"(?i)(?<![\w])(tầng|lầu|tang|lau|floor)\s*(\d{1,2})(?!\d)")
res = {"total": len(texts), "errors": [], "floor": [], "area_errors": []}
for src, t in texts:
    try:
        f = P._parse_listing_uncached(t)["fields"]
    except Exception as e:
        res["errors"].append({"src": src, "err": repr(e), "text": t[:300]}); continue
    try:
        P.parse_area(t)
    except Exception as e:
        res["area_errors"].append({"src": src, "err": repr(e)})
    hits = [m.group(0) for m in FLOOR_WORD.finditer(P._norm(t))]
    if hits:
        res["floor"].append({"src": src, "floor": f.get("floor_number"), "hits": hits, "text": t})
json.dump(res, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(len(texts), "errors", len(res["errors"]), "area_err", len(res["area_errors"]), "floor_word_posts", len(res["floor"]),
      "with_floor", sum(1 for r in res["floor"] if r["floor"]))
