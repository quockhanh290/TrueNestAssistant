"""Near-match measurement (read only). Proxy: each active deduped home = one renter demand
(district, bedrooms, property type, budget_max = its price). Supply = active homes of OTHER sellers.
Exact rule mirrors db/matching._passes_hard for a non-approx budget: same old district, same bedrooms,
same type, price <= budget_max. Prints only aggregates (no names, phones, ids)."""
import sys, json, sqlite3, random, statistics, collections
sys.stdout.reconfigure(encoding="utf-8")
DB = "file:D:/RentInDanang/DanangRental/sale-leads/hidden_files/nhatot-evidence.db?mode=ro"
ADJ = {"son tra": ("ngu hanh son", "hai chau"),
       "hai chau": ("son tra", "ngu hanh son", "cam le", "thanh khe", "lien chieu"),
       "ngu hanh son": ("son tra", "hai chau", "cam le"),
       "lien chieu": ("thanh khe", "hai chau"),
       "cam le": ("hai chau", "ngu hanh son", "thanh khe"),
       "thanh khe": ("hai chau", "lien chieu", "cam le")}

c = sqlite3.connect(DB, uri=True)
cluster = dict(c.execute("select external_id, cluster_id from dedup_clusters"))
dist = dict(c.execute("select external_id, district_norm from normalized_observations"))
homes = {}
seller_count = collections.Counter()
for ext, pj in c.execute("select external_id, payload_json from source_payloads"):
    p = json.loads(pj)
    if p.get("listing_status") != "active":
        continue
    sid = (p.get("seller") or {}).get("account_id")
    price, bed, typ = p.get("price_vnd"), p.get("bedrooms"), p.get("property_type")
    d = (dist.get(ext) or "").replace("quan ", "").replace("huyen ", "")
    if not (sid and price and bed is not None and typ and d):
        continue
    seller_count[sid] += 1
    cid = cluster.get(ext, ext)
    h = homes.setdefault(cid, {"d": d, "bed": bed, "typ": typ, "price": price, "sellers": set()})
    h["price"] = min(h["price"], price)
    h["sellers"].add(sid)
mega = seller_count.most_common(1)[0]
print(f"active homes usable={len(homes)} sellers={len(seller_count)} mega_seller_listings={mega[1]} (excluded)")
homes = [h for h in homes.values() if mega[0] not in h["sellers"]]
all_sellers = sorted({s for h in homes for s in h["sellers"]})
print(f"after excluding mega: homes={len(homes)} sellers={len(all_sellers)}")

def classify(demand, pool, pool_sellers):
    out = {}
    for name, fac, adj in (("exact", 1.0, False), ("p10", 1.1, False), ("p20", 1.2, False),
                           ("adj", 1.0, True), ("p10adj", 1.1, True), ("p20adj", 1.2, True)):
        areas = {demand["d"]} | (set(ADJ.get(demand["d"], ())) if adj else set())
        sel = set()
        for h in pool:
            if h is demand or h["bed"] != demand["bed"] or h["typ"] != demand["typ"]:
                continue
            if h["d"] in areas and h["price"] <= demand["price"] * fac:
                sel |= (h["sellers"] & pool_sellers) - demand["sellers"]
        out[name] = sel
    return out

# index by (bed, typ) for speed
by_key = collections.defaultdict(list)
for h in homes:
    by_key[(h["bed"], h["typ"])].append(h)

def run(k, seed):
    rnd = random.Random(seed)
    pool_sellers = set(all_sellers) if k is None else set(rnd.sample(all_sellers, k))
    stats = collections.Counter(); extra = collections.defaultdict(list)
    for dmd in homes:
        pool = [h for h in by_key[(dmd["bed"], dmd["typ"])] if h["sellers"] & pool_sellers]
        r = classify(dmd, pool, pool_sellers)
        stats["n"] += 1
        if r["exact"]:
            stats["exact>0"] += 1
            continue
        stats["exact0"] += 1
        for name in ("p10", "p20", "adj", "p10adj", "p20adj"):
            if r[name]:
                stats[name] += 1
                extra[name].append(len(r[name]))
        if not r["p20adj"]:
            stats["none_even_p20adj"] += 1
    return stats, extra

for k in (20, 50, 100, None):
    seeds = range(10) if k else range(1)
    agg = collections.Counter(); ex = collections.defaultdict(list)
    for s in seeds:
        st, e = run(k, s); agg.update(st)
        for kk, v in e.items(): ex[kk] += v
    n = agg["n"]; z = agg["exact0"]
    label = f"K={k or len(all_sellers)} brokers" + (f" (avg {len(seeds)} draws)" if k else "")
    print(f"\n{label}: demands={n//len(seeds)}  exact0={z/len(seeds):.0f} ({100*z/n:.1f}%)")
    for name in ("p10", "p20", "adj", "p10adj", "p20adj"):
        m = ex[name]
        med = statistics.median(m) if m else 0
        p90 = sorted(m)[int(0.9 * (len(m) - 1))] if m else 0
        print(f"  {name:7s}: rescued {agg[name]/len(seeds):6.0f} = {100*agg[name]/max(z,1):5.1f}% of exact0 | extra brokers median {med} p90 {p90}")
    print(f"  none even p20+adj: {100*agg['none_even_p20adj']/max(z,1):.1f}% of exact0")

print("\n--- Round exhausted: 1..5 exact brokers (all already invited in round 1) ---")
for k in (50, 100, None):
    seeds = range(10) if k else range(1)
    tot = collections.Counter(); adds = collections.defaultdict(list)
    for s in seeds:
        rnd = random.Random(s)
        ps = set(all_sellers) if k is None else set(rnd.sample(all_sellers, k))
        for dmd in homes:
            pool = [h for h in by_key[(dmd["bed"], dmd["typ"])] if h["sellers"] & ps]
            r = classify(dmd, pool, ps)
            if not (1 <= len(r["exact"]) <= 5):
                continue
            tot["n"] += 1
            for name in ("p10", "p20", "adj", "p20adj"):
                new = r[name] - r["exact"]
                if new:
                    tot[name] += 1; adds[name].append(len(new))
    n = max(tot["n"], 1)
    print(f"K={k or len(all_sellers)}: demands with 1-5 exact = {tot['n']/len(seeds):.0f}")
    for name in ("p10", "p20", "adj", "p20adj"):
        m = adds[name]
        print(f"  {name:7s}: gives >=1 NEW broker {100*tot[name]/n:5.1f}% | new brokers median {statistics.median(m) if m else 0}")

print("\n--- exact0: one axis (p20 OR adj, each alone) vs both axes ---")
for k in (20, 50, 100, None):
    seeds = range(10) if k else range(1)
    t = collections.Counter()
    for s in seeds:
        rnd = random.Random(s)
        ps = set(all_sellers) if k is None else set(rnd.sample(all_sellers, k))
        for dmd in homes:
            pool = [h for h in by_key[(dmd["bed"], dmd["typ"])] if h["sellers"] & ps]
            r = classify(dmd, pool, ps)
            if r["exact"]:
                continue
            t["z"] += 1
            t["one"] += bool(r["p20"] | r["adj"]); t["one10"] += bool(r["p10"] | r["adj"]); t["both"] += bool(r["p20adj"])
    z = max(t["z"], 1)
    print(f"K={k or len(all_sellers)}: p10|adj {100*t['one10']/z:.1f}%  p20|adj {100*t['one']/z:.1f}%  p20+adj together {100*t['both']/z:.1f}%")
