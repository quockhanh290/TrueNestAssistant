"""Shared storage and signed-proxy rules for Telegram listing photos."""
import asyncio
import base64
import hashlib
import hmac
import json
import logging
import os
import time

import db
from media import listing_photos
from media import photos


log = logging.getLogger("linh")

BROKER_PHOTO_TTL = 3600
HELD_KINDS = ("hold", "photohold", "stray", "dup")
STORE_PARALLEL = 4
_attempts = {}
_inflight = {}
_scheduled = set()
_DEFAULT_BATCH_UPLOAD = photos.upload_listing_photos


def _entry_key(listing_id, entry_id):
    return (os.environ.get("BOT_DB_PATH", ""), listing_id, entry_id)


def _entry(listing_id, entry_id):
    listing = db.get_listing(listing_id)
    if not listing:
        return None
    return next((item for item in listing_photos.list_entries(listing)
                 if item["id"] == entry_id), None)


async def _upload_entry(listing_id, entry_id, file_id, bot_token):
    """Upload and persist one canonical entry without replacing its file id.

    PHOTOFIX2: a photo that could not be fetched, or that only reached the local disk while R2 is on,
    leaves a durable row in db.photo_retry so retry_pending() finishes it later.
    """
    try:
        url, dhash, phash = await photos.upload_photo(file_id, bot_token)
    except Exception:
        url = dhash = phash = None
    if not photos.is_public_photo_url(url):
        record_retry(listing_id, entry_id, "fetch")
        return False
    if photos.R2_ENABLED and url.startswith("/media/"):
        record_retry(listing_id, entry_id, "r2")
    listing = db.get_listing(listing_id)
    if not listing:
        return False
    entries = listing_photos.list_entries(listing)
    current = next((item for item in entries if item["id"] == entry_id), None)
    if not current or current.get("telegram_file_id") != file_id:
        return False
    if not current.get("web_url"):
        entries = listing_photos.set_web_url(entries, entry_id, url)
        db.update_listing(listing_id, photos=entries)
    else:
        url = current["web_url"]
    db.add_photo_hash(listing_id, url, dhash, phash)
    return True


def record_retry(listing_id, entry_id, reason):
    """Remember a photo that needs a later try. Never lets the bookkeeping break photo storage."""
    try:
        from db import photo_retry
        photo_retry.record(listing_id, entry_id, reason)
    except Exception:
        log.warning("could not record photo retry %s/%s", listing_id, entry_id, exc_info=True)


def move_entry_url(listing, entry_id, old_url, new_url):
    """Point one entry at ``new_url`` and re-key its hashes from ``old_url`` (R15: one rule shared by
    the retry job and scripts/push_photos_r2.py). Returns (entries, photo_hashes, photo_phashes)."""
    entries = listing_photos.set_web_url(listing_photos.list_entries(listing), entry_id, new_url)
    dhashes = dict(listing.get("photo_hashes") or {})
    phashes = dict(listing.get("photo_phashes") or {})
    for hashes in (dhashes, phashes):
        if old_url in hashes:
            hashes[new_url] = hashes.pop(old_url)
    return entries, dhashes, phashes


async def _store_entry(listing_id, entry_id, file_id, bot_token, retry_failed):
    key = _entry_key(listing_id, entry_id)
    attempts_at_start = _attempts.get(key, 0)
    limit = 2 if retry_failed and attempts_at_start else 1
    while True:
        current = _entry(listing_id, entry_id)
        if not current or current.get("web_url"):
            return bool(current and current.get("web_url"))
        task = _inflight.get(key)
        if task is None:
            if _attempts.get(key, 0) >= limit:
                return False
            _attempts[key] = _attempts.get(key, 0) + 1
            task = asyncio.create_task(
                _upload_entry(listing_id, entry_id, file_id, bot_token))
            _inflight[key] = task
        try:
            await task
        finally:
            if _inflight.get(key) is task and task.done():
                _inflight.pop(key, None)


async def store_new_photos(listing_id, bot_token, *, entry_ids=None,
                           retry_failed=False):
    """Store selected Telegram-only entries, coalescing concurrent callers.

    CXDRAFT: when the hashes have landed, the shared duplicate check runs once for the
    listing (event, no timer); a new question goes to the notifier the bot registered.
    """
    result = await _store_new_photos(listing_id, bot_token, entry_ids=entry_ids,
                                     retry_failed=retry_failed)
    await _notice_duplicate_after_hashes(listing_id)
    return result


# DUPWAIT 16/12: the duplicate question waits until EVERY photo of the record is settled (hashed,
# or failed and parked in photo_retry), so an album does not ask on 2 of 3 hashes ("+1 ảnh mới"
# for three copies). Ceiling: a record older than this many seconds asks anyway.
DUP_HASH_WAIT_SECONDS = 120


def photos_unsettled(listing, now=None):
    """Entry ids that still wait for their hash: Telegram file, no stored hash, no failure row.
    A listing older than DUP_HASH_WAIT_SECONDS counts as settled (the ceiling)."""
    try:
        age = (time.time() if now is None else now) - float(listing.get("created_at") or 0)
    except (TypeError, ValueError):
        age = 0
    if age > DUP_HASH_WAIT_SECONDS:
        return []
    hashed = set(listing.get("photo_hashes") or {}) | set(listing.get("photo_phashes") or {})
    failed = None
    waiting = []
    for entry in listing_photos.list_entries(listing):
        if not entry.get("telegram_file_id") or entry.get("web_url") in hashed:
            continue
        if failed is None:
            from db import photo_retry
            failed = {r["entry_id"] for r in photo_retry.list_retries(listing["id"])}
        if entry["id"] not in failed:
            waiting.append(entry["id"])
    return waiting


async def _notice_duplicate_after_hashes(listing_id):
    try:
        from intake import review_queue
        listing = db.get_listing(listing_id)
        if listing and not photos_unsettled(listing):
            await review_queue.notice_and_notify(listing["broker_id"], listing_id)
    except Exception:
        log.warning("duplicate notice after hashes failed for %s", listing_id, exc_info=True)


async def _store_new_photos(listing_id, bot_token, *, entry_ids=None,
                            retry_failed=False):
    listing = db.get_listing(listing_id)
    if not listing or not bot_token:
        return []
    wanted = set(entry_ids) if entry_ids is not None else None
    selected = [entry for entry in listing_photos.list_entries(listing)
                if entry.get("telegram_file_id")
                and (wanted is None or entry["id"] in wanted)]
    # Keep the established dependency-injection seam used by bot tests and
    # local simulators. Production retains the per-entry coordinator below.
    if photos.upload_listing_photos is not _DEFAULT_BATCH_UPLOAD:
        missing = [entry for entry in selected if not entry.get("web_url")]
        if not missing:
            return [True for _entry_item in selected]
        callback_index = 0

        def store(_listing_id, url, dhash, phash):
            nonlocal callback_index
            entry = missing[callback_index]
            callback_index += 1
            if not photos.is_public_photo_url(url):
                return
            fresh = db.get_listing(listing_id)
            entries = listing_photos.set_web_url(
                listing_photos.list_entries(fresh), entry["id"], url)
            db.update_listing(listing_id, photos=entries)
            db.add_photo_hash(listing_id, url, dhash, phash)

        for entry in missing:
            _attempts[_entry_key(listing_id, entry["id"])] = 1
        await photos.upload_listing_photos(
            listing_id, [entry["telegram_file_id"] for entry in missing],
            bot_token, store)
        fresh = db.get_listing(listing_id)
        saved = {entry["id"]: bool(entry.get("web_url"))
                 for entry in listing_photos.list_entries(fresh)}
        return [saved.get(entry["id"], False) for entry in selected]
    # Up to STORE_PARALLEL photos of one listing at a time (one by one took
    # ~6 s per photo measured 07/11, so a 10-photo album needed a minute).
    gate = asyncio.Semaphore(STORE_PARALLEL)

    async def one(entry):
        async with gate:
            return await _store_entry(
                listing_id, entry["id"], entry["telegram_file_id"],
                bot_token, retry_failed)

    return list(await asyncio.gather(*(one(entry) for entry in selected)))


def schedule_new_photos(listing_id, bot_token, *, entry_ids=None):
    """Mark receipt work before yielding, then create its background task."""
    listing = db.get_listing(listing_id)
    wanted = set(entry_ids) if entry_ids is not None else None
    if listing:
        for entry in listing_photos.list_entries(listing):
            if (entry.get("telegram_file_id")
                    and (wanted is None or entry["id"] in wanted)):
                _scheduled.add(_entry_key(listing_id, entry["id"]))
    return asyncio.create_task(store_new_photos(
        listing_id, bot_token, entry_ids=entry_ids))


def has_receipt_attempt(listing_id, entry_ids):
    """Whether receipt-time work was scheduled or started for any entry."""
    return any(_entry_key(listing_id, entry_id) in _scheduled
               or _entry_key(listing_id, entry_id) in _attempts
               or _entry_key(listing_id, entry_id) in _inflight
               for entry_id in entry_ids)


def save_upload_count(listing_id, entry_ids=None):
    """Count entries for which a save call would start a download itself."""
    listing = db.get_listing(listing_id)
    if not listing:
        return 0
    wanted = set(entry_ids) if entry_ids is not None else None
    count = 0
    for entry in listing_photos.list_entries(listing):
        if (not entry.get("telegram_file_id") or entry.get("web_url")
                or (wanted is not None and entry["id"] not in wanted)):
            continue
        key = _entry_key(listing_id, entry["id"])
        if key not in _inflight and _attempts.get(key, 0) < 2:
            count += 1
    return count


def _signing_key(bot_token):
    return hmac.new(b"TrueNest broker photo", bot_token.encode(),
                    hashlib.sha256).digest()


def broker_photo_url(listing_id, entry_id, broker_id, bot_token, now=None):
    """Return a one-hour signed URL for an authenticated listing owner."""
    if not bot_token:
        return None
    payload = {"l": listing_id, "e": entry_id, "u": int(broker_id),
               "x": int(time.time() if now is None else now) + BROKER_PHOTO_TTL}
    raw = json.dumps(payload, separators=(",", ":"), sort_keys=True).encode()
    body = base64.urlsafe_b64encode(raw).decode().rstrip("=")
    signature = hmac.new(_signing_key(bot_token), body.encode(),
                         hashlib.sha256).hexdigest()
    return "/api/tgphoto/" + body + "." + signature


def held_photo_url(kind, raw_id, index, broker_id, bot_token, now=None):
    """One-hour signed URL for photo ``index`` of a held item (CXTHUMB).

    The payload carries the held record id and the position, never the Telegram file id.
    """
    if not bot_token or kind not in HELD_KINDS:
        return None
    payload = {"k": kind, "i": str(raw_id), "n": int(index), "u": int(broker_id),
               "x": int(time.time() if now is None else now) + BROKER_PHOTO_TTL}
    raw = json.dumps(payload, separators=(",", ":"), sort_keys=True).encode()
    body = base64.urlsafe_b64encode(raw).decode().rstrip("=")
    signature = hmac.new(_signing_key(bot_token), body.encode(),
                         hashlib.sha256).hexdigest()
    return "/api/tgphoto/" + body + "." + signature


def verify_broker_photo_token(value, bot_token, now=None):
    """Verify signature and expiry before any database or Telegram access."""
    if not bot_token or not isinstance(value, str):
        return None, "invalid"
    try:
        body, signature = value.rsplit(".", 1)
        expected = hmac.new(_signing_key(bot_token), body.encode(),
                            hashlib.sha256).hexdigest()
        if not hmac.compare_digest(signature, expected):
            return None, "invalid"
        raw = base64.urlsafe_b64decode(body + "=" * (-len(body) % 4))
        payload = json.loads(raw.decode())
        if "k" in payload:  # held photo (CXTHUMB): kind, record id, index, owner, expiry
            index = payload.get("n")
            if (payload["k"] not in HELD_KINDS or not payload.get("i")
                    or not payload.get("u") or not payload.get("x")
                    or isinstance(index, bool) or not isinstance(index, int)
                    or index < 0):
                return None, "invalid"
        elif not all(payload.get(key) for key in ("l", "e", "u", "x")):
            return None, "invalid"
        payload["u"] = int(payload["u"])
        payload["x"] = int(payload["x"])
        if payload["x"] < int(time.time() if now is None else now):
            return None, "expired"
        return payload, None
    except (TypeError, ValueError, KeyError, UnicodeDecodeError,
            json.JSONDecodeError):
        return None, "invalid"


def broker_photo_file(payload):
    """Re-check owner, listing and entry, then return its Telegram file id."""
    listing = db.get_listing(payload.get("l"))
    if not listing or listing.get("broker_id") != payload.get("u"):
        return None
    entry = next((item for item in listing_photos.list_entries(listing)
                  if item["id"] == payload.get("e")), None)
    return entry.get("telegram_file_id") if entry else None


def held_photo_file(payload, now=None):
    """Re-read the held record NOW (owner, unexpired, index still there); return the file id."""
    import db.listing_dupupdate as dupupdate
    import db.paste_drafts as paste_drafts
    now = time.time() if now is None else now
    kind, raw_id, broker = payload.get("k"), payload.get("i"), payload.get("u")
    index = payload.get("n")
    if kind in ("hold", "photohold"):
        row = paste_drafts.get_paste_draft(raw_id, broker_id=broker, now=now)
        ids = (row or {}).get("photo_file_ids") or []
    elif kind == "stray":
        row = paste_drafts.get_photo_hold(broker, raw_id, now=now)
        ids = (row or {}).get("photo_file_ids") or []
    elif kind == "dup":
        hold = dupupdate.get_duplicate_hold(broker, raw_id)
        if (not hold or hold.get("broker_id") != broker or hold.get("status") != "open"
                or hold.get("held_kind") != "paste_draft"
                or hold["created_at"] + dupupdate.DUPLICATE_HOLD_TTL <= now):
            return None
        row = paste_drafts.get_paste_draft(hold["draft_id"], broker_id=broker, now=now)
        ids = (row or {}).get("photo_file_ids") or []
    else:
        return None
    if not isinstance(index, int) or not 0 <= index < len(ids):
        return None
    return ids[index] or None


def _retry_r2(row):
    """Push one local /media/ photo to R2 and re-key its hashes. Returns "ok", "gone" or "fail"."""
    listing = db.get_listing(row["listing_id"])
    current = _entry(row["listing_id"], row["entry_id"]) if listing and listing.get("status") != "deleted" else None
    old = (current or {}).get("web_url") or ""
    if not old:
        return "gone"
    if not old.startswith("/media/"):
        return "ok"
    new = photos._r2_url_for_local(old)
    if not new:
        return "fail"
    entries, dhashes, phashes = move_entry_url(listing, row["entry_id"], old, new)
    db.update_listing(row["listing_id"], photos=entries, photo_hashes=dhashes, photo_phashes=phashes)
    return "ok"


async def _retry_fetch(row, bot_token):
    """Download a Telegram-only photo again and store it like _upload_entry. Returns "ok", "gone" or "fail"."""
    listing = db.get_listing(row["listing_id"])
    current = _entry(row["listing_id"], row["entry_id"]) if listing and listing.get("status") != "deleted" else None
    if not current:
        return "gone"
    if current.get("web_url"):
        return "ok"
    url, dhash, phash = await photos.upload_photo(current.get("telegram_file_id"), bot_token)
    if not photos.is_public_photo_url(url):
        return "fail"
    listing = db.get_listing(row["listing_id"])
    again = next((e for e in listing_photos.list_entries(listing or {}) if e["id"] == row["entry_id"]), None)
    if not again:
        return "gone"   # removed while we downloaded: write nothing
    if not again.get("web_url"):
        db.update_listing(row["listing_id"], photos=listing_photos.set_web_url(
            listing_photos.list_entries(listing), row["entry_id"], url))
    else:
        url = again["web_url"]
    db.add_photo_hash(row["listing_id"], url, dhash, phash)
    return "ok"


async def retry_pending(bot_token, *, now=None):
    """PHOTOFIX2: finish photos that did not reach final storage (db.photo_retry rows due at ``now``).

    Each row is claimed first, so two overlapping runs never work on the same photo."""
    from db import photo_retry
    now = time.time() if now is None else now
    if photos.R2_ENABLED:
        # Photos stored from the web have no entry while they upload; their row is made here.
        for listing_id, entry_id in await asyncio.to_thread(photo_retry.local_media_entries):
            await asyncio.to_thread(photo_retry.record, listing_id, entry_id, "r2", now=now)
    for row in await asyncio.to_thread(photo_retry.claim_due, now):
        try:
            if row["reason"] == "r2":
                outcome = await asyncio.to_thread(_retry_r2, row)
            else:
                outcome = await _retry_fetch(row, bot_token)
        except Exception:
            log.warning("photo retry failed for %s/%s", row["listing_id"], row["entry_id"], exc_info=True)
            outcome = "fail"
        status = await asyncio.to_thread(photo_retry.finish, row, outcome, now)
        if status == "failed":
            log.warning("photo %s/%s (%s) used every retry; photo kept as is",
                        row["listing_id"], row["entry_id"], row["reason"])
