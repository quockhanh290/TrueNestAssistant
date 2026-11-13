"""v6 against v7 on the real RID store, read only. Not a gate; shows what the pattern change moves on real posts."""
import sys, os, re, sqlite3, logging
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, r"D:\TrueNest\TrueNestAssistant"); sys.path.insert(0, HERE)
os.environ.update(LISTING_AI="0", BOT_DB_PATH=r"C:\tmp\ik2_run\m6.sqlite"); sys.stdout.reconfigure(encoding="utf-8"); logging.disable(logging.CRITICAL)
import cand_v6_frozen as v6, cand_v7_frozen as v7
r = sqlite3.connect("file:D:/RentInDanang/rental-leads/rental.db?mode=ro", uri=True)
rows = r.execute("select id, source_post_id, full_text, qc_reasons from listings where coalesce(full_text,'')<>''").fetchall()
print("rows", len(rows))
for i, p, t, q in rows:
    if "2667047563797098" in str(i) + str(p):
        print("GOLDEN id", i, p, "v6", v6.looks_like_sale(t), "v7", v7.looks_like_sale(t), "qc", q); print(t[:500])
gb = [(i, t) for i, p, t, q in rows if re.search(r"golden\s*bay", t, re.I) and re.search(r"bán\s*[&/+]\s*cho\s*thuê", t, re.I)]
print("golden bay both ways", len(gb))
ch = [(i, t, q) for i, p, t, q in rows if v6.looks_like_sale(t) != v7.looks_like_sale(t)]
print("verdict moved v6->v7", len(ch), "sale-labelled among them", sum("sale" in (q or "").lower() for _, _, q in ch))
print("v6 sale", sum(bool(v6.looks_like_sale(t)) for _, _, t, _ in rows), "v7 sale", sum(bool(v7.looks_like_sale(t)) for _, _, t, _ in rows))
for i, t, q in ch[:25]:
    m = re.search(r".{0,50}(?:b[áa]n\s*(?:[&/+]|v[àa]|hoặc)\s*cho\s*thu|cho\s*thu[êe]\s*(?:[&/+]|v[àa]|hoặc)\s*b[áa]n|sale\s*(?:&|/|and|\+)\s*rent|rent\s*(?:&|/|and|\+)\s*sale).{0,60}", t, re.I | re.S)
    print(" ", i[:18], (q or "-")[:20], "|", (m.group(0) if m else t[:110]).replace("\n", " / "))
