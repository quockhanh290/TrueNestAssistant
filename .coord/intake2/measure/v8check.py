"""v7 against v8 on used sets and real raw posts, read only, not a gate."""
import sys, os, json, re, sqlite3, logging
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, r"D:\TrueNest\TrueNestAssistant"); sys.path.insert(0, HERE)
os.environ.update(LISTING_AI="0", BOT_DB_PATH=r"C:\tmp\ik2_run\m6.sqlite"); sys.stdout.reconfigure(encoding="utf-8"); logging.disable(logging.CRITICAL)
import cand_v7_frozen as v7, cand_v8_frozen as v8
for n in ("blind.json", "blind2.json", "blind3.json", "blind4.json", "blind5.json", "blind6.json"):
    b = json.load(open(os.path.join(HERE, n), encoding="utf-8"))
    for k, items in b.items():
        if not isinstance(items, list) or not all(isinstance(t, str) for t in items):
            continue
        ch = [t for t in items if bool(v7.looks_like_sale(t)) != bool(v8.looks_like_sale(t))]
        if ch or k in ("sale_tenant", "both_ways"):
            print(n, k, "v7", sum(bool(v7.looks_like_sale(t)) for t in items), "v8", sum(bool(v8.looks_like_sale(t)) for t in items), "/", len(items), "moved", len(ch))
            for t in ch[:12]:
                print("    ", t[:100].replace("\n", " / "))
left = [t for t in json.load(open(os.path.join(HERE, "blind6.json"), encoding="utf-8"))["both_ways"] if v8.looks_like_sale(t)]
print("both_ways still sale", left)
KEEP = ["Bán căn hộ 2PN Sơn Trà 2,9 tỷ, đang cho thuê 12tr/tháng", "Bán 3 tỷ và đang cho thuê 12tr", "Bán 5 tỷ + cho thuê lại 20tr/tháng", "Bán nhà 4 tỷ, hợp đồng thuê còn 2 năm, 15tr/tháng"]
for t in KEEP:
    print("keep sale", bool(v8.looks_like_sale(t)), t)
c = sqlite3.connect("file:D:/TrueNest/TrueNestRID150/pulse_rid150_work.db?mode=ro", uri=True)
txt = [t for (t,) in c.execute("select text from pulse_posts where coalesce(text,'')<>''")]
ch = [t for t in txt if bool(v7.looks_like_sale(t)) != bool(v8.looks_like_sale(t))]
print("raw rows", len(txt), "moved", len(ch))
for t in ch[:15]:
    print("   ", t[:140].replace("\n", " / "))
