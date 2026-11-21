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


def _entry(unit, brokers, lang, merges=()):
    """One public entry for one real home. The single builder lives in db.kho_review.build_entry (KHOREVIEW2 7.1):
    the stock page, the admin preview and the client bot all get the same entry."""
    from db import kho_review
    return kho_review.build_entry(unit, brokers, lang, merges)


def kho_copies(conn, path=None, now=None, include_hidden=False):
    """[(broker_id, listing)]: every live copy that can be on the stock page (the candidate set of the kho and of
    the KHOREVIEW scan). now / include_hidden are for the age rules of KHOREVIEW2 L2 (a copy hidden for its age)."""
    rows = conn.execute(
        "SELECT l.* FROM tg_listings l JOIN brokers b ON b.user_id=l.broker_id"
        " WHERE l.status=? AND b.user_id>0", (LIVE_STATUS,)).fetchall()
    copies = [(row["broker_id"], _listing_dict(row)) for row in rows]
    copies = [(broker_id, listing) for broker_id, listing in copies if eligible(listing)]
    if include_hidden:
        return copies
    from db import kho_age          # KHOREVIEW2 L2: a copy hidden for its age, or every copy of a held home, is not on the kho
    out = kho_age.excluded_ids(conn, copies, now)
    return [pair for pair in copies if pair[1]["id"] not in out] if out else copies


def _broker_rows(conn, copies):
    brokers = {}
    for broker_id in {broker_id for broker_id, _ in copies}:
        brokers[broker_id] = conn.execute(
            "SELECT display_name, name FROM brokers WHERE user_id=?", (broker_id,)).fetchone()
    return brokers


def stock_index(path=None, lang="vi"):
    """([entry...] sorted by price then id, {copy listing id: entry id}). The index lets an old link find the entry
    of the home its copy belongs to now (find_entry)."""
    from db import kho_review
    with closing(connect(path)) as conn:
        copies = kho_copies(conn, path)
        brokers = _broker_rows(conn, copies)
        merges = kho_review.current_merges(None, conn)
    units = unit_pick.lowest_price_units(copies, path=path, human_labels=True)
    entries, index = [], {}
    for unit in units:
        ids = {listing["id"] for _, listing in unit["copies"]}
        own = [m for m in merges if m["a_id"] in ids and m["b_id"] in ids]
        entry = kho_review.build_entry(unit, brokers, lang, own, path)
        entries.append(entry)
        if own:                     # only a home the admin published: its copies' old links follow it (D32)
            for listing_id in ids:
                index[listing_id] = entry["id"]
    entries.sort(key=lambda e: (e["price_vnd"], e["id"]))
    return entries, index


def public_stock(path=None, lang="vi"):
    """[entry...] sorted by price ascending, then id. Each entry is safe to publish."""
    return stock_index(path, lang)[0]


def stock_index_only(path=None, lang="vi"):
    """{copy listing id: entry id} of the homes the admin published (used on a miss only)."""
    return stock_index(path, lang)[1]


def resolve_entry(entries, index, entry_id, path=None, index_fn=None):
    """(entry, moved_from): the exact entry id first; then a live copy of a home (the home's entry); then the alias
    table (a copy that left) up to 5 steps. moved_from is the id asked for when it was not the entry's own id."""
    asked = str(entry_id or "")
    by_id = {e["id"]: e for e in entries}
    current, seen = asked, set()
    for step in range(6):
        if current in by_id:
            return by_id[current], (None if step == 0 else asked)
        if index is None and index_fn is not None:
            index = index_fn()
        if current in (index or {}) and index[current] in by_id:
            return by_id[index[current]], asked
        seen.add(current)
        current = _alias(path, current)
        if not current or current in seen:
            break
    return None, None


def _alias(path, old_id):
    try:
        with closing(connect(path)) as conn:
            row = conn.execute("SELECT new_id FROM kho_entry_aliases WHERE old_id=?", (old_id,)).fetchone()
    except Exception:
        return None
    return row["new_id"] if row else None


def find_entry(entry_id, path=None, lang="vi"):
    """(entry, moved_from) or (None, None) (KHOREVIEW2 7.7)."""
    entries, index = stock_index(path, lang)
    return resolve_entry(entries, index, entry_id, path)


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
    """The live public entry behind a /start code, or None for a malformed, unknown, gone or non-public code.
    An old code follows its home to the entry that now shows it (KHOREVIEW2 D32)."""
    match = _START_RE.match(str(code or "").strip())
    if not match:
        return None
    entry, _ = find_entry("tg:" + match.group(1), path, lang)
    return entry
