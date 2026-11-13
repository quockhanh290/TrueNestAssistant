"""Targeted counts for the causes found in the 80-row sample. Usage: python probe.py <tree_root> <merged shards glob>"""
import os, sys, re, json, glob, sqlite3, tempfile, datetime, collections as C
tree = os.path.abspath(sys.argv[1])
os.environ.update(BOT_DB_PATH=os.path.join(tempfile.mkdtemp(dir="C:/tmp"), "b.db"), LISTING_AI="0", ANTHROPIC_API_KEY="")
sys.path.insert(0, tree); os.chdir(tree); sys.stdout.reconfigure(encoding="utf-8")
import listing_ai, locations
R = {}
for f in glob.glob(sys.argv[2]):
    for l in open(f, encoding="utf-8"):
        x = json.loads(l); R[x["id"]] = x
con = sqlite3.connect("file:D:/RentInDanang/rental-leads/rental.db?mode=ro", uri=True)
T = {i: t or "" for i, t in con.execute("select id, full_text from listings")}
np_ = [R[i] for i in sorted(R) if R[i]["route"][0] == "new_post"]
print("new_post rows", len(np_), "| len==200 (stored text cut at 200):", sum(1 for r in np_ if r["len"] == 200), "| len<=200:", sum(1 for r in np_ if r["len"] <= 200))
def reread(t): return listing_ai.read_listing(t, 0)["fields"]
# a) next-year dates
print("a) available_from year>=2027:", sum(1 for r in np_ if str(r["bot"]["available_from"] or "")[:4] >= "2027"))
# b) street equals an area name
names = set(locations.OLD_DISTRICTS) | {"Hội An"} | {r["bot"]["district"] for r in np_ if r["bot"]["district"]} | {r["bot"]["ward"] for r in np_ if r["bot"]["ward"]}
sb = [r for r in np_ if r["bot"]["street"] and re.sub(r"^(Đường|đường)\s+", "", r["bot"]["street"]) in names]
print("b) street == a district/ward name:", len(sb), [(r["id"][-6:], r["bot"]["street"]) for r in sb[:6]])
# c) bold markers inside numbers
cm = [r for r in np_ if re.search(r"\d\*\*[\d.,]", T[r["id"]])]
ch = 0; ex = []
for r in cm:
    f2 = reread(T[r["id"]].replace("**", ""))
    if f2.get("price_vnd") != r["raw_bot"]["price_vnd"]:
        ch += 1; ex.append((r["id"][-6:], r["raw_bot"]["price_vnd"], f2.get("price_vnd")))
print(f"c) digit**digit rows={len(cm)}; price changes once ** removed={ch}", ex[:6])
allstar = [r for r in np_ if "**" in T[r["id"]]]
ch2 = sum(1 for r in allstar if any(reread(T[r["id"]].replace("**", "")).get(k) != r["raw_bot"][k] for k in ("price_vnd", "bedrooms", "street", "property_type", "district")))
print(f"   any '**' rows={len(allstar)}; any of price/bedrooms/street/type/district changes once ** removed={ch2}")
# d) 'mil' prices
dm = [r for r in np_ if re.search(r"\b\d+(?:[.,]\d+)?\s*mils?\b", T[r["id"]], re.I)]
print(f"d) text has '<n> mil(s)': {len(dm)}; price None: {sum(1 for r in dm if r['raw_bot']['price_vnd'] is None)}")
# e) English 'house' type
eh = [r for r in np_ if re.search(r"\b(whole house|house for rent|private house|\d[- ]?stor(?:e)?y house|villa for rent)\b", T[r['id']], re.I) and not re.search(r"apartment|căn hộ", T[r['id']], re.I)]
print("e) English house/villa wording, no 'apartment':", len(eh), C.Counter(r["bot"]["property_type"] for r in eh).most_common(6))
# f) URL pollution
ur = [r for r in np_ if re.search(r"https?://\S*(apartment|house|villa|studio|room|rent)\S*", T[r["id"]], re.I)]
chg = C.Counter(); exu = []
for r in ur:
    f2 = reread(re.sub(r"https?://\S+", " ", T[r["id"]]))
    for k in ("property_type", "street", "district", "bedrooms", "price_vnd"):
        if f2.get(k) != r["raw_bot"][k]:
            chg[k] += 1
            if k == "property_type" and len(exu) < 5: exu.append((r["id"][-6:], r["raw_bot"][k], f2.get(k)))
print(f"f) rows with keyword-bearing URL={len(ur)}; field changes once URLs stripped={dict(chg)}", exu)
# g/h) bedroom wording
g = [r for r in np_ if re.search(r"\b[1-9]\s?bdrs?\b", T[r["id"]], re.I)]
h = [r for r in np_ if re.search(r"\b[1-9]\s+separate bedroom", T[r["id"]], re.I)]
print(f"g) '<n>bdr': {len(g)} bedrooms None {sum(1 for r in g if r['raw_bot']['bedrooms'] is None)}; h) '<n> separate bedroom': {len(h)} None {sum(1 for r in h if r['raw_bot']['bedrooms'] is None)}")
# i) USD
us = [r for r in np_ if re.search(r"\$\s?\d", T[r["id"]])]
print("i) rows with $ amount:", len(us), "price out of 500k..300tr among them:", sum(1 for r in us if r["raw_bot"]["price_vnd"] and not 5e5 <= r["raw_bot"]["price_vnd"] <= 3e8))
us2 = [r for r in us if re.search(r"\(\s*~?\s*(?:VND\s*)?\d+(?:[.,]\d+)?\s*(?:m|mil|million|triệu)", T[r["id"]], re.I)]
print("   $ rows that also state VND in brackets:", len(us2), [(r["id"][-6:], r["raw_bot"]["price_vnd"]) for r in us2[:6]])
# j) fee read as price
fee = [r for r in np_ if r["raw_bot"]["price_vnd"] and r["raw_bot"]["price_vnd"] < 1.5e6]
print("j) price < 1.5tr (likely fee/deposit/misread):", len(fee), [(r["id"][-6:], r["raw_bot"]["price_vnd"]) for r in fee[:8]])
