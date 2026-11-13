"""Which literal strings in old tests would change verdict. Static, frozen v3, no handler run."""
import ast, glob, os, sys, logging, json
sys.path.insert(0, r"C:\tmp\ik2"); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ.update(LISTING_AI="0", BOT_DB_PATH=r"C:\tmp\ik2_run\m.sqlite"); os.chdir(r"C:\tmp\ik2")
sys.stdout.reconfigure(encoding="utf-8"); logging.disable(logging.CRITICAL)
import cand
from db import listing_rules as lr
full = lambda t: (len(t) >= 40 and lr.price_answer_is_new_post(t)) or len(t) >= 120
files = [f for f in glob.glob("tests/**/*.py", recursive=True) + glob.glob("test_*.py") if "intake2" not in f and "_tmp_db" not in f]
res = {"renter": {}, "sale": {}, "multi": {}}; scanned = 0
for f in files:
    try: tree = ast.parse(open(f, encoding="utf-8").read())
    except Exception as e: print("skip", f, e); continue
    for n in ast.walk(tree):
        if isinstance(n, ast.Constant) and isinstance(n.value, str) and 8 <= len(n.value) < 3000 and any(c.isalpha() for c in n.value) and " " in n.value:
            s = n.value; scanned += 1
            if s.lstrip().startswith(("Cho thuê", "cho thuê")) is False and cand.looks_like_renter_request(s): res["renter"].setdefault(f, []).append((n.lineno, s[:75]))
            if cand.looks_like_sale(s): res["sale"].setdefault(f, []).append((n.lineno, s[:75]))
            if cand.has_several_prices(s): res["multi"].setdefault(f, []).append((n.lineno, s[:75]))
print("files", len(files), "strings", scanned)
for k, v in res.items():
    print("==", k, sum(len(x) for x in v.values()), "strings in", len(v), "files")
    for f, xs in sorted(v.items(), key=lambda kv: -len(kv[1]))[:14]:
        print(" ", f, len(xs), xs[:3])
