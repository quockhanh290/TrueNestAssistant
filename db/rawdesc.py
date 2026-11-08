"""RAWDESC: the Mô tả box written from the forwarded post (code-spec .coord/rawdesc/code-spec.md).

One shared function (``draft_from_source``) makes the text for every door: auto-fill when a listing is created,
the "Viết lại từ tin gốc" button in the bot and in the mini app, and the one-time back-fill.  After the AI a hard
rule removes any sentence that carries a contact.  Nothing here imports telegram or webapp code (R24).
"""
from __future__ import annotations

import hashlib
import json
import logging
import os
import re
import threading
import unicodedata
from contextlib import closing

from . import core
from .reply_ai_budget import _day_bounds

log = logging.getLogger(__name__)

MIN_SOURCE_LETTERS = 40
MAX_SENTENCES = 3
MAX_CHARS = 400

# ----------------------------------------------------------------------------- hard contact rule

_CONTACT = re.compile(
    r"zalo|whats\s{0,1}app|telegram|viber|wechat|kakao|\bline id|e-?mail|hotline|\bcontact|liên hệ|lien he|inbox"
    r"|\bcall\b|gọi|https?:|www\.|t\.me|\.com\b|\.vn\b|\.homes|@\w|facebook|fanpage|follow|\bdm\b|nhắn tin"
    r"|\btel\b|\bsdt\b|\bsđt\b|\bphone\b|\bmobile\b|booking|đặt phòng|hẹn xem"
    r"|(?:schedule|arrange)\s+(?:a\s+)?(?:viewing|visit)", re.I)
_INVITE = re.compile(
    r"\b(?:message|text|ping|reach out|get in touch)\b"
    r"|\b(?:arrange|book|schedule|hẹn)\b.{0,25}(?:viewing|visit|tour|lịch|xem)"
    r"|\bnhắn\b|\bib\b", re.I)
_PHONE_RUN = re.compile(r"\+?\d(?:[\s.\-()]{0,2}\d){7,}")
_TITLE_EN = re.compile(r"\b(?i:mr|mrs|ms|miss|mister|madam|sir)\b\.?\s+([^\W\d_][\w'’-]*)")
_TITLE_VI = re.compile(r"\b(?i:anh|chị|cô|chú|em)\s+([^\W\d_][\w'’-]*)")
_NAME_AFTER_VERB = re.compile(
    r"\b(?i:message|text|call|contact|liên hệ|nhắn|gọi)\s+(?:(?i:to|cho)\s+)?([^\W\d_][\w'’-]*)")
_PAREN = re.compile(r"\(([^()\n\d]{1,20})\)")
_HANDLE = re.compile(r"@(\w+)")
_CONTACT_LINE = re.compile(
    r"zalo|whats\s{0,1}app|telegram|viber|sđt|sdt|phone|\btel\b|hotline|\+?\d[\d\s.\-()]{7,}\d", re.I)
_NOT_NAMES = {"mr", "mrs", "ms", "miss", "mister", "madam", "sir", "zalo", "whatsapp", "telegram", "viber",
              "us", "me", "now", "the", "for", "to", "if", "today", "directly"}
_ABBREV = re.compile(r"\b(?:Mr|Mrs|Ms|Dr|St|Miss)\.$", re.I)
_URL = re.compile(r"(?:https?://|www\.)\S+|\bt\.me/\S+|\b[\w-]+\.(?:com|vn|homes)\b\S*", re.I)
_EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
_AT = re.compile(r"@\w+")


def _upper_first(word):
    return bool(word) and word[0].isupper()


def contact_names(raw_text):
    """Names the source itself gives for the contact person (a title name, a bracket, a handle...)."""
    text = raw_text or ""
    names = set()
    for rx in (_TITLE_EN, _TITLE_VI):
        for match in rx.finditer(text):
            if _upper_first(match.group(1)):
                names.add(match.group(1))
    for line in text.splitlines():
        if _CONTACT_LINE.search(line):
            for match in _PAREN.finditer(line):
                for word in re.findall(r"[^\W\d_][\w'’-]*", match.group(1)):
                    names.add(word)
    for match in _NAME_AFTER_VERB.finditer(text):
        word = match.group(1)
        if _upper_first(word):
            names.add(word)
    for match in _HANDLE.finditer(text):
        names.add(match.group(1))
    # A title word itself (Mr, a Vietnamese address word...) is not a name; the title regexes decide which.
    return {n for n in names if n.lower() not in _NOT_NAMES and not _TITLE_VI.fullmatch(n + " x")}


def _split_sentences(text):
    pieces = []
    for part in re.split(r"(?<=[.!?…])\s+|\n+", text or ""):
        part = part.strip()
        if not part:
            continue
        if pieces and _ABBREV.search(pieces[-1]):
            pieces[-1] = pieces[-1] + " " + part
        else:
            pieces.append(part)
    return pieces


def _names_hit(sentence, names):
    for name in names:
        flags = 0 if len(name) <= 3 else re.I
        if re.search(r"(?<!\w)" + re.escape(name) + r"(?!\w)", sentence, flags):
            return True
    return False


def _leaks(sentence, names):
    if _CONTACT.search(sentence) or _INVITE.search(sentence):
        return True
    if _PHONE_RUN.search(sentence):
        return True
    for rx in (_TITLE_EN, _TITLE_VI):
        if any(_upper_first(m.group(1)) for m in rx.finditer(sentence)):
            return True
    return bool(names) and _names_hit(sentence, names)


def scrub_contacts(text, raw_text=""):
    """Drop every sentence that carries a contact; keep the others in order."""
    names = contact_names(raw_text)
    kept = [s for s in _split_sentences(text) if not _leaks(s, names)]
    return " ".join(kept)


def _has_vi_marks(sentence):
    for ch in unicodedata.normalize("NFD", sentence):
        if ch in "đĐ" or unicodedata.category(ch) == "Mn":
            return True
    return False


def clean_ai_sentences(sentences, raw_text):
    """AI answer -> the text to store: first 3 Vietnamese sentences, contacts removed, at most MAX_CHARS."""
    picked = []
    for item in list(sentences or [])[:MAX_SENTENCES]:
        if isinstance(item, str) and item.strip() and _has_vi_marks(item):
            picked.append(item.strip())
    clean = _split_sentences(scrub_contacts(" ".join(picked), raw_text))[:MAX_SENTENCES]
    out = ""
    for sentence in clean:
        candidate = (out + " " + sentence).strip()
        if len(candidate) > MAX_CHARS:
            break
        out = candidate
    return out


# ----------------------------------------------------------------------------- source text

def source_text(raw_text):
    """The only text that goes to the AI: the post without phones, handles, links and emails."""
    import translate
    text = translate.strip_phone_numbers(raw_text or "")
    text = _EMAIL.sub("", text)
    text = _URL.sub("", text)
    text = _AT.sub("", text)
    return text.strip()


def _letters(text):
    return sum(1 for ch in text if ch.isalpha())


def has_source(listing):
    """True when the post has enough words once the contact-only lines are left out."""
    text = source_text((listing or {}).get("raw_text") or "")
    lines = [ln for ln in text.splitlines() if not _CONTACT.search(ln) and not _INVITE.search(ln)]
    return _letters("\n".join(lines)) >= MIN_SOURCE_LETTERS


_KNOWN_FIELDS = (
    "price_vnd", "property_type", "bedrooms", "bathrooms", "area_m2", "street", "ward", "district",
    "building_name", "unit_number", "floor_number", "furnishing", "available_from", "deposit_months",
    "min_lease_months", "pet_policy", "foreigner_ok", "electricity_price", "water_price", "management_fee",
    "highlights", "amenities")


def _known(listing):
    parsed = (listing or {}).get("parsed") or {}
    return {k: parsed[k] for k in _KNOWN_FIELDS if parsed.get(k) not in (None, "", [], {})}


# ----------------------------------------------------------------------------- storage

def _ensure(conn):
    core._migrate_listings_description_source(conn)
    core._migrate_desc_ai_calls(conn)


def _today_calls(path=None):
    start, end = _day_bounds(None)
    with closing(core.connect(path)) as conn:
        _ensure(conn)
        row = conn.execute("SELECT COUNT(*) FROM desc_ai_calls WHERE called_at>=? AND called_at<?",
                           (start, end)).fetchone()
    return int(row[0])


def _record_call(listing_id, ok, cost, source_hash, door, path=None):
    with closing(core.connect(path)) as conn:
        _ensure(conn)
        conn.execute("INSERT INTO desc_ai_calls (listing_id, called_at, ok, cost_usd, source_hash, door) "
                     "VALUES (?, ?, ?, ?, ?, ?)",
                     (listing_id, core._now(), 1 if ok else 0, float(cost or 0.0), source_hash, door))
        conn.commit()


def _already_called(listing_id, source_hash, path=None):
    with closing(core.connect(path)) as conn:
        _ensure(conn)
        row = conn.execute("SELECT 1 FROM desc_ai_calls WHERE listing_id=? AND source_hash=? AND ok=1 LIMIT 1",
                           (listing_id, source_hash)).fetchone()
    return row is not None


def description_source(listing_id, path=None):
    with closing(core.connect(path)) as conn:
        _ensure(conn)
        row = conn.execute("SELECT description_source FROM tg_listings WHERE id=?", (listing_id,)).fetchone()
    return row[0] if row else None


def mark_broker(listing_id, path=None):
    """The broker saved a different description (even an empty one): the AI never touches it again."""
    with closing(core.connect(path)) as conn:
        _ensure(conn)
        conn.execute("UPDATE tg_listings SET description_source='broker' WHERE id=?", (listing_id,))
        conn.commit()


def _source_hash(raw_text):
    return hashlib.sha256(source_text(raw_text).encode("utf-8")).hexdigest()


# ----------------------------------------------------------------------------- the shared function

def _enabled(path=None):
    from . import settings
    return bool(settings.get("DESC_AI", path))


def _cap(path=None):
    from . import settings
    return int(settings.get("DESC_AI_DAILY_CAP", path))


def draft_from_source(listing, *, door, path=None):
    """The one function that makes description text. Never raises. kind: ok|off|no_key|no_source|cap|ai_failed|empty."""
    try:
        if not _enabled(path):
            return {"ok": False, "kind": "off", "text": ""}
        if not os.environ.get("ANTHROPIC_API_KEY", "").strip():
            return {"ok": False, "kind": "no_key", "text": ""}
        if not has_source(listing):
            return {"ok": False, "kind": "no_source", "text": ""}
        if _today_calls(path) >= _cap(path):
            return {"ok": False, "kind": "cap", "text": ""}
        import desc_ai
        raw = listing.get("raw_text") or ""
        sentences = desc_ai.call_model(source_text(raw), _known(listing))
        _record_call(listing.get("id"), sentences is not None, desc_ai.last_cost_usd(),
                     _source_hash(raw), door, path)
        if sentences is None:
            return {"ok": False, "kind": "ai_failed", "text": ""}
        text = clean_ai_sentences(sentences, raw)
        if not text:
            return {"ok": False, "kind": "empty", "text": ""}
        return {"ok": True, "kind": "ok", "text": text}
    except Exception as exc:
        log.warning("rawdesc draft failed error=%s", type(exc).__name__)
        return {"ok": False, "kind": "ai_failed", "text": ""}


def _commit(listing_id, text, previous, path=None):
    """One matched write. ``previous`` is the description we expect to replace ('' for auto-fill).
    Written only if the description is still ``previous`` and the broker has not claimed it."""
    from . import listings
    with closing(core.connect(path)) as conn:
        _ensure(conn)
        conn.execute("BEGIN IMMEDIATE")
        try:
            row = conn.execute("SELECT parsed, missing_fields, description_source FROM tg_listings WHERE id=?",
                               (listing_id,)).fetchone()
            if not row:
                conn.rollback()
                return False
            parsed = json.loads(row["parsed"] or "{}")
            current = parsed.get("description") or ""
            src = row["description_source"]
            if src == "broker" or current != previous or (previous and src != "ai"):
                conn.rollback()
                return False
            missing = json.loads(row["missing_fields"] or "[]")
            if "description" in missing:
                missing.remove("description")
            listings._log_field_edit(conn, listing_id, "description", current, text, "ai_desc", core._now())
            parsed["description"] = text
            conn.execute("UPDATE tg_listings SET parsed=?, missing_fields=?, description_source='ai' WHERE id=?",
                         (json.dumps(parsed, ensure_ascii=False), json.dumps(missing), listing_id))
            conn.commit()
            return True
        except Exception:
            conn.rollback()
            raise


def _rebuild_posts(listing):
    """Rebuild the saved posts that carry the description, unless the broker edited them by hand (Q3, 08/11)."""
    try:
        from . import listing_rules
        listing_rules.regenerate_posts(listing["broker_id"], listing["id"], confirm=False)
    except Exception as exc:
        log.warning("rawdesc post rebuild failed error=%s", type(exc).__name__)


def autofill_if_empty(listing_id, *, door="autofill", path=None, _refresh=False):
    """Write an AI description when the listing has none. ``_refresh`` (Q2) lets an 'ai' description be rewritten."""
    from . import listings
    listing = listings.get_listing(listing_id, path)
    if not listing or listing.get("status") in ("draft", "deleted"):
        return {"written": False, "kind": "skipped"}
    previous = ((listing.get("parsed") or {}).get("description") or "")
    src = listing.get("description_source")
    if src == "broker" or (previous and not (_refresh and src == "ai")):
        return {"written": False, "kind": "skipped"}
    if not _refresh and _already_called(listing_id, _source_hash(listing.get("raw_text") or ""), path):
        return {"written": False, "kind": "skipped"}
    draft = draft_from_source(listing, door=door, path=path)
    if not draft.get("ok"):
        return {"written": False, "kind": draft.get("kind", "ai_failed")}
    if not _commit(listing_id, draft["text"], previous, path):
        return {"written": False, "kind": "skipped"}
    _rebuild_posts(listing)
    return {"written": True, "kind": "ok"}


def refresh_if_ai(listing_id, *, path=None):
    """Q2 (08/11): the broker updated the listing with a new post. An 'ai' description is written again from the
    new source; a 'broker' one stays. Call after raw_text changed."""
    return autofill_if_empty(listing_id, door="autofill", path=path, _refresh=True)


def _spawn(fn, *args, **kwargs):
    """The only place that starts a thread (tests replace it to run inline)."""
    threading.Thread(target=fn, args=args, kwargs=kwargs, daemon=True).start()


def schedule_autofill(listing_id):
    try:
        if not _enabled():
            return          # switch off (the default): no thread, no database work
        _spawn(autofill_if_empty, listing_id)
    except Exception as exc:
        log.warning("rawdesc schedule failed error=%s", type(exc).__name__)


# ----------------------------------------------------------------------------- rewrite button

_ERROR_VI = {
    "not_found": "Tin này không còn nữa.",
    "off": "Tính năng AI viết mô tả đang tắt.",
    "no_key": "AI viết mô tả chưa được cấu hình.",
    "no_source": "Tin gốc quá ngắn để viết mô tả.",
    "cap": "Hôm nay đã hết lượt AI viết mô tả, mai thử lại nhé.",
    "ai_failed": "AI chưa viết được lúc này, thử lại sau nhé.",
    "empty": "Tin gốc không có thêm điểm riêng nào để viết vào mô tả.",
}


def can_rewrite(broker_id, listing_id):
    from . import gate
    listing = gate.usable_listing(broker_id, listing_id)
    return bool(listing and _enabled() and has_source(listing))


def preview_rewrite(broker_id, listing_id):
    """AI text from the source for the button; nothing is saved."""
    from . import gate
    listing = gate.usable_listing(broker_id, listing_id)
    if not listing:
        return {"ok": False, "kind": "not_found", "text": "", "error_vi": _ERROR_VI["not_found"]}
    draft = draft_from_source(listing, door="rewrite")
    if draft["ok"]:
        return {"ok": True, "kind": "ok", "text": draft["text"], "error_vi": ""}
    return {"ok": False, "kind": draft["kind"], "text": "",
            "error_vi": _ERROR_VI.get(draft["kind"], _ERROR_VI["ai_failed"])}


def rewrite_from_source(broker_id, listing_id, *, source, confirm):
    """Replace the description with a fresh AI text (the broker asked for it). Asks first when text is there."""
    from . import gate, listing_rules
    listing = gate.usable_listing(broker_id, listing_id)
    if not listing:
        return {"ok": False, "kind": "not_found", "text": "", "error_vi": _ERROR_VI["not_found"]}
    if ((listing.get("parsed") or {}).get("description") or "").strip() and not confirm:
        return {"ok": False, "kind": "needs_confirm", "text": "", "error_vi": ""}
    preview = preview_rewrite(broker_id, listing_id)
    if not preview["ok"]:
        return preview
    edited = listing_rules.edit_listing_field(broker_id, listing_id, "description", preview["text"], source=source)
    if not edited.get("ok"):
        return {"ok": False, "kind": edited.get("kind", "write_failed"), "text": "",
                "error_vi": edited.get("error_vi", "Không lưu được mô tả.")}
    return {"ok": True, "kind": "ok", "text": preview["text"], "error_vi": "",
            "post_sync": edited.get("post_sync")}


# ----------------------------------------------------------------------------- one-time back-fill

def _eligible_ids(path=None):
    from . import listings
    with closing(core.connect(path)) as conn:
        _ensure(conn)
        rows = conn.execute("SELECT id FROM tg_listings WHERE status NOT IN ('draft','deleted') ORDER BY id").fetchall()
    out = []
    for row in rows:
        listing = listings.get_listing(row[0], path)
        if not listing or listing.get("description_source") == "broker":
            continue
        if (listing.get("parsed") or {}).get("description"):
            continue
        if has_source(listing):
            out.append(row[0])
    return out


def backfill(*, path=None, dry_run=False):
    ids = _eligible_ids(path)
    result = {"eligible": len(ids), "written": 0, "failed": 0, "skipped": 0}
    if dry_run:
        return result
    for index, listing_id in enumerate(ids):
        outcome = autofill_if_empty(listing_id, door="backfill", path=path)
        if outcome["written"]:
            result["written"] += 1
        elif outcome["kind"] == "ai_failed":
            result["failed"] += 1
        elif outcome["kind"] == "cap":
            result["skipped"] += len(ids) - index
            break
        else:
            result["skipped"] += 1
    return result
