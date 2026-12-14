"""Listings: CRUD, search, photos, posts, dedup."""
import collections
from contextlib import closing
import json
import logging
import pickle
import re
import threading

from .core import connect, _now, broker_default_city, reuse_connections
from . import vntime
from core import config
from media import photos
from .refresh import log_refresh_claim
from . import same_home
from . import pair_events
from . import listing_history
import uuid
from media.listing_photos import add_entry, legacy_columns, list_entries, set_web_url

from .validate import FieldError, to_bool, choice, listing_value
from geo.listing_address import ward_written_for_storage


log = logging.getLogger(__name__)


# Every status a listing row may hold. "active" is a filter alias in
# search_listings, but some readers (active_listing_count, feat_match,
# feat_notify) also accept it as a stored value and the test fixtures store
# it, so it stays allowed. 0 rows hold it in the real DB (17/10/2026).
LISTING_STATUSES = ("draft", "pending_info", "submitted", "negotiating",
                    "deposited", "rented", "expired", "uncertain", "deleted",
                    "active")

# tg_events.changed_by is a source label (which path made the change), not a
# person: the broker id is not stored in tg_events. Every value the code passes
# must be listed here; _check_changed_by refuses anything else (AUD1 finding).
CHANGE_SOURCES = frozenset({
    "broker", "bot", "web", "webapp", "text", "photo", "forward", "deal",
    "duplicate_hold", "system", "admin", "e2e",
    "send_auto", "bulk",  # AVAIL: auto-confirm on send (availability.py), bulk refresh from the fresh UI (fresh_ui.py)
})


def _check_changed_by(changed_by):
    if changed_by not in CHANGE_SOURCES:
        raise ValueError("changed_by %r is not a known change source; add it to "
                         "db.listings.CHANGE_SOURCES" % (changed_by,))
    return changed_by


ADDRESS_FIELDS = ("ward", "district", "building_name", "street")


def _follow_address_edit(conn, listing_id, old, new):
    if all(old.get(key) == new.get(key) for key in ADDRESS_FIELDS):
        return
    from geo import locations
    row = conn.execute("SELECT city FROM tg_listings WHERE id = ?", (listing_id,)).fetchone()
    place = locations.infer_city(new, "", default_city=row["city"])
    if place["source"] in ("default", "ambiguous"):
        return
    conn.execute("UPDATE tg_listings SET city = ?, city_source = ? WHERE id = ?",
                 (place["city"], place["source"], listing_id))

# SQL for "last confirmed available" (see core._migrate_listings_confirmed_at).
# Module-level so every SQL reader uses the same expression.
CONFIRMED_SQL = "COALESCE(l.confirmed_at, l.updated_at)"


# PERF5 13/12: decoding a row (six json.loads + photo normalisation) is a pure function of the row's values, but
# every page open decoded the same 300 rows again (Today: three times per request, 2.2 M json.loads over 648
# duplicate checks). The decoded dict is remembered as a pickle under the row's own content, so an edited row is a
# different key; each caller still gets a fresh, independent dict. In-process only, size-bounded.
_DECODE_CACHE = collections.OrderedDict()
_DECODE_CACHE_MAX = 2048
_DECODE_CACHE_LOCK = threading.Lock()


def _listing_dict(row):
    """Decode a row and expose canonical photos plus derived legacy columns (remembered by row content)."""
    try:
        key = (tuple(row.keys()), tuple(row))
        hash(key)
    except (AttributeError, TypeError):
        return _decode_listing_row(row)
    with _DECODE_CACHE_LOCK:
        blob = _DECODE_CACHE.get(key)
        if blob is not None:
            _DECODE_CACHE.move_to_end(key)
    if blob is not None:
        return pickle.loads(blob)
    d = _decode_listing_row(row)
    try:
        blob = pickle.dumps(d, pickle.HIGHEST_PROTOCOL)
    except Exception:
        return d
    with _DECODE_CACHE_LOCK:
        _DECODE_CACHE[key] = blob
        while len(_DECODE_CACHE) > _DECODE_CACHE_MAX:
            _DECODE_CACHE.popitem(last=False)
    return d


def _decode_listing_row(row):
    d = dict(row)
    raw_photos = d.get("photos") or "[]"
    try:
        d["photos"] = list_entries({"photos": raw_photos,
                                     "photo_file_ids": d.get("photo_file_ids") or "[]",
                                     "photo_urls": d.get("photo_urls") or "[]"})
    except (TypeError, ValueError, json.JSONDecodeError):
        d["photos"] = []
    d["photo_file_ids"], d["photo_urls"] = legacy_columns(d["photos"])
    d["photo_hashes"] = json.loads(d.get("photo_hashes") or "{}")
    d["photo_phashes"] = json.loads(d.get("photo_phashes") or "{}")
    d["parsed"] = json.loads(d["parsed"])
    if "missing_fields" in d:
        d["missing_fields"] = json.loads(d["missing_fields"])
    try:
        d["saved_post_meta"] = json.loads(d.get("saved_post_meta") or "{}")
    except (TypeError, ValueError):
        d["saved_post_meta"] = {}
    return d


def confirmed_ts(row):
    """When the broker last confirmed this listing is still available.

    The one reader for listing freshness (propose ranking, profile score,
    stale counts and reminders, badges). updated_at only says the row was
    changed: a price edit or a photo upload is not a confirmation.
    Falls back to updated_at/created_at for a row read before the migration.
    """
    for k in ("confirmed_at", "updated_at", "created_at"):
        v = row.get(k)
        if v is not None:
            return v
    return 0


SHARE_FRESH_KEY = "SHARE_FRESH_MAX_DAYS"


def share_fresh_days(path=None):
    """SHAREFRESH: how many days a confirmed send may extend freshness (0 = signal off). Unreadable -> 0 (R14)."""
    try:
        from . import settings
        return max(0, int(settings.get(SHARE_FRESH_KEY, path=path)))
    except Exception:
        return 0


def fresh_ts(row, days=None, path=None):
    """Effective freshness for hiding and nudging stale listings (SHAREFRESH 04/12/2026, AVAIL L4 11/12/2026):
    max(confirmed_ts, min(last_shared_at, confirmed_ts + N days), min(soft_signal_at, confirmed_ts + N days)).
    Both soft signals share the one cap and do not add up. Ranking badges still read confirmed_ts."""
    base = confirmed_ts(row)
    soft = [v for v in (row.get("last_shared_at"), row.get("soft_signal_at")) if v is not None]
    if not soft:
        return base
    n = share_fresh_days(path) if days is None else days
    if n <= 0:
        return base
    return max([base] + [min(v, base + n * 86400) for v in soft])


def _mark_signal(column, listing_ids, broker_id, kind, now, path):
    """AVAIL L4: stamp the acting broker's OWN submitted listings (never another broker's), then fan out through
    availability.on_confirmed. Off -> nothing is written. Never raises into the caller's flow."""
    try:
        from . import availability
        if not availability.enabled(path):
            return 0
        ids = [str(i) for i in dict.fromkeys(
            listing_ids if isinstance(listing_ids, (list, tuple, set)) else [listing_ids]) if i]
        if not ids or broker_id is None:
            return 0
        now = _now() if now is None else float(now)
        marks = ", ".join("?" for _ in ids)
        with reuse_connections():       # the stamp and the fan-out share this thread's connections (schema read once)
            with closing(connect(path)) as conn:
                done = [r[0] for r in conn.execute(
                    f"SELECT id FROM tg_listings WHERE broker_id=? AND status='submitted' AND id IN ({marks})",
                    (broker_id, *ids)).fetchall()]
                if done:
                    conn.execute(f"UPDATE tg_listings SET {column}=? WHERE broker_id=? AND status='submitted'"
                                 f" AND id IN ({', '.join('?' for _ in done)})", (now, broker_id, *done))
                    conn.commit()
            if not done:
                return 0
            cache = {}
            for lid in done:
                availability.hook_confirmed(lid, kind, at=now, path=path, snap_cache=cache)
        return len(done)
    except Exception:
        log.exception("availability %s signal failed for %s", column, listing_ids)
        return 0


def mark_strong_signal(listing_id, broker_id, kind="confirm", now=None, path=None):
    """The broker affirmed the state of his own listing (accepted a viewing, answered 'not rented'...):
    confirmed_at=now like a 'still available' tap, no refresh log (the penalty rule keeps its meaning).
    listing_id may be one id or a list. -> how many listings were stamped."""
    return _mark_signal("confirmed_at", listing_id, broker_id, kind, now, path)


def mark_soft_signal(listing_id, broker_id, kind="confirm", now=None, path=None):
    """A hint that the broker still tends the listing (price cut, moved viewing, liked debrief): soft_signal_at=now,
    read through fresh_ts under the SHARE_FRESH_MAX_DAYS cap. No refresh log, confirmed_at untouched."""
    return _mark_signal("soft_signal_at", listing_id, broker_id, kind, now, path)


def record_listings_shared(conn, broker_id, listing_ids, now):
    """A confirmed send of a share page: stamp the sender's own submitted listings. Not updated_at, not confirmed_at."""
    ids = [str(i) for i in dict.fromkeys(listing_ids or [])]
    if not ids:
        return 0
    cur = conn.execute(
        "UPDATE tg_listings SET last_shared_at=? WHERE broker_id=? AND status='submitted'"
        f" AND id IN ({', '.join('?' for _ in ids)})", (now, broker_id, *ids))
    return cur.rowcount


_KHO_PUBLIC_PARSED_FIELDS = frozenset({
    "price_vnd", "district", "ward", "property_type", "bedrooms", "bathrooms", "area_m2", "floor_number",
    "furnishing", "available_from", "min_lease_months", "deposit_months", "pet_policy", "management_fee",
    "electricity_price", "electricity_unit", "water_price", "water_unit", "balcony_direction", "amenities",
    "highlights", "description", "view", "lease_type", "pay_months", "foreigner_ok", "ev_policy",
    "property_subtype", "house_floors",
})


def _public_photo_ids(items):
    """Stable photo membership; a machine-filled web URL is not a public edit."""
    return [str(item.get("id") or item.get("telegram_file_id") or "") for item in items]


def _public_photos_changed(old, new):
    """A photo added, removed or reordered dates the card; filling a missing web_url on the same slot does not."""
    if len(old) != len(new):
        return True
    for before, after in zip(old, new):
        if before.get("web_url") and before.get("web_url") != after.get("web_url"):
            return True
        if not before.get("web_url") and before.get("telegram_file_id") != after.get("telegram_file_id") \
                and after.get("telegram_file_id"):
            return True
    return False


def _public_projection(parsed):
    from core import schema
    parsed = schema.normalize_parsed(parsed or {})
    return {key: parsed.get(key) for key in _KHO_PUBLIC_PARSED_FIELDS}


def active_listing_count(broker_id, path=None):
    """Count of non-deleted, non-draft listings (what the free limit applies to)."""
    return count_broker_listings(
        broker_id, statuses=("submitted", "pending_info", "negotiating",
                             "deposited", "rented", "active"),
        path=path)


def create_listing(broker_id, raw_text="", photo_file_ids=None, photos=None,
                   parsed=None, missing_fields=None, status="draft",
                   content_hash=None, path=None, lenient=False, changed_by="broker",
                   source_channel="telegram"):
    """Create a listing.  ``source_channel`` ('zalo' | 'whatsapp' | 'telegram' | 'app') is the
    channel the post came in on (BRIDGEFIX3); 'app' = typed in the mini app (SRCINFO 13/12);
    None stores NULL = unknown.

    ``lenient`` is an explicit bot-only escape hatch for parser output: bad
    parsed fields are omitted, appended to ``missing_fields``, and returned
    with the new id.  The default stays strict for the webapp and all other
    callers.
    """
    _check_changed_by(changed_by)
    choice(status, "status", LISTING_STATUSES)
    if lenient:
        parsed, dropped = _check_parsed_fields(parsed or {}, lenient=True)
        missing_fields = _merge_missing_fields(missing_fields, dropped)
    else:
        parsed = _check_parsed_fields(parsed or {})
        dropped = []
    parsed, dropped_ward = _canonicalize_create_location(parsed, raw_text)
    canonical_photos = (list_entries({"photos": photos}) if photos is not None
                        else list_entries({"photo_file_ids": photo_file_ids or [], "photo_urls": []}))
    legacy_file_ids, legacy_urls = legacy_columns(canonical_photos)
    listing_id = "tg:" + uuid.uuid4().hex[:12]
    now = _now()
    with closing(connect(path)) as conn:
        from geo import locations
        place = locations.infer_city(
            parsed, raw_text, default_city=broker_default_city(conn, broker_id))
        listing_history.stamp(conn, listing_history.source_for(changed_by), actor_id=broker_id, at=now)
        conn.execute(
            "INSERT INTO tg_listings (id, broker_id, raw_text, photos, photo_file_ids, photo_urls,"
            " parsed, missing_fields, status, content_hash, created_at, updated_at,"
            " confirmed_at, city, city_source, source_channel)"
            " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (listing_id, broker_id, raw_text,
             json.dumps(canonical_photos, ensure_ascii=False),
             json.dumps(legacy_file_ids, ensure_ascii=False),
             json.dumps(legacy_urls, ensure_ascii=False),
             json.dumps(parsed or {}, ensure_ascii=False),
             json.dumps(missing_fields or [], ensure_ascii=False),
             status, content_hash, now, now, now, place["city"], place["source"],
             source_channel),
        )
        conn.execute(
            "UPDATE brokers SET listings_count = listings_count + 1"
            " WHERE user_id = ?", (broker_id,),
        )
        conn.execute(
            "INSERT INTO tg_events (listing_id, old_status, new_status, changed_by, created_at)"
            " VALUES (?, NULL, ?, ?, ?)",
            (listing_id, status, changed_by, now),
        )
        if dropped_ward is not None:
            _log_field_edit(conn, listing_id, "ward", dropped_ward, None,
                            changed_by, now)
        if status == "submitted":
            # created directly as submitted (no missing fields) — count it,
            # since set_listing_status's draft/pending_info→submitted path won't fire
            conn.execute(
                "UPDATE brokers SET approved_count = approved_count + 1"
                " WHERE user_id = ?", (broker_id,),
            )
        listing_history.clear(conn)
        conn.commit()
        conn.close()
        return (listing_id, dropped) if lenient else listing_id


def _canonicalize_create_location(parsed, raw_text=""):
    """Apply the shared location gate to a validated create payload.

    XT2: the house number the post wrote in front of the street goes to its own key
    ``house_number`` (the readers only return street names; ``street`` stays the name, so dedup,
    the map, notices and every public text read exactly what they read before)."""
    from geo import location_fields

    out = dict(parsed)
    for field, canonicalize in (
            ("street", location_fields.canonical_street),
            ("building_name", location_fields.canonical_building),
            ("alley_info", location_fields.canonical_alley)):
        if field in out and out[field] is not None:
            out[field] = canonicalize(out[field])
    if raw_text and out.get("price_vnd") and not out.get("price_range"):
        from . import money
        rng = money.price_range_in_text(raw_text, out["price_vnd"])
        if rng:
            out["price_range"] = rng
    if isinstance(out.get("street"), str) and raw_text and not out.get("house_number"):
        number = location_fields.house_number_for(out["street"], raw_text)
        if number:
            out["house_number"] = number
    if isinstance(out.get("location"), dict):
        location = dict(out["location"])
        if "street" in location and location["street"] is not None:
            location["street"] = location_fields.canonical_street(location["street"])
        if "building_name" in location and location["building_name"] is not None:
            location["building_name"] = location_fields.canonical_building(
                location["building_name"])
        out["location"] = location

    dropped_ward = None
    if (out.get("district") and out.get("ward")
            and not location_fields.ward_fits(out["district"], out["ward"])):
        dropped_ward = out["ward"]
        out["ward"] = None
        out.pop("ward_written", None)
    return out, dropped_ward


def _forget_group_post(row):
    """GROUPPACK: a cancelled draft of a post from a group may come in again (any group)."""
    try:
        from core import group_intake
        group_intake.forget_listing({"id": row["id"], "broker_id": row["broker_id"], "raw_text": row["raw_text"]})
    except Exception:
        pass


def discard_unsubmitted_draft(listing_id, broker_id, path=None):
    """Delete an owned draft and undo only the writes made when it was created."""
    with closing(connect(path)) as conn:
        gone = conn.execute("SELECT id, broker_id, raw_text FROM tg_listings WHERE id = ? AND broker_id = ? "
                            "AND status = 'draft'", (listing_id, broker_id)).fetchone()
        removed = conn.execute(
            "DELETE FROM tg_listings"
            " WHERE id = ? AND broker_id = ? AND status = 'draft'",
            (listing_id, broker_id),
        ).rowcount
        if removed:
            conn.execute("DELETE FROM tg_events WHERE listing_id = ?", (listing_id,))
            conn.execute(
                "UPDATE brokers SET listings_count = MAX(listings_count - 1, 0)"
                " WHERE user_id = ?",
                (broker_id,),
            )
        conn.commit()
    if removed:
        _forget_group_post(gone)      # after the commit: it opens its own connection
    return bool(removed)


def get_listing(listing_id, path=None):
    with closing(connect(path)) as conn:
        row = conn.execute(
            "SELECT * FROM tg_listings WHERE id = ?", (listing_id,)
        ).fetchone()
        conn.close()
        if not row:
            return None
        return _listing_dict(row)


def set_listing_map(listing_id, map_dict_or_none, path=None):
    """Replace only ``parsed.map`` without making the row look broker-edited."""
    with closing(connect(path)) as conn:
        row = conn.execute(
            "SELECT parsed FROM tg_listings WHERE id = ?", (listing_id,)
        ).fetchone()
        if not row:
            return False
        try:
            parsed = json.loads(row["parsed"] or "{}")
        except (TypeError, ValueError, json.JSONDecodeError):
            parsed = {}
        if map_dict_or_none is None:
            parsed.pop("map", None)
        else:
            parsed["map"] = map_dict_or_none
        conn.execute("UPDATE tg_listings SET parsed = ? WHERE id = ?",
                     (json.dumps(parsed, ensure_ascii=False), listing_id))
        conn.commit()
        return True


def list_listings_for_map(path=None):
    """Return every non-deleted listing, newest broker edit first."""
    with closing(connect(path)) as conn:
        rows = conn.execute(
            "SELECT * FROM tg_listings WHERE status != 'deleted'"
            " ORDER BY updated_at DESC"
        ).fetchall()
        return [_listing_dict(row) for row in rows]


def update_listing(listing_id, path=None, lenient=False, **fields):
    """Update listing columns, optionally dropping bad parser fields.

    ``lenient=True`` is reserved for bot bulk/parser writes and returns the
    names it dropped.  Strict callers retain the existing ``FieldError``
    contract.
    """
    allowed = {"raw_text", "photos", "photo_file_ids", "photo_urls", "photo_hashes",
               "photo_phashes",
               "parsed", "missing_fields",
               "status", "view_count", "inquiry_count", "duplicate_of",
               "content_hash", "saved_post", "saved_post_meta", "private_note"}
    json_fields = {"photos", "photo_file_ids", "photo_urls", "photo_hashes",
                   "photo_phashes",
                   "parsed", "missing_fields"}
    unknown = set(fields) - allowed
    if unknown:
        raise FieldError(sorted(unknown)[0], "unknown_field")
    if "status" in fields:
        choice(fields["status"], "status", LISTING_STATUSES)
    requested_parsed = dict(fields.get("parsed") or {}) if "parsed" in fields else None
    dropped = []
    if "parsed" in fields:
        if lenient:
            fields["parsed"], dropped = _check_parsed_fields(
                fields["parsed"] or {}, lenient=True)
            base_missing = fields.get("missing_fields")
            if base_missing is None:
                existing = get_listing(listing_id, path=path)
                base_missing = ((existing or {}).get("missing_fields") or [])
            fields["missing_fields"] = _merge_missing_fields(
                base_missing, dropped)
        else:
            fields["parsed"] = _check_parsed_fields(fields["parsed"] or {})
    if {"photos", "photo_file_ids", "photo_urls"} & set(fields):
        existing = get_listing(listing_id, path=path) or {}
        if "photos" in fields:
            canonical_photos = list_entries({"photos": fields.pop("photos")})
        else:
            # Transitional callers may still submit either old column.  Convert
            # their complete intended legacy view immediately, then write only
            # canonical photos plus its two derived compatibility columns.
            canonical_photos = list_entries({
                "photo_file_ids": fields.pop("photo_file_ids", existing.get("photo_file_ids", [])),
                "photo_urls": fields.pop("photo_urls", existing.get("photo_urls", [])),
            })
        fields["photos"] = canonical_photos
        fields["photo_file_ids"], fields["photo_urls"] = legacy_columns(canonical_photos)
    new_parsed = fields.get("parsed")
    watch = _watch_before(listing_id, "parsed" in fields or "status" in fields, path)
    sets, vals = [], []
    for k, v in fields.items():
        if k not in allowed:
            continue
        if k in json_fields:
            v = json.dumps(v, ensure_ascii=False)
        sets.append(f"{k} = ?")
        vals.append(v)
    if not sets:
        return dropped if lenient else None
    sets.append("updated_at = ?")
    vals.append(_now())
    vals.append(listing_id)
    with closing(connect(path)) as conn:
        stored = conn.execute("SELECT parsed, photos FROM tg_listings WHERE id = ?", (listing_id,)).fetchone()
        public_changed = False
        if stored:
            try:
                old_parsed = json.loads(stored["parsed"] or "{}")
            except (TypeError, ValueError):
                old_parsed = {}
            public_changed = (requested_parsed is not None and
                              _public_projection(old_parsed) != _public_projection(requested_parsed))
            if "photos" in fields:
                try:
                    old_photos = list_entries({"photos": stored["photos"] or "[]"})
                except (TypeError, ValueError):
                    old_photos = []
                public_changed = public_changed or _public_photos_changed(old_photos, fields["photos"])
        if public_changed:
            sets.append("public_updated_at = ?")
            vals.insert(-1, vals[-2])
        listing_history.stamp(conn)     # LISTINGHIST: the caller's change_source, else 'unknown'
        conn.execute(
            f"UPDATE tg_listings SET {', '.join(sets)} WHERE id = ?", vals
        )
        if stored and new_parsed is not None:
            _follow_address_edit(conn, listing_id, old_parsed, new_parsed)
        listing_history.clear(conn)
        conn.commit()
        conn.close()
    if {"parsed", "photo_hashes", "photo_phashes"} & set(fields):
        recheck_open_duplicate_holds(listing_id, path=path)   # DUPFIX2: the one hook
    _watch_after(listing_id, watch, path)
    return dropped if lenient else None


def _watch_before(listing_id, wanted, path=None):
    """RENTNOTIFY: the watched values (price, bedrooms, status) before a write that can change them."""
    if not wanted:
        return None
    from renter import renter_listing_watch
    return renter_listing_watch.snapshot(listing_id, path)


def _watch_after(listing_id, before, path=None):
    """RENTNOTIFY: queue the renter notices (queue rows only, never a send) for what changed since `before`."""
    if before:
        from renter import renter_listing_watch
        renter_listing_watch.changed(listing_id, before, path)


def _refuse_unknown_source(fn):
    """set_listing_status is pinned byte-for-byte to the base commit by
    tests/acceptance/compare, so its changed_by check lives in a decorator."""
    import functools
    import inspect
    sig = inspect.signature(fn)

    @functools.wraps(fn)
    def wrapper(*args, **kwargs):
        _check_changed_by(sig.bind(*args, **kwargs).arguments.get("changed_by", "broker"))
        return fn(*args, **kwargs)
    return wrapper


@_refuse_unknown_source
def set_listing_status(listing_id, new_status, changed_by="broker", path=None,
                       only_if_status=None, now=None):
    """Raises FieldError for a status outside LISTING_STATUSES (the webapp
    stored "bogus" before, and the listing vanished from every filter).
    Publishing from draft, pending_info or rented confirms availability;
    other status changes leave confirmed_at alone.

    only_if_status (optional): compare-and-set. The write happens only while
    the stored status still equals it; otherwise nothing is written and the
    result is False (a missing listing is False too; the caller tells them
    apart). now (optional): timestamp to stamp instead of the clock."""
    choice(new_status, "status", LISTING_STATUSES)
    with closing(connect(path)) as conn:
        row = conn.execute(
            "SELECT status, broker_id FROM tg_listings WHERE id = ?", (listing_id,)
        ).fetchone()
        if not row:
            conn.close()
            return False
        old_status = row["status"]
        if only_if_status is not None and old_status != only_if_status:
            conn.close()
            return False
        if old_status == new_status:
            conn.close()
            return True
        now = _now() if now is None else now
        listing_history.stamp(conn, listing_history.source_for(changed_by), at=now)
        guard, guard_args = ("", ()) if only_if_status is None else (" AND status = ?", (only_if_status,))
        if new_status == "submitted" and old_status != "submitted":
            won = conn.execute(
                "UPDATE tg_listings SET status = ?, updated_at = ?,"
                " confirmed_at = ? WHERE id = ?" + guard,
                (new_status, now, now, listing_id) + guard_args,
            ).rowcount
        else:
            won = conn.execute(
                "UPDATE tg_listings SET status = ?, updated_at = ? WHERE id = ?" + guard,
                (new_status, now, listing_id) + guard_args,
            ).rowcount
        if not won:     # another writer moved it between our read and the UPDATE
            conn.rollback()
            conn.close()
            return False
        conn.execute(
            "INSERT INTO tg_events (listing_id, old_status, new_status, changed_by, created_at)"
            " VALUES (?, ?, ?, ?, ?)",
            (listing_id, old_status, new_status, changed_by, now),
        )
        pair_events.on_listing_status(conn, listing_id, old_status, new_status, changed_by, now)
        if new_status == "submitted" and old_status in ("draft", "pending_info"):
            # first-time submission only — toggling negotiating/deposited/rented
            # back to submitted must not inflate the qualification counter
            conn.execute(
                "UPDATE brokers SET approved_count = approved_count + 1"
                " WHERE user_id = ?", (row["broker_id"],),
            )
        listing_history.clear(conn)
        conn.commit()
        conn.close()
    if "rented" in (new_status, old_status):
        _watch_after(listing_id, {"price": None, "bedrooms": None, "status": old_status}, path)
    if new_status == "submitted" and old_status in ("draft", "pending_info", "rented"):
        # XT3: a listing that just went live may answer a cross-broker request posted earlier.
        from . import xbroker
        xbroker.queue_late_leads(listing_id, path=path)
    if new_status == "rented":
        # XBROKER2 2D: the ONE place every rented path goes through (bot, web,
        # deal close, reminders...): open proposals show "Đã thuê" at once.
        from . import xbroker_confirm
        xbroker_confirm.on_listing_rented(listing_id, path=path)
    try:
        from . import availability
        if new_status in ("rented", "deposited"):
            availability.hook_bad_news(listing_id, "deal" if changed_by == "deal" else new_status,
                                       path=path, at=now)
        elif new_status == "submitted":
            availability.hook_confirmed(listing_id, "confirm", at=now, path=path)
    except Exception:
        log.exception("availability status hook failed for %s", listing_id)
    return True


def refresh_listing(listing_id, broker_id=None, claimed_status="available",
                    velocity_flag=False, path=None, source=None, avail_kind="confirm", origin_ts=None, batch=None):
    """Mark the listing confirmed available now (confirmed_at), data unchanged.

    Used by the propose flow (Khanh 2026-10-16, revised): broker confirms the
    listing is still accurate after (claimed) real-world verification,
    resetting its freshness age to 0. Every claim is audit-logged;
    false "available" claims feed the reputation penalty system.
    Returns True if the listing exists. With batch (a RefreshBatch) the write joins its transaction.
    """
    if batch is not None:
        return batch.add(listing_id, broker_id, claimed_status, velocity_flag, source, avail_kind, origin_ts)
    with closing(connect(path)) as conn:
        now = _now()
        if not _refresh_write(conn, listing_id, broker_id, claimed_status, velocity_flag, source, now):
            conn.close()
            return False
        conn.commit()
        conn.close()
        # AVAIL L1 (E2 repost / E3 "Còn trống"): refresh the catalogue card of the same home's copies of OTHER
        # brokers. Writes only kho_group_fresh; never another broker's listing (spec 2, 3).
        from . import availability
        availability.hook_confirmed(listing_id, avail_kind, at=now, origin_ts=origin_ts, path=path)
        return True


def _refresh_write(conn, listing_id, broker_id, claimed_status, velocity_flag, source, now):
    """The writes of one refresh on a caller-owned connection, no commit: state + audit claim + closing the age ask."""
    row = conn.execute("SELECT 1 FROM tg_listings WHERE id = ?", (listing_id,)).fetchone()
    if not row:
        return False
    listing_history.stamp(conn, "broker_edit" if broker_id is not None else None, actor_id=broker_id, at=now)
    conn.execute(
        "UPDATE tg_listings SET status='submitted', confirmed_at = ?, updated_at = ? WHERE id = ?",
        (now, now, listing_id),
    )
    listing_history.clear(conn)
    if broker_id is not None:
        from .refresh import log_refresh_claim_conn
        log_refresh_claim_conn(conn, listing_id, broker_id, claimed_status,
                               velocity_flag=velocity_flag, source=source)
    try:
        conn.execute("UPDATE kho_age_asks SET closed_at=?, closed_reason='confirmed'"
                     " WHERE listing_id=? AND closed_at IS NULL", (now, listing_id))
    except Exception:
        pass
    return True


class RefreshBatch:
    """Several refresh_listing() writes of live listings in ONE transaction (one commit instead of one each).
    Pass it as refresh_listing(..., batch=b); flush() commits and then runs the catalogue hook of each. A failing
    write is rolled back alone (savepoint) and raised; the rest of the batch stays. The caller must flush() before
    any write on another connection."""

    def __init__(self, path=None):
        self.path, self.conn, self.pending = path, None, []

    def add(self, listing_id, broker_id, claimed_status, velocity_flag, source, avail_kind, origin_ts):
        if self.conn is None:
            conn = connect(self.path)
            began = False
            try:
                conn.execute("BEGIN IMMEDIATE")
                began = True
            finally:
                if not began:
                    conn.close()  # a failed BEGIN (locked DB) must not leak the connection
            self.conn = conn
        now = _now()
        self.conn.execute("SAVEPOINT refresh_item")
        try:
            ok = _refresh_write(self.conn, listing_id, broker_id, claimed_status, velocity_flag, source, now)
        except Exception:
            self.conn.execute("ROLLBACK TO refresh_item")
            self.conn.execute("RELEASE refresh_item")
            raise
        self.conn.execute("RELEASE refresh_item")
        if ok:
            self.pending.append((listing_id, now, avail_kind, origin_ts))
        return ok

    def flush(self):
        """Commit what was added, then the hooks. -> the ids committed; raises (nothing committed) on a commit error."""
        conn, pending, self.conn, self.pending = self.conn, self.pending, None, []
        if conn is None:
            return []
        try:
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()
        from . import availability
        cache = {}
        for listing_id, now, kind, origin_ts in pending:
            availability.hook_confirmed(listing_id, kind, at=now, origin_ts=origin_ts, path=self.path,
                                        snap_cache=cache)
        return [item[0] for item in pending]


def _is_number(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def update_listing_field(listing_id, field, value, changed_by="broker", path=None):
    """Update one listing field and log the edit to tg_events for audit.

    field: a key inside the `parsed` JSON (e.g. 'price_vnd'), or the
    special cases:
      - 'description' -> updates raw_text
      - 'location'    -> value is a dict with any of
                         district / street / building_name, merged into parsed

    After the update, the field is dropped from missing_fields if now
    filled. If the listing was pending_info and nothing is missing any
    more, it is promoted to 'submitted'. Returns False if not found.
    """
    _check_changed_by(changed_by)
    if field == "description" and value is None:
        value = ""
    if field == "private_note":
        if not isinstance(value, str):
            raise FieldError(field, "bad_text")
        with closing(connect(path)) as conn:
            row = conn.execute("SELECT private_note FROM tg_listings WHERE id = ?", (listing_id,)).fetchone()
            if not row:
                return False
            now = _now()
            _log_field_edit(conn, listing_id, field, row["private_note"], value, changed_by, now)
            listing_history.stamp(conn, listing_history.source_for(changed_by), at=now)
            conn.execute("UPDATE tg_listings SET private_note = ?, updated_at = ? WHERE id = ?", (value, now, listing_id))
            listing_history.clear(conn)
            conn.commit()
            return True
    from core import schema as master_schema
    if field != "location" and field not in master_schema.ALLOWED_PARSED_FIELDS:
        raise FieldError(field, "unknown_field")
    value = _check_parsed_value(field, value)
    watch = _watch_before(listing_id, field in ("price_vnd", "bedrooms"), path)
    with closing(connect(path)) as conn:
        row = conn.execute(
            "SELECT parsed, raw_text, missing_fields, status, broker_id FROM tg_listings"
            " WHERE id = ?", (listing_id,)
        ).fetchone()
        if not row:
            conn.close()
            return False
        parsed = json.loads(row["parsed"])
        before = dict(parsed)
        price_cut = (field == "price_vnd" and _is_number(before.get("price_vnd")) and _is_number(value)
                     and value < before["price_vnd"])
        missing = json.loads(row["missing_fields"])
        status = row["status"]
        now = _now()
        listing_history.stamp(conn, listing_history.source_for(changed_by), at=now)

        def _filled(v):
            return v is not None and v != "" and v != {}

        if field == "description":
            _log_field_edit(conn, listing_id, "description",
                            parsed.get("description"), value, changed_by, now)
            parsed["description"] = value
            conn.execute(
                "UPDATE tg_listings SET parsed = ?, updated_at = ? WHERE id = ?",
                (json.dumps(parsed, ensure_ascii=False), now, listing_id),
            )
            if _filled(value) and "description" in missing:
                missing.remove("description")
        elif field == "location" and isinstance(value, dict):
            for k in ("district", "ward", "street", "building_name"):
                if k in value:
                    _log_field_edit(conn, listing_id, k, parsed.get(k),
                                    value[k], changed_by, now)
                    parsed[k] = value[k]
            from geo import locations
            from geo import location_fields
            if ("district" in value and "ward" not in value and parsed.get("ward")
                    and not location_fields.ward_fits(parsed.get("district"), parsed.get("ward"))):
                # LOCFORM: a ward of the old district does not follow the listing to the new one.
                _log_field_edit(conn, listing_id, "ward", parsed.get("ward"), None, changed_by, now)
                parsed["ward"] = None
                parsed.pop("ward_written", None)
            levels = locations.area_levels(parsed.get("district"),
                                           parsed.get("ward"))
            parsed.update(levels)
            if "ward" in value:
                ward_written = ward_written_for_storage(
                    value.get("ward"), levels.get("ward"), edited=True)
                if ward_written:
                    parsed["ward_written"] = ward_written
                else:
                    parsed.pop("ward_written", None)
            _follow_address_edit(conn, listing_id, before, parsed)
            conn.execute(
                "UPDATE tg_listings SET parsed = ?, updated_at = ? WHERE id = ?",
                (json.dumps(parsed, ensure_ascii=False), now, listing_id),
            )
        elif field == "ward":
            from geo import locations
            levels = locations.area_levels(parsed.get("district"), value)
            stored_ward = levels.get("ward")
            ward_written = ward_written_for_storage(value, stored_ward, edited=True)
            _log_field_edit(conn, listing_id, field, parsed.get(field),
                            stored_ward, changed_by, now)
            parsed.update(levels)
            if ward_written:
                parsed["ward_written"] = ward_written
            else:
                parsed.pop("ward_written", None)
            _follow_address_edit(conn, listing_id, before, parsed)
            conn.execute(
                "UPDATE tg_listings SET parsed = ?, updated_at = ? WHERE id = ?",
                (json.dumps(parsed, ensure_ascii=False), now, listing_id),
            )
            if _filled(stored_ward) and field in missing:
                missing.remove(field)
        else:
            _log_field_edit(conn, listing_id, field, parsed.get(field),
                            value, changed_by, now)
            parsed[field] = value
            if field == "price_vnd" and "price_vnd" in (parsed.get("guessed_fields") or []):
                rest = [x for x in parsed["guessed_fields"] if x != "price_vnd"]    # SEC-R20: the broker set the price
                if rest:
                    parsed["guessed_fields"] = rest
                else:
                    parsed.pop("guessed_fields", None)
            if field == "amenities":
                from db.listing_rules import apply_amenity_edit   # PARSEA: removed machine-read item -> rejected mark
                apply_amenity_edit(parsed, value)
            _follow_address_edit(conn, listing_id, before, parsed)
            conn.execute(
                "UPDATE tg_listings SET parsed = ?, updated_at = ? WHERE id = ?",
                (json.dumps(parsed, ensure_ascii=False), now, listing_id),
            )
            if _filled(value) and field in missing:
                missing.remove(field)

        if _public_projection(before) != _public_projection(parsed):
            conn.execute("UPDATE tg_listings SET public_updated_at=? WHERE id=?", (now, listing_id))

        conn.execute(
            "UPDATE tg_listings SET missing_fields = ? WHERE id = ?",
            (json.dumps(missing, ensure_ascii=False), listing_id),
        )

        listing_history.clear(conn)
        conn.commit()
        conn.close()
        if field != "description":
            recheck_open_duplicate_holds(listing_id, path=path)   # DUPFIX2: same hook as update_listing
        _watch_after(listing_id, watch, path)
        if price_cut:
            mark_soft_signal(listing_id, row["broker_id"], "price_drop", path=path)   # AVAIL L4: a cut = still tended
        return True


def _check_parsed_value(field, value):
    """Validate and normalize one value before it enters parsed JSON."""
    if field == "description" or value is None:
        return value
    if field in {"amenities", "highlights"}:
        from db.listing_rules import clean_listing_text_list
        return clean_listing_text_list(field, value)
    from core import schema as master_schema   # root module; lazy keeps db importable
    if field == "location":
        if not isinstance(value, dict):
            return value
        return {key: _check_parsed_value(key, item)
                for key, item in value.items()}
    key = master_schema.FIELD_ALIASES.get(field, field)
    kind = master_schema.MASTER_SCHEMA.get(key, (None,))[0]
    if kind == "boolean":
        return to_bool(value, key)
    return listing_value(
        key, value,
        property_types=master_schema.PROPERTY_TYPES,
        furnishing_values=master_schema.FURNISHING_VALUES,
        balcony_directions=master_schema.BALCONY_DIRECTIONS,
    )


def _check_parsed_fields(parsed, *, lenient=False):
    """Validate a parsed payload, optionally returning omitted bad fields."""
    if not isinstance(parsed, dict):
        raise FieldError("parsed", "not_an_object")
    from core import schema as master_schema
    checked = {}
    dropped = []
    for field, value in parsed.items():
        if field not in master_schema.ALLOWED_PARSED_FIELDS:
            if lenient:
                continue
            raise FieldError(field, "unknown_field")
        canonical = master_schema.FIELD_ALIASES.get(field, field)
        try:
            checked[canonical] = _check_parsed_value(canonical, value)
        except FieldError as exc:
            if not lenient:
                raise
            dropped.append(exc.field or canonical)
    if "district" in checked or "ward" in checked:
        from geo import locations
        written_ward = checked.get("ward")
        levels = locations.area_levels(checked.get("district"), written_ward)
        checked.update(levels)
        ward_written = ward_written_for_storage(
            written_ward, levels.get("ward"), checked.get("ward_written"))
        if ward_written:
            checked["ward_written"] = ward_written
        else:
            checked.pop("ward_written", None)
    if lenient:
        return checked, list(dict.fromkeys(dropped))
    return checked


def _merge_missing_fields(missing_fields, dropped):
    """Append dropped field names without changing the caller's ordering."""
    merged = list(missing_fields or [])
    for field in dropped:
        if field not in merged:
            merged.append(field)
    return merged


def _log_field_edit(conn, listing_id, field, old, new, changed_by, now):
    """Audit-trail entry for a field edit, reusing tg_events."""
    conn.execute(
        "INSERT INTO tg_events (listing_id, old_status, new_status,"
        " changed_by, created_at) VALUES (?, ?, ?, ?, ?)",
        (listing_id, f"edit:{field}:{old}", f"edit:{field}:{new}",
         changed_by, now),
    )


def touch_listing(listing_id, path=None):
    """Refresh a listing: the broker confirms it is still available.
    Bumps confirmed_at, and created_at/updated_at as before (repost order).
    Used by 'Làm mới tin', the stale ✅ button and the refresh reminders."""
    now = _now()
    with closing(connect(path)) as conn:
        conn.execute(
            "UPDATE tg_listings SET created_at = ?, updated_at = ?,"
            " confirmed_at = ? WHERE id = ?",
            (now, now, now, listing_id),
        )
        conn.commit()
        conn.close()


def list_broker_listings(broker_id, limit=5, offset=0, statuses=None, path=None):
    with closing(connect(path)) as conn:
        if statuses:
            ph = ", ".join("?" for _ in statuses)
            rows = conn.execute(
                f"SELECT * FROM tg_listings WHERE broker_id = ? AND status IN ({ph})"
                " ORDER BY created_at DESC LIMIT ? OFFSET ?",
                (broker_id, *statuses, limit, offset),
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT * FROM tg_listings WHERE broker_id = ?"
                " ORDER BY created_at DESC LIMIT ? OFFSET ?",
                (broker_id, limit, offset),
            ).fetchall()
        conn.close()
        out = []
        for r in rows:
            d = _listing_dict(r)
            out.append(d)
        return out


def _parse_saved_post(raw):
    """Parse the saved_post JSON column into a {lang: text} dict."""
    if not raw or not raw.strip():
        return {}
    try:
        d = json.loads(raw)
    except (TypeError, ValueError):
        return {}
    if not isinstance(d, dict):
        return {}
    return {k: v for k, v in d.items() if isinstance(v, str) and v.strip()}


def save_post(listing_id, post_text, lang="vi", path=None, meta=None):
    """Save a generated FB post for a language. Merges into existing
    languages — never overwrites other languages' posts."""
    l = get_listing(listing_id, path=path)
    if not l:
        return False
    posts = _parse_saved_post(l.get("saved_post"))
    posts[lang or "vi"] = post_text or ""
    # drop emptied languages
    posts = {k: v for k, v in posts.items() if v.strip()}
    fields = {"saved_post": json.dumps(posts, ensure_ascii=False)}
    if meta is not None:
        stored_meta = dict(l.get("saved_post_meta") or {})
        stored_meta[lang or "vi"] = dict(meta)
        fields["saved_post_meta"] = json.dumps(stored_meta, ensure_ascii=False)
    update_listing(listing_id, path=path, **fields)
    return True


def get_saved_post_meta(listing_id, lang=None, path=None):
    l = get_listing(listing_id, path=path) or {}
    meta = l.get("saved_post_meta") or {}
    return meta.get(lang) if lang else meta


def save_post_meta(listing_id, lang, meta, path=None):
    l = get_listing(listing_id, path=path)
    if not l:
        return False
    stored = dict(l.get("saved_post_meta") or {})
    stored[lang] = dict(meta)
    update_listing(listing_id, path=path,
                   saved_post_meta=json.dumps(stored, ensure_ascii=False))
    return True


def get_saved_post(listing_id, lang="vi", path=None):
    """Return the saved post text for a language, or None if missing."""
    l = get_listing(listing_id, path=path)
    if not l:
        return None
    posts = _parse_saved_post(l.get("saved_post"))
    text = (posts.get(lang or "vi") or "").strip()
    return text or None


def get_saved_post_langs(listing_id, path=None):
    """Return list of language codes that have a saved post, e.g. ['vi', 'en'].
    Vietnamese first, then alphabetical."""
    l = get_listing(listing_id, path=path)
    if not l:
        return []
    posts = _parse_saved_post(l.get("saved_post"))
    langs = [k for k in posts if posts[k].strip()]
    langs.sort(key=lambda k: (k != "vi", k))
    return langs


def has_saved_post(listing_id, path=None):
    """True if the listing has at least one saved post."""
    return bool(get_saved_post_langs(listing_id, path=path))


def add_photo_url(listing_id, url, path=None):
    """Append a public R2 photo URL to the listing's photo_urls.

    Idempotent — won't add duplicates. Returns True if added.
    """
    if not url or (isinstance(url, str) and url.strip().startswith(photos.TELEGRAM_KEY_PREFIX)):
        return False
    l = get_listing(listing_id, path=path)
    if not l:
        return False
    entries = l.get("photos") or []
    if url in (entry.get("web_url") for entry in entries):
        return False
    target = next((entry for entry in entries if entry.get("telegram_file_id") and not entry.get("web_url")), None)
    entries = (set_web_url(entries, target["id"], url) if target
               else add_entry(entries, web_url=url))
    update_listing(listing_id, path=path, photos=entries)
    return True


def add_photo_hash(listing_id, url, dhash, phash=None, path=None):
    """Record perceptual hashes for a photo URL.

    Stores photo_hashes[url] = dhash (when given) and
    photo_phashes[url] = phash (when given). Skips when the respective
    hash is None (PIL missing at upload time) — upload still works,
    just no dedup for that photo. Returns True if anything was stored.
    """
    if not url or (not dhash and not phash):
        return False
    l = get_listing(listing_id, path=path)
    if not l:
        return False
    stored = False
    if dhash:
        hashes = l.get("photo_hashes") or {}
        if hashes.get(url) != dhash:
            hashes[url] = dhash
            update_listing(listing_id, path=path, photo_hashes=hashes)
            stored = True
    if phash:
        phashes = l.get("photo_phashes") or {}
        if phashes.get(url) != phash:
            phashes[url] = phash
            update_listing(listing_id, path=path, photo_phashes=phashes)
            stored = True
    try:
        from . import photo_embeddings
        photo_embeddings.enqueue(listing_id, url, path=path)
    except Exception:
        log.warning("could not enqueue photo embedding for %s", listing_id, exc_info=True)
    return stored


def save_web_photo_hash(url, broker_id, dhash, phash, path=None):
    """DUPUPDATE2-L2: remember the server-computed hashes of an uploaded web photo."""
    if not url or not (dhash or phash):
        return False
    with closing(connect(path)) as conn:
        conn.execute(
            "INSERT OR REPLACE INTO web_photo_hashes (url, broker_id, dhash, phash, created_at)"
            " VALUES (?, ?, ?, ?, ?)", (url, broker_id, dhash, phash, _now()))
        conn.commit()
    return True


def get_web_photo_hash(url, broker_id, path=None):
    """(dhash, phash) of a web photo uploaded by this broker, else None (other broker's URL, legacy URL)."""
    with closing(connect(path)) as conn:
        row = conn.execute(
            "SELECT dhash, phash FROM web_photo_hashes WHERE url = ? AND broker_id = ?",
            (url, broker_id)).fetchone()
    return (row["dhash"], row["phash"]) if row else None


def _hamming_hex(h1, h2):
    """Hamming distance between two 16-char hex dhashes (local, no PIL). DUPUPDATE2-L1: the one
    implementation is db.same_home.hamming_hex; this name stays for the other callers."""
    return same_home.hamming_hex(h1, h2)


def find_photos_by_hash(dhash, max_distance=5, path=None, exclude_id=None,
                        phash=None):
    """Find photos whose dHash OR pHash is within max_distance (hamming).

    Checks both hash columns: dHash catches small edits/crops, pHash
    catches resizes/recompressions/recolors. Either firing suggests a
    duplicate — callers decide, never auto-merge.

    Returns [(listing_id, url, distance)] ordered by distance (the best
    of the two hash distances). Skips exclude_id. Scans the whole
    tg_listings table — fine at broker-bot scale; revisit if listings
    grow past ~50k.
    """
    if not dhash and not phash:
        return []
    with closing(connect(path)) as conn:
        try:
            rows = conn.execute(
                "SELECT id, photo_hashes, photo_phashes FROM tg_listings"
                " WHERE (photo_hashes IS NOT NULL AND photo_hashes != '{}')"
                " OR (photo_phashes IS NOT NULL AND photo_phashes != '{}')"
            ).fetchall()
        except Exception:
            # photo_phashes column missing (migration not run yet) — dHash only.
            rows = conn.execute(
                "SELECT id, photo_hashes FROM tg_listings"
                " WHERE photo_hashes IS NOT NULL AND photo_hashes != '{}'"
            ).fetchall()
        conn.close()
        out = []
        out = []
        for r in rows:
            lid = r["id"]
            if exclude_id and lid == exclude_id:
                continue
            # photo_phashes may be absent on DBs created before the migration.
            keys = r.keys()
            try:
                hashes = json.loads(r["photo_hashes"] or "{}")
            except (json.JSONDecodeError, TypeError):
                hashes = {}
            try:
                ph_raw = r["photo_phashes"] if "photo_phashes" in keys else None
                phashes = json.loads(ph_raw or "{}")
            except (json.JSONDecodeError, TypeError):
                phashes = {}
            urls = set(hashes) | set(phashes)
            for url in urls:
                best = 64
                h = hashes.get(url)
                if dhash and h:
                    best = min(best, _hamming_hex(dhash, h))
                p = phashes.get(url)
                if phash and p:
                    best = min(best, _hamming_hex(phash, p))
                if best <= max_distance:
                    out.append((lid, url, best))
        out.sort(key=lambda t: t[2])
        return out


def list_broker_listings_with_posts(broker_id, limit=5, offset=0,
                                    statuses=None, path=None):
    """Listings that have at least one saved FB post.
    Same shape as list_broker_listings."""
    with closing(connect(path)) as conn:
        status_clause = ""
        params = [broker_id]
        if statuses:
            ph = ", ".join("?" for _ in statuses)
            status_clause = f" AND status IN ({ph})"
            params.extend(statuses)
        params.extend([limit, offset])
        rows = conn.execute(
            "SELECT * FROM tg_listings WHERE broker_id = ?"
            " AND saved_post != '' AND saved_post != '{}'" + status_clause +
            " ORDER BY created_at DESC LIMIT ? OFFSET ?",
            params,
        ).fetchall()
        conn.close()
        out = []
        for r in rows:
            d = _listing_dict(r)
            out.append(d)
        return out


def count_broker_listings(broker_id, statuses=None, path=None):
    with closing(connect(path)) as conn:
        if statuses:
            ph = ", ".join("?" for _ in statuses)
            n = conn.execute(
                f"SELECT COUNT(*) c FROM tg_listings WHERE broker_id = ? AND status IN ({ph})",
                (broker_id, *statuses),
            ).fetchone()["c"]
        else:
            n = conn.execute(
                "SELECT COUNT(*) c FROM tg_listings WHERE broker_id = ?",
                (broker_id,),
            ).fetchone()["c"]
        conn.close()
        return n


def count_recent_listings(broker_id, hours=1, path=None):
    """How many listings this broker submitted in the last N hours (rate limit)."""
    with closing(connect(path)) as conn:
        n = conn.execute(
            "SELECT COUNT(*) c FROM tg_listings"
            " WHERE broker_id = ? AND created_at > ?",
            (broker_id, _now() - hours * 3600),
        ).fetchone()["c"]
        conn.close()
        return n


def _append_parity_filters(conds, vals, filters):
    """Append pet/studio SQL kept equivalent to listing_rules' Python readers."""
    if filters.get("studio") is True:
        conds.append("(json_extract(parsed, '$.property_type') = 'studio' OR "
                     "CAST(json_extract(parsed, '$.bedrooms') AS REAL) = 0)")
    if "pet_friendly" in filters:
        policy_sql = (
            "CASE "
            "WHEN json_extract(parsed, '$.pet_policy') IN "
            "('allowed','small_only','not_allowed','ask') "
            "THEN json_extract(parsed, '$.pet_policy') "
            "WHEN json_type(parsed, '$.pet_friendly') = 'true' THEN 'allowed' "
            "WHEN json_type(parsed, '$.pet_friendly') = 'false' THEN 'not_allowed' "
            "END"
        )
        if filters["pet_friendly"]:
            conds.append(f"({policy_sql}) IN ('allowed','small_only')")
        else:
            conds.append(f"({policy_sql}) = 'not_allowed'")


def search_listings(broker_id, filters, limit=50, offset=0, path=None):
    """Search a broker's listings by parsed-field filters.

    filters keys: bedrooms (float), min_bedrooms (float, for 4PN+),
    min_price, max_price (VND float),
    district (str), building_name (str), pet_friendly (bool),
    property_type (str), status ("active" | "rented" | exact status).
    "active" expands to draft/pending_info/submitted.
    "inactive" expands to rented/negotiating/deposited.
    """
    from .listing_rules import AVAILABLE_LISTING_STATUSES, WAITING_LISTING_STATUSES
    ACTIVE = AVAILABLE_LISTING_STATUSES
    INACTIVE = ("rented", "negotiating", "deposited")
    conds = ["broker_id = ?"]
    vals = [broker_id]

    st = filters.get("status")
    if st == "active":
        ph = ", ".join("?" for _ in ACTIVE)
        conds.append(f"status IN ({ph})")
        vals.extend(ACTIVE)
    elif st == "waiting":
        ph = ", ".join("?" for _ in WAITING_LISTING_STATUSES)
        conds.append(f"status IN ({ph})")
        vals.extend(WAITING_LISTING_STATUSES)
    elif st == "inactive":
        ph = ", ".join("?" for _ in INACTIVE)
        conds.append(f"status IN ({ph})")
        vals.extend(INACTIVE)
    elif st == "rented":
        conds.append("status = ?")
        vals.append("rented")
    elif isinstance(st, str):
        conds.append("status = ?")
        vals.append(st)
    else:
        # default: hide deleted
        conds.append("status != 'deleted'")

    if "bedrooms" in filters:
        conds.append("CAST(json_extract(parsed, '$.bedrooms') AS REAL) = ?")
        vals.append(float(filters["bedrooms"]))
    if "min_bedrooms" in filters:
        conds.append("CAST(json_extract(parsed, '$.bedrooms') AS REAL) >= ?")
        vals.append(float(filters["min_bedrooms"]))
    if "min_price" in filters:
        conds.append("CAST(json_extract(parsed, '$.price_vnd') AS REAL) >= ?")
        vals.append(float(filters["min_price"]))
    if "max_price" in filters:
        conds.append("CAST(json_extract(parsed, '$.price_vnd') AS REAL) <= ?")
        vals.append(float(filters["max_price"]))
    if "district" in filters:
        conds.append("json_extract(parsed, '$.district') = ?")
        vals.append(filters["district"])
    if "building_name" in filters:
        conds.append("json_extract(parsed, '$.building_name') = ?")
        vals.append(filters["building_name"])
    _append_parity_filters(conds, vals, filters)
    if "property_type" in filters:
        conds.append("json_extract(parsed, '$.property_type') = ?")
        vals.append(filters["property_type"])

    sql = ("SELECT * FROM tg_listings WHERE " + " AND ".join(conds) +
           " ORDER BY created_at DESC LIMIT ? OFFSET ?")
    vals.extend([limit, offset])

    with closing(connect(path)) as conn:
        rows = conn.execute(sql, vals).fetchall()
        conn.close()
        out = []
        for r in rows:
            d = _listing_dict(r)
            out.append(d)
        return out


def count_search(broker_id, filters, path=None):
    """COUNT(*) for the same filter set as search_listings()."""
    from .listing_rules import AVAILABLE_LISTING_STATUSES, WAITING_LISTING_STATUSES
    ACTIVE = AVAILABLE_LISTING_STATUSES
    INACTIVE = ("rented", "negotiating", "deposited")
    conds = ["broker_id = ?"]
    vals = [broker_id]

    st = filters.get("status")
    if st == "active":
        ph = ", ".join("?" for _ in ACTIVE)
        conds.append(f"status IN ({ph})")
        vals.extend(ACTIVE)
    elif st == "waiting":
        ph = ", ".join("?" for _ in WAITING_LISTING_STATUSES)
        conds.append(f"status IN ({ph})")
        vals.extend(WAITING_LISTING_STATUSES)
    elif st == "inactive":
        ph = ", ".join("?" for _ in INACTIVE)
        conds.append(f"status IN ({ph})")
        vals.extend(INACTIVE)
    elif st == "rented":
        conds.append("status = ?")
        vals.append("rented")
    elif isinstance(st, str):
        conds.append("status = ?")
        vals.append(st)
    else:
        conds.append("status != 'deleted'")

    if "bedrooms" in filters:
        conds.append("CAST(json_extract(parsed, '$.bedrooms') AS REAL) = ?")
        vals.append(float(filters["bedrooms"]))
    if "min_bedrooms" in filters:
        conds.append("CAST(json_extract(parsed, '$.bedrooms') AS REAL) >= ?")
        vals.append(float(filters["min_bedrooms"]))
    if "min_price" in filters:
        conds.append("CAST(json_extract(parsed, '$.price_vnd') AS REAL) >= ?")
        vals.append(float(filters["min_price"]))
    if "max_price" in filters:
        conds.append("CAST(json_extract(parsed, '$.price_vnd') AS REAL) <= ?")
        vals.append(float(filters["max_price"]))
    if "district" in filters:
        conds.append("json_extract(parsed, '$.district') = ?")
        vals.append(filters["district"])
    if "building_name" in filters:
        conds.append("json_extract(parsed, '$.building_name') = ?")
        vals.append(filters["building_name"])
    _append_parity_filters(conds, vals, filters)
    if "property_type" in filters:
        conds.append("json_extract(parsed, '$.property_type') = ?")
        vals.append(filters["property_type"])

    sql = "SELECT COUNT(*) c FROM tg_listings WHERE " + " AND ".join(conds)
    with closing(connect(path)) as conn:
        n = conn.execute(sql, vals).fetchone()["c"]
        conn.close()
        return n


def stale_listings(older_than_days=7, statuses=("submitted",), path=None, *, now=None):
    """Listings not confirmed available in N days (confirmed_at): the
    candidates for the availability nudge. An edit is not a confirmation."""
    now_ts = _now() if now is None else (
        vntime.to_ts(now) if hasattr(now, "tzinfo") else now)
    with closing(connect(path)) as conn:
        ph = ", ".join("?" for _ in statuses)
        rows = conn.execute(
            f"SELECT l.*, b.username, b.display_name FROM tg_listings l"
            f" JOIN brokers b ON b.user_id = l.broker_id"
            f" WHERE l.status IN ({ph}) AND {CONFIRMED_SQL} < ?"
            f" ORDER BY {CONFIRMED_SQL} ASC",
            (*statuses, now_ts - older_than_days * 86400),
        ).fetchall()
        conn.close()
        out = []
        for r in rows:
            d = _listing_dict(r)
            out.append(d)
        return out


def _street_key(value):
    """'Đường Nguyễn Xuân Khoát' / 'Nguyen Xuan Khoat St.' -> 'nguyen xuan khoat'."""
    import re
    import unicodedata
    text = unicodedata.normalize("NFD", str(value or "")).replace("đ", "d").replace("Đ", "D")
    text = "".join(ch for ch in text if not unicodedata.combining(ch)).lower()
    text = re.sub(r"[^a-z0-9 ]+", " ", text)
    text = re.sub(r"\b(duong|pho|street|st|road|kiet|hem|ngo)\b", " ", text)
    return " ".join(text.split())


def _streets_differ(a, b):
    """True only when both streets are known and clearly not the same one.
    'Đa Mặn 14' and 'Đa Mặn' count as the same street."""
    ka, kb = _street_key(a), _street_key(b)
    if not ka or not kb:
        return False
    return not (ka == kb or ka.startswith(kb + " ") or kb.startswith(ka + " "))


def _old_parsed(old):
    """Parsed fields of a stored home; street falls back to the rule parser on
    its text when the stored fields lost it (real run 06/11: 'An Thượng 38
    Street' saved with street None, so the street rule had nothing to compare)."""
    value = old.get("parsed") or {}
    if isinstance(value, str):
        try:
            value = json.loads(value)
        except ValueError:
            value = {}
    value = dict(value)
    stored = _street_key(value.get("street"))
    if old.get("raw_text") and (not stored or not any(ch.isdigit() for ch in stored)):
        # Missing, or saved without its number ('An Thượng' for 'An Thượng 4').
        # DUPROOT 13/12: only the street rule runs, not the whole reader (same value; the web app
        # has no parse cache, so the whole reader ran once per stored home on every Hôm nay).
        try:
            from intake import parser as listing_parser
            from_text = listing_parser.street_from_text(old["raw_text"])
        except Exception:
            from_text = None
        key = _street_key(from_text)
        if key and (not stored or key.startswith(stored + " ")):
            value["street"] = from_text
    return value


_BUILDING_FILLER = frozenset((
    "the", "toa", "building", "apartment", "apartments", "residence", "residences",
    "can", "ho", "chung", "cu", "tower", "towers"))


def _building_words(value):
    return frozenset(w for w in _street_key(value).split() if w not in _BUILDING_FILLER)


def _buildings_differ(a, b):
    """DUPFIX3: both posts name a building and the names are clearly different
    ('Monarchy' vs 'Sơn Trà Ocean View'; 'The Monarchy' and 'Monarchy' are the same).
    Compared as word sets, so word order does not matter ('Sơn Trà Ocean View' =
    'Ocean View Sơn Trà') and one name being a subset of the other is the same building."""
    wa, wb = _building_words(a), _building_words(b)
    if not wa or not wb:
        return False
    return not (wa <= wb or wb <= wa)


def _fields_contradict(new, old):
    """Both posts place the home and the places disagree (district or street).
    Price and rooms are not used: a repost with a new price is still the same
    home (DUPUPDATE u3: 12tr -> 15tr with one same photo is found)."""
    d1 = (new.get("district") or "").strip().lower()
    d2 = (old.get("district") or "").strip().lower()
    if d1 and d2 and d1 != d2:
        return True
    return _streets_differ(new.get("street"), old.get("street"))


def find_potential_duplicates(broker_id, parsed, exclude_id=None, path=None,
                              skip_statuses=()):
    """BROAD filter of old homes with similar fields (same broker, not deleted).

    Match criteria: bedrooms equal and price within +-10% when both are known,
    and same building or same district; two different streets never match.
    This is deliberately loose and is NOT a duplicate question: DUPFIX
    (12/11/2026) -- every question put to a broker goes through
    ``find_duplicate_listing`` (photos, text, then the strict fields rule
    ``_strict_fields_match``). Use this only to decide whether it is worth
    hashing photos. Returns listing dicts, newest first; never auto-merges.
    """
    with closing(connect(path)) as conn:
        rows = conn.execute(
            "SELECT * FROM tg_listings WHERE broker_id = ?"
            " AND status != 'deleted'"
            " AND (duplicate_of IS NULL OR duplicate_of = '')",
            (broker_id,),
        ).fetchall()
        conn.close()

        br = parsed.get("bedrooms")
        price = parsed.get("price_vnd")
        district = (parsed.get("district") or "").strip().lower()
        building = (parsed.get("building_name") or "").strip().lower()

        out = []
        for r in rows:
            if exclude_id and r["id"] == exclude_id:
                continue
            if skip_statuses and r["status"] in skip_statuses:
                continue
            try:
                op = json.loads(r["parsed"])
            except (TypeError, ValueError):
                continue
            obr = op.get("bedrooms")
            oprice = op.get("price_vnd")
            odistrict = (op.get("district") or "").strip().lower()
            obuilding = (op.get("building_name") or "").strip().lower()

            # bedrooms must match when both known
            if br is not None and obr is not None and float(br) != float(obr):
                continue
            # price within ±10% when both known
            if price and oprice:
                if abs(float(price) - float(oprice)) / float(oprice) > 0.10:
                    continue
            # location: same building OR same district (both known)
            loc_match = False
            if building and obuilding and building == obuilding:
                loc_match = True
            elif district and odistrict and district == odistrict:
                loc_match = True
            if not loc_match:
                continue
            # Owner popup 06/11 (real channel run: 4 of 5 field matches were
            # other homes): both name a street and the streets differ ->
            # not the same home. Same photos / same text still match elsewhere.
            same_building = bool(building and obuilding and building == obuilding)
            if not same_building and _streets_differ(
                    parsed.get("street"),
                    _old_parsed({"parsed": op, "raw_text": r["raw_text"]}).get("street")):
                continue
            # need at least bedrooms or price to agree to avoid over-matching
            if br is None and not price:
                continue

            d = _listing_dict(r)
            d["parsed"] = op
            out.append(d)
        out.sort(key=lambda x: x["created_at"], reverse=True)
        return out


def find_exact_duplicate_by_hash(broker_id, content_hash, exclude_id=None,
                                 days=30, path=None):
    """Find a listing with the exact same content hash (same broker, recent).

    Used to suggest (never auto-merge) when a broker forwards the same
    listing twice. Returns the newest matching listing dict, or None.
    """
    if not content_hash:
        return None
    cutoff = _now() - days * 86400
    with closing(connect(path)) as conn:
        rows = conn.execute(
            "SELECT * FROM tg_listings WHERE broker_id = ?"
            " AND content_hash = ?"
            " AND created_at >= ?"
            " AND status != 'deleted'"
            " ORDER BY created_at DESC LIMIT 2",
            (broker_id, content_hash, cutoff),
        ).fetchall()
        conn.close()
        for r in rows:
            if exclude_id and r["id"] == exclude_id:
                continue
            d = _listing_dict(r)
            return d
        return None


_DRAFT_STATUSES = ("draft", "pending_info")   # same as intake/review_queue.DRAFT_STATUSES
SAME_HOME_PRICE_GAP = 0.05   # Khanh 30/11 (popup): 10% chained 10/11/12/13tr into one home; 5% chosen


def _same_home_prices_differ(pa, pb):
    """SMALLFIX2 same-home: True when both prices are known and the gap is > 5% of the lower price.
    A missing or unreadable price on either side says nothing (False)."""
    try:
        x, y = float(pa.get("price_vnd") or 0), float(pb.get("price_vnd") or 0)
    except (TypeError, ValueError):
        return False
    if x <= 0 or y <= 0:
        return False
    return abs(x - y) > SAME_HOME_PRICE_GAP * min(x, y) + 1e-6


class _DupContext:
    """DUPFIX2: everything one incoming listing needs to be judged against old
    homes of the same broker (photo groups, the common-photo test, candidates).
    ``judge_pair`` is the ONE per-pair rule; ``find_duplicate_listing`` and the
    re-check of open questions both call it."""

    def __init__(self, broker_id, *, photo_hashes=(), exclude_id=None, path=None,
                 skip_statuses=()):
        self.exclude_id = exclude_id
        self.scope = same_home.SAME_BROKER
        self.fusion_score = None      # late-fusion hook (DUPUPDATE2), unused in L1

        def incoming_hashes(value):
            if isinstance(value, dict):
                value = value.values()
            out = []
            for item in value or ():
                if isinstance(item, dict):
                    out.extend(v for v in (item.get("dhash"), item.get("phash")) if v)
                elif isinstance(item, (tuple, list)):
                    out.extend(v for v in item if isinstance(v, str) and v)
                elif item:
                    out.append(item)
            return out

        # PERF5 13/12: one read of the broker's homes (it was two full SELECT * of the same table) and each row
        # decoded once. The candidates are the same dicts as the photo-code table; the rules only read them, and
        # the one write (``match_by`` on the result) comes after every judgement.
        with closing(connect(path)) as conn:
            all_rows = conn.execute(
                "SELECT * FROM tg_listings WHERE broker_id = ? AND status != 'deleted'"
                " ORDER BY created_at DESC", (broker_id,)).fetchall()
        all_dicts = {r["id"]: _listing_dict(r) for r in all_rows}
        self.candidates = []
        for row in all_rows:
            if row["duplicate_of"]:
                continue
            if exclude_id and row["id"] == exclude_id:
                continue
            if skip_statuses and row["status"] in skip_statuses:
                continue
            self.candidates.append(all_dicts[row["id"]])

        # One group of hashes per incoming photo, so we count photos, not hashes.
        if isinstance(photo_hashes, dict):
            groups = [incoming_hashes([v]) for v in photo_hashes.values()]
        else:
            groups = [incoming_hashes([v]) for v in (photo_hashes or ())]
        self.photo_groups = [g for g in groups if g]

        # DUPFIX L1/L3: the stored hashes of the new listing count as "has photo
        # codes" too, and a photo shared by >= 3 other homes is not evidence.
        stored_by_owner = {oid: self.stored_codes(d) for oid, d in all_dicts.items()}
        self.new_has_codes = bool(
            self.photo_groups or (exclude_id and stored_by_owner.get(exclude_id)))
        # SMALLFIX2: the "common photo" count is over DISTINCT real homes: drafts and rows already marked as
        # duplicates of another listing are not counted, and rows of one home count once (is_common below).
        self._rows_by_id = all_dicts
        self._same_row_cache = {}
        self._flat_codes = [(oid, int(c, 16)) for oid, codes in stored_by_owner.items()
                            if all_dicts[oid].get("status") not in _DRAFT_STATUSES
                            and not (all_dicts[oid].get("duplicate_of") or "")
                            for c in codes if same_home.is_hex(c)]
        self._common_cache = {}
        self.usable_groups = []
        for group in self.photo_groups:
            kept = tuple(c for c in group if not self.is_common(c, exclude_id))
            if kept:
                self.usable_groups.append(kept)

    @staticmethod
    def stored_codes(d):
        return [v for v in list((d.get("photo_hashes") or {}).values())
                + list((d.get("photo_phashes") or {}).values()) if v]

    def is_common(self, code, owner_id):
        key = (code, owner_id)
        if key in self._common_cache:
            return self._common_cache[key]
        result = same_home.is_common_same_broker(code, owner_id, self._flat_codes,
                                                 same_home=self.same_row_home)
        self._common_cache[key] = result
        return result

    def same_row_home(self, id_a, id_b):
        """SMALLFIX2: two stored rows are one real home (a repost): equal normalized text, or no clash of rooms /
        building / place / unit codes AND positive agreement (same known bedrooms, building or street)."""
        key = (id_a, id_b) if str(id_a) <= str(id_b) else (id_b, id_a)
        if key in self._same_row_cache:
            return self._same_row_cache[key]
        a, b = self._rows_by_id.get(id_a), self._rows_by_id.get(id_b)
        result = False
        if a is not None and b is not None:
            from .paste_drafts import _normal_intake_text
            ta, tb = _normal_intake_text(a.get("raw_text")), _normal_intake_text(b.get("raw_text"))
            if _refs_conflict(a.get("raw_text"), b.get("raw_text")):
                result = False
            elif _same_home_prices_differ(_old_parsed(a), _old_parsed(b)):
                result = False      # Khanh 30/11 (popup): price gap > 5% = another home
            elif ta and ta == tb:
                result = True
            else:
                pa, pb = _old_parsed(a), _old_parsed(b)
                if not (_bedrooms_differ(pa, pb) or _buildings_differ(pa.get("building_name"), pb.get("building_name"))
                        or _fields_contradict(pa, pb)):
                    wa, wb = _building_words(pa.get("building_name")), _building_words(pb.get("building_name"))
                    ba, bb = pa.get("bedrooms"), pb.get("bedrooms")
                    result = bool((ba is not None and bb is not None)
                                  or (wa and wa == wb)
                                  or (_street_key(pa.get("street")) and _street_key(pa.get("street")) == _street_key(pb.get("street"))))
        self._same_row_cache[key] = result
        return result

    def photo_score(self, parsed, old):
        """Photos of the new home that match a photo of ``old`` (rule: db.same_home.photo_score)."""
        return same_home.photo_score(self, parsed, old)

    def judge_pair(self, parsed, raw_text, old):
        """The one per-pair rule (photo, then text, then strict fields), judged by
        ``same_home.judge_same_home``. Returns "photo", "text", "fields" or None."""
        verdict = same_home.judge_same_home({"parsed": parsed, "raw_text": raw_text}, old, ctx=self)
        return verdict.match_by if verdict.label != same_home.DIFFERENT else None


_LEADING_REF_RE = re.compile(r"^\s*(\d{2,6})\s+(?:cho thue|can ho|nha|villa)\b")
_UNIT_REF_RE = re.compile(r"\b(?:ma can|can so|unit|apartment)\s*[:#-]?\s*([a-z]?\d{2,6}[a-z]?)\b")
_FLOOR_REF_RE = re.compile(r"\b(?:tang|floor)\s*(?:thu\s*)?([a-z]?\d{1,2})\b")


def _raw_refs(text):
    """UNITREF: explicit leading code, unit code and floor written in a raw text."""
    from .post_lang import fold_place_name
    folded = fold_place_name(text or "").lower()
    return {"leading": set(_LEADING_REF_RE.findall(folded)),
            "unit": set(_UNIT_REF_RE.findall(folded)),
            "floor": set(_FLOOR_REF_RE.findall(folded))}


def _refs_conflict(left_text, right_text):
    """True when both texts state a code of the same kind and the sets are disjoint."""
    a, b = _raw_refs(left_text), _raw_refs(right_text)
    return any(a[k] and b[k] and a[k].isdisjoint(b[k]) for k in a)


def _bedrooms_differ(a, b):
    x, y = a.get("bedrooms"), b.get("bedrooms")
    if x is None or y is None:
        return False
    try:
        return float(x) != float(y)
    except (TypeError, ValueError):
        return False


def find_duplicate_listing(broker_id, *, parsed, raw_text="", photo_hashes=(),
                           exclude_id=None, path=None, skip_statuses=()):
    """Find an old home by photo, normalized text, then listing fields.

    DUPFIX (12/11/2026): the ONE rule behind every duplicate question (Cần xem,
    web 409, bot, drafts, pasted posts). Photos that are all different mean
    "not a duplicate"; the fields rule needs bedrooms, price and building or
    street on both sides and only runs when a side has no photo codes; photos
    on >= 3 other homes or one-colour photos are not evidence.  DUPFIX2 L5:
    shared photos with different known bedroom counts = same building, not a
    duplicate.  The per-pair judgement is ``_DupContext.judge_pair``.

    Photo/text matches select one home.  A fields-only result carries up to
    three candidates so the Telegram layer can let the broker choose.
    ``skip_statuses`` only narrows the candidate set (CXDRAFT: published homes
    first); the matching rules are the same.
    """
    from .paste_drafts import _normal_intake_text

    ctx = _DupContext(broker_id, photo_hashes=photo_hashes, exclude_id=exclude_id,
                      path=path, skip_statuses=skip_statuses)
    candidates = ctx.candidates

    if ctx.usable_groups:
        best, best_count = None, 0
        for old in candidates:
            count = same_home.judge_same_home(     # UNITREF is inside the verdict
                {"parsed": parsed, "raw_text": raw_text}, old, ctx=ctx, tiers=("photo",)).score
            if count > best_count:
                best, best_count = old, count
        if best is not None:
            best["match_by"] = "photo"
            return best

    wanted_text = _normal_intake_text(raw_text)
    if wanted_text:
        for old in candidates:
            if (_normal_intake_text(old.get("raw_text")) == wanted_text
                    and not _refs_conflict(raw_text, old.get("raw_text"))):
                old["match_by"] = "text"
                return old

    matches = []
    for old in candidates:  # newest first
        if ctx.judge_pair(parsed, "", old) == "fields":
            matches.append(old)
        if len(matches) >= 3:
            break
    if not matches:
        return None
    for old in matches:
        old["match_by"] = "fields"
    result = dict(matches[0])
    result["match_by"] = "fields"
    result["candidates"] = matches
    return result


def _same_post_unit(parsed, raw_text):
    """Canonical (unit, floor) identity used only by ``find_same_post``."""
    parsed = parsed or {}

    def unit_value(value):
        value = re.sub(r"\s+", "", str(value or "")).upper()
        return value or None

    def floor_value(value):
        if value in (None, ""):
            return None
        try:
            number = float(value)
            return str(int(number)) if number.is_integer() else str(number)
        except (TypeError, ValueError):
            return unit_value(value)

    refs = _raw_refs(raw_text)
    raw_units = sorted(refs["unit"] | refs["leading"])
    raw_floors = sorted(refs["floor"])
    return (
        unit_value(parsed.get("unit_number")) or unit_value(raw_units[0] if raw_units else None),
        floor_value(parsed.get("floor_number")) or floor_value(raw_floors[0] if raw_floors else None),
    )


def _same_post_photo_subset(photo_hashes, old):
    """Every coded incoming photo already occurs on ``old`` (an empty set is a subset)."""
    groups = []
    values = photo_hashes.values() if isinstance(photo_hashes, dict) else (photo_hashes or ())
    for value in values:
        if isinstance(value, dict):
            group = [v for v in (value.get("dhash"), value.get("phash")) if v]
        elif isinstance(value, (tuple, list)):
            group = [v for v in value if isinstance(v, str) and v]
        else:
            group = [value] if isinstance(value, str) and value else []
        if group:
            groups.append(group)
    stored = _DupContext.stored_codes(old)
    return all(any(same_home.hamming_hex(new, previous) <= same_home.HAMMING_MAX
                   for new in group for previous in stored)
               for group in groups)


def find_same_post(broker_id, *, raw_text, photo_hashes=(), exclude_id=None,
                   unit=None, path=None):
    """Newest own listing made from the same non-empty post, or ``None``.

    This is deliberately stricter than ``find_duplicate_listing``: normalized
    source text must be identical, every incoming photo must already be on the
    old listing, and both the unit and floor identities must be equal (including
    both being absent).
    """
    from .paste_drafts import _normal_intake_text

    wanted = _normal_intake_text(raw_text)
    if not wanted:
        return None
    if unit is None:
        excluded = get_listing(exclude_id, path=path) if exclude_id else None
        incoming_unit = _same_post_unit(
            (excluded or {}).get("parsed") or {}, raw_text)
    elif isinstance(unit, dict):
        incoming_unit = _same_post_unit(unit, raw_text)
    else:
        values = list(unit) if isinstance(unit, (tuple, list)) else [unit, None]
        incoming_unit = _same_post_unit(
            {"unit_number": values[0] if values else None,
             "floor_number": values[1] if len(values) > 1 else None}, raw_text)
    with closing(connect(path)) as conn:
        rows = conn.execute(
            "SELECT * FROM tg_listings WHERE broker_id=? AND status!='deleted' "
            "ORDER BY created_at DESC, id DESC", (broker_id,)).fetchall()
    for row in rows:
        if exclude_id and row["id"] == exclude_id:
            continue
        old = _listing_dict(row)
        if _normal_intake_text(old.get("raw_text")) != wanted:
            continue
        if _same_post_unit(old.get("parsed") or {}, old.get("raw_text") or "") != incoming_unit:
            continue
        if not _same_post_photo_subset(photo_hashes, old):
            continue
        old["match_by"] = "same_post"
        return old
    return None


def recheck_open_duplicate_holds(listing_id, path=None):
    """DUPFIX2: a listing changed (price, bedrooms, place or photo codes), so every
    OPEN listing duplicate question that involves it is judged again, pair by pair,
    with the same rule as ``find_duplicate_listing``.  Old homes that no longer match
    leave ``old_ids``; with none left the question closes as ``stale`` (closed by the
    machine, not answered by the broker).  Writes no listing."""
    if not listing_id:
        return
    try:
        with closing(connect(path)) as conn:
            holds = conn.execute(
                "SELECT token, broker_id, draft_id, old_ids FROM listing_duplicate_holds"
                " WHERE status = 'open' AND held_kind = 'listing'"
                " AND (draft_id = ? OR old_ids LIKE ?)",
                (listing_id, f'%"{listing_id}"%')).fetchall()
    except Exception:       # table not created yet in this database
        return
    for hold in holds:
        try:
            old_ids = json.loads(hold["old_ids"] or "[]")
        except (TypeError, ValueError):
            continue
        if hold["draft_id"] != listing_id and listing_id not in old_ids:
            continue
        new = get_listing(hold["draft_id"], path=path)
        if not new or new.get("status") == "deleted":
            continue
        ctx = _DupContext(hold["broker_id"], photo_hashes=listing_hash_groups(new),
                          exclude_id=new["id"], path=path)
        parsed = new.get("parsed") or {}
        kept = []
        for oid in old_ids:
            old = get_listing(oid, path=path)
            if not old or old.get("status") == "deleted":
                kept.append(oid)       # not this rule's business
            elif ctx.judge_pair(parsed, new.get("raw_text") or "", old):
                kept.append(oid)
        if kept == old_ids:
            continue
        with closing(connect(path)) as conn:
            if kept:
                conn.execute(
                    "UPDATE listing_duplicate_holds SET old_ids = ?, updated_at = ?"
                    " WHERE token = ? AND status = 'open'",
                    (json.dumps(kept, ensure_ascii=False), _now(), hold["token"]))
            else:
                conn.execute(
                    "UPDATE listing_duplicate_holds SET status = 'stale', updated_at = ?"
                    " WHERE token = ? AND status = 'open'", (_now(), hold["token"]))
            conn.commit()


def listing_hash_groups(listing):
    """One (dHash, pHash) tuple per stored photo of a listing, the shape
    ``find_duplicate_listing`` counts photos in (DUPFIX: every caller uses it)."""
    dhashes = dict(listing.get("photo_hashes") or {})
    phashes = dict(listing.get("photo_phashes") or {})
    groups = []
    for key in dict.fromkeys(list(dhashes) + list(phashes)):
        group = tuple(v for v in (dhashes.get(key), phashes.get(key)) if v)
        if group:
            groups.append(group)
    return groups


def _strict_fields_match(parsed, old):
    """DUPFIX L2: bedrooms, price and (building or street) known on BOTH sides."""
    op = _old_parsed(old)
    br, obr = parsed.get("bedrooms"), op.get("bedrooms")
    if br is None or obr is None:
        return False
    try:
        if float(br) != float(obr):
            return False
        price, oprice = parsed.get("price_vnd"), op.get("price_vnd")
        if not price or not oprice:
            return False
        if abs(float(price) - float(oprice)) / float(oprice) > 0.10:
            return False
    except (TypeError, ValueError):
        return False
    b = (parsed.get("building_name") or "").strip().lower()
    ob = (op.get("building_name") or "").strip().lower()
    if b and ob and b == ob:
        return True
    return bool(_street_key(parsed.get("street")) and _street_key(op.get("street"))
                and not _streets_differ(parsed.get("street"), op.get("street")))


def detect_amenity_gaming(broker_id, path=None):
    """Detect brokers who tick all amenities/highlights to game the score.

    Flags when a broker's listings suspiciously share identical amenity lists
    (copy-paste gaming) or claim an implausible number of amenities.

    Returns list of warning strings for admin review. Never auto-penalizes.
    """
    from .core import connect
    import json
    with closing(connect(path)) as conn:
        rows = conn.execute(
            "SELECT id, parsed FROM tg_listings WHERE broker_id = ?"
            " AND status != 'deleted' ORDER BY created_at DESC LIMIT 50",
            (broker_id,),
        ).fetchall()
        conn.close()

        warnings = []
        if len(rows) < 3:
            return warnings

        amenity_sets = []
        for r in rows:
            try:
                p = json.loads(r["parsed"] or "{}")
            except (ValueError, TypeError):
                continue
            amenities = p.get("amenities") or []
            highlights = p.get("highlights") or []
            # Implausible: 12+ amenities on every listing
            if len(amenities) >= 12:
                warnings.append(
                    f"listing {r['id']}: {len(amenities)} amenities claimed "
                    f"(implausibly many)"
                )
            amenity_sets.append(frozenset(str(a).strip().lower() for a in amenities))

        # Copy-paste: 3+ listings with IDENTICAL amenity sets
        from collections import Counter
        counts = Counter(amenity_sets)
        for amen_set, n in counts.most_common(1):
            if n >= 3 and len(amen_set) >= 5:
                warnings.append(
                    f"suspicious: {n} listings share identical {len(amen_set)} "
                    f"amenities (likely copy-paste gaming)"
                )
        return warnings
