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


# ----------------------------------------------------------------------------- RAWDESC3: check and compose

MAX_FEATURES_IN = 12
MAX_FEATURES = 10
MAX_VI_CHARS = 60
MAX_VI_WORDS = 10
MIN_QUOTE_WORDS = 2
MIN_QUOTE_LETTERS = 8

# Concept table (spec 3.1): (group, vi regex, words that must be in the quote). Order = rank.
_CONCEPTS = (
    (1, r"hồ bơi|bể bơi", r"pool|hồ bơi|bể bơi"),
    (1, r"gym|phòng tập|thể hình", r"gym|fitness|phòng tập|thể hình"),
    (1, r"xông hơi|sauna", r"sauna|steam|xông hơi"),
    (1, r"jacuzzi|bồn sục", r"jacuzzi|hot tub|whirlpool|bồn sục"),
    (1, r"thang máy", r"elevator|lift|thang máy"),
    (1, r"đậu xe|đỗ xe|đậu ô tô|bãi xe|hầm xe|để xe|hầm đậu",
     r"parking|garage|car park|hầm|đậu xe|đỗ xe|đậu ô tô|bãi xe|để xe"),
    (1, r"bbq|nướng", r"bbq|barbecue|grill|nướng"),
    (1, r"sân thượng", r"rooftop|roof|sân thượng"),
    (1, r"sân vườn|vườn", r"garden|yard|vườn"),
    (1, r"bảo vệ|an ninh", r"security|guard|bảo vệ|an ninh"),
    (2, r"ban công", r"balcon|ban công"),
    (2, r"bồn tắm", r"bathtub|tub|bồn tắm"),
    (2, r"máy giặt", r"washing|washer|laundry|máy giặt"),
    (3, r"biển", r"sea(?![a-z])|seaview|seaside|seafront|beach|ocean|biển"),
    (3, r"sông", r"river|sông"),
)
_CONCEPTS = tuple((g, re.compile(v, re.I), re.compile(r"(?<!\w)(?:" + q + ")", re.I)) for g, v, q in _CONCEPTS)
_LABELS = {1: "Tiện ích", 2: "Trong căn", 3: "Ngoài ra"}
_ITEM_SPLIT = re.compile(r"[,;/|&+•·]")
_PRICE_VI = re.compile(
    r"(?<!\w)giá(?!\w)|\$\s*\d"
    r"|\d[\d.,]*\s*(?:tr|triệu|trieu|million|k|nghìn|nghin|vnd|đ|đồng|usd|pn|phòng ngủ|wc|phòng tắm|m2|m²)(?!\w)",
    re.I)


def _norm(text):
    """Quote/post comparison form: NFC, casefold, every run of non-letter/digit -> one space."""
    text = unicodedata.normalize("NFC", text or "").casefold()
    return re.sub(r"[\W_]+", " ", text).strip()


def _fold(text):
    text = unicodedata.normalize("NFD", (text or "")).replace("đ", "d").replace("Đ", "d")
    text = "".join(ch for ch in text if unicodedata.category(ch) != "Mn")
    return _norm(text)


def _whole_items(source):
    items = set()
    for line in (source or "").splitlines():
        items.add(_norm(line))
        for part in _ITEM_SPLIT.split(line):
            items.add(_norm(part))
    items.discard("")
    return items


def _quote_status(quote, source):
    """'ok', 'quote_not_found' or 'quote_too_short'."""
    q, s = _norm(quote), _norm(source)
    if not q or (" " + q + " ") not in (" " + s + " "):
        return "quote_not_found"
    if len(q.split()) >= MIN_QUOTE_WORDS and sum(1 for ch in q if ch.isalpha()) >= MIN_QUOTE_LETTERS:
        return "ok"
    return "ok" if q in _whole_items(source) else "quote_too_short"


def quote_in_source(quote, source):
    """True when ``quote`` is really in ``source`` (whole words, case/space/punctuation ignored) and not too vague."""
    return _quote_status(quote, source) == "ok"


def _concept_rank(vi):
    text = unicodedata.normalize("NFC", vi or "")
    for index, (group, vi_rx, _src) in enumerate(_CONCEPTS):
        if vi_rx.search(text):
            return group, index
    return 3, len(_CONCEPTS)


def _vi_supported(vi, quote):
    text, q = unicodedata.normalize("NFC", vi or ""), unicodedata.normalize("NFC", quote or "")
    return all(src.search(q) for _g, vi_rx, src in _CONCEPTS if vi_rx.search(text))


def _known_places(known):
    out = []
    for key in ("street", "ward", "district", "building_name"):
        value = _fold(str((known or {}).get(key) or ""))
        if value:
            out.append(value)
    return out


def check_features(features, *, source, raw_text, known):
    """AI feature list -> (kept, drops). kept = [{"vi", "quote", "group", "rank", "pos"}] in text order."""
    names = contact_names(raw_text)
    places = _known_places(known)
    nsource = " " + _norm(source) + " "
    kept, drops, seen = [], {}, set()

    def drop(reason):
        drops[reason] = drops.get(reason, 0) + 1

    for item in list(features or [])[:MAX_FEATURES_IN]:
        if not (isinstance(item, dict) and isinstance(item.get("vi"), str) and isinstance(item.get("quote"), str)):
            drop("malformed")
            continue
        vi, quote = item["vi"].strip(), item["quote"]
        vi = re.sub(r"[\s.!?,;:…]+$", "", vi)
        if (not vi or len(vi) > MAX_VI_CHARS or len(vi.split()) > MAX_VI_WORDS
                or re.search(r"[.!?]\s", vi)):
            drop("shape")
            continue
        status = _quote_status(quote, source)
        if status != "ok":
            drop(status)
            continue
        if _leaks(vi, names) or _leaks(quote, names):
            drop("contact")
            continue
        folded = " " + _fold(vi) + " "
        if any((" " + place + " ") in folded for place in places):
            drop("known_place")
            continue
        if _PRICE_VI.search(vi):
            drop("known_price")
            continue
        if not _vi_supported(vi, quote):
            drop("vi_unsupported")
            continue
        group, rank = _concept_rank(vi)
        if not _has_vi_marks(vi) and rank == len(_CONCEPTS):
            drop("not_vietnamese")
            continue
        key = _norm(vi)
        if key in seen:
            drop("duplicate")
            continue
        seen.add(key)
        pos = nsource.find(" " + _norm(quote) + " ")
        kept.append({"vi": vi, "quote": quote, "group": group, "rank": rank, "pos": pos})
    kept.sort(key=lambda f: (f["group"], f["rank"], f["pos"]))
    if len(kept) > MAX_FEATURES:
        drops["over_limit"] = len(kept) - MAX_FEATURES
        kept = kept[:MAX_FEATURES]
    return kept, drops


def _lower_first(vi):
    if len(vi) > 1 and vi[0].isupper() and vi[1].islower():
        return vi[0].lower() + vi[1:]
    return vi


def _compose(kept):
    sentences = []
    for group in (1, 2, 3):
        parts = [_lower_first(f["vi"]) for f in kept if f["group"] == group]
        if parts:
            sentences.append(_LABELS[group] + ": " + ", ".join(parts) + ".")
    return " ".join(sentences)


def compose_description(kept):
    """Deterministic text from the checked features: one labelled sentence per group, at most MAX_CHARS."""
    kept = sorted(kept or [], key=lambda f: (f["group"], f["rank"], f["pos"]))
    text = _compose(kept)
    while text and len(text) > MAX_CHARS:
        kept = kept[:-1]
        text = _compose(kept)
    return text


# ----------------------------------------------------------------------------- RAWDESC4: machine road (non-Vietnamese)

VI_SHARE = 0.4


def is_vietnamese(source):
    """True when at least VI_SHARE of the words carry a Vietnamese-only letter (NFKC first)."""
    from . import post_lang
    text = unicodedata.normalize("NFKC", source or "")
    words = post_lang._LETTER_WORD.findall(text)
    if not words:
        return False
    return post_lang.vietnamese_word_count(text) / len(words) >= VI_SHARE


# (group, code, sub-pattern the matched text must satisfy or None, label); the order is the rank.
_MACHINE_AMENITIES = (
    (1, "pool", None, "hồ bơi"),
    (1, "gym", None, "gym"),
    (1, "spa_sauna", r"sauna|xong hoi|steam", "xông hơi"),
    (1, "spa_sauna", r"jacuzzi", "jacuzzi"),
    (1, "spa_sauna", r"\bspa\b", "spa"),
    (1, "elevator", None, "thang máy"),
    (1, "parking", None, "chỗ đậu xe"),
    (1, "bbq", None, "khu BBQ"),
    (1, "rooftop_terrace", r"roof|san thuong", "sân thượng"),
    (1, "garden", r"garden|san vuon", "sân vườn"),
    (1, "garden", r"yard|san truoc", "sân"),
    (1, "security", r"camera|cctv", "camera an ninh"),
    (1, "security", r"guard|bao ve", "bảo vệ"),
    (1, "security", r"security|an ninh", "an ninh"),
    (2, "balcony", None, "ban công"),
    (2, "bathtub", None, "bồn tắm"),
    (2, "washing_machine", None, "máy giặt"),
    (2, "dryer", None, "máy sấy"),
)
_MACHINE_VIEWS = (("sea", "view biển"), ("river", "view sông"), ("city", "view thành phố"),
                  ("mountain", "view núi"), ("bridge", "view cầu"), ("park_garden", "view công viên/cây xanh"),
                  ("pool", "view hồ bơi"), ("lake", "view hồ"), ("street", "view đường phố"),
                  ("panorama", "view toàn cảnh"))
_CLAUSE_END = "\n.;|,•!?"
_NEG_BEFORE = re.compile(r"(?<![a-z0-9])(?:no|not|without|khong(?: co)?|chua co)\s*$|[❌✖✗]\s*$")
_NEG_AFTER = re.compile(r"^\s*:\s*(?:no|none|khong(?: co)?)\s*$")
_NEAR_BEFORE = re.compile(r"(?<![a-z0-9])(?:near(?:by)?|close to|next to|walk(?:ing)?|minutes?|mins?|gan|cach)(?![a-z0-9])")
_NEAR_AFTER = re.compile(r"^\s*nearby")
_NOT_AMENITY_AFTER = re.compile(r"^\s*(?:tables?|fees?|charges?)(?![a-z0-9])")
_ROOF_HOST = re.compile(r"^\s*(?:swimming\s+)?(?:pools?|bar|gym|cafe|restaurant)(?![a-z0-9])")
_MACHINE_RX = {}


def _machine_regex(code):
    rx = _MACHINE_RX.get(code)
    if rx is None:
        import listing_codes
        rx = _MACHINE_RX[code] = [re.compile(r"(?<![a-z0-9])(?:" + p + r")(?![a-z0-9])")
                                  for p in listing_codes.ALIASES["amenities"][code]]
    return rx


def _machine_hit_ok(folded, start, end, code):
    cs = max([folded.rfind(c, 0, start) for c in _CLAUSE_END] + [-1]) + 1
    ends = [i for i in (folded.find(c, end) for c in _CLAUSE_END) if i >= 0]
    ce = min(ends) if ends else len(folded)
    before, after = folded[cs:start], folded[end:ce]
    if _NEG_BEFORE.search(before[-14:]) or _NEG_AFTER.match(after):
        return False
    if _NEAR_BEFORE.search(before[-25:]) or _NEAR_AFTER.match(after):
        return False
    if _NOT_AMENITY_AFTER.match(folded[end:end + 12]):
        return False
    if code == "rooftop_terrace" and _ROOF_HOST.match(folded[end:end + 20]):
        return False
    return True


def machine_features(source):
    """Fixed-label features read by the shared alias table. No AI, no translation, no free text."""
    import listing_codes
    text = unicodedata.normalize("NFKC", source or "")
    folded = listing_codes._fold(text)
    found = {}
    for rank, (group, code, sub, label) in enumerate(_MACHINE_AMENITIES, 1):
        for rx in _machine_regex(code):
            for m in rx.finditer(folded):
                if sub and not re.search(sub, m.group(0)):
                    continue
                if _machine_hit_ok(folded, m.start(), m.end(), code):
                    found[rank] = (group, label, m.start())
                    break
            if rank in found:
                break
    rank = len(_MACHINE_AMENITIES)
    furn = {h["code"]: h["span"][0] for h in listing_codes.match_field("furnishing", text)}
    if ("full" in furn) != ("basic" in furn):
        if "full" in furn:
            found[rank + 1] = (2, "nội thất đầy đủ", furn["full"])
        else:
            found[rank + 2] = (2, "nội thất cơ bản", furn["basic"])
    rank += 2
    views = {h["code"]: h["span"][0] for h in listing_codes.match_field("view", text)}
    for i, (code, label) in enumerate(_MACHINE_VIEWS, 1):
        if code in views:
            found[rank + i] = (3, label, views[code])
    rank += len(_MACHINE_VIEWS)
    pets = {h["code"]: h["span"][0] for h in listing_codes.match_field("pet_policy", text)}
    if "allowed" in pets and not ({"not_allowed", "small_only"} & set(pets)):
        found[rank + 1] = (3, "cho nuôi thú cưng", pets["allowed"])
    for off, (code, label) in enumerate((("cleaning", "dọn phòng"), ("laundry_service", "dịch vụ giặt")), 2):
        for rx in _machine_regex(code):
            hit = next((m for m in rx.finditer(folded) if _machine_hit_ok(folded, m.start(), m.end(), code)), None)
            if hit:
                found[rank + off] = (3, label, hit.start())
                break
    return [{"vi": label, "group": group, "rank": r, "pos": pos, "code": label}
            for r, (group, label, pos) in sorted(found.items())]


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


def _record_call(listing_id, ok, cost, source_hash, door, path=None, n_features=None, n_kept=None, drops=None):
    with closing(core.connect(path)) as conn:
        _ensure(conn)
        conn.execute("INSERT INTO desc_ai_calls (listing_id, called_at, ok, cost_usd, source_hash, door, "
                     "n_features, n_kept, drop_reasons) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                     (listing_id, core._now(), 1 if ok else 0, float(cost or 0.0), source_hash, door,
                      n_features, n_kept, json.dumps(drops, sort_keys=True) if drops is not None else None))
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
        if not has_source(listing):
            return {"ok": False, "kind": "no_source", "text": ""}
        raw = listing.get("raw_text") or ""
        source = source_text(raw)
        if not is_vietnamese(source):
            text = compose_description(machine_features(source))
            if text:
                return {"ok": True, "kind": "ok", "text": text, "route": "machine"}
            return {"ok": False, "kind": "empty", "text": "", "route": "machine"}
        if not os.environ.get("ANTHROPIC_API_KEY", "").strip():
            return {"ok": False, "kind": "no_key", "text": ""}
        if _today_calls(path) >= _cap(path):
            return {"ok": False, "kind": "cap", "text": ""}
        import desc_ai
        known = _known(listing)
        features = desc_ai.call_model(source, known)
        if features is None:
            _record_call(listing.get("id"), False, desc_ai.last_cost_usd(), _source_hash(raw), door, path)
            return {"ok": False, "kind": "ai_failed", "text": ""}
        kept, drops = check_features(features, source=source, raw_text=raw, known=known)
        text = compose_description(kept)
        _record_call(listing.get("id"), True, desc_ai.last_cost_usd(), _source_hash(raw), door, path,
                     len(features), len(kept) if text else 0, drops)
        if not text:
            return {"ok": False, "kind": "empty", "text": "", "route": "ai"}
        return {"ok": True, "kind": "ok", "text": text, "route": "ai"}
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
