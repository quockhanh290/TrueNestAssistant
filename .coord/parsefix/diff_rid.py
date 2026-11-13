"""PARSEFIX gate tool: read every RID post on two trees and compare field by field.

  python diff_rid.py read <tree> <out_dir>            read 9,960 posts on a tree, 12 processes
  python diff_rid.py compare <base_dir> <new_dir> [--report out.txt] [--labels labels.jsonl]
  python diff_rid.py sample <base_dir> <new_dir> <out.jsonl>   seeded rows to label, blind (no old/new tag)
  python diff_rid.py resolve <out.jsonl> <answers.jsonl> <labels.jsonl>   turn X/Y answers into better/worse

read: rental.db is opened read only, AI is off, no network, the clock is pinned to PIN_TODAY so a date
rule cannot look different between two runs, PYTHONHASHSEED is fixed. Phones are masked in anything written.
compare: thresholds below are fixed before the fix exists. Do not change them after seeing a result.
"""
import collections as C
import glob
import json
import os
import random
import re
import sqlite3
import subprocess
import sys
import tempfile

DB = "D:/RentInDanang/rental-leads/rental.db"
PIN_TODAY = "2026-11-01"
SHARDS = 12
SEED_SAMPLE = 20261103
TRACKED = ("price_vnd", "bedrooms", "property_type", "street", "district", "ward", "available_from")
EXPECTED_ROWS = 9960
# Pre-registered gate (spec.md section 7). Limits come from group sizes measured on main 6066a4a, before any
# fix exists. Do not change them after seeing a result.
GATE = {
    "max_worse_rate": 0.05,        # worse / labelled, per field, on the seeded sample
    "max_unclear_rate": 0.25,      # unclear / labelled, per field: above this the sample says nothing
    "sample_per_field": 60,
    "max_unexpected": 10,          # per field, moves outside expected_move
    # Scope 1/11: price, street, district and ward are out of this round, so they must not move at all.
    "max_value_to_none": {"price_vnd": 0, "bedrooms": 30, "property_type": 260, "street": 0, "district": 0,
                          "ward": 0, "available_from": 0},
    "max_change": {"price_vnd": 0, "bedrooms": 300, "property_type": 1500, "street": 0, "district": 0,
                   "ward": 0, "available_from": 1000},
    "max_untracked_rows": 40,      # rows where a field outside TRACKED changed
}
PTYPES = {None, "apartment", "house", "villa", "room", "studio", "commercial"}
AREA_NAMES = {"Hải Châu", "Thanh Khê", "Sơn Trà", "Ngũ Hành Sơn", "Liên Chiểu", "Cẩm Lệ", "Hòa Vang", "Hội An"}


def expected_move(k, old, new):
    """The direction each field may move in. Anything else is an unexpected change."""
    if k == "property_type":
        # ("villa", "house") added 2/11 AFTER round 1 results, owner decision by popup: spec group a already named
        # villa read from Village / #PoolVilla / Sevilla as wrong; these moves still go to the blind sample.
        return (old, new) in {("villa", "house"),(None, "house"), (None, "villa"), ("apartment", "house"), ("apartment", "villa"),
                              ("apartment", "room"), ("apartment", None), ("house", "villa"), ("house", None),
                              ("room", None), ("studio", "apartment"), ("studio", None), ("villa", None)}
    if k == "available_from":
        return (old is None and new is not None) or (str(old)[:4] == "2027" and new == PIN_TODAY)
    if k == "bedrooms":
        return (old is None and new is not None) or (old == 0 and new is None)
    return False


def mask(s):
    return re.sub(r"(?:\+?84|0)[\d .\-]{8,13}\d", lambda m: "0*****" + re.sub(r"\D", "", m.group())[-3:], s)


def worker(tree, out, shard):
    tmp = tempfile.mkdtemp(prefix="parsefix_", dir="C:/tmp")
    os.environ.update(BOT_DB_PATH=os.path.join(tmp, "bot.db"), LISTING_AI="0", ANTHROPIC_API_KEY="",
                      WEBAPP_DEV="0", PYTHONUTF8="1", ANTHROPIC_WORKSPACE_ID="")
    sys.path.insert(0, tree)
    os.chdir(tree)
    sys.stdout.reconfigure(encoding="utf-8")
    import datetime
    import listing_ai
    import parser as P
    from db import vntime
    day = datetime.date.fromisoformat(PIN_TODAY)
    vntime.today = lambda: day
    con = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
    rows = [(r[0], r[1] or "") for r in con.execute("select id, full_text from listings order by id")]
    con.close()
    assert len(rows) == EXPECTED_ROWS, len(rows)
    with open(out, "w", encoding="utf-8") as fo:
        for i, (rid, text) in enumerate(rows):
            if i % SHARDS != shard:
                continue
            res = listing_ai.read_listing(text, 0)
            f = {k: v for k, v in res["fields"].items() if k not in ("highlights",)}
            rel = P.is_rental_relevant(text)[0]
            fo.write(json.dumps({"id": rid, "len": len(text.strip()), "rental": bool(rel), "f": f},
                                ensure_ascii=False, default=str) + "\n")


def read_all(tree, out_dir):
    tree = os.path.abspath(tree)
    os.makedirs(out_dir, exist_ok=True)
    env = dict(os.environ, PYTHONHASHSEED="0", PYTHONUTF8="1", PYTHONIOENCODING="utf-8")
    procs = [subprocess.Popen([sys.executable, os.path.abspath(__file__), "_w", tree,
                               os.path.join(out_dir, f"r_{i}.jsonl"), str(i)], env=env) for i in range(SHARDS)]
    codes = [p.wait() for p in procs]
    if any(codes):
        sys.exit(f"worker failed: {codes}")
    rows = load(out_dir)
    print(f"[SC1] rows read {len(rows)} of {EXPECTED_ROWS}: {'PASS' if len(rows) == EXPECTED_ROWS else 'FAIL'}")
    sys.exit(0 if len(rows) == EXPECTED_ROWS else 1)


def load(d):
    out = {}
    for f in glob.glob(os.path.join(d, "r_*.jsonl")):
        for line in open(f, encoding="utf-8"):
            x = json.loads(line)
            out[x["id"]] = x
    return out


def changes(A, B):
    assert set(A) == set(B), "row ids differ between the two runs"
    by = C.defaultdict(list)
    other = []
    for i in sorted(A):
        a, b = A[i]["f"], B[i]["f"]
        for k in TRACKED:
            if a.get(k) != b.get(k):
                by[k].append(i)
        if any(a.get(k) != b.get(k) for k in (set(a) | set(b)) - set(TRACKED) - {"availability_note"}):
            other.append(i)
    return by, other


def kind(a, b):
    if a is None:
        return "none_to_value"
    if b is None:
        return "value_to_none"
    return "value_to_value"


def texts():
    con = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
    t = {i: x or "" for i, x in con.execute("select id, full_text from listings")}
    con.close()
    return t


def sample(base, new, out):
    """Seeded rows per field. old and new values are shown in random order as X and Y, with no tag."""
    A, B = load(base), load(new)
    by, _ = changes(A, B)
    T = texts()
    rnd = random.Random(SEED_SAMPLE)
    n = 0
    with open(out, "w", encoding="utf-8") as fo, open(out + ".key", "w", encoding="utf-8") as fk:
        for k in TRACKED:
            ids = by.get(k, [])
            pick = rnd.sample(ids, min(GATE["sample_per_field"], len(ids)))
            for i in pick:
                old, new_v = A[i]["f"].get(k), B[i]["f"].get(k)
                flip = rnd.random() < .5
                fo.write(json.dumps({"n": n, "field": k, "X": new_v if flip else old, "Y": old if flip else new_v,
                                     "text": mask(T[i])[:1200]}, ensure_ascii=False) + "\n")
                fk.write(json.dumps({"n": n, "id": i, "field": k, "x_is_new": flip}) + "\n")
                n += 1
    print("sampled", n, "->", out, "(the .key file stays with the coordinator)")


def resolve(sample_file, answers, out):
    """answers: one {n, pick} per row, pick = X, Y, both_wrong or unclear, from a reader who saw only the sample."""
    key = {}
    for line in open(sample_file + ".key", encoding="utf-8"):
        x = json.loads(line)
        key[x["n"]] = x
    with open(out, "w", encoding="utf-8") as fo:
        for line in open(answers, encoding="utf-8"):
            x = json.loads(line)
            k = key[x["n"]]
            new_side = "X" if k["x_is_new"] else "Y"
            v = {"unclear": "unclear", "both_wrong": "same"}.get(x["pick"]) or ("better" if x["pick"] == new_side else "worse")
            fo.write(json.dumps({"field": k["field"], "id": k["id"], "verdict": v}) + "\n")


def compare(base, new, report=None, labels=None):
    A, B = load(base), load(new)
    by, other = changes(A, B)
    bad = []
    lines = [f"rows {len(A)} vs {len(B)}; pinned today {PIN_TODAY}"]
    for k in TRACKED:
        ids = by.get(k, [])
        kinds = C.Counter(kind(A[i]["f"].get(k), B[i]["f"].get(k)) for i in ids)
        rental = sum(1 for i in ids if A[i]["rental"])
        lines.append(f"{k}: changed {len(ids)} (rental verdict {rental}) {dict(kinds)}")
        if len(ids) > GATE["max_change"][k]:
            bad.append(f"{k}: {len(ids)} changes above max {GATE['max_change'][k]}")
        if kinds["value_to_none"] > GATE["max_value_to_none"][k]:
            bad.append(f"{k}: value to None {kinds['value_to_none']} above max {GATE['max_value_to_none'][k]}")
        top = C.Counter((str(A[i]["f"].get(k))[:24], str(B[i]["f"].get(k))[:24]) for i in ids).most_common(10)
        lines.append("   top: " + "; ".join(f"{a} -> {b} x{n}" for (a, b), n in top))
    for k in TRACKED:
        odd = [i for i in by.get(k, []) if not expected_move(k, A[i]["f"].get(k), B[i]["f"].get(k))]
        lines.append(f"{k}: unexpected moves {len(odd)} " + "; ".join(
            f"{i[-6:]} {str(A[i]['f'].get(k))[:20]!r}->{str(B[i]['f'].get(k))[:20]!r}" for i in odd[:6]))
        if len(odd) > GATE["max_unexpected"]:
            bad.append(f"{k}: {len(odd)} unexpected moves above max {GATE['max_unexpected']}")
    if any(r["f"].get("property_type") not in PTYPES for r in B.values()):
        bad.append("property_type value outside the known set")
    lines.append(f"rows with a change outside the tracked fields: {len(other)}")
    if len(other) > GATE["max_untracked_rows"]:
        bad.append(f"untracked changes {len(other)} above max {GATE['max_untracked_rows']}")
    if labels:
        tally = C.defaultdict(C.Counter)
        for line in open(labels, encoding="utf-8"):
            x = json.loads(line)
            tally[x["field"]][x["verdict"]] += 1        # verdict: better, worse, same, unclear (old vs new, resolved)
        for k, c in tally.items():
            n = sum(c.values())
            lines.append(f"labelled {k}: n={n} {dict(c)}")
            if c["worse"] / n > GATE["max_worse_rate"]:
                bad.append(f"{k}: worse rate {c['worse']}/{n} above {GATE['max_worse_rate']}")
            if c["unclear"] / n > GATE["max_unclear_rate"]:
                bad.append(f"{k}: unclear rate {c['unclear']}/{n} above {GATE['max_unclear_rate']}")
    else:
        bad.append("no labelled sample given: the gate cannot pass without one")
    lines.append("GATE: " + ("PASS" if not bad else "FAIL"))
    lines += [f"  - {b}" for b in bad]
    text = "\n".join(lines)
    print(text)
    if report:
        open(report, "w", encoding="utf-8").write(text + "\n")
    sys.exit(0 if not bad else 1)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    a = sys.argv[1:]
    opt = lambda n: a[a.index(n) + 1] if n in a else None
    if a[0] == "_w":
        worker(a[1], a[2], int(a[3]))
    elif a[0] == "read":
        read_all(a[1], a[2])
    elif a[0] == "sample":
        sample(a[1], a[2], a[3])
    elif a[0] == "resolve":
        resolve(a[1], a[2], a[3])
    elif a[0] == "compare":
        compare(a[1], a[2], opt("--report"), opt("--labels"))
    else:
        sys.exit(__doc__)
