"""STREETGATE phase 2: ~100 RID posts that WRITE the district in their text. Label = the district written in the text
(single prefixed mention: quan/Q./district/dist/huyen + name), NOT parsed.district, never from the random filler.
The district words are masked, then the rule parser runs flag OFF / ON.
Source: D:/TrueNest/radar-backup-2026-11-28/sweep.db (backup copy, opened read-only), table stories
(is_demand=0). The 300 posts of the old fixture are excluded. Sample: rowid % 23 == 0, then sorted by sha1(post_id).
Run from repo root: python -X utf8 -I .coord/streetgate-2026-11-29/measure2.py"""
import hashlib, json, os, re, sqlite3, sys, collections
sys.path.insert(0, os.getcwd())
from intake import parser as P
from geo import locations as L

SWEEP = os.environ.get("SWEEP_DB", "D:/TrueNest/radar-backup-2026-11-28/sweep.db")
WANT = int(os.environ.get("WANT", "100"))
OUT = os.path.dirname(os.path.abspath(__file__))
old_ids = {x["rid"] for x in json.load(open("scripts/e2e/fixtures/rid_texts.json", encoding="utf-8"))["items"]}
DISTRICTS = {"Hải Châu": "hai chau", "Thanh Khê": "thanh khe", "Sơn Trà": "son tra", "Ngũ Hành Sơn": "ngu hanh son",
             "Liên Chiểu": "lien chieu", "Cẩm Lệ": "cam le", "Hòa Vang": "hoa vang"}
fold = lambda s: P._strip_accents(L._norm(s or ""))
PREFIX = r"(?:quan|q\.?|huyen|district|dist\.?)\s*"


def named_districts(text):
    f = fold(text)
    prefixed = set()
    for d, k in DISTRICTS.items():
        if re.search(r"(?<![a-z0-9])" + PREFIX + re.escape(k) + r"(?![a-z0-9])", f) or \
           re.search(r"(?<![a-z0-9])" + re.escape(k) + r"\s+(?:district|dist)(?![a-z0-9])", f):
            prefixed.add(d)
    anyment = {d for d, k in DISTRICTS.items() if re.search(r"(?<![a-z0-9])" + re.escape(k) + r"(?![a-z0-9])", f)}
    return prefixed, anyment


def mask(text, d):
    """Remove every mention of district d (accented or not, with prefix) from the text."""
    key = DISTRICTS[d]
    out, f = [], fold(text)
    # fold() keeps length for Vietnamese? verify by length check, else fall back to unaccented-only masking
    if len(f) != len(text):
        return None
    rx = re.compile(r"(?<![a-z0-9])(?:(?:" + PREFIX + r")?" + re.escape(key) + r"(?:\s+(?:district|dist))?)(?![a-z0-9])")
    res, last = [], 0
    for m in rx.finditer(f):
        res.append(text[last:m.start()]); res.append(" "); last = m.end()
    res.append(text[last:])
    return "".join(res)


con = sqlite3.connect("file:%s?mode=ro" % SWEEP, uri=True)
cands = []
seen = set()
for post_id, txt in con.execute(
        "select post_id, message_text from stories where is_demand=0 and rowid % 23 = 0 and length(message_text) between 150 and 1500"):
    if post_id in old_ids or not txt:
        continue
    pre, anym = named_districts(txt)
    if len(pre) != 1 or len(anym) != 1:
        continue
    d = next(iter(pre))
    m = mask(txt, d)
    if m is None or m == txt:
        continue
    h = hashlib.sha1(fold(m).encode()).hexdigest()
    if h in seen:
        continue
    seen.add(h)
    cands.append((hashlib.sha1(post_id.encode()).hexdigest(), post_id, d, txt, m))
cands.sort()
print("candidates after filters:", len(cands))
rows = []
for _, pid, d, txt, m in cands[:WANT]:
    res = {}
    for flag in ("0", "1"):
        os.environ["RULE_LEARNED_STREETS"] = flag
        f = P._parse_listing_uncached(m, 1)["fields"]
        res[flag] = (f.get("district"), f.get("street"), f.get("ward"))
    rows.append(dict(id=pid, lab=d, off=res["0"][0], on=res["1"][0], street=res["1"][1], ward=res["1"][2], masked=m))


def cls(g, lab):
    return "thieu" if not g else ("dung" if g == lab else "sai")


c = collections.Counter()
for r in rows:
    c[("off", cls(r["off"], r["lab"]))] += 1
    c[("on", cls(r["on"], r["lab"]))] += 1
print("n=%d TRUOC dung/sai/thieu = %d/%d/%d  SAU = %d/%d/%d" % (len(rows), c[("off", "dung")], c[("off", "sai")], c[("off", "thieu")],
      c[("on", "dung")], c[("on", "sai")], c[("on", "thieu")]))
print("by label:", dict(collections.Counter(r["lab"] for r in rows)))
print("after masking, posts with a street found:", sum(1 for r in rows if r["street"]))
PH = re.compile(r"(?<![\d.,])(\+?84|0)((?:[ .\-]?\d){9})(?!\d)")
for r in rows:
    if r["off"] != r["on"]:
        key = L._strip_road_prefix(L._norm(r["street"] or ""))
        key = key[6:] if key.startswith("duong ") else key
        print("\n%s answer=%s off=%s on=%s | %s->%s street=%s ward=%s" % (r["id"], r["lab"], r["off"], r["on"],
              cls(r["off"], r["lab"]), cls(r["on"], r["lab"]), r["street"], r["ward"]))
        print("   learned:", L._learned_table().get(key), "| segments:", L.street_segments(key),
              "| counts:", L._street_evidence()[0].get(key))
        print("   text:", PH.sub("<tel>", r["masked"])[:420].replace("\n", " / "))
for r in rows:
    r["masked"] = PH.sub("<tel>", r["masked"])
json.dump(rows, open(os.path.join(OUT, "result2.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
