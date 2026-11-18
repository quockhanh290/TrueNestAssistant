"""LF0b: RID data as a second source of ambiguous pairs (read-only).

Why: the TrueNest DB has only 2 brokers, so there are almost no pairs of different sellers. RID (D:\\RentInDanang) holds
~8k Nha Tot rentals (seller = seller.account_id) and ~10k Facebook group posts (seller = first phone).

What it reads (never writes; the sqlite file is opened mode=ro, the json is only read):
- Nha Tot : sale-leads/hidden_files/nhatot_recent_180d/combined.full.with-image-hashes.json (dHash per photo, image URLs)
- Facebook: rental-leads/rental.db  tables listings + image_phashes (hash per photo), photos = r2.dev links in image_urls
- already labelled: rental-leads/nhatot_pipeline/data/processed/nhatot_pair_labels.jsonl (213 pairs) -> EXCLUDED, so
  the new held-out set never overlaps the old one.

"Ambiguous" is the SAME rule as the TrueNest side (suggest_pairs.classify, which uses db.same_unit / db.same_home):
not certain by rule F (>= 2 counted shared photos across sellers) and not unrelated. Kinds: one_photo_rule_no/yes,
same_specs_no_photo, building_photos_only, close_price_area, same_broker_photo (here "broker" = seller).

Photos are NOT copied: each pair carries the image links, the label page shows them by link (see report).
"""
import json
import os
import re
import sqlite3
import sys
from collections import defaultdict

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from db.same_unit import Snapshot, _Index, _Listing  # noqa: E402
from tools.kho_label import suggest_pairs as sp  # noqa: E402

RID_ROOT = os.environ.get("RID_ROOT", r"D:\RentInDanang")
NHATOT_JSON = os.path.join(RID_ROOT, "DanangRental", "sale-leads", "hidden_files", "nhatot_recent_180d",
                           "combined.full.with-image-hashes.json")
FB_DB = os.path.join(RID_ROOT, "rental-leads", "rental.db")
OLD_LABELS = os.path.join(RID_ROOT, "DanangRental", "rental-leads", "nhatot_pipeline", "data", "processed",
                          "nhatot_pair_labels.jsonl")

MIN_HASHES = 2
MAX_PHOTO_FANOUT = 40      # a photo near more listings than this is a building/stock photo: no candidate pairs from it
PER_LISTING_CAP = 3        # one listing appears in at most this many selected pairs
# selection quotas per (group, source combination). LF0c (Khanh 17/11): 140 pairs = 100 cross-seller + 40 same-seller,
# and these 140 ARE the test set ("bo_kiem"): no held-out/train split for this selection.
QUOTA = {
    ("cross_broker", "nhatot|nhatot"): 34, ("cross_broker", "facebook|facebook"): 33,
    ("cross_broker", "facebook|nhatot"): 33,
    ("same_broker", "nhatot|nhatot"): 20, ("same_broker", "facebook|facebook"): 20,
}
TEST_SET = "bo_kiem"
DEFAULT_OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "pairs.jsonl")


# ---- load -------------------------------------------------------------------------------------------------------

def _num(value):
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if number == number else None


def _phone(value):
    first = re.split(r"[,;/]+", str(value or "").strip())[0]
    digits = re.sub(r"\D", "", first)
    if digits.startswith("84") and len(digits) >= 11:
        digits = "0" + digits[2:]
    return digits or None


def _hex_ok(code):
    try:
        return 0 <= int(str(code), 16) < (1 << 64)
    except (TypeError, ValueError):
        return False


def load_nhatot(path=NHATOT_JSON, include_deleted=False):
    """Nha Tot records. Only status 'active' by default: measured, the photo links of deleted ads are all 404."""
    with open(path, encoding="utf-8") as fh:
        rows = json.load(fh)
    out = []
    for row in rows:
        seller = (row.get("seller") or {}).get("account_id")
        status = row.get("listing_status")
        if not seller or (status != "active" and not include_deleted):
            continue
        hashes = row.get("image_dhashes") or []
        urls = row.get("images") or []
        hash_map = {f"i{i}": h for i, h in enumerate(hashes) if _hex_ok(h)}
        out.append({
            "uid": f"nt:{row['external_id']}", "ext_id": str(row["external_id"]), "source": "nhatot",
            "seller": f"nt:{seller}", "status": status, "url": row.get("source_url"),
            "title": row.get("title") or "", "text": row.get("description") or "",
            "parsed": {"price_vnd": row.get("price_vnd"), "district": row.get("district"),
                       "bedrooms": row.get("bedrooms"), "area_m2": row.get("area_m2"),
                       "building_name": (row.get("project") or {}).get("name") or "",
                       "street": row.get("address") or ""},
            "hashes": hash_map, "urls": [u for u in urls if isinstance(u, str)],
        })
    return out


def load_facebook(path=FB_DB):
    conn = sqlite3.connect("file:" + os.path.abspath(path).replace("\\", "/") + "?mode=ro", uri=True)
    try:
        hashes = defaultdict(dict)
        for post_id, idx, code in conn.execute("SELECT post_id, img_index, phash FROM image_phashes"):
            if _hex_ok(code):
                hashes[str(post_id)][f"i{idx}"] = code
        rows = conn.execute(
            "SELECT id, source_post_id, title, excerpt, full_text, price_vnd, bedrooms, area_m2, district_std,"
            " phones, post_url, image_urls, street_norm FROM listings WHERE qc_verdict='PASS' AND price_vnd>0"
            " AND phones IS NOT NULL AND phones!='' AND district_std IS NOT NULL AND bedrooms IS NOT NULL").fetchall()
    finally:
        conn.close()
    out = []
    for lid, post_id, title, excerpt, full_text, price, beds, area, district, phones, url, image_urls, street in rows:
        seller = _phone(phones)
        hash_map = hashes.get(str(post_id))
        if not seller or not hash_map:
            continue
        try:
            urls = json.loads(image_urls) if image_urls else []
        except ValueError:
            urls = []
        out.append({
            "uid": f"fb:{post_id}", "ext_id": str(post_id), "source": "facebook", "seller": f"fb:{seller}",
            "status": None, "url": url, "title": title or "", "text": full_text or excerpt or "",
            "parsed": {"price_vnd": price, "district": district, "bedrooms": beds, "area_m2": area,
                       "building_name": "", "street": street or ""},
            "hashes": hash_map, "urls": [u for u in urls if isinstance(u, str)] if isinstance(urls, list) else [],
        })
    return out


def load_old_pairs(path=OLD_LABELS):
    """Set of frozenset({left_id, right_id}) of the pairs Khanh already labelled (Nha Tot external ids)."""
    out = set()
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            row = json.loads(line)
            out.add(frozenset((str(row["left_id"]), str(row["right_id"]))))
    return out


def eligible(records, min_hashes=MIN_HASHES):
    return [r for r in records
            if (_num(r["parsed"].get("price_vnd")) or 0) > 0 and r["parsed"].get("district")
            and _num(r["parsed"].get("bedrooms")) is not None and len(r["hashes"]) >= min_hashes and r["urls"]]


# ---- pairs ------------------------------------------------------------------------------------------------------

def _memory_db(records):
    """Minimal tg_listings so that the TrueNest Snapshot / classify run unchanged on RID records."""
    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row
    conn.execute("CREATE TABLE tg_listings (id TEXT, broker_id TEXT, parsed TEXT, photo_hashes TEXT, status TEXT)")
    conn.executemany("INSERT INTO tg_listings VALUES (?,?,?,?,NULL)",
                     [(r["uid"], r["seller"], json.dumps(r["parsed"]), json.dumps(r["hashes"])) for r in records])
    return conn


def _candidates(items, prepared):
    """Pairs worth classifying: share a photo, or same district + bedrooms + area within 10%, or same bedrooms +
    area and price within 5%. Everything else cannot become an ambiguous pair, so it is never compared."""
    cands = set()
    photo_index = _Index()
    for uid, item in prepared.items():
        for value in item.hashes:
            photo_index.add(value, uid)
    for uid, item in prepared.items():
        for value in item.hashes:
            near = {tag for _, tag in photo_index.near(value)}
            if len(near) > MAX_PHOTO_FANOUT:
                continue
            for other in near:
                if other != uid:
                    cands.add((uid, other) if uid < other else (other, uid))
    by_beds = defaultdict(list)
    for uid, item in prepared.items():
        if item.bedrooms is not None and item.area:
            by_beds[item.bedrooms].append(uid)
    for uids in by_beds.values():
        uids.sort(key=lambda u: prepared[u].area)
        for i, a_id in enumerate(uids):
            a = prepared[a_id]
            pa = sp._price(items[a_id])
            for b_id in uids[i + 1:]:
                b = prepared[b_id]
                if b.area > a.area * 1.10 + 1e-9:
                    break
                same_district = bool(a.district) and a.district == b.district
                close = b.area <= a.area * 1.05 + 1e-9 and sp._close(pa, sp._price(items[b_id]), 0.05)
                if same_district or close:
                    cands.add((a_id, b_id) if a_id < b_id else (b_id, a_id))
    return cands


def card(record):
    p = record["parsed"]
    return {"id": record["uid"], "source": record["source"], "seller": record["seller"], "status": record["status"],
            "url": record["url"], "title": record["title"][:160], "text": record["text"][:400],
            "price_vnd": p.get("price_vnd"), "district": p.get("district"), "bedrooms": p.get("bedrooms"),
            "area_m2": p.get("area_m2"), "street": p.get("street"), "urls": record["urls"][:7]}


def _combo(a, b):
    return "|".join(sorted((a["source"], b["source"])))


def build_pool(records, old_pairs, seed=sp.SEED):
    """All ambiguous pairs among eligible records minus the already labelled ones.
    Returns (pairs, stats) with stats = counts needed for the report (all before selection)."""
    items = {r["uid"]: {"id": r["uid"], "parsed": r["parsed"]} for r in records}
    by_uid = {r["uid"]: r for r in records}
    conn = _memory_db(records)
    snap = Snapshot(conn)
    prepared = {row["id"]: _Listing(row)
                for row in conn.execute("SELECT id, broker_id, parsed, photo_hashes FROM tg_listings")}
    conn.close()
    stats = {"eligible": len(records), "candidates": 0, "ambiguous": 0, "excluded_old": 0}
    pairs = []
    cands = _candidates(items, prepared)
    stats["candidates"] = len(cands)
    for a_id, b_id in sorted(cands):
        a, b = prepared[a_id], prepared[b_id]
        result = sp.classify(snap, a, b, items[a_id], items[b_id])
        if not result:
            continue
        stats["ambiguous"] += 1
        ra, rb = by_uid[a_id], by_uid[b_id]
        if ra["source"] == rb["source"] == "nhatot" and frozenset((ra["ext_id"], rb["ext_id"])) in old_pairs:
            stats["excluded_old"] += 1
            continue
        kind, reason = result
        same = a.broker == b.broker
        pairs.append({
            "pair_id": f"{a_id}|{b_id}", "a": a_id, "b": b_id, "same_broker": same,
            "group": "same_broker" if same else "cross_broker", "source_combo": _combo(ra, rb),
            "kind": kind, "reason": reason, "priority": sp._priority(kind, a, b, items[a_id], items[b_id]),
            "split": sp.split_for(a_id, b_id, seed), "rule_f_same": bool(snap.same(a, b)),
        })
    return pairs, stats


def select(pairs, by_uid, quota=None, exclude=frozenset()):
    """Per (group, source combo): round-robin over kinds (best priority first), a listing in <= PER_LISTING_CAP pairs.
    `exclude` = uids whose photos could not be copied (LF0c): pairs holding one are skipped, so the same quota is
    refilled with the next best pair of the same group + source combo."""
    quota = QUOTA if quota is None else quota
    used = defaultdict(int)
    out = []
    for (group, combo), want in quota.items():
        pool = defaultdict(list)
        for p in pairs:
            if p["group"] == group and p["source_combo"] == combo:
                pool[p["kind"]].append(p)
        for rows in pool.values():
            rows.sort(key=lambda p: (-p["priority"], p["pair_id"]))
        chosen = 0
        progressing = True
        while chosen < want and progressing:
            progressing = False
            for kind in sorted(pool):
                while pool[kind]:
                    p = pool[kind].pop(0)
                    if p["a"] in exclude or p["b"] in exclude:
                        continue
                    if used[p["a"]] >= PER_LISTING_CAP or used[p["b"]] >= PER_LISTING_CAP:
                        continue
                    used[p["a"]] += 1
                    used[p["b"]] += 1
                    out.append(dict(p, split=TEST_SET, cards={"a": card(by_uid[p["a"]]), "b": card(by_uid[p["b"]])}))
                    chosen += 1
                    progressing = True
                    break
                if chosen >= want:
                    break
    out.sort(key=lambda p: (-p["priority"], p["pair_id"]))
    return out


def summarize(pairs, selected, stats):
    photo_kinds = ("one_photo_rule_no", "one_photo_rule_yes", "same_broker_photo", "building_photos_only")
    lines = [f"RID: tin du dieu kien {stats['eligible']}, cap ung vien {stats['candidates']}, mo ho {stats['ambiguous']},"
             f" loai vi da cham (213 cap cu) {stats['excluded_old']}, con lai {len(pairs)}"]
    for group, target in (("cross_broker", sp.TARGET_CROSS), ("same_broker", sp.TARGET_SAME)):
        rows = [p for p in pairs if p["group"] == group]
        chosen = [p for p in selected if p["group"] == group]
        with_photo = sum(1 for p in rows if p["kind"] in photo_kinds)
        lines.append(f"{group}: goi duoc {len(rows)} cap (trong do co chung anh {with_photo}; muc tieu {target}),"
                     f" chon de gan {len(chosen)} (bo kiem)")
        for combo in sorted({p["source_combo"] for p in rows}):
            sub = [p for p in rows if p["source_combo"] == combo]
            kinds = defaultdict(int)
            for p in sub:
                kinds[p["kind"]] += 1
            lines.append(f"  {combo}: goi duoc {len(sub)}, chon {sum(1 for p in chosen if p['source_combo'] == combo)};"
                         f" theo loai {dict(kinds)}")
    return "\n".join(lines)


def run(out_path=DEFAULT_OUT, seed=sp.SEED, include_deleted=False, nhatot_json=NHATOT_JSON, fb_db=FB_DB,
        old_labels=OLD_LABELS):
    records = eligible(load_nhatot(nhatot_json, include_deleted) + load_facebook(fb_db))
    by_uid = {r["uid"]: r for r in records}
    pairs, stats = build_pool(records, load_old_pairs(old_labels), seed)
    selected = select(pairs, by_uid)
    sp.write_pairs(selected, out_path)
    return pairs, selected, stats
