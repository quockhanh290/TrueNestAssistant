"""TAIL4 bug 2: run the PRODUCT demand reader with a fake AI that answers the owner-checked bedroom list, over a
gold file, and count correct answers the product cuts (spec 2.4/2.5). No network, temp DB.
usage (tree root): python .coord/tail4/ref_demand.py D:/TrueNest/TrueNestAssistant/.coord/clientbot/demand_holdout2.json"""
import datetime as dt, json, os, sys, tempfile, urllib.request
os.environ["LISTING_AI"] = "0"; os.environ["BOT_DB_PATH"] = os.path.join(tempfile.mkdtemp(), "d.db")
os.environ["ANTHROPIC_API_KEY"] = "fake"
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT); os.chdir(ROOT)
import ai_budget, demand_ai  # noqa: E402
ai_budget.reserve = lambda *a, **k: {"x": 1}
ai_budget.settle = lambda *a, **k: None
ANSWER = [None]


class R:
    def __init__(self, b): self.b = b
    def read(self): return self.b
    def __enter__(self): return self
    def __exit__(self, *a): return False


def fake(req, timeout=None, **k):
    body = {"max_price_vnd": None, "bedrooms": ANSWER[0], "districts": [], "move_in": None, "off_topic": False}
    return R(json.dumps({"content": [{"type": "text", "text": json.dumps(body)}]}).encode())


urllib.request.urlopen = fake
rows = json.load(open(sys.argv[1], encoding="utf-8"))["rows"]
cut = []
withb = [r for r in rows if r.get("bedroom_options")]
for r in withb:
    ANSWER[0] = sorted(r["bedroom_options"])
    got = demand_ai.read_demand_ex(r["text"], dt.datetime(2026, 11, 12, 10))["parsed"].get("bedroom_options")
    if got != ANSWER[0]:
        cut.append((r["id"], ANSWER[0], got))
print(f"{len(rows)} rows, {len(withb)} with bedrooms, correct answers cut by the product: {len(cut)}")
for c in cut:
    print(" ", c)
