"""Merge shards, assert row count == DB, print the measurements of sections 1-4 and write the sample."""
import json, glob, sys, sqlite3, statistics as st, collections as C, random, datetime, re
sys.stdout.reconfigure(encoding="utf-8")
pat = sys.argv[1]  # e.g. C:/tmp/ridcheck-out/new_*.jsonl
R = {}
for f in glob.glob(pat):
    for l in open(f, encoding="utf-8"):
        x = json.loads(l); R[x["id"]] = x
con = sqlite3.connect("file:D:/RentInDanang/rental-leads/rental.db?mode=ro", uri=True)
N = con.execute("select count(*) from listings").fetchone()[0]; con.close()
rows = [R[k] for k in sorted(R)]
print(f"[SC1] processed {len(rows)} vs DB {N}: {'PASS' if len(rows)==N else 'FAIL'}")
TODAY = datetime.date(2026, 11, 1)
empty = sum(1 for r in rows if r["len"] == 0); short = sum(1 for r in rows if 0 < r["len"] < 30)
print(f"1. empty={empty} short(<30 chars)={short}")
ex = C.Counter(); exs = {}
for r in rows:
    for k, v in r["exc"].items():
        key = (k, v.split(":")[0]); ex[key] += 1; exs.setdefault(key, (r["id"], v))
print("   exceptions:", dict(ex), list(exs.values())[:5])
tt = [r["t"]["route"] + r["t"]["bot"] + r["t"]["web"] for r in rows]
print(f"   time/tin median={st.median(tt):.3f}s p95={sorted(tt)[int(.95*len(tt))]:.3f}s max={max(tt):.2f}s")
print("2. route (no photo):", C.Counter(tuple(r["route"] or ["EXC"]) for r in rows).most_common(12))
print("   action no-photo:", C.Counter(r["route"][0] for r in rows if r["route"]), "photo:", C.Counter(r["route_ph"][0] for r in rows if r["route_ph"]))
print("   changes with photo:", C.Counter((r["route"][0], r["route_ph"][0]) for r in rows if r["route"] and r["route_ph"] and r["route"][0] != r["route_ph"][0]))
def has(r, k): return r["bot"].get(k) not in (None, "", [])
sub = {"all": rows, "new_post": [r for r in rows if r["route"] and r["route"][0] == "new_post"]}
for nm, rs in sub.items():
    print(f"3. field read rate [{nm}] n={len(rs)}:", {k: f"{100*sum(has(r,k) for r in rs)/max(1,len(rs)):.1f}%" for k in rows[0]["bot"]})
imp = C.defaultdict(list)
for r in sub["new_post"]:
    p = r["bot"]["price_vnd"]
    if p is not None and (p < 500_000 or p > 300_000_000): imp["price_out"].append(r["id"])
    a = r["bot"]["available_from"]
    if isinstance(a, str) and re.fullmatch(r"\d{4}-\d{2}-\d{2}", a):
        try:
            d = datetime.date.fromisoformat(a)
            if (TODAY - d).days > 60: imp["date_past60d"].append(r["id"])
            if (d - TODAY).days > 400: imp["date_far_future"].append(r["id"])
        except ValueError: imp["date_invalid"].append(r["id"])
    elif a not in (None, "", "now"): imp["date_odd_format"].append(r["id"])
    ph = r["bot"]["primary_phone"]
    if ph and not re.fullmatch(r"0\d{9}", re.sub(r"\D", "", str(ph))): imp["phone_len"].append(r["id"])
    b = r["bot"]["bedrooms"]
    if b is not None and (b > 8 or b < 0): imp["bedrooms_out"].append(r["id"])
print("   impossible (new_post rows):", {k: len(v) for k, v in imp.items()})
pv = [r["bot"]["price_vnd"] for r in sub["new_post"] if r["bot"]["price_vnd"]]
print("   price deciles new_post:", [round(q) for q in st.quantiles(pv, n=10)])
json.dump(imp, open("C:/tmp/ridcheck-out/impossible.json", "w"))
kmap = {"new_post": "listing", "correction": "listing", "not_rental": "not_rental", "renter_request": "renter_request"}
dis = [r for r in rows if r["route"] and kmap[r["route"][0]] != r["web_kind"]]
print("4. route vs web intake_kind disagree:", len(dis), C.Counter((r["route"][0], r["web_kind"]) for r in dis).most_common(8))
fd = C.Counter(k for r in rows for k in r["fdiff"]); print("   field diff bot-lenient vs web-strict:", dict(fd), "rows:", sum(1 for r in rows if r["fdiff"]))
rawd = C.Counter(k for r in rows for k in r["raw_bot"] if r["raw_bot"][k] != r["raw_web"][k]); print("   raw read diff (before validation):", dict(rawd))
print("   bot dropped (lenient):", C.Counter(k for r in rows for k in r["bot_drop"]), "web errors:", C.Counter(k for r in rows for k in r["web_err"]))
print("   drop-set != err-set rows:", sum(1 for r in rows if r["bot_drop"] != r["web_err"]))
for r in [r for r in rows if r["fdiff"] or r["bot_drop"] != r["web_err"]][:10]:
    print("   ex", r["id"], {k: (r["bot"][k], r["web"][k]) for k in r["fdiff"]}, r["bot_drop"], r["web_err_detail"], "|", r["ex"][:100].replace("\n", " "))
for r in dis[:10]: print("   routeex", r["id"], r["route"], r["web_kind"], "|", r["ex"][:110].replace("\n", " "))
rnd = random.Random(20261101); smp = rnd.sample(rows, 80)
with open("C:/tmp/ridcheck-out/sample80.jsonl", "w", encoding="utf-8") as f:
    for r in smp: f.write(json.dumps(r, ensure_ascii=False) + "\n")
print("sample written")
