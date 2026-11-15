"""GEOSEG step 7: how many Nha Tot posts on the 'left empty' streets are REALLY asked for the district.
Source: nhatot-evidence.db normalized_observations (the table that produced street_district_counts.json),
same filters as scripts/build_street_district.py (street key from address_norm, district_norm present,
holdout texts skipped).  Post text = title + description (what a broker would forward), read with
parser.parse_listing under the new rules and under the old rules (segment table switched off).
Run inside pytest-free python:  PYTHONUTF8=1 python .coord/geoseg/asked_count.py   (read-only DB)."""
import json, os, sqlite3, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "scripts"))
import locations
import parser as P
import build_street_district as B

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")
table = json.load(open(os.path.join(ROOT, "data", "street_segments.json"), encoding="utf-8"))["entries"]
counts = json.load(open(os.path.join(ROOT, "data", "street_district_counts.json"), encoding="utf-8"))
catalog = {locations._strip_road_prefix(locations._norm(s["name"])) for s in locations._load()["streets"]}
empty = set()
for key, row in table.items():
    hit = locations.street_segment_area(key)
    if key in catalog and hit and hit["status"] == "ambiguous":
        empty.add(key)
holdouts = B._holdout_texts()
posts = {}
with sqlite3.connect("file:" + B.NHATOT_DB + "?mode=ro", uri=True) as db:
    for address_norm, district_norm, nj in db.execute(
            "SELECT address_norm, district_norm, normalized_json FROM normalized_observations "
            "WHERE address_norm IS NOT NULL AND district_norm IS NOT NULL"):
        try:
            obj = json.loads(nj)
        except (TypeError, ValueError):
            obj = {}
        text = obj.get("text") or address_norm
        if B._is_holdout(text, holdouts):
            continue
        street = B._nhatot_street_key(address_norm)
        if street in empty and B._district(district_norm):
            body = ((obj.get("title") or "") + "\n" + (obj.get("description") or "")).strip()
            posts.setdefault(street, []).append(body or address_norm)
total = sum(len(v) for v in posts.values())
print("empty keys", len(empty), "with posts", len(posts), "posts read", total)


def asked(text):
    P._PARSE_CACHE.clear() if hasattr(P, "_PARSE_CACHE") else None
    return "district" in P.parse_listing(text)["missing"]


new = {k: [asked(t) for t in v] for k, v in posts.items()}
saved = locations.street_segments
locations.street_segments = lambda *a, **k: None
locations.reload()
old = {k: [asked(t) for t in v] for k, v in posts.items()}
locations.street_segments = saved
locations.reload()
n_new = sum(sum(v) for v in new.values())
n_old = sum(sum(v) for v in old.values())
print("asked now", n_new, "asked with the segment table off", n_old)
print("by key (asked now / posts / asked before):")
for k in sorted(posts, key=lambda k: -sum(new[k])):
    print(f"  {k}: {sum(new[k])} / {len(posts[k])} / {sum(old[k])}")
print("examples:")
shown = 0
for k in sorted(posts, key=lambda k: -sum(new[k])):
    for t, a in zip(posts[k], new[k]):
        if a and shown < 10:
            print(f"  [{k}] " + " ".join(t.split())[:200])
            shown += 1
            break
