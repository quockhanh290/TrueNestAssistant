"""How often real raw posts take the shape blind set 6 failed on: both ways, with a price or words between. Read only, not a gate."""
import sys, os, re, sqlite3, logging
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, r"D:\TrueNest\TrueNestAssistant"); sys.path.insert(0, HERE)
os.environ.update(LISTING_AI="0", BOT_DB_PATH=r"C:\tmp\ik2_run\m6.sqlite"); sys.stdout.reconfigure(encoding="utf-8"); logging.disable(logging.CRITICAL)
import cand_v7_frozen as v7
lp = v7.lp
c = sqlite3.connect("file:D:/TrueNest/TrueNestRID150/pulse_rid150_work.db?mode=ro", uri=True)
txt = [t for (t,) in c.execute("select text from pulse_posts where coalesce(text,'')<>''")]
fold = lambda s: lp._strip_accents(lp._norm(lp._ascii_digits(s)))
SALE = [t for t in txt if v7.looks_like_sale(t)]
print("rows", len(txt), "v7 sale", len(SALE))
GAP = re.compile(r"(?<![a-z])ban\s+(?:gia\s+|voi\s+gia\s+)?\d[\d.,]*\s*(?:ty|ti)[^\n]{0,25}?(?:&|\+|/|\bva\b|\bhoac\b)\s*(?:cho\s+)?thue(?!\s*tu)")
VUA = re.compile(r"vua\s+ban\s+vua\s+cho\s+thue|ban\s*,\s*cho\s+thue|ban\s*\|\s*cho\s+thue|(?:can|muon)\s+ban\s*(?:gap\s*)?/\s*cho\s+thue")
SIT = re.compile(r"dang\s+(?:cho\s+)?thue|co\s+san\s+khach|khach\s+thue|hop\s+dong\s+thue")
g = [t for t in SALE if GAP.search(fold(t)) or VUA.search(fold(t))]
print("v7 sale with both-way shape", len(g), "of which also sitting-tenant wording", sum(bool(SIT.search(fold(t))) for t in g))
for t in g[:20]:
    f = fold(t); m = GAP.search(f) or VUA.search(f)
    print("  ", ("T " if SIT.search(f) else "- "), f[max(0, m.start() - 40):m.end() + 40].replace("\n", " / "))
