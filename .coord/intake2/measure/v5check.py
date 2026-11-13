"""v5 working copy against all used sets; compare with frozen v4. Not a gate."""
import json, os, sys, logging, sqlite3
M = r"D:\TrueNest\TrueNestAssistant\.coord\intake2\measure"
sys.path[:0] = [r"C:\tmp\ik2", M]
os.environ.update(LISTING_AI="0", BOT_DB_PATH=r"C:\tmp\ik2_run\m.sqlite"); os.chdir(r"C:\tmp\ik2")
sys.stdout.reconfigure(encoding="utf-8"); logging.disable(logging.CRITICAL)
import cand as n, cand_v4_frozen as o
R, S = n.looks_like_renter_request, n.looks_like_sale
def J(p): return json.load(open(p, encoding="utf-8"))
b1, b2, b3 = J(M + r"\blind.json"), J(M + r"\blind2.json"), J(M + r"\blind3.json")
def show(name, s, f, want):
    bad = [t for t in s if f(t) != want]
    print(f"{name}: hit {sum(map(f, s))}/{len(s)}")
    for t in bad[:12]: print("    ", t[:105].replace("\n", " / "))
for name, s in (("b1 renter", b1["renter"]), ("b2 renter", b2["renter"]), ("b3 renter", b3["renter"])):
    print(name, "hit", sum(map(R, s)), "/", len(s), "v4", sum(map(o.looks_like_renter_request, s)), "to-sale", sum(map(S, s)))
    for t in s:
        if o.looks_like_renter_request(t) and not R(t): print("   LOST", t[:100])
show("b1 offer->renter", b1["offer_tricky"], R, False); show("b2 offer->renter", b2["offer_ad"], R, False); show("b3 offer->renter", b3["offer_ad"], R, False)
show("b1 sale", b1["sale"], S, True); show("b2 sale", b2["sale"], S, True); show("b3 sale", b3["sale_tenant"], S, True)
for name, s in (("b1 offer", b1["offer_tricky"]), ("b1 offsale", b1["offer_sale_words"]), ("b2 offer", b2["offer_ad"]), ("b3 offer", b3["offer_ad"]), ("b1 one", b1["one_price"]), ("b2 one", b2["one_price"]), ("b1 short", b1["short_post"]), ("b2 multi", b2["multi_price"])):
    show(name + "->sale", s, S, False)
gold = [p["text"] for p in J(r"D:\TrueNest\TrueNestPARSEGOLD\gold_posts.json")]
print("gold renter", sum(map(R, gold)), "sale", sum(map(S, gold)))
blind = {x["code"]: x["text"] for x in J("D:/TrueNest/TrueNestRID150/rid150_blind.json")["items"]}
lost = [t for t in blind.values() if o.looks_like_renter_request(t) and not R(t)]
print("RID150 lost", len(lost)); [print("   ", t[:100].replace("\n", " / ")) for t in lost[:8]]
print("RID150 sale hits", sum(map(S, blind.values())))
c = sqlite3.connect("file:D:/RentInDanang/rental-leads/rental.db?mode=ro", uri=True)
rows = [r[0] for r in c.execute("select full_text from listings where coalesce(full_text,'')<>''")]
ns = [t for t in rows if S(t) and not o.looks_like_sale(t)]; print("RID", len(rows), "sale v5", sum(map(S, rows)), "new", len(ns), "renter v5", sum(map(R, rows)))
for t in ns[:14]: print("   NEW", t[:130].replace("\n", " / "))

ro = [t for t in rows if R(t) != o.looks_like_renter_request(t)]; print("RID renter changed", len(ro))
p = sqlite3.connect("file:D:/TrueNest/TrueNestRID150/pulse_rid150_work.db?mode=ro", uri=True)
