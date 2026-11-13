"""New post versus correction: price_answer_is_new_post plus a length floor. Correction set comes from existing tests."""
import json, sys, os, re, glob, logging, statistics
sys.path.insert(0, r"C:\tmp\ik2"); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ.update(LISTING_AI="0", BOT_DB_PATH=r"C:\tmp\ik2_run\m.sqlite"); os.chdir(r"C:\tmp\ik2")
sys.stdout.reconfigure(encoding="utf-8"); logging.disable(logging.CRITICAL)
from db import listing_rules as lr
import parser as lp
import cand
G = r"D:\TrueNest\TrueNestPARSEGOLD\\"
posts = json.load(open(G + "gold_posts.json", encoding="utf-8"))
corpus = json.load(open(r"D:\TrueNest\TrueNestAssistant\.coord\fwdfix\sim\corpus.json", encoding="utf-8"))
# 1. sentences typed at the bot in existing tests and sim scenarios
found = {}
for f in glob.glob("tests/**/*.py", recursive=True) + glob.glob("scripts/e2e/scenarios/*.py"):
    src = open(f, encoding="utf-8", errors="replace").read()
    for m in re.finditer(r"\.text\(\s*(?:self\.)?\w+\s*,\s*(?:f)?\"([^\"\n{]{2,140})\"", src):
        found.setdefault(m.group(1), os.path.basename(f))
known = ["giá 13tr","13tr","giá 13tr, 2PN","2PN","2PN 70m2","cọc 1 tháng","đổi quận Hải Châu","Hải Châu","sđt 0905123456","2PN Hải Châu","70m2 2PN giá 13tr","đường Trần Phú","toà Monarchy, 2PN","giá 13tr, sđt 0905123456","8tr, Hải Châu, full nội thất, trống ngay, cọc 1 tháng"]
for k in known: found.setdefault(k, "exp6/exp3")
fold = lambda s: lp._strip_accents(lp._norm(s))
OFFER = re.compile(r"cho thue|for rent|apartment|can ho|cho muon")
commands = re.compile(r"^/|^(ok|dung roi|huy|co|khong)$")
corr = [t for t in found if not OFFER.search(fold(t)) and not commands.search(fold(t)) and not cand.looks_like_renter_request(t)]
posts_like = [t for t in found if OFFER.search(fold(t))]
print("typed strings", len(found), "correction-like", len(corr), "offer-shaped short posts", len(posts_like))
det = {t: lr.price_answer_is_new_post(t) for t in corr}
base = [t for t in corr if det[t]]
print("price_answer_is_new_post true on corrections:", len(base), "of", len(corr))
for t in sorted(base, key=len): print("   ", len(t), repr(t), found[t])
g = [(p["text"], lr.price_answer_is_new_post(p["text"])) for p in posts]
c = [(x["text"], lr.price_answer_is_new_post(x["text"])) for x in corpus]
s = [(t, lr.price_answer_is_new_post(t)) for t in posts_like]
lens = sorted(len(t) for t, h in g if h)
print("gold caught", len(lens), "of 300, len min/p1/p5/p50", lens[0], lens[3], lens[14], lens[len(lens)//2])
print("gold missed lens", sorted(len(t) for t, h in g if not h))
print("corpus caught", sum(h for _, h in c), "of", len(c), "; short offer posts caught", sum(h for _, h in s), "of", len(s))
for L in (20, 25, 30, 35, 40, 45, 50, 55, 60, 70, 80, 100):
    fp = [t for t in base if len(t) >= L]
    print(f"L={L:3d} gold {sum(1 for t, h in g if h and len(t) >= L)}/300 corpus {sum(1 for t, h in c if h and len(t) >= L)}/{len(c)} short_offer {sum(1 for t, h in s if h and len(t) >= L)}/{len(s)} corrections_wrong {len(fp)}/{len(corr)}")
print("short offers below 60:", [(len(t), t) for t, h in s if h and len(t) < 60][:14])
print("gold missed samples:")
for t, h in g:
    if not h:
        fx = lp.parse_listing(t).get("fields") or {}
        print("   ", len(t), sorted(k for k in fx if k in ("bedrooms","area_m2","primary_phone","district","street","building_name","price_vnd")), repr(t[:70]))
longest = sorted((len(t), t) for t in corr)[-8:]; print("longest corrections", longest)
