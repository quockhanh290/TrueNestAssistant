"""Blind set, written by a Sonnet agent that never saw the rules. Second blind set. Run once on frozen v3."""
import json, sys, os, logging, hashlib
sys.path.insert(0, r"C:\tmp\ik2"); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ.update(LISTING_AI="0", BOT_DB_PATH=r"C:\tmp\ik2_run\m.sqlite"); os.chdir(r"C:\tmp\ik2")
sys.stdout.reconfigure(encoding="utf-8"); logging.disable(logging.CRITICAL)
import cand
from db import listing_rules as lr
print("cand sha", hashlib.sha256(open(cand.__file__, "rb").read()).hexdigest()[:12])
b = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "blind2.json"), encoding="utf-8"))
print({k: len(v) for k, v in b.items()})
LONG, L = 120, 40
new = lambda t: (len(t) >= L and lr.price_answer_is_new_post(t)) or len(t) >= LONG
def show(name, items, f, want):
    hit = [t for t in items if f(t)]; bad = [t for t in items if f(t) != want]
    print(f"{name}: {len(hit)}/{len(items)} hit; off-target {len(bad)}")
    for t in bad[:40]: print("    ", t[:95].replace("\n", " / "))
show("renter", b["renter"], cand.looks_like_renter_request, True)
show("offer_ad->renter", b["offer_ad"], cand.looks_like_renter_request, False)
show("sale", b["sale"], cand.looks_like_sale, True)
show("offer_ad->sale", b["offer_ad"], cand.looks_like_sale, False)
show("renter->sale", b["renter"], cand.looks_like_sale, False)
show("multi", b["multi_price"], cand.has_several_prices, True)
show("one_price", b["one_price"], cand.has_several_prices, False)
show("correction->new", b["correction"], new, False)
show("short_post->new", b["short_post"], new, True)
show("correction->renter", b["correction"], cand.looks_like_renter_request, False)
show("correction->sale", b["correction"], cand.looks_like_sale, False)
print("len correction max", max(map(len, b["correction"])), "short_post min/max", min(map(len, b["short_post"])), max(map(len, b["short_post"])))
for LL in (25, 30, 35, 40, 45, 50):
    n2 = lambda t: (len(t) >= LL and lr.price_answer_is_new_post(t)) or len(t) >= LONG
    print(f"L={LL} corrections_wrong {sum(n2(t) for t in b['correction'])}/20 short_post {sum(n2(t) for t in b['short_post'])}/15")

gold = json.load(open(r"D:\TrueNest\TrueNestPARSEGOLD\gold_posts.json", encoding="utf-8"))
corpus = json.load(open(r"D:\TrueNest\TrueNestAssistant\.coord\fwdfix\sim\corpus.json", encoding="utf-8"))
print("gold new", sum(new(p["text"]) for p in gold), "/", len(gold), "min len", min(len(p["text"]) for p in gold))
print("gold renter", sum(cand.looks_like_renter_request(p["text"]) for p in gold), "sale", sum(cand.looks_like_sale(p["text"]) for p in gold))
print("gold multi warn", sum(cand.has_several_prices(p["text"]) for p in gold))
