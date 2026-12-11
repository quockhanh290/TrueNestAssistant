"""KHOREVIEW v2 (21/11/2026) - BAN NHAP CHUA CHAY, chua qua pytest. Dich den: db/kho_review.py trong worktree
agent-a50474c6851f8d3d7. Spec: .coord/khoreview/spec.md.

Moi thu quyet dinh nam o day (R24: khong telegram, khong webapp); webapp/api_admin.py chi doc input, goi ham, tra JSON;
`python -m db.kho_review tick` la job moi gio.
"""
import base64
import hashlib
import hmac
import json
import logging
import re
import sqlite3
import sys
import time
from contextlib import closing

from core import config
from db import descsrc, unit_pick, vntime
from db.core import connect
from db.listings import _listing_dict
from media.listing_photos import list_entries

log = logging.getLogger(__name__)

GROUP_BATCH = 5
MAX_WAIT_SECONDS = 3 * 86400
BUTTON_TEXT = "Mở trang chấm"
REVIEW_PATH = "/admin/khoreview"


def webapp_path(path):
    """Duong mini app moi gioi theo cong tac WEBAPP_UI (v2/v3), doc luc goi; gia tri la -> v2 (cung luat core.utils.webapp_url)."""
    ui = config.WEBAPP_UI if config.WEBAPP_UI in ("v2", "v3") else "v2"
    return "/" + ui + "/" + str(path).lstrip("/")
PHOTO_TTL = 3600
PHOTO_ROUTE = "/api/admin/khophoto/"

COMPARE_ROWS = (
    ("price_vnd", "price", "Giá thuê"), ("deposit_months", "price", "Cọc"),
    ("min_lease_months", "price", "Thuê tối thiểu"), ("management_fee", "price", "Phí quản lý"),
    ("electricity_price", "price", "Điện"), ("water_price", "price", "Nước"),
    ("property_type", "unit", "Loại nhà"), ("bedrooms", "unit", "Phòng ngủ"), ("bathrooms", "unit", "WC"),
    ("area_m2", "unit", "Diện tích"), ("floor_number", "unit", "Tầng"), ("house_floors", "unit", "Số tầng nhà"),
    ("unit_number", "unit", "Số căn"), ("building_name", "unit", "Toà nhà"),
    ("balcony_direction", "unit", "Ban công"), ("view", "unit", "View"), ("furnishing", "unit", "Nội thất"),
    ("district", "location", "Quận"), ("ward", "location", "Phường"), ("street", "location", "Đường"),
    ("alley_info", "location", "Hẻm"),
    ("available_from", "terms", "Ngày trống"), ("pet_policy", "terms", "Thú cưng"),
    ("foreigner_ok", "terms", "Người nước ngoài"), ("ev_policy", "terms", "Xe điện"),
    ("lease_type", "terms", "Hợp đồng"),
    ("highlights", "content", "Điểm nổi bật"), ("amenities", "content", "Tiện ích"),
    ("description", "content", "Mô tả"), ("photo_count", "content", "Số ảnh"),
    ("primary_phone", "contact", "SĐT"), ("username", "contact", "Username"),
)
LOCKED_FIELDS = ("price_vnd", "available_from", "primary_phone", "username")
KHO_FIELDS = (
    "district", "ward", "property_type", "bedrooms", "bathrooms", "area_m2", "floor_number", "furnishing",
    "available_from", "min_lease_months", "deposit_months", "pet_policy", "management_fee", "electricity_price",
    "water_price", "balcony_direction", "view", "lease_type", "pay_months", "foreigner_ok", "ev_policy",
    "property_subtype", "house_floors", "amenities", "highlights", "description",
)
_UTILITY_PAIRS = {"electricity_price": "electricity_unit", "water_price": "water_unit"}
_LIST_FIELDS = ("amenities", "highlights")
_DIFF_VI = {"district": "quận", "bedrooms": "số phòng ngủ", "area": "diện tích"}
_STREET_NUMBER = re.compile(r"^\s*(?:số\s*)?\d+[\w/\-]*\s*,?\s*", re.I)


class KhoReviewError(Exception):
    def __init__(self, code, text_vi, status=400, **extra):
        super().__init__(code)
        self.code, self.text_vi, self.status, self.extra = code, text_vi, status, extra

    def body(self):
        return {"error": self.code, "error_vi": self.text_vi, **self.extra}


def _bad(text="Dữ liệu gửi lên chưa đúng."):
    return KhoReviewError("bad_request", text, 400)


# ---- schema -------------------------------------------------------------------------------------------------------

def _migrate_kho_review(conn):
    conn.execute("""CREATE TABLE IF NOT EXISTS kho_review_pairs (
        a_id TEXT NOT NULL, b_id TEXT NOT NULL, source TEXT NOT NULL,
        diff TEXT NOT NULL DEFAULT '[]', score REAL, state TEXT NOT NULL DEFAULT 'open',
        first_seen REAL NOT NULL, last_seen REAL NOT NULL, notified_at REAL,
        PRIMARY KEY (a_id, b_id))""")
    conn.execute("""CREATE TABLE IF NOT EXISTS kho_review_labels (
        id INTEGER PRIMARY KEY AUTOINCREMENT, a_id TEXT NOT NULL, b_id TEXT NOT NULL, label TEXT NOT NULL,
        labeled_by INTEGER NOT NULL, labeled_at REAL NOT NULL, source TEXT,
        snapshot TEXT NOT NULL DEFAULT '{}', superseded_at REAL)""")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_kho_review_labels_pair ON kho_review_labels(a_id, b_id, superseded_at)")
    conn.execute("""CREATE TABLE IF NOT EXISTS kho_review_merges (
        id INTEGER PRIMARY KEY AUTOINCREMENT, a_id TEXT NOT NULL, b_id TEXT NOT NULL, label_id INTEGER NOT NULL,
        shown_id TEXT NOT NULL, shown_set INTEGER NOT NULL DEFAULT 0, choices TEXT NOT NULL DEFAULT '{}',
        fingerprints TEXT NOT NULL DEFAULT '{}', published_by INTEGER NOT NULL, published_at REAL NOT NULL,
        ended_at REAL, ended_reason TEXT)""")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_kho_review_merges_pair ON kho_review_merges(a_id, b_id, ended_at)")
    conn.execute("CREATE TABLE IF NOT EXISTS kho_review_meta (key TEXT PRIMARY KEY, value TEXT NOT NULL)")
    conn.execute("""CREATE TABLE IF NOT EXISTS kho_entry_aliases (
        old_id TEXT PRIMARY KEY, new_id TEXT NOT NULL, created_at REAL NOT NULL)""")


def _now(now):
    return time.time() if now is None else now


def _key(a, b):
    return (a, b) if a < b else (b, a)


def _json(value, default):
    try:
        out = json.loads(value) if isinstance(value, str) else value
    except (TypeError, ValueError):
        return default
    return out if isinstance(out, type(default)) else default


def _admin(admin_id):
    if not config.is_admin(admin_id):
        raise KhoReviewError("not_admin", "Trang này chỉ dành cho quản trị.", 403)


# ---- readers ------------------------------------------------------------------------------------------------------

def current_label_rows(ids, conn):
    """[(a, b, label)] nhan same/different dang hieu luc (cu truoc). Mot ben da xoa thi nhan vo hieu."""
    try:
        rows = conn.execute(
            "SELECT l.a_id, l.b_id, l.label FROM kho_review_labels l"
            " JOIN tg_listings x ON x.id=l.a_id JOIN tg_listings y ON y.id=l.b_id"
            " WHERE l.superseded_at IS NULL AND l.label IN ('same','different')"
            " AND COALESCE(x.status,'')!='deleted' AND COALESCE(y.status,'')!='deleted'"
            " ORDER BY l.labeled_at, l.a_id, l.b_id").fetchall()
    except sqlite3.OperationalError:
        return []
    wanted = None if ids is None else set(ids)
    return [(r[0], r[1], r[2]) for r in rows if wanted is None or (r[0] in wanted and r[1] in wanted)]


def current_labels(ids, conn):
    return {(a, b): label for a, b, label in current_label_rows(ids, conn)}


def current_merges(ids, conn):
    try:
        rows = conn.execute(
            "SELECT m.* FROM kho_review_merges m"
            " JOIN kho_review_labels l ON l.id=m.label_id AND l.superseded_at IS NULL AND l.label='same'"
            " JOIN tg_listings x ON x.id=m.a_id JOIN tg_listings y ON y.id=m.b_id"
            " WHERE m.ended_at IS NULL AND COALESCE(x.status,'')!='deleted' AND COALESCE(y.status,'')!='deleted'"
            " ORDER BY m.published_at, m.id").fetchall()
    except sqlite3.OperationalError:
        return []
    wanted = None if ids is None else set(ids)
    out = []
    for row in rows:
        if wanted is not None and not (row["a_id"] in wanted and row["b_id"] in wanted):
            continue
        out.append({"id": row["id"], "a_id": row["a_id"], "b_id": row["b_id"], "label_id": row["label_id"],
                    "shown_id": row["shown_id"], "shown_set": int(row["shown_set"] or 0),
                    "choices": _json(row["choices"], {}), "fingerprints": _json(row["fingerprints"], {}),
                    "published_at": row["published_at"]})
    return out


def _load(conn, ids):
    out = {}
    for listing_id in ids:
        row = conn.execute("SELECT * FROM tg_listings WHERE id=?", (listing_id,)).fetchone()
        if row:
            out[listing_id] = _listing_dict(row)
    return out


def _broker(conn, broker_id):
    return conn.execute("SELECT display_name, name, username FROM brokers WHERE user_id=?", (broker_id,)).fetchone()


# ---- field values -------------------------------------------------------------------------------------------------

def _empty(value):
    return value is None or value == [] or value == () or (isinstance(value, str) and not value.strip())


def field_value(listing, field):
    from db import public_stock
    from core import schema
    if field == "description":
        return descsrc.public_description(listing) or ""
    parsed = schema.normalize_parsed((listing or {}).get("parsed") or {})
    if field in _LIST_FIELDS:
        return public_stock._clean(parsed.get(field) or [])
    if field == "pet_policy":
        from db import listing_rules
        value = parsed.get(field)
        if _empty(value):
            value = listing_rules.listing_pet_policy(parsed)
        return public_stock._clean(value)
    return public_stock._clean(parsed.get(field))


def _fp(value):
    return hashlib.sha1(json.dumps(value, sort_keys=True, ensure_ascii=False, default=str).encode("utf-8")).hexdigest()


def valid_choices(merge, by_id):
    """({field: listing id} con hieu luc, [field nguon da doi]). Lua chon con hieu luc khi tin nguon con trong nha
    va truong cua no van la gia tri luc admin chon (D19)."""
    held, changed = {}, []
    for field, listing_id in (merge.get("choices") or {}).items():
        listing = by_id.get(listing_id)
        if (listing is not None and field in KHO_FIELDS and field not in LOCKED_FIELDS
                and _fp(field_value(listing, field)) == (merge.get("fingerprints") or {}).get(field)):
            held[field] = listing_id
        else:
            changed.append(field)
    return held, changed


def _hash_ints(listing, item):
    hashes = listing.get("photo_hashes") or {}
    out = []
    for key in (item.get("web_url"), item.get("telegram_file_id")):
        value = hashes.get(key) if key else None
        try:
            if value is not None:
                out.append(int(str(value), 16))
        except (TypeError, ValueError):
            pass
    return out


def build_entry(unit, brokers, lang, merges=(), path=None, info=None):
    """MOT builder duy nhat cua entry kho (spec 7.1). unit = {"copies": [(broker_id, listing)], "rep": (...)}."""
    from db import public_stock
    copies = list(unit["copies"])
    by_id = {listing["id"]: (broker_id, listing) for broker_id, listing in copies}
    priced = unit_pick.price_info(copies, path)      # path None = the configured database, as everywhere else
    rep = priced["rep"]
    ordered = sorted(merges or (), key=lambda m: (m.get("published_at") or 0, m.get("id") or 0))
    broker_id, listing = rep
    entry = {"id": str(listing["id"]), "price_vnd": public_stock._price(listing), "copies": len(copies),
             "broker_count": len({bid for bid, _ in copies}),
             "quality": public_stock.listing_rules.listing_quality(listing),
             "broker": {"name": public_stock._public_name(brokers.get(broker_id), lang)}}
    marks = {}
    field_sources = {}
    others = [pair for pair in unit_pick.copy_order(copies) if pair[1]["id"] != listing["id"]]
    chosen = {}
    if len(copies) > 1:
        listings = {lid: pair[1] for lid, pair in by_id.items()}
        for merge in ordered:
            held, _ = valid_choices(merge, listings)
            for field in (merge.get("choices") or {}):
                chosen.pop(field, None)
            chosen.update(held)
    for field in KHO_FIELDS:
        value = field_value(listing, field)
        source_pair = rep
        if field in chosen and chosen[field] in by_id:
            source_pair = by_id[chosen[field]]
            value = field_value(source_pair[1], field)
            marks[field] = "chosen"
        elif _empty(value) and len(copies) > 1 and (field not in LOCKED_FIELDS or field == "available_from"):
            for _, other in others:
                candidate = field_value(other, field)
                if not _empty(candidate):
                    value = candidate
                    source_pair = next(pair for pair in copies if pair[1]["id"] == other["id"])
                    marks[field] = "filled"
                    break
        entry[field] = value
        if field == "house_floors" and entry.get("property_type") not in ("house", "villa"):
            entry[field] = value = None
        if not _empty(value):
            field_sources[field] = [{"value": value, "listing_id": source_pair[1]["id"],
                                     "broker_id": source_pair[0]}]
        if field in _UTILITY_PAIRS:
            unit_field = _UTILITY_PAIRS[field]
            source = listing
            if field in chosen and chosen[field] in by_id:
                source = by_id[chosen[field]][1]
            elif _empty(field_value(listing, field)) and not _empty(value):
                source = next((other for _, other in others if field_value(other, field) == value), listing)
            entry[unit_field] = field_value(source, unit_field)
            if not _empty(entry[unit_field]):
                source_broker = next(b for b, item in copies if item["id"] == source["id"])
                field_sources[unit_field] = [{"value": entry[unit_field], "listing_id": source["id"],
                                              "broker_id": source_broker}]
    for field in _LIST_FIELDS:
        combined = []
        for _, source in [rep, *others]:
            for value in field_value(source, field) or []:
                key = str(value).strip().casefold()
                if key and all(str(old).strip().casefold() != key for old in combined):
                    combined.append(value)
        entry[field] = combined
        field_sources[field] = []
        for value in combined:
            for source_broker, source in [rep, *others]:
                if any(str(item).strip().casefold() == str(value).strip().casefold()
                       for item in field_value(source, field) or []):
                    field_sources[field].append({"value": value, "listing_id": source["id"],
                                                 "broker_id": source_broker})
                    break
    stats = {"shown": 0, "other": 0, "dropped": 0}
    if len(copies) == 1:
        from db import same_home
        taken, unique = [], []
        for item in list_entries(listing):
            if not (item.get("telegram_file_id") or item.get("web_url")):
                continue
            hashes = _hash_ints(listing, item)
            if hashes and any(same_home.near(h, old) for h in hashes for old in taken):
                stats["dropped"] += 1
                continue
            unique.append({"ref": item["id"], "web_url": item.get("web_url") or None})
            taken.extend(hashes)
        entry["photos"] = unique
        stats["shown"] = sum(1 for p in entry["photos"] if p["web_url"])
    else:
        from db import same_home
        taken, photos = [], []
        for item in list_entries(listing):
            if item.get("web_url"):
                photos.append({"ref": item["id"], "web_url": item["web_url"]})
                taken.extend(_hash_ints(listing, item))
                stats["shown"] += 1
        for _, other in others:
            for item in list_entries(other):
                if not item.get("web_url"):
                    continue
                hashes = _hash_ints(other, item)
                if hashes and any(same_home.near(h, t) for h in hashes for t in taken):
                    stats["dropped"] += 1
                    continue
                photos.append({"ref": item["id"], "web_url": item["web_url"]})
                taken.extend(hashes)
                stats["other"] += 1
        entry["photos"] = photos
    quality_parsed = dict(listing.get("parsed") or {})
    for _, other in others:
        for key, value in (other.get("parsed") or {}).items():
            if _empty(quality_parsed.get(key)) and not _empty(value):
                quality_parsed[key] = value
    quality_parsed.update({field: entry.get(field) for field in KHO_FIELDS})
    quality_parsed["price_vnd"] = entry["price_vnd"]
    quality_parsed["primary_phone"] = (listing.get("parsed") or {}).get("primary_phone")
    # listing_quality reads photos through media.listing_photos.normalize_entries,
    # which drops entries without "id"; the card photos carry the id as "ref".
    quality_photos = [{"id": str(photo["ref"]), "web_url": photo.get("web_url")}
                      for photo in entry["photos"] if photo.get("ref")]
    entry["quality"] = public_stock.listing_rules.listing_quality(
        {"parsed": quality_parsed, "photos": quality_photos, "status": "submitted"})
    prices = sorted({_price for _price in (public_stock._price(item) for _, item in copies) if _price is not None})
    if len(prices) > 1:
        entry["other_prices"] = [price for price in prices if price != entry["price_vnd"]]
        entry["price_counts"] = [{"price_vnd": price,
                                  "count": sum(public_stock._price(item) == price for _, item in copies)}
                                 for price in prices]
    suspects = priced.get("suspect_prices", [])
    if suspects:
        entry["suspect_prices"] = suspects
    entry["updated_at"] = max(max(item.get("confirmed_at") or 0,
                                   item.get("public_updated_at") or 0,
                                   item.get("created_at") or 0) for _, item in copies)
    if info is not None:
        photo_sources = []
        owners = {item.get("id"): (source["id"], broker_id) for broker_id, source in copies
                  for item in list_entries(source)}
        for photo in entry["photos"]:
            owner = owners.get(photo["ref"])
            if owner:
                photo_sources.append({**photo, "listing_id": owner[0], "broker_id": owner[1]})
        info["marks"], info["photos"] = marks, stats
        info["sources"] = {"fields": field_sources, "photos": photo_sources,
                           "prices": [{"price_vnd": public_stock._price(source), "listing_id": source["id"],
                                       "broker_id": broker_id,
                                       "state": "main" if source["id"] == entry["id"] else "other"}
                                      for broker_id, source in copies]}
    return entry


# ---- helpers on listings ------------------------------------------------------------------------------------------

def _num(value):
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if number == number else None


def _num_text(value):
    number = _num(value)
    if number is None:
        return None
    return str(int(number)) if number == int(number) else ("%g" % number)


def _bedrooms(parsed):
    return 0 if parsed.get("property_type") == "studio" else _num(parsed.get("bedrooms"))


def diff_fields(a, b):
    from db import same_unit
    pa, pb = (a.get("parsed") or {}), (b.get("parsed") or {})
    out = []
    da, db_ = same_unit._district(pa.get("district")), same_unit._district(pb.get("district"))
    if not da or da != db_:
        out.append("district")
    ba, bb = _bedrooms(pa), _bedrooms(pb)
    if ba is None or ba != bb:
        out.append("bedrooms")
    xa, xb = _num(pa.get("area_m2")), _num(pb.get("area_m2"))
    if not xa or not xb or xa <= 0 or xb <= 0 or abs(xa - xb) * 10 > min(xa, xb):
        out.append("area")
    return out


def reason_vi(pair):
    source = pair.get("source")
    if source == "lf":
        score = pair.get("score")
        return "Ảnh gần giống (điểm %.2f)" % float(score if score is not None else 0)
    if source == "avail":
        gap = next((str(d)[4:] for d in (pair.get("diff") or []) if str(d).startswith("gap:")), "0")
        score = pair.get("score")
        return "Chung %d ảnh, giá lệch %s%%" % (int(score if score is not None else 0), gap)
    if source == "conflict":
        return "Luật nói cùng căn nhưng mâu thuẫn với nhãn Khác căn đã chấm"
    diff = [_DIFF_VI[d] for d in (pair.get("diff") or []) if d in _DIFF_VI]
    return "Chung 1 ảnh; lệch " + ", ".join(diff) if diff else "Chung 1 ảnh"


def side_text(listing):
    """'12tr · 2PN · 65m² · Hải Châu' (khong duong, so nha, toa nha, SDT, ten)."""
    from core.utils import fmt_price
    parsed = (listing or {}).get("parsed") or {}
    parts = []
    try:
        parts.append(fmt_price(int(parsed.get("price_vnd"))))
    except (TypeError, ValueError):
        pass
    if parsed.get("property_type") == "studio":
        parts.append("Studio")
    elif _num_text(parsed.get("bedrooms")):
        parts.append(_num_text(parsed.get("bedrooms")) + "PN")
    if _num_text(parsed.get("area_m2")):
        parts.append(_num_text(parsed.get("area_m2")) + "m²")
    if str(parsed.get("district") or "").strip():
        parts.append(str(parsed["district"]).strip())
    return " · ".join(parts)


def _street(value):
    from db import public_stock
    text = _STREET_NUMBER.sub("", str(value or "")).strip()
    return (public_stock._clean(text) or None) if text else None


# ---- queue --------------------------------------------------------------------------------------------------------

def _pair_table_ok(conn):
    return conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='kho_review_pairs'").fetchone()


def _upsert_pair(conn, key, source, diff, score, now):
    row = conn.execute("SELECT source, state FROM kho_review_pairs WHERE a_id=? AND b_id=?", key).fetchone()
    diff_json = json.dumps(diff)
    if row is None:
        conn.execute("INSERT INTO kho_review_pairs(a_id, b_id, source, diff, score, state, first_seen, last_seen)"
                     " VALUES (?,?,?,?,?,'open',?,?)", (key[0], key[1], source, diff_json, score, now, now))
        return True
    keep = row["source"] if (row["source"] in ("lf", "avail") and source != row["source"]
                             and row["state"] == "open") else source
    came_back = row["state"] != "open"
    conn.execute("UPDATE kho_review_pairs SET source=?, diff=?, score=COALESCE(?, score), state='open', last_seen=?"
                 " WHERE a_id=? AND b_id=?", (keep, diff_json, score, now, key[0], key[1]))
    return came_back


def scan(path=None, now=None):
    """Tim cac cap luat F khong quyet duoc (maybe khac MG) + canh sure bi nhan Khac can tu choi."""
    from db import public_stock, same_unit
    now = _now(now)
    with closing(connect(path)) as conn:
        if not _pair_table_ok(conn):
            return {"open": 0, "new": 0, "gone": 0}
        copies = public_stock.kho_copies(conn, path)
        labels = {(a, b) for a, b in conn.execute(
            "SELECT a_id, b_id FROM kho_review_labels WHERE superseded_at IS NULL").fetchall()}
    banned = unit_pick.banned_brokers([broker_id for broker_id, _ in copies], path)
    by_id = {listing["id"]: listing for broker_id, listing in copies if broker_id not in banned}
    owner = {listing["id"]: broker_id for broker_id, listing in copies}
    out = same_unit.analyse(list(by_id), path, human_labels=True)
    home = {}
    for index, group in enumerate(out["groups"]):
        for listing_id in group:
            home[listing_id] = index
    seen = {}
    for pair, verdict in out["verdicts"].items():
        a, b = pair
        if owner.get(a) is not None and owner.get(a) == owner.get(b):
            continue          # SAMEMG2 (Khanh 29/11): same-broker "maybe" is the broker's call, never the admin queue
        if verdict == "maybe" and home.get(a) != home.get(b):
            seen[pair] = ("rule", diff_fields(by_id[a], by_id[b]))
    for pair in out["refused"]:
        if owner.get(pair[0]) is not None and owner.get(pair[0]) == owner.get(pair[1]):
            continue          # SAMEMG2: a same-broker pair is never the admin's to judge
        if pair not in labels:
            seen[pair] = ("conflict", diff_fields(by_id[pair[0]], by_id[pair[1]]))
    new = gone = 0
    with closing(connect(path)) as conn:
        conn.execute("BEGIN IMMEDIATE")
        for key, (source, diff) in sorted(seen.items()):
            if _upsert_pair(conn, key, source, diff, None, now):
                new += 1
        for row in conn.execute("SELECT a_id, b_id, source FROM kho_review_pairs WHERE state='open'").fetchall():
            key = (row["a_id"], row["b_id"])
            if key in seen:
                continue
            if row["source"] in ("lf", "avail") and row["a_id"] in by_id and row["b_id"] in by_id:
                continue
            conn.execute("UPDATE kho_review_pairs SET state='gone' WHERE a_id=? AND b_id=?", key)
            gone += 1
        conn.commit()
        open_now = len(_open_pairs(conn))
    return {"open": open_now, "new": new, "gone": gone}


def offer_pairs(pairs, source="lf", path=None, now=None):
    """Late fusion de xuat [(a_id, b_id, score)]. Cung MG, tin xoa/khong ton tai, cap da co nhan -> bo."""
    now = _now(now)
    with closing(connect(path)) as conn:
        if not _pair_table_ok(conn):
            return 0
        conn.execute("BEGIN IMMEDIATE")
        labeled = {(a, b) for a, b in conn.execute(
            "SELECT a_id, b_id FROM kho_review_labels WHERE superseded_at IS NULL").fetchall()}
        added = 0
        for item in pairs or ():
            a, b, score = item[:3]
            extra = list(item[3]) if len(item) > 3 else []
            if not a or not b or a == b:
                continue
            key = _key(str(a), str(b))
            if key in labeled:
                continue
            listings = _load(conn, key)
            if len(listings) < 2 or any(l.get("status") == "deleted" for l in listings.values()):
                continue
            if listings[key[0]]["broker_id"] == listings[key[1]]["broker_id"]:
                continue
            if _upsert_pair(conn, key, source,
                             diff_fields(listings[key[0]], listings[key[1]]) + extra, score, now):
                added += 1
        conn.commit()
    return added


def _open_pairs(conn):
    try:
        rows = conn.execute("SELECT * FROM kho_review_pairs WHERE state='open'"
                            " ORDER BY first_seen, a_id, b_id").fetchall()
        labeled = {(a, b) for a, b in conn.execute(
            "SELECT a_id, b_id FROM kho_review_labels WHERE superseded_at IS NULL").fetchall()}
    except sqlite3.OperationalError:
        return []
    return [r for r in rows if (r["a_id"], r["b_id"]) not in labeled]


def _groups(conn):
    """[(group dict, [pair rows])], cu truoc. Nhom = thanh phan lien thong cua cac cap dang cho."""
    rows = _open_pairs(conn)
    parent = {}

    def find(x):
        parent.setdefault(x, x)
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    for row in rows:
        parent[find(row["b_id"])] = find(row["a_id"])
    comps = {}
    for row in rows:
        comps.setdefault(find(row["a_id"]), []).append(row)
    out = []
    for comp_rows in comps.values():
        ids = sorted({i for r in comp_rows for i in (r["a_id"], r["b_id"])})
        comp_rows = sorted(comp_rows, key=lambda r: (r["a_id"], r["b_id"]))
        group = {"id": "g_" + hashlib.sha1(",".join(ids).encode()).hexdigest()[:12], "listing_ids": ids,
                 "pairs": [{"a": r["a_id"], "b": r["b_id"], "source": r["source"],
                            "diff": _json(r["diff"], []), "score": r["score"]} for r in comp_rows],
                 "first_seen": min(r["first_seen"] for r in comp_rows),
                 "notified": all(r["notified_at"] is not None for r in comp_rows)}
        out.append((group, comp_rows))
    out.sort(key=lambda gr: (gr[0]["first_seen"], gr[0]["listing_ids"][0]))
    return out


def open_groups(path=None):
    with closing(connect(path)) as conn:
        return [group for group, _ in _groups(conn)]


# ---- digest -------------------------------------------------------------------------------------------------------

def digest_due(path=None, now=None):
    now = _now(now)
    if not config.is_admin(getattr(config, "ADMIN_TELEGRAM_ID", 0)):
        return None
    base = str(getattr(config, "WEBAPP_URL", "") or "")
    if not base.startswith("https://"):
        return None
    with closing(connect(path)) as conn:
        found = [(g, rows) for g, rows in _groups(conn) if any(r["notified_at"] is None for r in rows)]
        if not found:
            return None
        oldest = min(r["first_seen"] for _, rows in found for r in rows if r["notified_at"] is None)
        if len(found) < GROUP_BATCH and now - oldest < MAX_WAIT_SECONDS:
            return None
        listings = _load(conn, {i for g, _ in found[:5] for i in g["listing_ids"][:3]})
    lines = ["Danh mục: %d nhóm tin cần chấm cùng căn hay khác căn (%d cặp)." % (len(found), sum(len(r) for _, r in found)),
             "Nhóm cũ nhất chờ từ %s." % vntime.fmt(oldest, "%d/%m"), ""]
    for index, (group, rows) in enumerate(found[:5], 1):
        sides = " ↔ ".join(side_text(listings[i]) for i in group["listing_ids"][:3] if i in listings)
        extra = len(group["listing_ids"]) - 3
        if extra > 0:
            sides += " +%d tin" % extra
        first = min(rows, key=lambda r: (r["first_seen"], r["a_id"], r["b_id"]))
        reason = reason_vi({"source": first["source"], "diff": _json(first["diff"], []), "score": first["score"]})
        lines.append("%d. %s · %s" % (index, sides, reason[:1].lower() + reason[1:]))
    if len(found) > 5:
        lines.append("… và %d nhóm nữa" % (len(found) - 5))
    keys = [(r["a_id"], r["b_id"]) for _, rows in found for r in rows]
    return {"text": "\n".join(lines), "button_text": BUTTON_TEXT, "url": base.rstrip("/") + webapp_path(REVIEW_PATH),
            "pair_keys": keys, "groups": [g for g, _ in found]}


def mark_notified(pair_keys, path=None, now=None):
    now = _now(now)
    with closing(connect(path)) as conn:
        conn.execute("BEGIN IMMEDIATE")
        for a, b in pair_keys:
            conn.execute("UPDATE kho_review_pairs SET notified_at=? WHERE a_id=? AND b_id=? AND notified_at IS NULL",
                         (now, a, b))
        conn.commit()


def run_digest(send, path=None, now=None):
    due = digest_due(path, now)
    if not due:
        return False
    ok = bool(send(due["text"], due["button_text"], due["url"]))
    if ok:
        mark_notified(due["pair_keys"], path, now)
    return ok


def send_via_ops(text, button_text, url):
    from tgkit import admin_notify
    markup = {"inline_keyboard": [[{"text": button_text, "web_app": {"url": url}}]]}
    with admin_notify.topic_scope("kho_review"):      # OPSTHREAD: topic Cần xử lý (web_app button, no callback)
        return bool(admin_notify.send_sync(text, via="ops", reply_markup=markup))


def _set_meta(path, key, value):
    with closing(connect(path)) as conn:
        conn.execute("INSERT OR REPLACE INTO kho_review_meta(key, value) VALUES (?, ?)", (key, str(value)))
        conn.commit()


def tick(path=None, now=None):
    now = _now(now)
    out = {"scan": scan(path, now)}
    try:
        from db import kho_age          # KHOREVIEW2 L2 (chua co)
    except ImportError:
        kho_age = None
    if kho_age is not None:
        out["age"] = kho_age.tick(path, now)
    from db import kho_sources
    out["sources"] = kho_sources.record(path, now)
    out["sent"] = run_digest(send_via_ops, path, now)
    _set_meta(path, "last_tick_at", now)
    return out


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if argv != ["tick"]:
        print("usage: python -m db.kho_review tick")
        return 2
    try:
        out = tick(config.DB_PATH, time.time())
    except Exception:
        log.exception("kho_review tick failed")
        return 1
    print("kho_review tick: %s" % json.dumps(out, ensure_ascii=False, default=str))
    return 0


# ---- admin photos -------------------------------------------------------------------------------------------------

def _photo_key(bot_token):
    return hmac.new(b"TrueNest kho review photo", str(bot_token).encode(), hashlib.sha256).digest()


def _sign(bot_token, body):
    """base64url signature (not hex: a hex run of digits would look like a phone number in the payload)."""
    digest = hmac.new(_photo_key(bot_token), body.encode(), hashlib.sha256).digest()
    return base64.urlsafe_b64encode(digest).decode().rstrip("=")


def photo_token(listing_id, entry_id, bot_token, now=None):
    if not bot_token:
        return None
    payload = {"l": listing_id, "e": entry_id, "x": int(_now(now)) + PHOTO_TTL}
    body = base64.urlsafe_b64encode(json.dumps(payload, separators=(",", ":"), sort_keys=True).encode()).decode()
    body = body.rstrip("=")
    return body + "." + _sign(bot_token, body)


def verify_photo_token(value, bot_token, now=None):
    if not bot_token or not isinstance(value, str) or "." not in value:
        return None, "invalid"
    try:
        body, signature = value.rsplit(".", 1)
        expected = _sign(bot_token, body)
        if not hmac.compare_digest(signature, expected):
            return None, "invalid"
        payload = json.loads(base64.urlsafe_b64decode(body + "=" * (-len(body) % 4)).decode())
        if not (payload.get("l") and payload.get("e") and payload.get("x")):
            return None, "invalid"
        if int(payload["x"]) < int(_now(now)):
            return None, "expired"
        return payload, None
    except (TypeError, ValueError, KeyError, UnicodeDecodeError):
        return None, "invalid"


def photo_file(payload, path=None):
    with closing(connect(path)) as conn:
        listing = _load(conn, [payload.get("l")]).get(payload.get("l"))
    if not listing or listing.get("status") == "deleted":
        return None
    item = next((i for i in list_entries(listing) if i["id"] == payload.get("e")), None)
    return item.get("telegram_file_id") if item else None


def _photo_urls(listing, bot_token, other=None):
    from db import same_home
    other_hashes = []
    if other is not None:
        for item in list_entries(other):
            other_hashes.extend(_hash_ints(other, item))
    shared, rest = [], []
    for item in list_entries(listing):
        url = item.get("web_url")
        if not url and item.get("telegram_file_id"):
            token = photo_token(listing["id"], item["id"], bot_token)
            url = PHOTO_ROUTE + token if token else None
        if not url:
            continue
        mine = _hash_ints(listing, item)
        (shared if any(same_home.near(h, o) for h in mine for o in other_hashes) else rest).append(url)
    return shared + rest


def _public_name(conn, broker_id):
    from db import public_stock
    return public_stock._public_name(conn.execute(
        "SELECT display_name, name FROM brokers WHERE user_id=?", (broker_id,)).fetchone(), "vi")


def review_payload(path=None, photo_token=None, now=None):
    from core.utils import fmt_price
    with closing(connect(path)) as conn:
        found = _groups(conn)
        listings = _load(conn, {i for g, _ in found for i in g["listing_ids"]})
        groups = []
        for group, _ in found:
            items = []
            for listing_id in group["listing_ids"]:
                listing = listings.get(listing_id)
                if not listing:
                    continue
                parsed = listing.get("parsed") or {}
                try:
                    price = int(parsed.get("price_vnd"))
                except (TypeError, ValueError):
                    price = None
                items.append({"id": listing_id, "broker_name": _public_name(conn, listing["broker_id"]),
                              "price_vnd": price, "price_text": fmt_price(price) if price is not None else None,
                              "bedrooms": parsed.get("bedrooms"), "property_type": parsed.get("property_type"),
                              "area_m2": parsed.get("area_m2"), "district": parsed.get("district"),
                              "street": _street(parsed.get("street")),
                              "photos": _photo_urls(listing, photo_token)})
            groups.append({"id": group["id"], "first_seen": group["first_seen"], "notified": group["notified"],
                           "listings": items,
                           "pairs": [{"a": p["a"], "b": p["b"], "source": p["source"], "diff": p["diff"],
                                      "reason_vi": reason_vi(p)} for p in group["pairs"]]})
        labeled = len(current_label_rows(None, conn))
        open_pairs = sum(len(g["pairs"]) for g, _ in found)
    return {"groups": groups, "open_pairs": open_pairs, "labeled": labeled}


# ---- one pair -----------------------------------------------------------------------------------------------------

def _resolve(conn, a, b, allow_deleted=False):
    if not (isinstance(a, str) and isinstance(b, str) and a.strip() and b.strip() and a != b):
        raise _bad()
    lo, hi = _key(a, b)
    listings = _load(conn, (lo, hi))
    if len(listings) < 2:
        raise KhoReviewError("not_found", "Không tìm thấy cặp tin này.", 404)
    la, lb = listings[lo], listings[hi]
    known = conn.execute("SELECT 1 FROM kho_review_pairs WHERE a_id=? AND b_id=?", (lo, hi)).fetchone() or \
        conn.execute("SELECT 1 FROM kho_review_labels WHERE a_id=? AND b_id=?", (lo, hi)).fetchone()
    if not known:
        raise KhoReviewError("not_found", "Cặp này chưa nằm trong hàng chờ chấm.", 404)
    if not allow_deleted and "deleted" in (la.get("status"), lb.get("status")):
        raise KhoReviewError("gone", "Một trong hai tin đã bị xóa.", 409)
    return lo, hi, la, lb


def _machine_shown(la, lb, path=None):
    copies = [(la["broker_id"], la), (lb["broker_id"], lb)]
    return (unit_pick.price_info(copies, path)["rep"] if path
            else unit_pick.copy_order(copies)[0])[1]["id"]


def _shown_id(shown, lo, hi):
    if shown in (None, ""):
        return None
    if shown not in (lo, hi):
        raise _bad("Tin hiện phải là một trong hai tin của cặp.")
    return shown


def _mask_phone(value):
    digits = re.sub(r"\D", "", str(value or ""))
    if not digits:
        return None
    return "•••" if len(digits) < 7 else "%s ••• %s" % (digits[:4], digits[-3:])


def _cmp(value):
    if _empty(value):
        return None
    if isinstance(value, bool):
        return str(value)
    if isinstance(value, (int, float)):
        return float(value)
    if isinstance(value, (list, tuple)):
        return frozenset(str(v).casefold().strip() for v in value)
    return str(value).casefold().strip()


def _row_values(key, listing, broker):
    """(gia tri hien thi, gia tri so sanh). LUU Y spec: payload cap cam moi chuoi \\d{8,}, nen gia hien thi dang
    '12tr', khong phai so nguyen."""
    from core.utils import fmt_price
    from db import public_stock
    parsed = listing.get("parsed") or {}
    if key == "street":
        value = _street(parsed.get("street"))
        return value, _cmp(value)
    if key == "description":
        value = descsrc.public_description(listing) or None
        return value, _cmp(value)
    if key == "photo_count":
        count = len(list_entries(listing))
        return count, float(count)
    if key == "primary_phone":
        digits = re.sub(r"\D", "", str(parsed.get("primary_phone") or ""))
        return _mask_phone(parsed.get("primary_phone")), digits or None
    if key == "username":
        name = (broker["username"] if broker is not None else None) or None
        name = ("@" + str(name).lstrip("@")) if name else None
        return name, _cmp(name)
    value = public_stock._clean(parsed.get(key))
    if _empty(value):
        return None, None
    display = value
    if key == "price_vnd":
        try:
            display = fmt_price(int(value))
        except (TypeError, ValueError):
            pass
    return display, _cmp(value)


def _rows(la, lb, ba, bb, shown_side):
    rows = []
    for key, group, label in COMPARE_ROWS:
        va, ca = _row_values(key, la, ba)
        vb, cb = _row_values(key, lb, bb)
        if ca is None and cb is None:
            state = "both_empty"
        elif ca is None:
            state = "a_empty"
        elif cb is None:
            state = "b_empty"
        else:
            state = "same" if ca == cb else "diff"
        on_kho = key in KHO_FIELDS
        locked = key in LOCKED_FIELDS
        choosable = on_kho and not locked and state in ("diff", "a_empty", "b_empty")
        default = shown_side
        if choosable:
            if state == "a_empty" and shown_side == "a":
                default = "b"
            elif state == "b_empty" and shown_side == "b":
                default = "a"
        rows.append({"key": key, "group": group, "label_vi": label, "a": va, "b": vb, "state": state,
                     "on_kho": on_kho, "locked": locked, "choosable": choosable, "default": default})
    return rows


def _active_merge(conn, lo, hi):
    return next((m for m in current_merges([lo, hi], conn) if (m["a_id"], m["b_id"]) == (lo, hi)), None)


def pair_view(admin_id, a, b, shown=None, path=None, now=None, photo_token=None):
    from core.utils import fmt_price
    from db import today
    _admin(admin_id)
    now = _now(now)
    with closing(connect(path)) as conn:
        lo, hi, la, lb = _resolve(conn, a, b)
        asked = _shown_id(shown, lo, hi)
        default_id = _machine_shown(la, lb, path)
        if asked is not None and asked != default_id:
            raise _bad("Tin hiện do hệ thống chọn theo giá chính.")
        shown_id = default_id
        ba, bb = _broker(conn, la["broker_id"]), _broker(conn, lb["broker_id"])
        pair_row = conn.execute("SELECT * FROM kho_review_pairs WHERE a_id=? AND b_id=?", (lo, hi)).fetchone()
        found = _groups(conn)
        names = (_public_name(conn, la["broker_id"]), _public_name(conn, lb["broker_id"]))
    rows = _rows(la, lb, ba, bb, "a" if shown_id == lo else "b")
    head = []
    for listing, other, name in ((la, lb, names[0]), (lb, la, names[1])):
        head.append({"id": listing["id"], "broker_name": name, "posted_dm": vntime.fmt(listing["created_at"], "%d/%m"),
                     "age_days": today.listing_age_days(listing, now), "photo_count": len(list_entries(listing)),
                     "photos": _photo_urls(listing, photo_token, other)})
    shown_listing = la if shown_id == lo else lb
    try:
        price_text = fmt_price(int((shown_listing.get("parsed") or {}).get("price_vnd")))
    except (TypeError, ValueError):
        price_text = "?"
    pair_info = {"source": pair_row["source"] if pair_row else None, "position": 1, "total": 1,
                 "group_id": "g_" + hashlib.sha1(",".join((lo, hi)).encode()).hexdigest()[:12]}
    for group, _rows_ in found:
        if lo in group["listing_ids"] and hi in group["listing_ids"]:
            keys = [(p["a"], p["b"]) for p in group["pairs"]]
            pair_info.update({"position": keys.index((lo, hi)) + 1 if (lo, hi) in keys else 1,
                              "total": len(keys), "group_id": group["id"]})
    reason = reason_vi({"source": pair_row["source"], "diff": _json(pair_row["diff"], []),
                        "score": pair_row["score"]}) if pair_row else ""
    return {"a": head[0], "b": head[1], "shown": shown_id, "shown_default": default_id,
            "shown_reason_vi": ("còn trống, giá thấp nhất (%s)" % price_text) if shown_id == default_id else "chọn thủ công",
            "reason_vi": reason, "rows": rows,
            "counts": {"diff": sum(1 for r in rows if r["state"] == "diff"),
                       "one_empty": sum(1 for r in rows if r["state"] in ("a_empty", "b_empty"))},
            "pair": pair_info}


# ---- merge --------------------------------------------------------------------------------------------------------

def _validate_choices(choices, rows):
    """{field: 'a'|'b'} -> {field: ('a'|'b', default side)}, nem 400 theo spec 7.2."""
    if choices in (None, ""):
        return {}
    if not isinstance(choices, dict):
        raise _bad()
    by_key = {r["key"]: r for r in rows}
    out = {}
    for field, side in choices.items():
        row = by_key.get(field)
        if row is None:
            raise KhoReviewError("bad_field", "Trường này không có trong bảng so sánh.", 400, field=field)
        if row["locked"]:
            raise KhoReviewError("locked_field", "Trường này luôn theo tin hiện, không chọn được.", 400, field=field)
        if not row["on_kho"] or not row["choosable"]:
            raise KhoReviewError("bad_field", "Trường này không chọn được.", 400, field=field)
        if side not in ("a", "b"):
            raise _bad("Mỗi lựa chọn phải là a hoặc b.")
        if (row["state"] == "a_empty" and side == "a") or (row["state"] == "b_empty" and side == "b"):
            raise KhoReviewError("empty_choice", "Bên này đang trống, không chọn được.", 400, field=field)
        out[field] = (side, row["default"])
    return out


def _prepare(conn, path, admin_id, a, b, shown, choices):
    _admin(admin_id)
    lo, hi, la, lb = _resolve(conn, a, b)
    default_id = _machine_shown(la, lb, path)
    shown_id = _shown_id(shown, lo, hi) or default_id
    if shown_id != default_id:
        raise _bad("Tin hiện do hệ thống chọn theo giá chính.")
    shown_set = 0
    ba, bb = _broker(conn, la["broker_id"]), _broker(conn, lb["broker_id"])
    rows = _rows(la, lb, ba, bb, "a" if shown_id == lo else "b")
    picked = _validate_choices(choices, rows)
    store, fingerprints = {}, {}
    for field, (side, default_side) in picked.items():
        if side != default_side:       # chi luu lua chon khac mac dinh
            source = la if side == "a" else lb
            store[field] = lo if side == "a" else hi
            fingerprints[field] = _fp(field_value(source, field))
    return {"lo": lo, "hi": hi, "la": la, "lb": lb, "shown_id": shown_id, "shown_set": shown_set,
            "choices": store, "fingerprints": fingerprints}


def _unit_for(conn, path, prep):
    from db import public_stock
    lo, hi = prep["lo"], prep["hi"]
    copies = public_stock.kho_copies(conn, path)
    by_id = {listing["id"]: (broker_id, listing) for broker_id, listing in copies}
    if lo not in by_id or hi not in by_id:
        raise KhoReviewError("not_in_kho", "Một trong hai tin không còn trên trang danh mục.", 409)
    from geo import market
    with market.cells_scope():      # OFFERSPEED: one read of the market for every home
        units = unit_pick.lowest_price_units(copies, path=path, human_labels=True)
        unit_a = next(u for u in units if lo in {l["id"] for _, l in u["copies"]})
        unit_b = next(u for u in units if hi in {l["id"] for _, l in u["copies"]})
        if unit_a is unit_b:
            unit = unit_a
        else:
            members = unit_a["copies"] + unit_b["copies"]
            unit = {"copies": members, "rep": unit_pick.price_info(members, path)["rep"]}
    brokers = public_stock._broker_rows(conn, unit["copies"])
    ids = {listing["id"] for _, listing in unit["copies"]}
    merges = [m for m in current_merges(ids, conn) if (m["a_id"], m["b_id"]) != (lo, hi)]
    return unit, brokers, merges


def _temp_merge(prep, now):
    return {"id": 10 ** 12, "a_id": prep["lo"], "b_id": prep["hi"], "shown_id": prep["shown_id"],
            "shown_set": prep["shown_set"], "choices": prep["choices"], "fingerprints": prep["fingerprints"],
            "published_at": now}


def _preview_entry(conn, path, prep, now, lang):
    unit, brokers, merges = _unit_for(conn, path, prep)
    info = {}
    entry = build_entry(unit, brokers, lang, merges + [_temp_merge(prep, now)], path, info)
    return entry, info


def merge_preview(admin_id, a, b, shown=None, choices=None, path=None, now=None, lang="vi"):
    now = _now(now)
    with closing(connect(path)) as conn:
        prep = _prepare(conn, path, admin_id, a, b, shown, choices)
        entry, info = _preview_entry(conn, path, prep, now, lang)
    entry["marks"] = info["marks"]
    entry["map"] = ward_map(entry, lang)
    order = {f: i for i, f in enumerate(KHO_FIELDS)}
    marks = info["marks"]
    return {"entry": entry,
            "summary": {"chosen": sorted((f for f, m in marks.items() if m == "chosen"), key=order.get),
                        "filled": sorted((f for f, m in marks.items() if m == "filled"), key=order.get),
                        "photos": info["photos"]}}


def ward_map(entry, lang="vi"):
    """Static map at ward level only (D13/D34); None without Google keys or without a ward."""
    from geo import map_service
    parsed = {"district": entry.get("district"), "ward": entry.get("ward")}
    return map_service.public_map_payload({"parsed": parsed}, lang, max_level="ward")


def _human_components(conn, skip_pair=None):
    parent = {}

    def find(x):
        parent.setdefault(x, x)
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    edges = []
    for a, b, label in current_label_rows(None, conn):
        if label == "same" and (a, b) != skip_pair:
            parent[find(b)] = find(a)
            edges.append((a, b))
    return find, edges


def _conflict(conn, lo, hi, label):
    find, edges = _human_components(conn, (lo, hi))
    if label == "different":
        if find(lo) == find(hi):
            root = find(lo)
            raise KhoReviewError("conflict", "Hai tin này đã được chấm cùng căn qua tin khác. Đổi một nhãn trước.",
                                 409, **{"with": [[a, b, "same"] for a, b in edges if find(a) == root]})
        return
    ra, rb = find(lo), find(hi)
    clash = [[a, b, "different"] for a, b, lab in current_label_rows(None, conn)
             if lab == "different" and {find(a), find(b)} == {ra, rb}]
    if clash:
        raise KhoReviewError("conflict", "Cùng căn mâu thuẫn với nhãn Khác căn đã chấm. Đổi một nhãn trước.",
                             409, **{"with": clash})


def _snapshot(la, lb):
    out = {}
    for tag, listing in (("a", la), ("b", lb)):
        parsed = listing.get("parsed") or {}
        out[tag] = {"id": listing["id"], "broker_id": listing["broker_id"], "price_vnd": parsed.get("price_vnd"),
                    "bedrooms": parsed.get("bedrooms"), "area_m2": parsed.get("area_m2"),
                    "district": parsed.get("district"),
                    "photo_hashes": sorted(str(v) for v in (listing.get("photo_hashes") or {}).values())}
    return json.dumps(out, ensure_ascii=False)


def _current_label(conn, lo, hi):
    return conn.execute("SELECT * FROM kho_review_labels WHERE a_id=? AND b_id=? AND superseded_at IS NULL"
                        " ORDER BY id DESC LIMIT 1", (lo, hi)).fetchone()


def _end_merges(conn, lo, hi, reason, now):
    conn.execute("UPDATE kho_review_merges SET ended_at=?, ended_reason=? WHERE a_id=? AND b_id=? AND ended_at IS NULL",
                 (now, reason, lo, hi))


def _write_label(conn, admin_id, lo, hi, label, la, lb, now):
    current = _current_label(conn, lo, hi)
    if current is not None and current["label"] == label:
        return current["id"], False
    if current is not None:
        conn.execute("UPDATE kho_review_labels SET superseded_at=? WHERE id=?", (now, current["id"]))
    row = conn.execute("SELECT source FROM kho_review_pairs WHERE a_id=? AND b_id=?", (lo, hi)).fetchone()
    cur = conn.execute("INSERT INTO kho_review_labels(a_id, b_id, label, labeled_by, labeled_at, source, snapshot)"
                       " VALUES (?,?,?,?,?,?,?)",
                       (lo, hi, label, admin_id, now, row["source"] if row else None, _snapshot(la, lb)))
    return cur.lastrowid, True


def set_label(admin_id, a_id, b_id, label, path=None, now=None):
    _admin(admin_id)
    now = _now(now)
    if label == "same":
        raise KhoReviewError("use_publish", "Cùng căn phải qua Xem trước rồi Đăng lên danh mục.", 400)
    if label not in ("different", "skip"):
        raise _bad("Nhãn phải là different hoặc skip.")
    with closing(connect(path)) as conn:
        lo, hi, la, lb = _resolve(conn, a_id, b_id)
        conn.execute("BEGIN IMMEDIATE")
        if label == "different":
            _conflict(conn, lo, hi, "different")
        label_id, changed = _write_label(conn, admin_id, lo, hi, label, la, lb, now)
        if changed:
            _end_merges(conn, lo, hi, "relabel", now)
        conn.commit()
    return {"label": label, "changed": changed}


def publish(admin_id, a, b, shown=None, choices=None, path=None, now=None):
    now = _now(now)
    with closing(connect(path)) as conn:
        prep = _prepare(conn, path, admin_id, a, b, shown, choices)
        entry, _ = _preview_entry(conn, path, prep, now, "vi")
        lo, hi = prep["lo"], prep["hi"]
        conn.execute("BEGIN IMMEDIATE")
        _conflict(conn, lo, hi, "same")
        label_id, label_changed = _write_label(conn, admin_id, lo, hi, "same", prep["la"], prep["lb"], now)
        active = conn.execute("SELECT * FROM kho_review_merges WHERE a_id=? AND b_id=? AND ended_at IS NULL"
                              " ORDER BY id DESC LIMIT 1", (lo, hi)).fetchone()
        merge_changed = True
        if active is not None and not label_changed:
            same = (int(active["shown_set"] or 0) == prep["shown_set"]
                    and (active["shown_id"] == prep["shown_id"] or not prep["shown_set"])
                    and _json(active["choices"], {}) == prep["choices"]
                    and _json(active["fingerprints"], {}) == prep["fingerprints"])
            merge_changed = not same
        if merge_changed:
            _end_merges(conn, lo, hi, "republish", now)
            conn.execute("INSERT INTO kho_review_merges(a_id, b_id, label_id, shown_id, shown_set, choices,"
                         " fingerprints, published_by, published_at) VALUES (?,?,?,?,?,?,?,?,?)",
                         (lo, hi, label_id, prep["shown_id"], prep["shown_set"], json.dumps(prep["choices"]),
                          json.dumps(prep["fingerprints"]), admin_id, now))
        for old in (lo, hi):
            if old != entry["id"]:
                conn.execute("INSERT OR REPLACE INTO kho_entry_aliases(old_id, new_id, created_at) VALUES (?,?,?)",
                             (old, entry["id"], now))
        conn.commit()
    return {"label": "same", "changed": bool(label_changed or merge_changed), "entry_id": entry["id"]}


def unmerge(admin_id, a, b, path=None, now=None):
    _admin(admin_id)
    now = _now(now)
    with closing(connect(path)) as conn:
        lo, hi, la, lb = _resolve(conn, a, b, allow_deleted=True)
        current = _current_label(conn, lo, hi)
        if current is None or current["label"] != "same":
            raise KhoReviewError("not_merged", "Cặp này chưa được gộp.", 409)
        conn.execute("BEGIN IMMEDIATE")
        conn.execute("UPDATE kho_review_labels SET superseded_at=? WHERE id=?", (now, current["id"]))
        _end_merges(conn, lo, hi, "unmerge", now)
        row = conn.execute("SELECT 1 FROM kho_review_pairs WHERE a_id=? AND b_id=?", (lo, hi)).fetchone()
        if row:
            conn.execute("UPDATE kho_review_pairs SET state='open', last_seen=? WHERE a_id=? AND b_id=?", (now, lo, hi))
        else:
            conn.execute("INSERT INTO kho_review_pairs(a_id, b_id, source, diff, state, first_seen, last_seen,"
                         " notified_at) VALUES (?,?,?,?,'open',?,?,?)",
                         (lo, hi, current["source"] or "rule", json.dumps(diff_fields(la, lb)), now, now, now))
        conn.commit()
    return {"unmerged": True}


def labeled(path=None, label="all", limit=50):
    if label not in ("all", "same", "different"):
        raise _bad("label phải là all, same hoặc different.")
    with closing(connect(path)) as conn:
        try:
            rows = conn.execute("SELECT * FROM kho_review_labels WHERE superseded_at IS NULL"
                                " AND label IN ('same','different') ORDER BY labeled_at DESC, id DESC").fetchall()
        except sqlite3.OperationalError:
            rows = []
        merges = {(m["a_id"], m["b_id"]): m for m in current_merges(None, conn)}
        counts = {"all": 0, "same": 0, "different": 0}
        items = []
        for row in rows:
            listings = _load(conn, (row["a_id"], row["b_id"]))
            if len(listings) < 2 or any(l.get("status") == "deleted" for l in listings.values()):
                continue
            counts["all"] += 1
            counts[row["label"]] += 1
            if label != "all" and row["label"] != label:
                continue
            changed = []
            merge = merges.get((row["a_id"], row["b_id"])) if row["label"] == "same" else None
            if merge:
                changed = valid_choices(merge, listings)[1]
            items.append({"a": row["a_id"], "b": row["b_id"], "label": row["label"], "labeled_at": row["labeled_at"],
                          "line": " ↔ ".join(side_text(listings[i]) for i in (row["a_id"], row["b_id"])),
                          "changed_after": bool(changed), "changed_fields": changed})
    items.sort(key=lambda i: (not i["changed_after"], -i["labeled_at"]))
    return {"counts": counts, "items": items[:max(1, int(limit))]}


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
