"""MATCHFIX1b: studio vs not, base vs branch, on RID tg_listings. usage: measure_type.py <tree> <rid.sqlite> -> json"""
import os, sys, json, tempfile, sqlite3
tree = os.path.abspath(sys.argv[1]); src = sys.argv[2]
os.environ.update(BOT_DB_PATH=os.path.join(tempfile.mkdtemp(prefix="mt_"), "b.db"), LISTING_AI="0", ANTHROPIC_API_KEY="")
sys.path.insert(0, tree); os.chdir(tree)
from intake.parser import parse_property_type
c = sqlite3.connect("file:" + src + "?mode=ro", uri=True)
out = {}
for i, t in c.execute("select id, raw_text from tg_listings"):
    t = t or ""
    out[str(i)] = [parse_property_type(t, skip_negated_studio=True, listing=True)[0], t]
json.dump(out, open(sys.argv[3], "w", encoding="utf-8"), ensure_ascii=False)
