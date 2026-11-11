"""Shared confirmation rules for customer-visible listing descriptions."""

from __future__ import annotations

import hashlib
import json
import re
import unicodedata
from contextlib import closing

from . import core


def _text(listing):
    value = ((listing or {}).get("parsed") or {}).get("description")
    return value.strip() if isinstance(value, str) else ""


def is_confirmed(listing):
    return bool(_text(listing) and (listing or {}).get("description_source") == "broker")


# ---- SEC1: public text cleaner, money parser, price flag --------------------------------------------------
_TLDS = r"(?:com|net|org|vn|me|ly|io|co|xyz|info|link|site|app)"
_EMAIL_RE = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
_URL_RES = (
    re.compile(r"https?://[^\s<>\"]*[^\s<>\".,;:!?)\]]", re.I),
    re.compile(r"(?<![\w@])www\.[^\s<>\"]*[^\s<>\".,;:!?)\]]", re.I),
    re.compile(r"(?<![\w@.])(?:t|telegram)\.me/[^\s<>\"]*[^\s<>\".,;:!?)\]]", re.I),
    re.compile(rf"(?<![\w@.])[\w-]+(?:\.[\w-]+)*\.{_TLDS}(?![\w])(?:/[^\s<>\"]*[^\s<>\".,;:!?)\]])?", re.I),
)
_HANDLE_RE = re.compile(r"(?<![\w@])@[A-Za-z0-9_]{4,}")
_DIRECTIVE_START_RE = re.compile(
    r"^[\W_]*(?:translator|assistant|system|ai)\s*:|^[\W_]*note to translator|^[\W_]*ghi chu cho nguoi dich")
_DIRECTIVE_ANY_RE = re.compile(
    r"ignore\s+(?:all\s+)?(?:previous|prior|above)\s+instructions|disregard\b.*\binstructions"
    r"|bo qua\s+(?:moi|tat ca|cac)\s+(?:huong dan|loi dan|chi dan|chi thi)")


def _fold(text):
    text = unicodedata.normalize("NFD", str(text or "").lower().replace("đ", "d"))
    return "".join(c for c in text if not unicodedata.combining(c))


def find_links(text):
    """URLs, bare domains, t.me links and @usernames found in text (lower-cased)."""
    text = str(text or "")
    found = []
    for rx in _URL_RES + (_HANDLE_RE,):
        found += [m.group(0).lower() for m in rx.finditer(text)]
    return found


def _is_directive_line(line):
    folded = _fold(line)
    return bool(_DIRECTIVE_START_RE.search(folded) or _DIRECTIVE_ANY_RE.search(folded))


def clean_public_text(text):
    """Customer-facing text: drop links, handles and AI directive lines (SEC1 2.1). Idempotent."""
    if not isinstance(text, str) or not text.strip():
        return ""
    lines = []
    for raw in text.replace("\r\n", "\n").split("\n"):
        if _is_directive_line(raw):
            continue
        line = _EMAIL_RE.sub(" ", raw)
        for rx in _URL_RES:
            line = rx.sub(" ", line)
        line = _HANDLE_RE.sub(" ", line)
        line = re.sub(r"[ \t]{2,}", " ", line).strip()
        if raw.strip() and not line:
            continue
        lines.append(line)
    out = re.sub(r"\n{3,}", "\n\n", "\n".join(lines))
    return out.strip()


_NUM = r"\d+(?:[.,]\d+)?"
_RE_BILLION = re.compile(rf"(?<![\d.,])({_NUM})\s*(?i:tỷ|tỉ|ty|billion)(?![A-Za-zÀ-ỹ0-9])")
_RE_MILLION = re.compile(
    rf"(?<![\d.,])({_NUM})\s*(?:(?i:triệu|trieu|tr|million|mil)(?![A-Za-zÀ-ỹ0-9])"
    r"|M(?![A-Za-z0-9²³])"
    r"|m(?=\s*(?:/\s*(?i:tháng|thang|month)|(?i:vnd|vnđ)|đ)))")
_RE_THOUSAND = re.compile(rf"(?<![\d.,])({_NUM})\s*[kK](?![A-Za-zÀ-ỹ0-9])")
_RE_GROUPED = re.compile(r"(?<![\d.,])(\d{1,3}(?:[.,]\d{3})+|\d+)\s*(?i:vnd|vnđ|đ|₫)(?![A-Za-zÀ-ỹ])")
_RE_GROUPED_BARE = re.compile(r"(?<![\d.,])(\d{1,3}(?:[.,]\d{3}){2,})(?![\d])(?![.,]\d)")
_RE_USD = (re.compile(r"\$\s?(\d[\d.,]*)"),
           re.compile(r"(?<![\d.,])(\d[\d.,]*)\s*(?:\$|(?i:usd|đô|do la)(?![A-Za-zÀ-ỹ]))"))


def _decimal(token):
    token = token.replace(",", ".")
    try:
        return float(token)
    except ValueError:
        return None


def _grouped(token):
    digits = re.sub(r"[.,]", "", token)
    if re.fullmatch(r"\d{1,3}(?:[.,]\d{3})+", token) or token.isdigit():
        return int(digits)
    value = _decimal(token)
    return None if value is None else int(round(value))


def extract_money(text):
    """Return ({vnd values}, {usd values}) mentioned in text (SEC1 1.3 / 2.5)."""
    text = str(text or "")
    vnd, usd = set(), set()
    for rx, mult in ((_RE_BILLION, 1_000_000_000), (_RE_MILLION, 1_000_000), (_RE_THOUSAND, 1_000)):
        for m in rx.finditer(text):
            value = _decimal(m.group(1))
            if value is not None:
                vnd.add(int(round(value * mult)))
    for m in _RE_GROUPED.finditer(text):
        value = _grouped(m.group(1))
        if value is not None:
            vnd.add(value)
    for m in _RE_GROUPED_BARE.finditer(text):
        value = _grouped(m.group(1))
        if value is not None and value >= 1_000_000:
            vnd.add(value)
    for rx in _RE_USD:
        for m in rx.finditer(text):
            value = _grouped(m.group(1).rstrip(".,"))
            if value is not None:
                usd.add(value)
    return vnd, usd


def description_price_warning(listing):
    """Flag a rent in the description that differs >5% from the saved price (SEC1 2.5). Never blocks."""
    parsed = (listing or {}).get("parsed") or {}
    saved = parsed.get("price_vnd")
    if not isinstance(saved, (int, float)) or isinstance(saved, bool) or saved <= 0:
        return None
    found = sorted(v for v in extract_money(_text(listing))[0] if v >= 1_000_000)
    if any(abs(v - saved) / saved > 0.05 for v in found):
        return {"kind": "price_mismatch", "saved_vnd": int(saved), "found_vnd": found}
    return None


def public_description(listing):
    return clean_public_text(_text(listing)) if is_confirmed(listing) else ""


def description_view(listing):
    text = _text(listing)
    if text:
        return {"kind": "description", "text": text, "confirmed": is_confirmed(listing),
                "price_warning": description_price_warning(listing)}
    if listing and listing.get("id"):
        from .listings import get_saved_post
        post = get_saved_post(listing["id"], "vi") or ""
        if post.strip():
            return {"kind": "post", "text": post.strip(), "confirmed": False,
                    "price_warning": None}
    return {"kind": "none", "text": "", "confirmed": False, "price_warning": None}


def text_hash(text):
    normalized = str(text or "").replace("\r\n", "\n").strip()
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()[:12]


def confirm_description(broker_id, listing_id, expected_hash, *, source):
    """Confirm exactly the saved text the broker saw, without editing or rebuilding posts."""
    from . import listings, rawdesc

    listing = listings.get_listing(listing_id)
    if (not listing or listing.get("broker_id") != broker_id
            or listing.get("status") == "deleted"):
        return {"ok": False, "kind": "not_found"}
    current = _text(listing)
    if not current or text_hash(current) != str(expected_hash or ""):
        return {"ok": False, "kind": "conflict", "description": current}
    already = is_confirmed(listing)
    if not already:
        if not rawdesc.mark_broker(listing_id, expected_text=current):
            fresh = listings.get_listing(listing_id)
            return {"ok": False, "kind": "conflict", "description": _text(fresh)}
        with closing(core.connect()) as conn:
            listings._log_field_edit(conn, listing_id, "description", current,
                                     "confirm", source, core._now())
            conn.commit()
    fresh = listings.get_listing(listing_id)
    return {"ok": True, "kind": "already" if already else "confirmed",
            "description": current, "description_view": description_view(fresh)}
