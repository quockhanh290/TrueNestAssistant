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
import time
from contextlib import closing

from db import listing_rules, unit_pick
from db.core import connect
from db.listings import _listing_dict
from media.listing_photos import list_entries

QUALITY_MIN = 65          # strictly above (owner decision 17/11); the live value is the setting KHO_QUALITY_MIN


def _quality_min():
    from . import settings
    return settings.get("KHO_QUALITY_MIN")
LIVE_STATUS = "submitted"  # the same set the renter stock page reads

_PUBLIC_FIELDS = (
    "district", "ward", "property_type", "bedrooms", "bathrooms", "area_m2", "floor_number", "furnishing",
    "available_from", "min_lease_months", "deposit_months", "pet_policy", "management_fee", "electricity_price",
    "water_price", "balcony_direction", "view", "lease_type", "pay_months", "foreigner_ok", "ev_policy",
    "property_subtype", "house_floors",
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
    return (listing_rules.listing_quality(listing) > _quality_min()
            and not listing_rules.critical_missing_fields(listing, allow_legacy_pet_friendly=True)
            and _price(listing) is not None)


def kho_candidate(listing):
    """Per-copy kho bar (74/75): price and bedrooms, no other card fields."""
    missing = listing_rules.critical_missing_fields(listing, allow_legacy_pet_friendly=True)
    return _price(listing) is not None and "bedrooms" not in missing


def card_eligible(entry):
    parsed = {field: entry.get(field) for field in (*_PUBLIC_FIELDS, *_LIST_FIELDS, "description")}
    parsed["price_vnd"] = entry.get("price_vnd")
    card = {"parsed": parsed, "photos": entry.get("photos") or [], "status": LIVE_STATUS}
    visible = {p.get("web_url") for p in card["photos"] if p.get("web_url")}
    missing = set(listing_rules.critical_missing_fields(card, allow_legacy_pet_friendly=True))
    missing.discard("primary_phone")       # decision s: contact is not a card field
    missing.discard("photos")              # the card uses public refs, counted above
    return len(visible) >= 5 and entry.get("quality", listing_rules.listing_quality(card)) > _quality_min() and not missing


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
    copies = [(broker_id, listing) for broker_id, listing in copies if kho_candidate(listing)]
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


def _grouping_copies(conn, copies):
    """Add non-candidate endpoints of live human labels as bridges (2.0)."""
    from db import kho_review
    by_id = {listing["id"]: (broker_id, listing) for broker_id, listing in copies}
    labeled = {item for a, b, _label in kho_review.current_label_rows(None, conn) for item in (a, b)}
    for listing_id in labeled - set(by_id):
        row = conn.execute("SELECT * FROM tg_listings WHERE id=?", (listing_id,)).fetchone()
        if not row:
            continue
        listing = _listing_dict(row)
        if listing.get("status") != "deleted" and kho_candidate(listing):
            by_id[listing_id] = (row["broker_id"], listing)
    return list(by_id.values())


def _fresh_ages(conn, copies, path=None):
    """FRESHLABEL /kho (Khanh duyet 11/12): {copy id: age in days} from the same catalogue age the kho hides homes
    by (kho_age.kho_ages: newest confirmation of the copy or of its same-home group). {} when AVAIL is off or the
    read fails: then no entry carries "fresh" and the page keeps its old date."""
    try:
        from db import availability, kho_age
        if not availability.enabled(path):
            return {}
        now = time.time()
        return {key: max(0.0, age) / 86400 for key, age in kho_age.kho_ages(conn, copies, now).items()}
    except Exception:
        return {}


def _uncertain_days(path=None):
    from db import availability
    return availability._int("AVAIL_UNCERTAIN_DAYS", path)


def _fresh(ages, ids, uncertain):
    """{"days": n, "old": bool} for one home: its freshest copy (Khanh 11/12: newest confirmation of the home, by any
    broker). "old" = past AVAIL_UNCERTAIN_DAYS on the raw days, like the /s/ chip."""
    known = [ages[i] for i in ids if i in ages]
    if not known:
        return None
    raw = min(known)
    return {"days": int(raw), "old": raw > uncertain}


def stock_index(path=None, lang="vi", hide_blocked=False):
    """([entry...] sorted by price then id, {copy listing id: entry id}). The index lets an old link find the entry
    of the home its copy belongs to now (find_entry)."""
    from db import kho_review
    with closing(connect(path)) as conn:
        bridges = _grouping_copies(conn, kho_copies(conn, path, include_hidden=True))
        copies = kho_copies(conn, path)
        brokers = _broker_rows(conn, copies)
        merges = kho_review.current_merges(None, conn)
        ages = _fresh_ages(conn, copies, path)
        uncertain = _uncertain_days(path) if ages else 0
    from geo import market
    entries, index = [], {}
    with market.cells_scope():      # OFFERSPEED: every home's price check shares one read of the market
        units = unit_pick.lowest_price_units(bridges, path=path, human_labels=True,
                                             keep_ids={listing["id"] for _, listing in copies})
        if hide_blocked:
            # FEEBLOCK (Khanh 01/12): a card whose only copies belong to brokers stopped by an overdue fee is not
            # public. Only the people-facing views ask for this: kho_copies/KHOREVIEW still see every copy.
            from db import broker_terms
            blocked = {b for b in {b for u in units for b, _ in u["copies"]}
                       if broker_terms.is_fee_blocked(b, path=path)}
            if blocked:
                units = [dict(u, copies=[pair for pair in u["copies"] if pair[0] not in blocked]) for u in units]
                units = [u for u in units if u["copies"]]
            # HIDEBTN (Khanh 04/12): a copy its own broker hid from the broker page (broker_page_hidden) is not public
            # here either. Only that broker's copy goes; a merged card keeps the other brokers' copies.
            with closing(connect(path)) as conn:
                hid = {(r["broker_id"], r["listing_id"]) for r in conn.execute(
                    "SELECT broker_id, listing_id FROM broker_page_hidden").fetchall()}
            if hid:
                units = [dict(u, copies=[pair for pair in u["copies"] if (pair[0], pair[1]["id"]) not in hid])
                         for u in units]
                units = [u for u in units if u["copies"]]
        for unit in units:
            ids = {listing["id"] for _, listing in unit["copies"]}
            own = [m for m in merges if m["a_id"] in ids and m["b_id"] in ids]
            entry = kho_review.build_entry(unit, brokers, lang, own, path)
            if not card_eligible(entry):
                continue
            fresh = _fresh(ages, ids, uncertain)
            if fresh is not None:
                entry["fresh"] = fresh
            entries.append(entry)
            for listing_id in ids:
                index[listing_id] = entry["id"]
    # A live/rented/hidden/banned copy can still identify its home even when it
    # cannot contribute to the public card.  Group these only for link lookup.
    with closing(connect(path)) as conn:
        rows = conn.execute("SELECT * FROM tg_listings WHERE status!='deleted'").fetchall()
    link_copies = [(row["broker_id"], _listing_dict(row)) for row in rows]
    link_copies = [pair for pair in link_copies if kho_candidate(pair[1])]
    link_ids = {listing["id"] for _, listing in link_copies}
    if link_ids and index:
        from db import same_unit
        for group in same_unit.same_unit_groups(sorted(link_ids), path, human_labels=True):
            targets = {index[item] for item in group if item in index}
            if len(targets) == 1:
                target = next(iter(targets))
                for item in group:
                    index[item] = target
    entries.sort(key=lambda e: (e["price_vnd"], e["id"]))
    return entries, index


def public_stock(path=None, lang="vi"):
    """[entry...] sorted by price ascending, then id. Each entry is safe to publish."""
    return stock_index(path, lang, hide_blocked=True)[0]


def stock_index_only(path=None, lang="vi"):
    """{copy listing id: entry id} of the homes the admin published (used on a miss only)."""
    return stock_index(path, lang, hide_blocked=True)[1]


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
        snapshot_target = _snapshot_target(path, current, index or {})
        if snapshot_target in by_id:
            return by_id[snapshot_target], asked
        seen.add(current)
        current = _alias(path, current)
        if not current or current in seen:
            break
    return None, None


def _snapshot_target(path, old_id, index):
    if not index:
        return None
    try:
        with closing(connect(path)) as conn:
            row = conn.execute(
                "SELECT snapshot_id FROM kho_source_snapshot_ids WHERE listing_id=?"
                " ORDER BY snapshot_id DESC LIMIT 1", (old_id,)).fetchone()
            if not row:
                return None
            ids = [item[0] for item in conn.execute(
                "SELECT listing_id FROM kho_source_snapshot_ids WHERE snapshot_id=?", (row[0],)).fetchall()]
            for item in ids:
                lo, hi = sorted((str(old_id), str(item)))
                if lo != hi and conn.execute(
                        "SELECT 1 FROM kho_review_labels WHERE a_id=? AND b_id=? AND label='different'"
                        " AND superseded_at IS NULL LIMIT 1", (lo, hi)).fetchone():
                    return None
    except Exception:
        return None
    targets = {index[item] for item in ids if item in index}
    return next(iter(targets)) if len(targets) == 1 else None


def _alias(path, old_id):
    try:
        with closing(connect(path)) as conn:
            row = conn.execute("SELECT new_id FROM kho_entry_aliases WHERE old_id=?", (old_id,)).fetchone()
            if row is None:
                row = conn.execute(
                    "SELECT s.entry_id AS new_id FROM kho_source_snapshots s"
                    " JOIN kho_source_snapshot_ids i ON i.snapshot_id=s.id"
                    " WHERE i.listing_id=? ORDER BY s.recorded_at DESC,s.id DESC LIMIT 1", (old_id,)).fetchone()
            if row:
                lo, hi = sorted((str(old_id), str(row["new_id"])))
                different = conn.execute(
                    "SELECT 1 FROM kho_review_labels WHERE a_id=? AND b_id=? AND label='different'"
                    " AND superseded_at IS NULL LIMIT 1", (lo, hi)).fetchone()
                if different:
                    return None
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
