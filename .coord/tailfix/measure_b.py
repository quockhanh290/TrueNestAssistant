"""TAILFIX B: count posts whose parse_listing price_vnd changes when word units need a word end."""
import json, os, sys, types
os.environ["LISTING_AI"] = "0"
TREE = sys.argv[1]; OUT = sys.argv[2]; CORPORA = sys.argv[3:]
sys.path.insert(0, TREE); os.chdir(TREE)
import parser as P
OLD = r'r"(tỷ|ty|" + _MILLION_UNIT_WORDS + r"|cu|tr(?![^\W\d_])|m\b)"'
NEW = r'r"(?!(?:củ|cu)[^\W\d_]|miles?(?![^\W\d_]))(tỷ|ty|" + _MILLION_UNIT_WORDS + r"|cu|tr(?![^\W\d_])|m\b)"'
src = open(P.__file__, encoding="utf-8").read()
assert src.count(OLD) == 1, "rule line not found"
Q = types.ModuleType("parser_tailfix"); Q.__file__ = P.__file__
exec(compile(src.replace(OLD, NEW), P.__file__, "exec"), Q.__dict__)
texts = []
for c in CORPORA:
    d = json.load(open(c, encoding="utf-8"))
    if isinstance(d, dict):
        d = d.get("cases") or d.get("posts") or list(d.values())
    for x in d:
        t = x if isinstance(x, str) else (x.get("t") or x.get("text") or x.get("raw_text") or "")
        if t: texts.append((os.path.basename(c), t))
diff = []; errors = []
for src_name, t in texts:
    try:
        a = P._parse_listing_uncached(t)["fields"].get("price_vnd")
    except Exception as e:
        errors.append({"src": src_name, "err": repr(e), "text": t[:300]}); continue
    b = Q._parse_listing_uncached(t)["fields"].get("price_vnd")
    if a != b:
        diff.append({"src": src_name, "old": a, "new": b, "text": t})
json.dump({"total": len(texts), "changed": len(diff), "cases": diff, "errors": errors}, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(len(texts), len(diff), len(errors))
