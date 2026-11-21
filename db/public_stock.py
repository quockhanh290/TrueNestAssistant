"""KHO PUBLIC (owner decisions 17/11/2026): the public stock page /kho, one entry per real home.

What goes in: a live listing ("submitted") of a broker who is not locked, with listing_quality > QUALITY_MIN and all 12
REQUIRED_LISTING_FIELDS. What comes out: one entry per real home (same home = db.unit_pick.lowest_price_units, which calls
db.same_unit.same_unit_groups: rule F today, the single "same home" function of DUPUPDATE2 L1 later; /kho follows it
with no code change here), shown with the copy of the broker who asks the
lowest price (db.unit_pick.lowest_price_units). Nothing here reads or writes anything but the database file.

PUBLIC FIELDS ONLY: no phone, Zalo, link, street, building, private note or raw post; the broker appears by public name
(no contact handles). A viewing is requested through the CB3 flow; the number opens after the time is fixed.
"""
import json
import re
from contextlib import closing

from db import listing_rules, unit_pick
from db.core import connect
from db.listings import _listing_dict
from media.listing_photos import list_entries

QUALITY_MIN = 65          # strictly above (owner decision 17/11)
LIVE_STATUS = "submitted"  # the same set the renter stock page reads

_PUBLIC_FIELDS = (
    "district", "ward", "property_type", "bedrooms", "bathrooms", "area_m2", "floor_number", "furnishing",
    "available_from", "min_lease_months", "deposit_months", "pet_policy", "management_fee", "electricity_price",
    "water_price", "balcony_direction",
)
_LIST_FIELDS = ("amenities", "highlights")
_LONG_DIGITS = re.compile(r"\d[\d .\-]{6,}\d")
# A date is not a phone: strip date pieces before looking for a long digit run (KHODATE 21/11).
_DATE_PIECES = re.compile(r"(?<![\d.\-/])20\d{2}-\d{1,2}-\d{1,2}(?![\d\-])|(?<![\d.\-/])\d{1,2}/\d{1,2}(?:/\d{2,4})?(?![\d/])")


def _clean(value):
    """A broker-typed text may hold a number (phone). Public output keeps no run of 8+ digits."""
    if isinstance(value, str):
        return None if _LONG_DIGITS.search(_DATE_PIECES.sub(" ", value)) else value
    if isinstance(value, (list, tuple)):
        return [item for item in (_clean(v) for v in value) if item not in (None, "")]
    return value


def _price(listing):
    try:
        return int((listing.get("parsed") or {}).get("price_vnd"))
    except (TypeError, ValueError):
        return None


def eligible(listing):
    """Quality above QUALITY_MIN and every required field present."""
    return (listing_rules.listing_quality(listing) > QUALITY_MIN
            and not listing_rules.critical_missing_fields(listing, allow_legacy_pet_friendly=True)
            and _price(listing) is not None)


def _public_name(row, lang):
    from renter import renter_offers
    raw = ((row["display_name"] or row["name"]) if row else "") or ""
    raw = raw.strip()
    return renter_offers.public_broker_name(raw, lang) if raw else ""


def _entry(unit, brokers, lang):
    broker_id, listing = unit["rep"]
    parsed = listing.get("parsed") or {}
    entry = {"id": str(listing["id"]), "price_vnd": _price(listing), "copies": len(unit["copies"]),
             "quality": listing_rules.listing_quality(listing),
             "broker": {"name": _public_name(brokers.get(broker_id), lang)}}
    for field in _PUBLIC_FIELDS:
        entry[field] = _clean(parsed.get(field))
    for field in _LIST_FIELDS:
        entry[field] = _clean(parsed.get(field) or [])
    entry["photos"] = [{"ref": item["id"], "web_url": item.get("web_url") or None}
                       for item in list_entries(listing)
                       if item.get("telegram_file_id") or item.get("web_url")]
    entry["updated_at"] = listing.get("confirmed_at") or listing.get("updated_at")
    return entry


def public_stock(path=None, lang="vi"):
    """[entry...] sorted by price ascending, then id. Each entry is safe to publish."""
    with closing(connect(path)) as conn:
        rows = conn.execute(
            "SELECT l.* FROM tg_listings l JOIN brokers b ON b.user_id=l.broker_id"
            " WHERE l.status=? AND b.user_id>0", (LIVE_STATUS,)).fetchall()
        copies = [(row["broker_id"], _listing_dict(row)) for row in rows]
        copies = [(broker_id, listing) for broker_id, listing in copies if eligible(listing)]
        brokers = {}
        for broker_id in {broker_id for broker_id, _ in copies}:
            brokers[broker_id] = conn.execute(
                "SELECT display_name, name FROM brokers WHERE user_id=?", (broker_id,)).fetchone()
    entries = [_entry(unit, brokers, lang) for unit in unit_pick.lowest_price_units(copies, path=path)]
    entries.sort(key=lambda e: (e["price_vnd"], e["id"]))
    return entries


def public_stock_json(path=None, lang="vi"):
    return json.dumps(public_stock(path, lang), ensure_ascii=False)


# KHO K3b: the short public code of a home for the client bot's /start (Telegram allows [A-Za-z0-9_-] only, 64 chars).
# It is the same id the public /kho/<id> page already carries ("tg:" + 12 hex), re-spelled as k_<12 hex>; the bot
# turns it back with entry_from_start_code() and still checks the home is live and public before using it.
START_PREFIX = "k_"
_START_RE = re.compile(r"^k_([0-9a-f]{12})$")


def start_code(entry_id):
    match = re.fullmatch(r"tg:([0-9a-f]{12})", str(entry_id or ""))
    return START_PREFIX + match.group(1) if match else None


def entry_from_start_code(code, path=None, lang="vi"):
    """The live public entry behind a /start code, or None for a malformed, unknown, gone or non-public code."""
    match = _START_RE.match(str(code or "").strip())
    if not match:
        return None
    wanted = "tg:" + match.group(1)
    for entry in public_stock(path, lang):
        if entry["id"] == wanted:
            return entry
    return None
