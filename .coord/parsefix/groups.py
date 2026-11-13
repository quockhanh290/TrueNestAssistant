"""Group sizes on main, and the holdout split. Usage: python groups.py <base_dir> [split]
Holdout seed 20261102, drawn BEFORE anyone reads a row of a group; the 80 rows already seen are excluded."""
import collections as C, glob, json, os, random, re, sqlite3, sys
sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import diff_rid as D
HERE = os.path.dirname(os.path.abspath(__file__))
base = sys.argv[1]
A = D.load(base)
T = D.texts()
Rt = {}
for f in glob.glob("C:/tmp/ridcheck-out/new_*.jsonl"):
    for l in open(f, encoding="utf-8"):
        x = json.loads(l); Rt[x["id"]] = (x["route"] or [None])[0]
np_ = [i for i in sorted(A) if Rt.get(i) == "new_post"]
print("rows", len(A), "new_post (INTAKE2 route, older run)", len(np_), "rental verdict on main", sum(A[i]["rental"] for i in A))
f = lambda i, k: A[i]["f"].get(k)
AREAS = {"Hải Châu", "Thanh Khê", "Sơn Trà", "Ngũ Hành Sơn", "Liên Chiểu", "Cẩm Lệ", "Hòa Vang", "Hội An"}
RE = {
 "a": r"\b(whole house|house for rent|private house|\d[- ]?stor(?:e)?y house|villa for rent)\b",
 "b": r"https?://\S*(apartment|house|villa|studio|room|rent)\S*",
 "d": r"\b\d+(?:[.,]\d+)?\s*mils?\b|price\s+from\s*:",
 "g": r"\b[1-9]\s?bdrs?\b|\b[1-9]\s+separate bedroom",
 "h": r"\b(?:available|avail\.?|from|move[- ]in)\b[^\n]{0,20}\b(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\b|\b\d{1,2}(?:st|nd|rd|th)\s+(?:of\s+)?(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)|\b(?:jan|feb|mar|apr|may|jun|jul|aug|sep|sept|oct|nov|dec)[a-z]*\.?\s+\d{1,2}(?:st|nd|rd|th)\b",
}
G = {k: [i for i in np_ if re.search(p, T[i], re.I)] for k, p in RE.items()}
ga = [i for i in G["a"] if not re.search(r"apartment|căn hộ", T[i], re.I)]
print("a) English house words, no apartment word:", len(ga), C.Counter(f(i, "property_type") for i in ga).most_common(6))
print("a2) same words, any:", len(G["a"]), C.Counter(f(i, "property_type") for i in G["a"]).most_common(6))
print("b) keyword URL rows:", len(G["b"]))
print("d) mil or Price From:", len(G["d"]), "price None", sum(1 for i in G["d"] if f(i, "price_vnd") is None))
G["e"] = [i for i in np_ if (f(i, "price_vnd") and f(i, "price_vnd") < 1.5e6) or (re.search(r"\$\s?\d|\d\s?(?:usd|\$)", T[i], re.I) and re.search(r"\d\s*(?:triệu|tr\b|million|vnd|vnđ)", T[i], re.I))]
print("e) price<1.5tr:", sum(1 for i in np_ if f(i, "price_vnd") and f(i, "price_vnd") < 1.5e6), "; $ with VND words:", len(G["e"]))
G["f"] = [i for i in np_ if f(i, "street") and re.sub(r"^(Đường|đường)\s+", "", f(i, "street")) in (AREAS | {f(j, "ward") for j in [i] if f(j, "ward")} | {f(i, "district")})]
print("f) street equals an area name:", len(G["f"]), C.Counter(f(i, "street") for i in G["f"]).most_common(10))
print("g) bdr/separate:", len(G["g"]), "None:", sum(1 for i in G["g"] if f(i, "bedrooms") is None))
print("h) English date words:", len(G["h"]), "None:", sum(1 for i in G["h"] if f(i, "available_from") is None))
afrom = [i for i in np_ if re.search(r"available\s+from\s+(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)", T[i], re.I)]
print("h2) 'available from <month>':", len(afrom), "year 2027:", sum(1 for i in afrom if str(f(i, "available_from"))[:4] == "2027"), "None:", sum(1 for i in afrom if f(i, "available_from") is None))
print("h3) any 2027 date all rows:", sum(1 for i in A if str(f(i, "available_from"))[:4] == "2027"), "; new_post:", sum(1 for i in np_ if str(f(i, "available_from"))[:4] == "2027"))
print("h4) dates by value on new_post:", C.Counter(str(f(i, "available_from"))[:7] for i in np_).most_common(14))
print("read rate new_post:", {k: f"{100*sum(1 for i in np_ if f(i,k) is not None)/len(np_):.1f}%" for k in D.TRACKED})
if len(sys.argv) > 2 and sys.argv[2] == "split":
    seen = {json.loads(l)["id"] for l in open(os.path.join(HERE, "..", "ridcheck", "samples.jsonl"), encoding="utf-8")}
    rnd = random.Random(20261102)
    out, used = [], set(seen)
    for k in ("a", "b", "d", "e", "f", "g", "h"):
        pool = [i for i in G[k] if i not in used and A[i]["len"] >= 60]
        pick = rnd.sample(pool, min(22, len(pool)))
        used |= set(pick); out += [(i, k) for i in pick]
    pool = [i for i in np_ if i not in used and A[i]["len"] >= 60]
    pick = rnd.sample(pool, 50); used |= set(pick); out += [(i, "r") for i in pick]
    rnd.shuffle(out)
    d = os.path.join(HERE, "holdout"); os.makedirs(d, exist_ok=True)
    json.dump({"seed": 20261102, "n": len(out), "strata": dict(C.Counter(k for _, k in out)), "ids": out}, open(os.path.join(d, "holdout_ids.json"), "w", encoding="utf-8"))
    with open(os.path.join(d, "to_label.jsonl"), "w", encoding="utf-8") as fo:
        for n, (i, _) in enumerate(out):
            fo.write(json.dumps({"n": n, "id": i, "text": D.mask(T[i])[:1100]}, ensure_ascii=False) + "\n")
    print("holdout", len(out), C.Counter(k for _, k in out))

if len(sys.argv) > 2 and sys.argv[2] == "split2":
    # Holdout 2 (2/11): holdout 1 was spent by PARSEFIX round 1. New seed, drawn before anyone reads a row; excludes the
    # 80 seen rows, every holdout 1 row and the round 1 blind sample.
    seen = {json.loads(l)["id"] for l in open(os.path.join(HERE, "..", "ridcheck", "samples.jsonl"), encoding="utf-8")}
    seen |= {i for i, _ in json.load(open(os.path.join(HERE, "holdout", "holdout_ids.json"), encoding="utf-8"))["ids"]}
    seen |= {json.loads(l)["id"] for l in open(os.path.join(HERE, "run1", "sample.jsonl.key"), encoding="utf-8")}
    rnd = random.Random(20261104)
    out, used = [], set(seen)
    for k in ("a", "b", "d", "e", "f", "g", "h"):
        pool = [i for i in G[k] if i not in used and A[i]["len"] >= 60]
        pick = rnd.sample(pool, min(22, len(pool)))
        used |= set(pick); out += [(i, k) for i in pick]
    pool = [i for i in np_ if i not in used and A[i]["len"] >= 60]
    pick = rnd.sample(pool, 50); used |= set(pick); out += [(i, "r") for i in pick]
    rnd.shuffle(out)
    d = os.path.join(HERE, "holdout2"); os.makedirs(d, exist_ok=True)
    json.dump({"seed": 20261104, "n": len(out), "strata": dict(C.Counter(k for _, k in out)), "ids": out}, open(os.path.join(d, "holdout_ids.json"), "w", encoding="utf-8"))
    with open(os.path.join(d, "to_label.jsonl"), "w", encoding="utf-8") as fo:
        for n, (i, _) in enumerate(out):
            fo.write(json.dumps({"n": n, "id": i, "text": D.mask(T[i])[:1100]}, ensure_ascii=False) + "\n")
    print("holdout2", len(out), C.Counter(k for _, k in out))

if len(sys.argv) > 2 and sys.argv[2] == "split3":
    # Holdout 3 (2/11): for AIFIELDS; holdout 2 was used to measure the AI prompt. New seed, drawn before anyone reads a row; excludes the
    # 80 seen rows, every holdout 1 row and the round 1 blind sample.
    seen = {json.loads(l)["id"] for l in open(os.path.join(HERE, "..", "ridcheck", "samples.jsonl"), encoding="utf-8")}
    seen |= {i for i, _ in json.load(open(os.path.join(HERE, "holdout", "holdout_ids.json"), encoding="utf-8"))["ids"]}
    seen |= {json.loads(l)["id"] for l in open(os.path.join(HERE, "run1", "sample.jsonl.key"), encoding="utf-8")}
    seen |= {i for i, _ in json.load(open(os.path.join(HERE, "holdout2", "holdout_ids.json"), encoding="utf-8"))["ids"]}
    rnd = random.Random(20261105)
    out, used = [], set(seen)
    for k in ("a", "b", "d", "e", "f", "g", "h"):
        pool = [i for i in G[k] if i not in used and A[i]["len"] >= 60]
        pick = rnd.sample(pool, min(22, len(pool)))
        used |= set(pick); out += [(i, k) for i in pick]
    pool = [i for i in np_ if i not in used and A[i]["len"] >= 60]
    pick = rnd.sample(pool, 50); used |= set(pick); out += [(i, "r") for i in pick]
    rnd.shuffle(out)
    d = os.path.join(HERE, "holdout3"); os.makedirs(d, exist_ok=True)
    json.dump({"seed": 20261105, "n": len(out), "strata": dict(C.Counter(k for _, k in out)), "ids": out}, open(os.path.join(d, "holdout_ids.json"), "w", encoding="utf-8"))
    with open(os.path.join(d, "to_label.jsonl"), "w", encoding="utf-8") as fo:
        for n, (i, _) in enumerate(out):
            fo.write(json.dumps({"n": n, "id": i, "text": D.mask(T[i])[:1100]}, ensure_ascii=False) + "\n")
    print("holdout3", len(out), C.Counter(k for _, k in out))
