"""How often the query step (bot.py step 4) would catch posts before the verdict. Frozen v4."""
import ast, glob, json, os, sys, logging
M = r"D:\TrueNest\TrueNestAssistant\.coord\intake2\measure"
sys.path[:0] = [r"C:\tmp\ik2", M]
os.environ.update(LISTING_AI="0", BOT_DB_PATH=r"C:\tmp\ik2_run\m.sqlite"); os.chdir(r"C:\tmp\ik2")
sys.stdout.reconfigure(encoding="utf-8"); logging.disable(logging.CRITICAL)
import cand_v4_frozen as c, parser as lp
from db import listing_rules as lr
full = lambda t: (len(t.strip()) >= 40 and lr.price_answer_is_new_post(t)) or len(t.strip()) >= 120
q = lp.looks_like_query
b1 = json.load(open(M + r"\blind.json", encoding="utf-8")); b2 = json.load(open(M + r"\blind2.json", encoding="utf-8"))
gold = [p["text"] for p in json.load(open(r"D:\TrueNest\TrueNestPARSEGOLD\gold_posts.json", encoding="utf-8"))]
for name, s in (("gold", gold), ("b1 renter", b1["renter"]), ("b2 renter", b2["renter"]), ("b1 offer", b1["offer_tricky"]), ("b2 offer", b2["offer_ad"]), ("b1 short", b1["short_post"]), ("b2 short", b2["short_post"]), ("b1 fix", b1["correction"])):
    h = [t for t in s if q(t)]
    print(name, len(s), "query", len(h), "query&renter", sum(c.looks_like_renter_request(t) for t in h), "query&full", sum(full(t) for t in h), "query&len>=40", sum(len(t) >= 40 for t in h))
qs = []
for f in glob.glob("tests/**/test_*.py", recursive=True):
    if "intake2" in f: continue
    try: tree = ast.parse(open(f, encoding="utf-8").read())
    except Exception: continue
    for n in ast.walk(tree):
        if isinstance(n, ast.Call) and getattr(n.func, "attr", "") in ("text", "looks_like_query", "_handle_query", "parse_query"):
            for a in n.args:
                if isinstance(a, ast.Constant) and isinstance(a.value, str) and q(a.value):
                    qs.append((f, a.value))
print("test query strings", len(qs), "renter", sum(c.looks_like_renter_request(t) for _, t in qs), "len>=40", sum(len(t) >= 40 for _, t in qs), "full", sum(full(t) for _, t in qs))
for f, t in qs:
    if c.looks_like_renter_request(t) or len(t) >= 40: print("  ", os.path.basename(f), len(t), t[:80])
