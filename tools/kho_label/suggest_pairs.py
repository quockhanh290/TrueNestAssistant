"""LF0: suggest AMBIGUOUS listing pairs for Khanh to label (same home / different home).

Reads tg_listings read-only. Eligible = what /kho needs: quality score > 65 and every REQUIRED_LISTING_FIELDS present
(both checked with the existing functions, not rewritten). Pairs that rule F already settles with certainty
(>= 2 counted shared photos across brokers) or that share nothing at all are NOT suggested; the ambiguous middle is.

Run:  python tools/kho_label/suggest_pairs.py [--db PATH] [--out PATH] [--seed N]
Output: JSONL, one pair per line, highest priority first. 'split' (held_out 30% / train) is fixed here by a hash of
the seed + the sorted ids, so it never changes between runs.
"""
import argparse
import hashlib
import json
import os
import sqlite3
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from core import schema  # noqa: E402
from db import listing_rules  # noqa: E402
from db.same_unit import Snapshot, _Listing, _near  # noqa: E402

QUALITY_MIN = 65  # strictly greater
HELD_OUT_SHARE = 0.30
SEED = 20261117
TARGET_CROSS, TARGET_SAME = 100, 40
CAP_PER_GROUP = 600
DEFAULT_OUT = os.path.join(os.path.dirname(__file__), "pairs.jsonl")

# base priority per kind: bigger = more informative to label
KIND_BASE = {
    "one_photo_rule_no": 100,    # 1 shared photo but district/bedroom/area differ: rule says different
    "one_photo_rule_yes": 80,    # 1 shared photo and everything matches: rule says same on thin evidence
    "same_specs_no_photo": 60,   # same district+bedrooms+area (+-10%), no counted shared photo
    "building_photos_only": 50,  # shares only photos that many brokers have (building photos)
    "close_price_area": 40,      # area and price within 5%, same bedrooms, other district
    "same_broker_photo": 70,     # same broker, shares a photo
}


def default_db_path():
    from core import config
    return config.DB_PATH


def _json(value, default):
    try:
        data = json.loads(value) if isinstance(value, str) else value
    except (TypeError, ValueError):
        return default
    return data if isinstance(data, type(default)) else default


def eligible(conn, min_quality=QUALITY_MIN):
    """{id: listing dict} of listings that pass the /kho gate."""
    rows = conn.execute("SELECT id, broker_id, raw_text, photos, parsed, status FROM tg_listings"
                        " WHERE COALESCE(status,'') NOT IN ('deleted','draft')").fetchall()
    out = {}
    for row in rows:
        parsed = _json(row[4], {})
        photos = _json(row[3], [])
        listing = {"id": row[0], "broker_id": row[1], "parsed": parsed, "photos": photos, "status": row[5]}
        if listing_rules.critical_missing_fields(listing):
            continue
        score = schema.quality_score(parsed, listing_rules.listing_photo_count(listing))[0]
        if not score > min_quality:
            continue
        listing["score"] = score
        listing["raw_text"] = row[2] or ""
        out[row[0]] = listing
    return out


def _close(a, b, tolerance):
    return bool(a) and bool(b) and a > 0 and b > 0 and abs(a - b) <= tolerance * min(a, b)


def _price(item):
    try:
        value = float(item["parsed"].get("price_vnd"))
    except (TypeError, ValueError):
        return None
    return value if value > 0 else None


def shared_count(snap, a, b, counted=True):
    ha = snap.counted(a) if counted else list(a.hashes)
    hb = snap.counted(b) if counted else list(b.hashes)
    if not ha or not hb:
        return 0
    return min(sum(1 for x in ha if any(_near(x, y) for y in hb)),
               sum(1 for y in hb if any(_near(y, x) for x in ha)))


def classify(snap, a, b, la, lb):
    """(kind, reason) for an ambiguous pair, or None when the pair is certain or unrelated."""
    cross = a.broker != b.broker
    shared = shared_count(snap, a, b)
    if cross and shared >= 2:
        return None  # rule F is certain: same home
    district_eq = bool(a.district) and a.district == b.district
    bed_eq = a.bedrooms is not None and a.bedrooms == b.bedrooms
    area_eq = _close(a.area, b.area, 0.10)
    if not cross:
        if shared >= 1:
            return "same_broker_photo", f"cùng môi giới, {shared} ảnh chung"
    elif shared >= 1:
        if snap.same(a, b):
            return "one_photo_rule_yes", "1 ảnh chung, cùng quận, phòng ngủ, diện tích"
        why = [name for name, ok in (("quận", district_eq), ("phòng ngủ", bed_eq), ("diện tích", area_eq)) if not ok]
        return "one_photo_rule_no", "1 ảnh chung nhưng lệch " + ", ".join(why)
    if district_eq and bed_eq and area_eq:
        return "same_specs_no_photo", "cùng quận, phòng ngủ, diện tích ±10%, chưa chung ảnh"
    if shared_count(snap, a, b, counted=False) >= 1 and district_eq and bed_eq:
        return "building_photos_only", "chỉ chung ảnh phổ biến (tòa nhà), cùng quận và phòng ngủ"
    pa, pb = _price(la), _price(lb)
    if bed_eq and _close(a.area, b.area, 0.05) and _close(pa, pb, 0.05) and not district_eq:
        return "close_price_area", "diện tích và giá lệch ≤5%, cùng phòng ngủ, khác quận"
    return None


def split_for(a_id, b_id, seed=SEED):
    ids = sorted((str(a_id), str(b_id)))
    digest = hashlib.sha1(f"{seed}:{ids[0]}|{ids[1]}".encode()).digest()
    fraction = int.from_bytes(digest[:8], "big") / float(1 << 64)
    return "held_out" if fraction < HELD_OUT_SHARE else "train"


def _priority(kind, a, b, la, lb):
    bonus = 0.0
    if _close(a.area, b.area, 0.02):
        bonus += 5
    if _close(_price(la), _price(lb), 0.03):
        bonus += 5
    name_a, name_b = la["parsed"].get("building_name"), lb["parsed"].get("building_name")
    if name_a and name_a == name_b:
        bonus += 5
    return KIND_BASE[kind] + bonus


def build_pairs(conn, seed=SEED, min_quality=QUALITY_MIN):
    items = eligible(conn, min_quality)
    snap = Snapshot(conn)
    prepared = {}
    for listing_id in items:
        row = conn.execute("SELECT id, broker_id, parsed, photo_hashes FROM tg_listings WHERE id=?",
                           (listing_id,)).fetchone()
        prepared[listing_id] = _Listing(row)
    ids = sorted(prepared)
    pairs = []
    for i, a_id in enumerate(ids):
        for b_id in ids[i + 1:]:
            a, b = prepared[a_id], prepared[b_id]
            result = classify(snap, a, b, items[a_id], items[b_id])
            if not result:
                continue
            kind, reason = result
            same_broker = a.broker == b.broker
            pairs.append({
                "pair_id": f"{a_id}|{b_id}", "a": a_id, "b": b_id,
                "same_broker": same_broker, "group": "same_broker" if same_broker else "cross_broker",
                "kind": kind, "reason": reason,
                "priority": _priority(kind, a, b, items[a_id], items[b_id]),
                "split": split_for(a_id, b_id, seed),
                "rule_f_same": bool(snap.same(a, b)),
            })
    out = []
    for group in ("cross_broker", "same_broker"):
        out.extend(sorted((p for p in pairs if p["group"] == group),
                          key=lambda p: (-p["priority"], p["pair_id"]))[:CAP_PER_GROUP])
    out.sort(key=lambda p: (-p["priority"], p["pair_id"]))
    return out, len(items)


def write_pairs(pairs, out_path):
    with open(out_path, "w", encoding="utf-8", newline="\n") as fh:
        for pair in pairs:
            fh.write(json.dumps(pair, ensure_ascii=False) + "\n")


def summarize(pairs, n_eligible):
    lines = [f"Tin du dieu kien kho: {n_eligible}"]
    for group, target in (("cross_broker", TARGET_CROSS), ("same_broker", TARGET_SAME)):
        rows = [p for p in pairs if p["group"] == group]
        held = sum(1 for p in rows if p["split"] == "held_out")
        kinds = {}
        for p in rows:
            kinds[p["kind"]] = kinds.get(p["kind"], 0) + 1
        status = "DAT" if len(rows) >= target else f"THIEU {target - len(rows)} (muc tieu {target})"
        lines.append(f"{group}: {len(rows)} cap, held_out {held}, {status}; theo loai {kinds}")
    return "\n".join(lines)


def connect_ro(path):
    conn = sqlite3.connect("file:" + os.path.abspath(path).replace("\\", "/") + "?mode=ro", uri=True)
    conn.row_factory = sqlite3.Row
    return conn


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", default=None)
    ap.add_argument("--out", default=DEFAULT_OUT)
    ap.add_argument("--seed", type=int, default=SEED)
    ap.add_argument("--source", choices=("truenest", "rid"), default="truenest",
                    help="truenest = the TrueNest DB (default); rid = Nha Tot + Facebook data of RID (D:/RentInDanang), read-only")
    ap.add_argument("--rid-include-deleted", action="store_true", help="also Nha Tot ads that are no longer active")
    ap.add_argument("--min-quality", type=float, default=QUALITY_MIN, help="strict lower bound; default 65 = the /kho gate")
    args = ap.parse_args(argv)
    if args.source == "rid":
        from tools.kho_label import rid_source
        pool, selected, stats = rid_source.run(args.out, args.seed, args.rid_include_deleted)
        print(rid_source.summarize(pool, selected, stats))
        print("Da ghi", args.out)
        return
    conn = connect_ro(args.db or default_db_path())
    try:
        pairs, n = build_pairs(conn, args.seed, args.min_quality)
    finally:
        conn.close()
    write_pairs(pairs, args.out)
    print(summarize(pairs, n))
    print("Da ghi", args.out)


if __name__ == "__main__":
    main()
