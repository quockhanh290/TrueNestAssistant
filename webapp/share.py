"""Public share pages: GET /s/<token> (no auth).

Standalone mobile-first pages a broker sends to clients via any channel
(Zalo/SMS/...). Vietnamese, light and dark, TrueNest branding + broker
attribution for commission tracking. One listing opens its detail view; two or
more open a compact list, a detail view per listing and a comparison table,
all inside the same page (views switch with history.pushState). Stdlib only.
"""
import os as _lo, sys as _ls  # repo root on sys.path when run as a script
_ls.path.insert(0, _lo.path.abspath(_lo.path.join(_lo.path.dirname(__file__), "..")))
import html
import json
import os
import re
import sys
import threading
import time
import unicodedata
from collections import defaultdict, deque

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import db  # noqa: E402
from geo import market  # noqa: E402
from geo import locations  # noqa: E402
from core import schema as master_schema  # noqa: E402
from geo.listing_address import format_listing_address  # noqa: E402
from listings.listing_labels import fields as listing_labels, value as listing_label  # noqa: E402
from listings.listing_codes import availability  # noqa: E402
from db import share as share_db  # noqa: E402
from db import money  # noqa: E402
from db import vntime  # noqa: E402
from db import viewings as viewings_db  # noqa: E402
from db import listing_rules  # noqa: E402
from db import deals as deals_db  # noqa: E402
from db import viewing_bands  # noqa: E402
from db import rate_limit  # noqa: E402
import logging as _logging
log = _logging.getLogger(__name__)
from db.post_lang import fold_place_name  # noqa: E402
from db.reply_log import mask_phones  # noqa: E402
from db.viewings import format_share_booking_lines, _share_date_text  # noqa: E402
from media.listing_photos import list_entries, web_url  # noqa: E402
from media import photos  # noqa: E402
from geo import map_service  # noqa: E402
from webapp import share_text
NATIVE = share_text.NATIVE


def _localized_reply(payload, lang):
    """Keep the Vietnamese compatibility field and add tenant-facing copy."""
    if payload.get("duplicate"):
        return dict(payload)
    if payload.get("ok"):
        key = "report_thanks" if payload.get("report_id") else "booking_ok"
        return dict(payload, message=share_text.text(lang, key))
    messages = {"invalid_input": "err_input", "invalid_name": "err_name",
                "invalid_phone": "err_phone", "invalid_date": "err_date",
                "invalid_channel": "err_channel", "channel_required": "err_channel_required",
                "booking_failed": "err_booking",
                "invalid_token": "err_token", "rate_limited": "err_rate",
                "invalid_listing": "err_listing", "invalid_reason": "err_report",
                "invalid_band": "r_err_band", "band_out_of_range": "r_err_range",
                "band_too_soon": "r_err_soon", "band_required": "r_err_band_required",
                "booking_exists": "r_err_exists"}
    key = messages.get(payload.get("error"), "booking_bad")
    if payload.get("error") == "invalid_phone" and payload.get("reason") == "missing_country_code":
        key = "err_phone_country"
    if payload.get("error") == "booking_failed" and "đã qua" in payload.get("error_vi", ""):
        key = "err_past"
    return dict(payload, message=share_text.text(lang, key))


_RATE_WINDOW = 10 * 60
_RATE_MAX = 3
_INVALID_RATE_MAX = 20
class _RateHits(defaultdict):
    """RAM fallback counters. SIPLIMIT: the real counts live in the DB (db.rate_limit); clear() wipes both."""

    def __init__(self, bucket_prefix):
        super().__init__(deque)
        self.bucket_prefix = bucket_prefix

    def clear(self):
        super().clear()
        rate_limit.clear_bucket(self.bucket_prefix)


_rate_hits = _RateHits("share.")
_invalid_rate_hits = _RateHits("shareinv.")
_rate_lock = threading.Lock()


def _persisted_limited(bucket_prefix, kind, token, client_ip, limit):
    """True/False from the DB counters (link + IP together); None when the DB failed (caller uses RAM)."""
    try:
        return not rate_limit.hit(f"{bucket_prefix}{kind}", ("link:" + str(token), "ip:" + str(client_ip or "unknown")),
                                  limit, _RATE_WINDOW)
    except rate_limit.RateStoreError:
        log.warning("rate store unavailable; using in-memory limit", exc_info=True)
        return None


def _rate_limited(kind, token, client_ip):
    """Limit each public POST by both share link and client IP."""
    persisted = _persisted_limited("share.", kind, token, client_ip, _RATE_MAX)
    if persisted is not None:
        return persisted
    now = time.monotonic()
    keys = ((kind, "link", token), (kind, "ip", client_ip or "unknown"))
    with _rate_lock:
        queues = [_rate_hits[key] for key in keys]
        for queue in queues:
            while queue and queue[0] <= now - _RATE_WINDOW:
                queue.popleft()
        if any(len(queue) >= _RATE_MAX for queue in queues):
            return True
        for queue in queues:
            queue.append(now)
    return False


def _invalid_rate_limited(kind, token, client_ip):
    """Wider abuse guard for rejected submissions; valid-rate is separate."""
    persisted = _persisted_limited("shareinv.", kind, token, client_ip, _INVALID_RATE_MAX)
    if persisted is not None:
        return persisted
    now = time.monotonic()
    keys = ((kind, "link", token), (kind, "ip", client_ip or "unknown"))
    with _rate_lock:
        queues = [_invalid_rate_hits[key] for key in keys]
        for queue in queues:
            while queue and queue[0] <= now - _RATE_WINDOW:
                queue.popleft()
        if any(len(queue) >= _INVALID_RATE_MAX for queue in queues):
            return True
        for queue in queues:
            queue.append(now)
    return False


def _esc(v):
    return html.escape(str(v or ""), quote=True)


# ---------------------------------------------------------------- data helpers

_TYPE_LABEL = {
    "apartment": "Căn hộ", "studio": "Studio", "house": "Nhà phố",
    "villa": "Villa", "room": "Phòng trọ", "commercial": "Mặt bằng",
}
_DIRECTION_VI = {
    "north": "Bắc", "northeast": "Đông Bắc", "east": "Đông",
    "southeast": "Đông Nam", "south": "Nam", "southwest": "Tây Nam",
    "west": "Tây", "northwest": "Tây Bắc",
}
_DEFAULT_TITLE = "Gợi ý nhà cho thuê"


def _int_text(v):
    try:
        return str(int(float(v)))
    except (TypeError, ValueError):
        return ""


def _num_text(v):
    try:
        f = float(v)
    except (TypeError, ValueError):
        return ""
    if f <= 0:
        return ""
    return f"{f:.1f}".rstrip("0").rstrip(".").replace(".", ",")


def _price_parts(vnd, lang="vi", price_range=None):
    """('15,5', 'triệu') for 15_500_000; ('10–12', 'triệu') for a posted range (C1); ('', '') when no price."""
    if price_range:
        num, unit = share_text.money_range(price_range[0], price_range[1], lang)
        if num:
            return num, unit
    return share_text.money(vnd, lang, "rent")


def _price_text(vnd, lang="vi", price_range=None):
    num, unit = _price_parts(vnd, lang, price_range)
    return (f"{share_text.rent_cluster(num, unit, lang)} {share_text.text(lang, 'unit_month')}" if num
            else share_text.text(lang, "contact_price"))


def _money_text(v, suffix="", lang="vi"):
    number, unit = share_text.money(v, lang, "fee")
    return f"{number} {unit}{suffix}" if number else ""


def _utility_text(v, suffix, lang="vi"):
    """Electricity / water: a number per unit, or the state price."""
    if isinstance(v, str) and v.strip().lower() == "giá nhà nước":
        return share_text.text(lang, "state_electricity")
    return _money_text(v, suffix, lang)


def _months_text(v, lang="vi"):
    n = _num_text(v)
    return f"{n} {share_text.month_word(lang, v)}" if n else ""


def _date_text(v):
    s = str(v or "").strip()
    m = re.fullmatch(r"(\d{4})-(\d{2})-(\d{2})", s)
    return f"{m.group(3)}/{m.group(2)}/{m.group(1)}" if m else s


def _share_booking_error(pending, pronoun="anh/chị"):
    """Return a client-safe reason; never expose broker workflow text."""
    kind = (pending or {}).get("kind")
    reason = (pending or {}).get("reason")
    if kind == "bad_time" and reason == "in_the_past":
        return f"Ngày hẹn đã qua rồi ạ. {pronoun[:1].upper()+pronoun[1:]} chọn ngày khác giúp em nhé."
    if kind == "bad_time" and reason == "too_far":
        return f"Ngày hẹn quá xa rồi ạ. {pronoun[:1].upper()+pronoun[1:]} chọn ngày gần hơn giúp em nhé."
    if kind == "not_found":
        return f"Tin này không còn khả dụng. {pronoun[:1].upper()+pronoun[1:]} liên hệ trực tiếp môi giới giúp em nhé."
    return f"Chưa đặt được lịch, {pronoun} liên hệ trực tiếp môi giới giúp em nhé."


def _client_notes(row, client, lang):
    """RUIFIX7 C2: what the page says about this home for the client it was sent to (MATCHCODE rules).

    A pet owner gets "Small pets only"; the matched wants become one "Matches: ..." line.  No client, no notes."""
    if not client:
        return {}
    from db import matching
    notes = {}
    if matching._pet_note(row, client) == matching.PET_SMALL_ONLY_REASON:
        notes["pet_note"] = (matching.PET_SMALL_ONLY_NOTE_EN if lang == "en" else
                             matching.PET_SMALL_ONLY_NOTE if lang == "vi" else
                             share_text.text(lang, "pet_small_only"))
    fit = matching.fit_note_text(matching.fit_matched(row, client), lang, words=share_text.fit_words(lang))
    if fit:
        notes["fit_note"] = fit
    return notes


def _pet_text(v):
    if v is True:
        return "Được nuôi"
    if v is False:
        return "Không nuôi"
    return ""


def _availability_text(parsed, status, lang):
    """Render the canonical availability state in the public page language."""
    value = availability(parsed, status)
    state = value["state"]
    if state == "dated":
        # listing_codes owns the date rules and emits ``Từ DD/MM[/YYYY]``.
        # Only the fixed words belong to this page's translation table.
        date_text = value["label"].split(" ", 1)[-1]
        return share_text.text(lang, "availability_dated", date=date_text)
    return share_text.text(lang, "availability_" + state)


def public_area_label(p, lang="vi"):
    """The public address line of a listing (ward when there is one, else the old district; never the street).
    One function for the /m/ list row and the detail so the two always match (MFIX 06/12)."""
    district = str(p.get("district") or "").strip()
    levels = locations.area_levels(p.get("district"), p.get("ward"))
    label = format_listing_address(
        levels, ("ward", "district"), include_ward_written=False,
        first_only=True) or district
    return fold_place_name(label) if lang != "vi" else label


def _public_title(p, lang="vi", stock=False):
    """Title of a listing on the public pages: the building name, else «<type> <district>», else the generic text.
    p is the normalized parsed dict (shared by _facts and the link preview, OGIMG 07/12)."""
    ptype = str(p.get("property_type") or "").lower().strip()
    district = str(p.get("district") or "").strip()
    building = "" if stock else str(p.get("building_name") or "").strip()
    type_label = (_TYPE_LABEL.get(ptype, "Căn hộ") if lang == "vi"
                  else listing_label("property_type", ptype, lang))
    if lang != "vi":
        district = fold_place_name(district)
        building = fold_place_name(building)
    return building or (f"{type_label} {district}".strip() if district
                        else share_text.text(lang, "home_rental"))


def _facts(lst, number, lang="vi", stock=False):
    """Everything the page shows about one listing, privacy filtered.

    Never reads alley_info, house number or any free address field. Text shown: the building name and the
    district. The map link/image may use the street NAME (level 'street', labelled «Vị trí gần đúng») when the
    listing does not match a building (Khanh 06/12: /s/ allows street names); never the house number or alley.
    stock=True (BROKERKHO-DETAIL 04/12, the public /m/ page and /kho): no building name either, and the map is
    forced to the ward level (no street).
    """
    p = master_schema.normalize_parsed(lst.get("parsed") or {})
    labels = listing_labels(p, lst.get("status"), lang)
    ptype = str(p.get("property_type") or "").lower().strip()
    br = ""
    if ptype == "studio":
        br = ("Studio" if lang == "vi"
              else listing_label("property_type", "studio", lang))
    elif p.get("bedrooms") not in (None, ""):
        br = _int_text(p.get("bedrooms"))
    district = str(p.get("district") or "").strip()
    building = "" if stock else str(p.get("building_name") or "").strip()
    type_label = (_TYPE_LABEL.get(ptype, "Căn hộ") if lang == "vi"
                  else listing_label("property_type", ptype, lang))
    kicker_type = type_label
    if br and ptype != "studio":
        kicker_type = f"{type_label} {br} {share_text.text(lang, 'bedroom_unit')}"
    if lang != "vi":
        district = fold_place_name(district)
        building = fold_place_name(building)
    title = _public_title(p, lang, stock)
    floor = _int_text(p.get("floor_number")) or _int_text(p.get("house_floors"))
    direction = str(p.get("balcony_direction") or "").strip()
    desc = str(p.get("description") or "").strip()
    street = str(p.get("street") or "").strip()
    if desc and len(street) >= 3:
        desc = re.sub(re.escape(street), "", desc, flags=re.IGNORECASE)
    photos = [url for entry in list_entries(lst) if (url := web_url(entry))]
    # Area: the ward when there is one, else the old district (never both).
    area_label = public_area_label(p, lang)
    price_range = money.shown_range(p)     # IN-21: the posted range, while it still matches the price
    price_num, price_unit = _price_parts(p.get("price_vnd"), lang, price_range)
    return {
        "n": number, "id": lst["id"], "p": p, "title": title,
        "kicker_type": kicker_type, "district": district,
        "area_label": area_label, "building": building,
        "type_text": (_TYPE_LABEL.get(ptype, "") if lang == "vi"
                      else listing_label("property_type", ptype, lang)),
        "available": _availability_text(p, lst.get("status"), lang),
        "avail_state": availability(p, lst.get("status"))["state"],     # SREDESIGN: «dated» = free from a future day
        "deposit": _months_text(p.get("deposit_months"), lang),
        "min_lease": _months_text(p.get("min_lease_months"), lang),
        "pet": labels["pet_policy"],
        "electricity": _utility_text(p.get("electricity_price"), "/kWh", lang),
        "water": _utility_text(p.get("water_price"), "/m³", lang),
        "mgmt_fee": _money_text(p.get("management_fee"),
                                 "/" + share_text.text(lang, "fee_month_word"), lang),
        "price_num": price_num, "price_unit": price_unit,
        "price_text": _price_text(p.get("price_vnd"), lang, price_range),
        "bedrooms": br, "studio": ptype == "studio",
        "bathrooms": _int_text(p.get("bathrooms")),
        "area": _num_text(p.get("area_m2")),
        "floor": floor,
        "floor_label": share_text.text(
            lang, "floor" if p.get("floor_number") not in (None, "") else "floors"),
        "direction": (_DIRECTION_VI.get(direction.lower(), direction) if lang == "vi"
                      else listing_label("balcony_direction", direction, lang)),
        "view": ", ".join(labels["view"]),
        "furnishing": labels["furnishing"],
        "amenities": labels["amenities"],
        "highlights": _clean_list(p.get("highlights")),
        "description": desc.strip(),
        "photos": photos,
        "photo_thumbs": [photos_module_thumb_url(url) for url in photos],
        "rented": lst.get("status") == "rented",
        "uncertain": lst.get("status") == "uncertain",
        "insight": market.get_market_insight(p, exclude_id=lst.get("id"), lang=lang),
        "map": map_service.public_map_payload(lst, lang, max_level="ward" if stock else None),
    }


def photos_module_thumb_url(url):
    """Return a deterministic thumb URL, or the original for legacy photos."""
    return photos.thumb_url(url) or url


def _clean_list(v):
    if not isinstance(v, list):
        return []
    return [str(x).strip() for x in v if str(x or "").strip()]


def _add_distinguishing_lines(facts, lang="vi"):
    """Add the first useful difference to duplicate public cards.

    R2 order is deliberate: floor, direction/view, furnishing, then stable id.
    The input facts are already public-safe and this mutates only their render
    metadata, never the stored listing.
    """
    fields = (("floor", "dist_floor"), ("direction", "dist_direction"),
              ("view", "dist_view"), ("furnishing", "dist_furnishing"),
              ("id", "dist_id"))
    signatures = []
    for f in facts:
        signatures.append((f.get("title", ""), f.get("price_num", ""),
                           f.get("bedrooms", ""), f.get("area", ""),
                           f.get("area_label", ""), f.get("available", "")))
    groups = {}
    for i, signature in enumerate(signatures):
        groups.setdefault(signature, []).append(i)
    for indexes in groups.values():
        if len(indexes) < 2:
            continue
        key, label_key = fields[-1]
        for candidate, candidate_label in fields[:-1]:
            values = [str(facts[i].get(candidate) or "").strip() for i in indexes]
            if len(set(values)) > 1:
                key, label_key = candidate, candidate_label
                break
        for i in indexes:
            value = str(facts[i].get(key) or "—")
            facts[i]["distinguishing_line"] = f"{share_text.text(lang, label_key)}: {value}"
    return facts


# ---------------------------------------------------------------- markup

_ICON_ATTRS = ('class="ic" viewBox="0 0 24 24" fill="none" stroke="currentColor"'
               ' stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"'
               ' aria-hidden="true"')

_SPRITE = """<svg width="0" height="0" style="position:absolute" aria-hidden="true"><defs>
<symbol id="i-bed" viewBox="0 0 24 24"><path d="M3 19v-8a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2v8M3 15h18M7 9V6h4v3"/></symbol>
<symbol id="i-bath" viewBox="0 0 24 24"><path d="M4 12h16v2a4 4 0 0 1-4 4H8a4 4 0 0 1-4-4zM6 12V6a2 2 0 0 1 4 0M7 20l-1 1M17 20l1 1"/></symbol>
<symbol id="i-area" viewBox="0 0 24 24"><path d="M4 4h16v16H4zM4 9h5M9 4v5M20 15h-5M15 20v-5"/></symbol>
<symbol id="i-floor" viewBox="0 0 24 24"><path d="M6 21V4h12v17M9 8h2M13 8h2M9 12h2M13 12h2M10 21v-4h4v4"/></symbol>
<symbol id="i-compass" viewBox="0 0 24 24"><circle cx="12" cy="12" r="9"/><path d="M15.5 8.5l-2 5-5 2 2-5z"/></symbol>
<symbol id="i-view" viewBox="0 0 24 24"><path d="M3 9c2-2 4-2 6 0s4 2 6 0 4-2 6 0M3 15c2-2 4-2 6 0s4 2 6 0 4-2 6 0"/></symbol>
<symbol id="i-sofa" viewBox="0 0 24 24"><path d="M5 11V8a2 2 0 0 1 2-2h10a2 2 0 0 1 2 2v3M3 13a2 2 0 0 1 4 0v2h10v-2a2 2 0 0 1 4 0v5H3zM6 18v2M18 18v2"/></symbol>
<symbol id="i-pin" viewBox="0 0 24 24"><path d="M12 21s7-6.5 7-12a7 7 0 0 0-14 0c0 5.5 7 12 7 12z"/><circle cx="12" cy="9" r="2.5"/></symbol>
<symbol id="i-phone" viewBox="0 0 24 24"><path d="M5 4h4l2 5-2.5 1.5a11 11 0 0 0 5 5L15 13l5 2v4a2 2 0 0 1-2 2A16 16 0 0 1 3 6a2 2 0 0 1 2-2z"/></symbol>
<symbol id="i-chat" viewBox="0 0 24 24"><path d="M4 5h16v11H9l-5 4z"/></symbol>
<symbol id="i-check" viewBox="0 0 24 24"><path d="M5 12l5 5 9-10"/></symbol>
<symbol id="i-star" viewBox="0 0 24 24"><path d="M12 3l2.7 5.6 6.1.9-4.4 4.3 1 6.1L12 17l-5.4 2.9 1-6.1L3.2 9.5l6.1-.9z"/></symbol>
<symbol id="i-cal" viewBox="0 0 24 24"><path d="M4 6h16v14H4zM4 10h16M8 3v4M16 3v4"/></symbol>
<symbol id="i-flag" viewBox="0 0 24 24"><path d="M5 21V4M5 5h13l-2 4 2 4H5"/></symbol>
<symbol id="i-home" viewBox="0 0 24 24"><path d="M3 11l9-7 9 7M5 10v10h14V10M10 20v-6h4v6"/></symbol>
<symbol id="i-list" viewBox="0 0 24 24"><path d="M4 6h16M4 12h16M4 18h16"/></symbol>
<symbol id="i-link" viewBox="0 0 24 24"><path d="M10 14a4 4 0 0 0 5.7 0l3-3a4 4 0 0 0-5.7-5.7l-1 1M14 10a4 4 0 0 0-5.7 0l-3 3a4 4 0 0 0 5.7 5.7l1-1"/></symbol>
<symbol id="i-globe" viewBox="0 0 24 24"><circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3c3 3 3 15 0 18M12 3c-3 3-3 15 0 18"/></symbol>
<symbol id="i-alert" viewBox="0 0 24 24"><path d="M12 3 2 20h20zM12 10v4M12 17h.01"/></symbol>
<symbol id="i-clock" viewBox="0 0 24 24"><circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/></symbol>
<symbol id="i-chevron" viewBox="0 0 24 24"><path d="M9 5l7 7-7 7"/></symbol>
<symbol id="i-send" viewBox="0 0 24 24"><path d="m22 2-7 20-4-9-9-4Z"/><path d="M22 2 11 13"/></symbol>
<symbol id="i-wa" viewBox="0 0 24 24"><path d="M21 11.5a8.4 8.4 0 0 1-12.4 7.4L3 21l1.7-4.9A8.4 8.4 0 1 1 21 11.5Z"/><path d="M9 8.5c0 3 2.5 5.5 5.5 5.5l1-1.5-2-1-.8.8c-.9-.4-1.600-1.100-2-2l.8-.8-1-2Z"/></symbol>
<symbol id="i-map" viewBox="0 0 24 24"><path d="m9 18-6-3V5l6 3 6-3 6 3v10l-6-3Z"/><path d="M9 8v10M15 5v10"/></symbol>
<symbol id="i-a-building" viewBox="0 0 24 24"><path d="M6 22V4a2 2 0 0 1 2-2h8a2 2 0 0 1 2 2v18Z"/><path d="M6 12H4a2 2 0 0 0-2 2v6a2 2 0 0 0 2 2h2"/><path d="M18 9h2a2 2 0 0 1 2 2v9a2 2 0 0 1-2 2h-2"/><path d="M10 6h4"/><path d="M10 10h4"/><path d="M10 14h4"/><path d="M10 18h4"/></symbol>
<symbol id="i-a-map" viewBox="0 0 24 24"><path d="m9 18-6-3V5l6 3 6-3 6 3v10l-6-3Z"/><path d="M9 8v10M15 5v10"/></symbol>
<symbol id="i-a-door" viewBox="0 0 24 24"><path d="M4 21h16M6 21V4a2 2 0 0 1 2-2h8a2 2 0 0 1 2 2v17"/><path d="M15 12h.01"/></symbol>
<symbol id="i-a-home" viewBox="0 0 24 24"><path d="m3 11 9-8 9 8v9a1 1 0 0 1-1 1H4a1 1 0 0 1-1-1Z"/><path d="M9 21v-6h6v6"/></symbol>
<symbol id="i-a-compass" viewBox="0 0 24 24"><circle cx="12" cy="12" r="9"/><path d="m15 9-2 4-4 2 2-4Z"/></symbol>
<symbol id="i-a-paw" viewBox="0 0 24 24"><circle cx="11.5" cy="14.5" r="3.5"/><circle cx="5.5" cy="10" r="1.5"/><circle cx="10" cy="6.5" r="1.5"/><circle cx="15" cy="6.5" r="1.5"/><circle cx="19" cy="10" r="1.5"/></symbol>
<symbol id="i-a-bolt" viewBox="0 0 24 24"><path d="m13 2-9 12h7l-1 8 9-12h-7Z"/></symbol>
<symbol id="i-a-droplet" viewBox="0 0 24 24"><path d="M12 2s7 7.1 7 12a7 7 0 0 1-14 0c0-4.9 7-12 7-12Z"/></symbol>
<symbol id="i-a-receipt" viewBox="0 0 24 24"><path d="M4 3v18l2-1.5L8 21l2-1.5 2 1.5 2-1.5 2 1.5 2-1.5L20 21V3Z"/><path d="M8 8h8M8 12h8M8 16h5"/></symbol>
<symbol id="i-a-car" viewBox="0 0 24 24"><path d="m5 16-1 0v-5l2-5h12l2 5v5h-1"/><path d="M6 16h12"/><path d="M7 16v2M17 16v2"/><circle cx="7.5" cy="12" r="1"/><circle cx="16.5" cy="12" r="1"/></symbol>
<symbol id="i-a-sea" viewBox="0 0 24 24"><circle cx="16" cy="7" r="3"/><path d="M2 16c2 1.5 4 1.5 6 0s4-1.5 6 0 4 1.5 6 0M2 20c2 1.5 4 1.5 6 0s4-1.5 6 0 4 1.5 6 0"/></symbol>
<symbol id="i-a-city" viewBox="0 0 24 24"><path d="M3 21V9h5v12M8 13h5v8M13 5h5v16M18 11h3v10"/><path d="M5 12h1M5 16h1M10 16h1M15 8h1M15 12h1"/></symbol>
<symbol id="i-a-shield" viewBox="0 0 24 24"><path d="M12 3 20 6v5c0 5-3.4 8.3-8 10-4.6-1.7-8-5-8-10V6Z"/><path d="m9 12 2 2 4-4"/></symbol>
<symbol id="i-a-laundry" viewBox="0 0 24 24"><rect x="3" y="3" width="18" height="18" rx="2"/><circle cx="12" cy="14" r="4"/><path d="M7 7h.01M10 7h.01"/></symbol>
<symbol id="i-a-kitchen" viewBox="0 0 24 24"><path d="M4 5h16v14H4Z"/><circle cx="8" cy="10" r="1"/><circle cx="16" cy="10" r="1"/><path d="M8 16h8"/></symbol>
<symbol id="i-a-snowflake" viewBox="0 0 24 24"><path d="M12 2v20M4.9 6l14.2 12M4.9 18 19.1 6M2 12h20"/></symbol>
<symbol id="i-a-cleaning" viewBox="0 0 24 24"><path d="m5 3 1.5 4L10 8.5 6.5 10 5 14l-1.5-4L0 8.5 3.5 7ZM15 12l1.2 3 2.8 1.2-2.8 1.2L15 20l-1.2-2.6L11 16.2l2.8-1.2Z"/></symbol>
<symbol id="i-a-elevator" viewBox="0 0 24 24"><rect x="4" y="3" width="16" height="18" rx="2"/><path d="m9 9 3-3 3 3M9 15l3 3 3-3M8 12h8"/></symbol>
<symbol id="i-a-wifi" viewBox="0 0 24 24"><path d="M5 12.55a11 11 0 0 1 14.08 0"/><path d="M1.42 9a16 16 0 0 1 21.16 0"/><path d="M8.53 16.11a6 6 0 0 1 6.95 0"/><line x1="12" x2="12.01" y1="20" y2="20"/></symbol>
<symbol id="i-a-sofa" viewBox="0 0 24 24"><path d="M5 11V8a3 3 0 0 1 3-3h8a3 3 0 0 1 3 3v3"/><path d="M5 10a3 3 0 0 0-3 3v5h20v-5a3 3 0 0 0-3-3 2 2 0 0 0-2 2v2H7v-2a2 2 0 0 0-2-2Z"/><path d="M5 18v2m14-2v2"/></symbol>
<symbol id="i-a-waves" viewBox="0 0 24 24"><path d="M2 6c.6.5 1.2 1 2.5 1C7 7 7 5 9.5 5c2.6 0 2.4 2 5 2 2.5 0 2.5-2 5-2 1.3 0 1.9.5 2.5 1"/><path d="M2 12c.6.5 1.2 1 2.5 1 2.5 0 2.5-2 5-2 2.6 0 2.4 2 5 2 2.5 0 2.5-2 5-2 1.3 0 1.9.5 2.5 1"/><path d="M2 18c.6.5 1.2 1 2.5 1 2.5 0 2.5-2 5-2 2.6 0 2.4 2 5 2 2.5 0 2.5-2 5-2 1.3 0 1.9.5 2.5 1"/></symbol>
<symbol id="i-a-dumbbell" viewBox="0 0 24 24"><path d="m6.5 6.5 11 11"/><path d="m21 21-1-1"/><path d="m3 3 1 1"/><path d="m18 22 4-4"/><path d="m2 6 4-4"/></symbol>
<symbol id="i-a-lock" viewBox="0 0 24 24"><rect width="18" height="11" x="3" y="11" rx="2" ry="2"/><path d="M7 11V7a5 5 0 0 1 10 0v4"/></symbol>
<symbol id="i-a-eye" viewBox="0 0 24 24"><path d="M2 12s3.6-7 10-7 10 7 10 7-3.6 7-10 7S2 12 2 12Z"/><circle cx="12" cy="12" r="3"/></symbol>
<symbol id="i-a-clock" viewBox="0 0 24 24"><circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/></symbol>
<symbol id="i-a-calendar" viewBox="0 0 24 24"><rect width="18" height="18" x="3" y="4" rx="2" ry="2"/><line x1="16" x2="16" y1="2" y2="6"/><line x1="8" x2="8" y1="2" y2="6"/><line x1="3" x2="21" y1="10" y2="10"/></symbol>
<symbol id="i-a-tick" viewBox="0 0 24 24"><path d="M20 6 9 17l-5-5"/></symbol>
</defs></svg>"""


# Brand wordmark: plain text (a house/pill logo was tried 1/12 and rejected by the owner).
_WORDMARK = 'TrueNest'


def _ic(name):
    return f'<svg {_ICON_ATTRS}><use href="#i-{name}"/></svg>'


# Amenity icon, same rule as UI.amenityIcon in the mini app: shared codes first,
# then Vietnamese keywords without accents; a free-typed item that matches
# nothing gets the tick.
_AMENITY_CODE_ICON = {
    "pool": "waves", "gym": "dumbbell", "parking": "car", "seaview": "sea",
    "cityview": "city", "balcony": "door", "pet": "paw", "security": "shield",
    "laundry": "laundry", "wifi": "wifi", "kitchen": "kitchen",
    "ac": "snowflake", "cleaning": "cleaning",
}
_AMENITY_WORDS = (
    (("ho boi",), "waves"), (("gym",), "dumbbell"),
    (("dau xe", "do xe"), "car"), (("view bien",), "sea"),
    (("view thanh pho",), "city"), (("ban cong",), "door"),
    (("pet", "thu cung"), "paw"), (("bao ve", "an ninh"), "shield"),
    (("may giat", "giat"), "laundry"), (("wifi", "wi-fi"), "wifi"),
    (("bep",), "kitchen"), (("dieu hoa", "may lanh"), "snowflake"),
    (("don phong",), "cleaning"), (("thang may",), "elevator"),
)


def amenity_icon(label):
    """Sprite icon name (without the i-a- prefix) for one amenity."""
    raw = str(label or "").lower()
    if raw in _AMENITY_CODE_ICON:
        return _AMENITY_CODE_ICON[raw]
    name = unicodedata.normalize("NFD", raw)
    name = "".join(c for c in name if not unicodedata.combining(c))
    name = name.replace("đ", "d")
    for words, icon in _AMENITY_WORDS:
        if any(w in name for w in words):
            return icon
    return "tick"


def _ica(name):
    return f'<svg {_ICON_ATTRS}><use href="#i-a-{name}"/></svg>'


def _insight_badge(insight, lang="vi"):
    if insight.get("insufficient_data"):
        return ('<div class="insight insight-na">'
                f'{_esc(share_text.text(lang, "market_insufficient"))}</div>')
    label = insight["label"]
    pct = insight.get("vs_median_pct", 0)
    cls = "good" if pct < -5 else "fair" if pct <= 5 else "high"
    text = market.insight_badge_text(insight, lang)
    count = insight["count"]
    price_label = share_text.text(lang, "market_price", label=label.lower())
    return (f'<div class="insight insight-{cls}"><b>{_esc(price_label)}</b>'
            f' — {_esc(text or "")}'
            f'<small>{_esc(share_text.market_based_on(lang, count))}</small></div>')


def _status_attr(f):
    return "rented" if f["rented"] else "uncertain" if f["uncertain"] else "open"


def _status_chip(f, lang="vi"):
    """Status chip. «Còn trống» = primary fill; a home free from a future day shows the same chip with that date
    (the existing «availability_dated» words, e.g. «Từ 15/12»); rented / unknown keep their old colours."""
    state = _status_attr(f)
    label = {"rented": share_text.text(lang, "rented_status"),
             "uncertain": share_text.text(lang, "uncertain"),
             "open": share_text.text(lang, "available")}[state]
    cls = {"rented": "chip--rented", "uncertain": "chip--attn", "open": "chip--open"}[state]
    extra = ""
    if state == "open" and f.get("avail_state") == "dated" and f.get("available"):
        label = f["available"]
        extra = ' data-avail="dated"'
    return f'<span class="chip {cls}" data-status="{state}"{extra}>{_esc(label)}</span>'


def _status_pill(f, lang="vi"):
    """Kept name (older callers); the status chip of the B look."""
    return _status_chip(f, lang)


_IMG_FALLBACK = ('onerror="this.src=this.dataset.full;this.removeAttribute(\'data-full\');'
                 'this.onerror=function(){this.remove()}"')


def _img(src, full, alt, w, h, lazy=True, priority=False):
    """One <img>: always the thumbnail URL as src (the original only as the onerror fallback), with
    width/height so the box is reserved before the photo arrives (mau B, 15/11/2026)."""
    attrs = f'src="{_esc(src)}" data-full="{_esc(full)}" alt="{_esc(alt)}" width="{w}" height="{h}"'
    if priority:
        attrs += ' fetchpriority="high"'
    elif lazy:
        attrs += ' loading="lazy"'
    return f'<img {attrs} {_IMG_FALLBACK}>'


# Words only the redesigned (SREDESIGN 07/12) pages need, in the five page languages (vi, en, ko, zh, ru).
# vi texts of contact/call/msg/days are the approved mock words; en/ko/zh/ru are proposals awaiting approval.
_LIST_TEXT = {
    "days_left": ("còn {n} ngày", "{n} days left", "{n}일 남음", "还剩 {n} 天", "осталось дней: {n}"),
    "days_left_l": ("ngày còn lại", "days left", "일 남음", "剩余天数", "дн. осталось"),
    "more_homes": ("Thêm căn khác", "More homes", "다른 집", "更多房源", "Другие варианты"),
    "contact_btn": ("Liên hệ", "Contact", "문의", "联系", "Связаться"),
    "call_sheet": ("Gọi", "Call", "전화", "拨打", "Позвонить"),
    "msg_sheet": ("Nhắn {ch}", "Message on {ch}", "{ch}로 메시지", "通过 {ch} 联系", "Написать в {ch}"),
}
_LANG_INDEX = {"vi": 0, "en": 1, "ko": 2, "zh": 3, "ru": 4}


def _lt(lang, key, **values):
    return _LIST_TEXT[key][_LANG_INDEX.get(lang, 0)].format(**values)


def _price_parts3(f, lang):
    """(number, unit, per) of the rent for the redesigned price: the «VND» mark is drawn by the caller. en/ko/zh glue the
    unit to the number ('15.5M'); vi/ru keep it apart ('15,5' + 'triệu'); the currency sign is dropped for «VND»."""
    if lang in share_text.GLUED_RENT:
        number, _cur = share_text.detail_rent_parts(f["price_num"], f["price_unit"], lang)
        unit = ""
    else:
        number = f["price_num"]
        unit = str(f["price_unit"] or "").replace(share_text.text(lang, "currency_sign"), "").strip()
    return number, unit, share_text.text(lang, "unit_month")


def _price_big(f, lang):
    """Detail price: «VND» small then the number, the unit and «/ tháng» one line below."""
    if not f["price_num"]:
        return f'<span class="noprice" data-price>{_esc(share_text.text(lang, "contact_price"))}</span>'
    number, unit, per = _price_parts3(f, lang)
    return (f'<span class="price" data-price><span class="pn"><i class="cur">VND</i>{_esc(number)}</span>'
            f'<small>{_esc((unit + " " + per).strip())}</small></span>')


def _price_row(f, lang):
    """List-row price: «VND» small, number + unit on one line, «/ tháng» small after it."""
    if not f["price_num"]:
        return f'<span class="noprice" data-price>{_esc(share_text.text(lang, "contact_price"))}</span>'
    number, unit, per = _price_parts3(f, lang)
    return (f'<span class="price price--m" data-price><i class="cur">VND</i>{_esc((number + " " + unit).strip())}'
            f'<small>{_esc(per)}</small></span>')


def _row_card(f, lang="vi"):
    """One home of the many-homes page: surface row, photo left, price, name, one line of facts with icons (v3 .v3-sp),
    status chip. No availability line (the chip carries «Từ dd/mm»)."""
    photos = f["photos"]
    thumb = _img(f["photo_thumbs"][0], photos[0], "", 208, 208) if photos else _ic("home")
    bits = []
    if f["bedrooms"]:
        bed = f["bedrooms"] if f.get("studio") else f'{f["bedrooms"]} {share_text.text(lang, "bedroom_short")}'
        bits.append(f'<span class="v3-sp">{_ic("bed")}{_esc(bed)}</span>')
    if f["area"]:
        bits.append(f'<span class="v3-sp">{_ic("area")}{_esc(f["area"])} m²</span>')
    if f["area_label"]:
        bits.append(f'<span class="v3-sp">{_ic("pin")}{_esc(f["area_label"])}</span>')
    line3 = (share_text.text(lang, "rented_note") if f["rented"] else f.get("distinguishing_line") or "")
    extra = f'<span class="s2-lrow__d">{_esc(line3)}</span>' if line3 else ""      # R2: duplicate homes tell themselves apart
    rented_attr = ' data-rented="1"' if f["rented"] else ''
    return (
        f'<a class="lrow s2-lrow"{rented_attr} href="#can-{f["n"]}" data-go="can-{f["n"]}">'
        f'<span class="lrow__img">{thumb}</span>'
        f'<span class="s2-lrow__bd">{_price_row(f, lang)}'
        f'<span class="s2-lrow__n">{_esc(f["title"])}</span>'
        f'<span class="s2-lrow__l">{"".join(bits)}</span>{extra}'
        f'{_status_chip(f, lang)}</span></a>')


def _tiles(rows):
    """Detail rows in the page's own style: icon box, label, value; empty values are skipped."""
    tiles = [f'<div class="grow"><span class="grow__ic">{_ica(icon[2:]) if icon.startswith("a:") else _ic(icon)}</span>'
             f'<span class="grow__b"><span class="grow__t">{key}</span></span>'
             f'<span class="grow__r">{_esc(value)}</span></div>'
             for icon, key, value in rows if value]
    return "".join(tiles)


def _block(title, rows, nested=False):
    """A titled card of detail rows; no row at all means no card either."""
    tiles = _tiles(rows)
    cls = "detail-segment" if nested else "card-b card-pad--rows"
    return (f'<section class="{cls}"><h3 class="group__t">{title}</h3>{tiles}</section>'
            if tiles else "")


def _spec_tiles(f, nested=False, lang="vi"):
    # 05/12 (owner): always one row of 4 cells (bedrooms, bathrooms, area, furnishing); a missing fact shows "-".
    # SREDESIGN 07/12: one surface block, thin vertical rules between the 4 columns, icons in the button colour.
    items = [(_ic("bed"), share_text.text(lang, "bedrooms"), f["bedrooms"]),
             (_ic("bath"), share_text.text(lang, "bathrooms"), f["bathrooms"]),
             (_ic("area"), share_text.text(lang, "size"), f'{f["area"]} m²' if f["area"] else ""),
             (_ica("sofa"), share_text.text(lang, "furnishing"), f["furnishing"])]
    tiles = "".join(f'<div class="spec">{"" if value else "<i data-miss></i>"}{icon}<span class="spec__v">{_esc(value or "-")}</span>'
                    f'<span class="spec__l">{_esc(label)}</span></div>'
                    for icon, label, value in items)
    return f'<section class="s2-specs"><div class="spec-grid" data-specs>{tiles}</div></section>'


def _info_blocks(f, lang="vi"):
    """Location, rent terms and monthly costs (client-safe fields only).

    The price is already at the top of the page, so it is not repeated here;
    the building is only listed when it is not already the page title.
    """
    building = f["building"]
    if building.casefold() == f["title"].casefold():
        building = ""
    blocks = (
        _block(share_text.text(lang, "location"), [
            ("a:map", share_text.text(lang, "area"), f["area_label"]),
            ("a:building", share_text.text(lang, "building"), building),
            ("a:home", share_text.text(lang, "type"), f["type_text"]),
            ("a:building", f["floor_label"], f["floor"]),     # left the spec grid 05/12
            ("a:compass", share_text.text(lang, "direction"), f["direction"]),
            ("a:eye", share_text.text(lang, "view"), f["view"]),
        ], nested=True)
        + _block(share_text.text(lang, "conditions"), [
            ("a:calendar", share_text.text(lang, "move_in"), f["available"]),
            ("a:lock", share_text.text(lang, "deposit"), f["deposit"]),
            ("a:clock", share_text.text(lang, "min_lease"), f["min_lease"]),
            ("a:paw", share_text.text(lang, "pets"), f["pet"]),
        ], nested=True)
        + _block(share_text.text(lang, "monthly"), [
            ("a:bolt", share_text.text(lang, "electricity"), f["electricity"]),
            ("a:droplet", share_text.text(lang, "water"), f["water"]),
            ("a:receipt", share_text.text(lang, "management"), f["mgmt_fee"]),
        ], nested=True))
    extras = _chips(share_text.text(lang, "amenities"), f["amenities"], "check",
                    amenity_icon, nested=True)
    extras += _chips(share_text.text(lang, "highlights"), f["highlights"], "star",
                     nested=True)
    if f.get("insight") and not f["insight"].get("insufficient_data"):
        extras += (f'<section class="detail-segment card-pad">'
                   f'{_insight_badge(f["insight"], lang)}</section>')
    if f["description"]:
        extras += (f'<section class="detail-segment card-pad"><h3 class="sec__h">'
                   f'{_esc(share_text.text(lang, "description"))}</h3>'
                   f'<p class="desc">{_esc(f["description"])}</p>'
                   f'<button class="more" type="button">'
                   f'{_esc(share_text.text(lang, "more"))}</button></section>')
    return f'<section class="card-b detail-info">{blocks}{extras}</section>' if blocks or extras else ""


def _chips(title, items, icon, per_item=None, nested=False):
    if not items:
        return ""
    chips = "".join(
        f'<li class="chip">{_ica(per_item(x)) if per_item else _ic(icon)}{_esc(x)}</li>'
        for x in items)
    cls = "detail-segment card-pad" if nested else "card-b card-pad"
    return (f'<section class="{cls}"><h3 class="sec__h">{title}</h3>'
            f'<ul class="chips chips-{icon}">{chips}</ul></section>')


def _contact_methods(broker, lang):
    """Every way the page shows to reach the broker: [{'ch','href','icon','text','sub','qr'}]. Phone first (tel: link, when a
    number is shown), then Telegram, Zalo, WhatsApp. PHONEGATE (visible=False) hands over an empty list."""
    bname, bphone, bzalo, *rest = broker
    extras = rest[0] if rest else []           # CONTACTSET: WhatsApp / Telegram the broker chose to show (db.broker_contacts)
    phone_digits = re.sub(r"[^0-9+]", "", bphone or "")
    zalo_digits = re.sub(r"[^0-9]", "", bzalo or "")
    names = {"telegram": "Telegram", "zalo": share_text.text(lang, "r_zalo"), "whatsapp": "WhatsApp"}
    icons = {"zalo": "chat", "whatsapp": "wa", "telegram": "send"}
    found = {}
    if zalo_digits:
        found["zalo"] = {"href": f"https://zalo.me/{zalo_digits}", "qr": ""}
    for item in extras:
        found[item["channel"]] = {"href": item["href"], "qr": item.get("qr") or "",
                                  "label": item.get("label")}
    out = []
    if phone_digits:
        out.append({"ch": "phone", "href": f"tel:{phone_digits}", "icon": "phone",
                    "text": _lt(lang, "call_sheet"), "sub": bphone, "qr": ""})
    # 01/12: a channel the broker does not have is simply absent; order stays Telegram, Zalo, WhatsApp.
    for ch in ("telegram", "zalo", "whatsapp"):
        if ch in found:
            out.append({"ch": ch, "href": found[ch]["href"], "icon": icons[ch],
                        "text": _lt(lang, "msg_sheet", ch=names[ch]), "sub": "", "qr": found[ch]["qr"]})
    return out


def _broker_card(broker, lang="vi", line_key=None, book_lid=None):
    """Broker block of the detail (SREDESIGN 07/12): one surface row: avatar, name, number (when shown), round button.
    More than one way to reach him: one round «Liên hệ» button that opens a bottom sheet listing each way (icon row + ›);
    exactly one: that way's own round button opens it at once; none (PHONEGATE): name only. Every tap that opens a way
    carries data-contact so the page script logs it (POST /s/<token>/contact -> handle_contact_click)."""
    bname = broker[0]
    initial = (bname.strip()[:1] or "T").upper()
    methods = _contact_methods(broker, lang)
    phone = next((m for m in methods if m["ch"] == "phone"), None)
    phone_line = f'<div class="broker-b__phone">{_esc(phone["sub"])}</div>' if phone else ""
    qr_dialog = ""
    qr_item = next((m for m in methods if m["ch"] == "zalo" and m["qr"]), None)
    if qr_item:
        # CONTACTSET 30/11: the broker uploaded a Zalo QR, so the Zalo way opens a frame with the code (and the link).
        qr_dialog = (f'<div class="zqr" data-zqr hidden role="dialog" aria-modal="true" aria-label="{_esc(share_text.text(lang, "r_zalo_qr"))}">'
                     f'<div class="zqr__box"><img src="{_esc(qr_item["qr"])}" alt="{_esc(share_text.text(lang, "r_zalo_qr"))}" '
                     f'class="zqr__img"><p class="zqr__t">{_esc(share_text.text(lang, "r_zalo_qr"))}</p>'
                     f'<a class="chip chip--blue" data-contact="zalo" href="{_esc(qr_item["href"])}" rel="noopener">'
                     f'{_ic("chat")}{_esc(share_text.text(lang, "r_zalo_qr_link"))}</a>'
                     f'<button type="button" class="chip" data-zqr-close>{_esc(share_text.text(lang, "r_zalo_qr_close"))}</button></div></div>')

    def way(m, cls, inner, label):
        if m["qr"]:
            return (f'<button type="button" class="{cls}" data-contact="{m["ch"]}" data-zalo-qr '
                    f'aria-label="{_esc(label)}">{inner}</button>')
        extra = ' data-action="call"' if m["ch"] == "phone" else ' rel="noopener"'
        return (f'<a class="{cls}" data-contact="{m["ch"]}"{extra} href="{_esc(m["href"])}" '
                f'aria-label="{_esc(label)}">{inner}</a>')

    action = sheet = ""
    if len(methods) == 1:
        m = methods[0]
        action = way(m, "s2-rb", _ic(m["icon"]), m["text"] + (" " + m["sub"] if m["sub"] else ""))
    elif len(methods) > 1:
        title = f'{_lt(lang, "contact_btn")} {bname}'
        action = (f'<button type="button" class="s2-rb" data-sheet-open aria-haspopup="dialog" '
                  f'aria-label="{_esc(_lt(lang, "contact_btn"))}">{_ic("chat")}</button>')
        rows = "".join(
            way(m, "s2-sheet__r",
                f'{_ic(m["icon"])}<span class="s2-sheet__g">{_esc(m["text"])}'
                f'{("<small>" + _esc(m["sub"]) + "</small>") if m["sub"] else ""}</span>{_ic("chevron")}', m["text"])
            for m in methods)
        sheet = (f'<div class="s2-ovl" data-sheet-close hidden></div>'
                 f'<div class="s2-sheet" data-sheet role="dialog" aria-modal="true" aria-label="{_esc(title)}" hidden>'
                 f'<div class="s2-sheet__grab" data-sheet-grab></div>'
                 f'<div class="s2-sheet__t">{_esc(title)}</div>{rows}</div>')
    return (f'<section class="s2-broker" data-broker-card><span class="avatar">{_esc(initial)}</span>'
            f'<div class="broker-b__t"><b>{_esc(bname)}</b>{phone_line}</div>{action}{sheet}{qr_dialog}</section>')


def _picked_block(broker, lang, days):
    """Many-homes page: surface block with the broker's avatar, name, the «picked these homes for you» line and, when the
    link expires, a count box (days left, big number + small word). days=None (no expiry): no count box."""
    bname = broker[0]
    initial = (bname.strip()[:1] or "T").upper()
    count = (f'<span class="s2-mb__cnt" data-expires><span class="n">{days}</span>'
             f'<small>{_esc(_lt(lang, "days_left_l"))}</small></span>' if days is not None else "")
    return (f'<section class="s2-mb"><span class="avatar">{_esc(initial)}</span>'
            f'<span class="s2-mb__t"><b>{_esc(bname)}</b>{_esc(share_text.text(lang, "r_broker_picked"))}</span>'
            f'{count}</section>')


def _day_label(day, lang):
    import datetime
    d = datetime.date.fromisoformat(day)
    return f"{share_text.weekday_short(lang, d.weekday())} {d.day:02d}/{d.month:02d}"


def _booking_form(f, lang="vi", nested=False, client_pronoun="bạn"):
    """Three quick days plus the shared calendar; all seven slot groups stay in the form."""
    from db import viewing_bands
    k, lid = f["n"], _esc(f["id"])
    choices = viewing_bands.band_choices()
    default = next((c["date"] for c in choices if any(b["ok"] for b in c["bands"])), "")
    day_chips, groups = [], []
    quick_names = ("r_day_today", "r_day_tomorrow", "r_day_after")
    for index, c in enumerate(choices):
        usable = any(b["ok"] for b in c["bands"])
        picked = c["date"] == default
        sel_cls = " chip--sel" if picked else ""
        pressed = "true" if picked else "false"
        off = "" if usable else ' disabled aria-disabled="true"'
        if index < 3:
            short = c["date"][8:10] + "/" + c["date"][5:7]
            day_chips.append(
                f'<button type="button" class="chip{sel_cls}" data-day="{c["date"]}"'
                f' aria-pressed="{pressed}"{off}>{_esc(share_text.text(lang, quick_names[index]))}'
                f'<small>{short}</small></button>')
        slots = []
        for b in c["bands"]:
            name = share_text.text(lang, "r_band_" + b["band"])
            if b["ok"]:
                label = f'{name} · {share_text.text(lang, "r_band_from", hour=b["first_hour"])}'
                state = f' data-from="{b["first_hour"]}"'
            else:
                label, state = name, ' disabled aria-disabled="true"'
            slots.append(f'<button type="button" class="slot" data-band="{b["band"]}" data-day="{c["date"]}"'
                         f' data-label="{_esc(name)}" aria-pressed="false"{state}>{_esc(label)}</button>')
        hide = "" if picked else " hidden"
        groups.append(f'<div class="slots" data-slots-for="{c["date"]}"{hide}>{"".join(slots)}</div>')
    t = lambda key, **kw: _esc(share_text.text(lang, key, **kw))
    usable_days = [c["date"] for c in choices if any(b["ok"] for b in c["bands"])]
    picker_labels = {
        "title": share_text.text(lang, "dpk_title"), "close": share_text.text(lang, "dpk_close"),
        "prev": share_text.text(lang, "dpk_prev"), "next": share_text.text(lang, "dpk_next"),
        "today": share_text.text(lang, "dpk_today"),
        "weekdays": [share_text.weekday_short(lang, i) for i in range(7)],
        "months": [share_text.text(lang, f"dpk_month_{i}") for i in range(1, 13)],
    }
    picker_json = _esc(json.dumps(picker_labels, ensure_ascii=False))
    phone_note = f'<p class="meta" data-phone-note>{t("phone_note")}</p>' if t("phone_note") else ""
    cls = "detail-segment card-pad" if nested else "card-b card-pad"
    name_value = f' value="{_esc(f["prefill_name"])}"' if f.get("prefill_name") else ""
    return f'''<section class="{cls}" id="book-{k}">
      <div class="sec__h"><span>{t("book")}</span><small>{t("r_vn_time")}</small></div>
      <form data-form="book" data-listing="{lid}" data-today="{choices[0]["date"]}" data-last="{choices[-1]["date"]}"
        data-usable-days="{','.join(usable_days)}" data-picker-labels="{picker_json}" novalidate>
        <div data-fields>
          <div class="chips">{"".join(day_chips)}<button type="button" class="chip" data-day-more
            data-label="{t('r_day_other')}" aria-pressed="false">{t('r_day_other')}</button></div>
          {"".join(groups)}
          <small class="field-error" data-error="band"></small>
          <p class="meta" style="margin-top:8px">{t("r_band_hint")}</p>
          <div class="sec__h" style="margin-top:16px"><span>{t("r_your_details")}</span></div>
          <label class="field"><input name="name" placeholder="{t("name", client_pronoun=client_pronoun)}"{name_value} required maxlength="80" autocomplete="name"><small class="field-error" data-error="name"></small></label>
          <label class="field"><input name="phone" placeholder="{t("phone")}" required maxlength="32" inputmode="tel" autocomplete="tel"><small class="field-error" data-error="phone"></small></label>
          {phone_note}
          <div class="sec__h sec__h--gap"><span>{t("r_contact_via")}</span></div>
          <div class="chips" data-channels role="radiogroup">{"".join(
              f'<button type="button" class="chip" data-channel="{ch}"'
              f' role="radio" aria-checked="false">{t("r_ch_" + ch)}</button>'
              for ch in share_db.CONTACT_CHANNELS)}</div>
          <small class="field-error" data-error="contact_channel"></small>
          <label class="field"><textarea name="note" placeholder="{t("note")}" rows="2" maxlength="300"></textarea></label>
          <label class="field field--check"><input type="checkbox" name="consent" value="1"> <span>{_consent_words(lang)}</span></label>
          <small class="field-error" data-error="consent"></small>
          <button type="submit" class="btn btn--block">{t("send")}</button>
          <div class="form-msg" role="status"></div>
        </div>
        <div class="sent" data-state="sent" hidden>
          <div class="sent__ic">{_ic("check")}</div>
          <h2>{t("r_sent_title")}</h2>
          <p class="sent__sum"><span data-slot="day"></span> · <span data-slot="band"></span></p>
          <p>{t("r_sent_body")}</p>
        </div>
        <div class="errbox" data-state="error" hidden>
          <div class="errbox__ic">{_ic("alert")}</div>
          <h2>{t("r_net_title")}</h2><p>{t("r_net_body")}</p>
          <button type="button" class="btn btn--sub" data-action="retry">{t("r_retry")}</button>
        </div>
      </form>
    </section>'''


def _report_form(f, lang="vi", nested=False):
    k, lid = f["n"], _esc(f["id"])
    t = lambda key, **kw: _esc(share_text.text(lang, key, **kw))
    radios = "".join(
        f'<label class="grow"><span class="grow__b"><span class="grow__t">{t(reason)}</span></span>'
        f'<input type="radio" name="rr-{k}" value="{reason}"></label>'
        for reason in share_db.REPORT_REASONS)
    cls = "detail-segment" if nested else "card-b card-pad--rows"
    return f'''<section class="{cls}"><button type="button" class="grow" data-report-open="{k}">
        <span class="grow__ic">{_ic("flag")}</span>
        <span class="grow__b"><span class="grow__t">{t("report")}</span><span class="grow__s">{t("r_report_sub")}</span></span>
        <span class="grow__r">{_ic("chevron")}</span></button></section>
      <section class="{cls}" id="report-{k}" hidden>
        <form data-form="report" data-listing="{lid}" novalidate>
          <h3 class="group__t">{t("report_title")}</h3>
          <div data-fields>{radios}
            <div style="padding:8px 14px 10px"><button type="submit" class="btn btn--block" style="margin-top:4px">{t("send_report")}</button>
            <div class="form-msg" role="status"></div></div>
          </div>
          <div class="sent" data-state="sent" hidden><div class="sent__ic">{_ic("check")}</div><p>{t("report_thanks")}</p></div>
          <div class="errbox" data-state="error" hidden>
            <div class="errbox__ic">{_ic("alert")}</div><h2>{t("r_net_title")}</h2><p>{t("r_net_body")}</p>
            <button type="button" class="btn btn--sub" data-action="retry">{t("r_retry")}</button>
          </div>
        </form>
      </section>'''


def _gallery(f, total, lang="vi"):
    """Big photo (4:3, 24px corners) with the status chip on its top-left and, over its bottom edge, a strip of small photos
    (the one in view: full brightness + thin white ring; the rest dimmed). A single photo: no strip."""
    photos = f["photos"]
    chip = f'<span class="s2-ph__chip">{_status_chip(f, lang)}</span>'
    if not photos:
        return f'<div class="s2-ph" data-gallery><div class="gal-ph">{_ic("home")}</div>{chip}</div>'
    imgs = []
    for i, u in enumerate(photos, 1):
        first_only = i == 1 and total == 1
        alt = share_text.text(lang, "image", i=i, title=f["title"])
        imgs.append(_img(f["photo_thumbs"][i - 1], u, alt, 480, 360,
                         lazy=not first_only, priority=first_only))
    strip = ""
    if len(photos) > 1:
        word = share_text.text(lang, "r_gallery")
        def thumb(i):
            cur = ' aria-current="true"' if i == 1 else ""
            return (f'<button type="button" class="gal-t" data-i="{i - 1}" aria-label="{_esc(word)} {i}/{len(photos)}"{cur}>'
                    f'<img src="{_esc(f["photo_thumbs"][i - 1])}" alt="" width="56" height="40" loading="lazy"></button>')
        thumbs = "".join(thumb(i) for i in range(1, len(photos) + 1))
        strip = f'<div class="gal-strip" role="group" aria-label="{_esc(word)}">{thumbs}</div>'
    return f'<div class="s2-ph" data-gallery><div class="gal">{"".join(imgs)}</div>{chip}{strip}</div>'


def _detail(f, total, lang="vi", broker=("", "", ""), client_pronoun="bạn"):
    k = f["n"]
    gallery = _gallery(f, total, lang)

    warning = ""
    if f["uncertain"]:
        warning = (f'<div class="avail-warn">'
                   f'{_esc(share_text.text(lang, "uncertain_warning"))}</div>')

    price = _price_big(f, lang)

    loc = (f'<div class="meta">{_esc(f["area_label"])}, '
           f'{_esc(share_text.text(lang, "city"))}</div>'
           if f["area_label"] else "")

    public_map = f.get("map")
    map_block = ""
    if public_map:
        map_block = (
            f'<section class="card-b card-pad map-block map-level-{_esc(public_map["level"])}" data-map-level="{_esc(public_map["level"])}"><div class="map-media">'
            f'<picture><source media="(prefers-color-scheme: dark)" srcset="{_esc(public_map["url_dark"])}">'
            f'<img class="map" src="{_esc(public_map["url"])}" width="600" height="300" alt="" loading="lazy" '
            'onerror="this.closest(\'.map-block\').remove()">'
            '</picture>'
            f'<b class="map-chip">{_esc(public_map["label"])}</b>'
            '</div>'
            f'<a href="{_esc(public_map["maps_url"])}" target="_blank" rel="noopener noreferrer">'
            f'{_esc(share_text.text(lang, "open_maps"))}</a></section>')

    notes = ""
    if f.get("pet_note"):
        notes += f'<p class="meta" data-pet-note>{_esc(f["pet_note"])}</p>'
    if f.get("fit_note"):
        notes += f'<p class="meta" data-fit-note>{_esc(f["fit_note"])}</p>'
    head = (f'<article class="s2-d" data-card>{gallery}'
            f'<div class="s2-row" data-q="main"><div class="s2-nm"><h1 class="title">{_esc(f["title"])}</h1>{loc}</div>'
            f'<div class="s2-pr">{price}</div></div>'
            f'{warning}{notes}{_spec_tiles(f, nested=True, lang=lang)}</article>')
    if f["rented"]:
        tail = (f'<section class="card-b detail-actions"><section class="detail-segment card-pad">'
                f'<p class="meta">{_esc(share_text.text(lang, "rented_note"))}</p></section>'
                f'{_report_form(f, lang, nested=True)}</section>')
    else:
        tail = (f'<section class="card-b detail-actions">'
                f'{_booking_form(f, lang, nested=True, client_pronoun=client_pronoun)}'
                f'{_report_form(f, lang, nested=True)}</section>')
        # SNOBAR 07/12 (Khanh: "Sao có 2 nút vậy? Vậy bỏ nút ở đáy đi"): no pinned bar; the in-page form's
        # «Gửi yêu cầu» is the only way to book.
    return f"""
    <section class="detail" id="detail-{k}">
      {head}
      {_broker_card(broker, lang)}
      {map_block}
      {_info_blocks(f, lang)}
      {tail}
    </section>"""


def _consent_words(lang):
    """Consent sentence with the policy name inside it as the link (Khanh 07/12: no repeated policy link after it)."""
    label, phrase = share_text.text(lang, "consent_label"), share_text.text(lang, "consent_link")
    link = f'<a href="/legal/privacy?lang={_esc(lang)}" target="_blank" rel="noopener">{_esc(phrase)}</a>'
    if phrase and phrase in label:
        before, after = label.split(phrase, 1)
        return f"{_esc(before)}{link}{_esc(after)}"
    return f"{_esc(label)} {link}"


def _rented_card(f, broker, lang="vi"):
    """Single rented listing: a status card with how to reach the broker; no bar, no form."""
    photos = f["photos"]
    img = (_img(f["photo_thumbs"][0], photos[0], "", 480, 320, lazy=False)
           if photos else _ic("home"))
    return (f'<article class="card-b" data-card><div class="rented__img">{img}'
            f'<span class="hero__badge chip chip--rented" data-status="rented">'
            f'{_esc(share_text.text(lang, "rented_status"))}</span></div>'
            f'<div class="st"><div class="st__ic">{_ic("home")}</div>'
            f'<h2>{_esc(f["title"])}</h2><p>{_esc(share_text.text(lang, "rented_note"))}</p></div></article>'
            f'{_broker_card(broker, lang)}')


def _compare_table(facts, lang="vi", links=None):
    """links (the /m/ compare, BROKERKHO-COMPARE 04/12): one detail URL per home; a column head opens that page instead
    of switching to the in-page detail view of /s/."""
    def best_indices(raw_key, largest=False):
        available = [(i, f["p"].get(raw_key)) for i, f in enumerate(facts) if not f["rented"]]
        available = [(i, value) for i, value in available if value not in (None, "")]
        if len(available) < 2:
            return set()
        best = (max if largest else min)(value for _, value in available)
        return {i for i, value in available if value == best}

    best_price = best_indices("price_vnd")
    best_area = best_indices("area_m2", largest=True)

    def row(label, key, num=False, best_kind=None, best=None):
        vals = [f[key] for f in facts]
        if not any(vals):
            return ""
        cells = ""
        for i, value in enumerate(vals):
            cls = ' class="num"' if num else ""
            best_attr = f' data-best="{best_kind}"' if best_kind and i in best else ""
            cells += f'<td{cls}{best_attr}>{_esc(value) if value else "—"}</td>'
        return f"<tr><th>{label}</th>{cells}</tr>"

    def compare_head(f):
        image = (_img(f["photo_thumbs"][0], f["photos"][0], "", 144, 144).replace(
            "<img ", '<img class="cmp-thumb" ', 1) if f["photos"] else "")
        rented = (f'<span class="chip chip--rented" data-status="rented">'
                  f'{_esc(share_text.text(lang, "rented_status"))}</span>'
                  if f["rented"] else "")
        go = (f'href="{_esc(links[f["n"] - 1])}"' if links else f'href="#can-{f["n"]}" data-go="can-{f["n"]}"')
        return (f'<th><a {go}>'
                f'{image}{_esc(f["title"])}</a>{rented}'
                f'<small>{_esc(f["area_label"])}</small></th>')
    head = "".join(compare_head(f) for f in facts)
    for f in facts:
        f["price_cell"] = share_text.rent_cluster(f["price_num"], f["price_unit"], lang) if f["price_num"] else ""
        f["area_cell"] = f'{f["area"]} m²' if f["area"] else ""
    labels = {key: share_text.text(lang, key) for key in (
        "rent", "bedrooms", "bathrooms", "size", "floor", "direction_compare", "view",
        "furnishing", "area", "type", "move_in", "deposit", "min_lease", "pets",
        "electricity", "water", "management")}
    rows = "".join([
        row(labels["rent"], "price_cell", num=True, best_kind="price", best=best_price),
        row(labels["bedrooms"], "bedrooms"),
        row(labels["bathrooms"], "bathrooms"),
        row(labels["size"], "area_cell", best_kind="area", best=best_area),
            row(labels["floor"], "floor"), row(labels["direction_compare"], "direction"),
        row(labels["view"], "view"), row(labels["furnishing"], "furnishing"),
        row(labels["area"], "area_label"), row(labels["type"], "type_text"),
        row(labels["move_in"], "available"), row(labels["deposit"], "deposit"),
        row(labels["min_lease"], "min_lease"), row(labels["pets"], "pet"),
        row(labels["electricity"], "electricity"), row(labels["water"], "water"),
        row(labels["management"], "mgmt_fee"),
    ])
    return (f'<section class="card-b cmp" data-card><h2>{_esc(share_text.text(lang, "compare"))}</h2>'
            f'<p class="hint">{_esc(share_text.text(lang, "compare_hint"))}</p>'
            f'<div class="cmpw"><table><thead><tr><th></th>{head}</tr></thead>'
            f'<tbody>{rows}</tbody></table></div>'
            f'<div class="cmplegend" data-best-legend><i></i>'
            f'<span>{_esc(share_text.text(lang, "best_legend"))}</span></div></section>')


SCHEME_JS = """(function(){try{var m=window.matchMedia('(prefers-color-scheme: light)');var r=document.documentElement;
function s(e){r.setAttribute('data-scheme',e.matches?'light':'dark');}
s(m);if(m.addEventListener){m.addEventListener('change',s);}else if(m.addListener){m.addListener(s);}}catch(e){}})();"""

PAGE_JS = """
var app=document.querySelector('.rt-app');
var shareToken=app.dataset.token;
var sharePath=app.hasAttribute('data-path')?app.getAttribute('data-path'):'/s/'+encodeURIComponent(shareToken);
function msg(key){return app.getAttribute('data-m-'+key)||'';}
function done(p){
  return p.then(function(r){return r.json().then(function(j){return {s:r.status,j:j};},function(){return {s:r.status,j:{}};});});
}
function platformInitData(){
  try{
    var webApp=window.Telegram&&window.Telegram.WebApp;
    return webApp&&typeof webApp.initData==='string'?webApp.initData:'';
  }catch(e){return '';}
}
function postBook(body){
  var headers={'Content-Type':'application/json'};
  var initData=platformInitData();
  if(initData){headers['X-Telegram-Init-Data']=initData;}
  return done(fetch(sharePath + '/book',{method:'POST',headers:headers,body:JSON.stringify(body)}));
}
function postReport(body){
  return done(fetch(sharePath + '/report',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)}));
}
function postStatus(body){return done(fetch(sharePath+'/booking-status',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)}));}
function postCancel(body){return done(fetch(sharePath+'/booking-cancel',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)}));}
/* CONTACTSET: a tap on a contact button (call, Zalo, WhatsApp, Telegram) leaves one row in the broker's contact log; the link still opens at once. */
document.addEventListener('click',function(e){
var a=e.target.closest&&e.target.closest('[data-contact]'); if(!a||!sharePath) return;
var v=a.closest('.view')||document.querySelector('.view:not([hidden])'), f=v&&v.querySelector('[data-listing]');
var raw=JSON.stringify({channel:a.getAttribute('data-contact'),listing_id:(f&&f.getAttribute('data-listing'))||''});
try{ if(!(navigator.sendBeacon&&navigator.sendBeacon(sharePath+'/contact',new Blob([raw],{type:'application/json'})))) fetch(sharePath+'/contact',{method:'POST',headers:{'Content-Type':'application/json'},body:raw,keepalive:true}); }catch(_){}
},true);
/* CONTACTSET 30/11: the Zalo chip opens the QR frame; the frame closes on the button, a tap outside, or Escape. */
document.addEventListener('click',function(e){
var t=e.target; if(!t||!t.closest) return;
var open=t.closest('[data-zalo-qr]');
if(open){var card=open.closest('[data-broker-card]'); var d=card&&card.querySelector('[data-zqr]'); if(d){d.hidden=false;} return;}
var box=t.closest('[data-zqr]');
if(box&&(t.closest('[data-zqr-close]')||t===box)){box.hidden=true;}
});
document.addEventListener('keydown',function(e){
if(e.key!=='Escape') return;
var all=document.querySelectorAll('[data-zqr]'); for(var i=0;i<all.length;i++){all[i].hidden=true;}
closeSheets();
});
/* SREDESIGN 07/12: the contact bottom sheet (broker has more than one way): opens on the round button, closes on the dimmed
   backdrop, on Escape, on a swipe down, or when a way is chosen. */
function closeSheets(){
var a=document.querySelectorAll('[data-sheet],[data-sheet-close]'); for(var i=0;i<a.length;i++){a[i].hidden=true;}
}
document.addEventListener('click',function(e){
var t=e.target; if(!t||!t.closest) return;
var op=t.closest('[data-sheet-open]');
if(op){var card=op.closest('[data-broker-card]'); if(card){var x=card.querySelectorAll('[data-sheet],[data-sheet-close]'); for(var i=0;i<x.length;i++){x[i].hidden=false;}} return;}
if(t.closest('[data-sheet-close]')){closeSheets(); return;}
if(t.closest('[data-sheet] [data-contact]')){setTimeout(closeSheets,150);}
});
(function(){
var y0=null;
document.addEventListener('touchstart',function(e){var s=e.target.closest&&e.target.closest('[data-sheet]'); y0=s&&e.touches.length===1?e.touches[0].clientY:null;},{passive:true});
document.addEventListener('touchend',function(e){
if(y0===null) return;
var dy=(e.changedTouches[0]||{}).clientY-y0; y0=null;
if(dy>48){closeSheets();}
},{passive:true});
})();
var bookStore={
  key:'tn_bk_'+shareToken,
  read:function(){try{return JSON.parse(localStorage.getItem(this.key)||'[]');}catch(e){return [];}},
  write:function(items){try{localStorage.setItem(this.key,JSON.stringify(items.slice(0,20)));}catch(e){}},
  add:function(l,c){var a=this.read().filter(function(x){return x.c!==c;});a.unshift({l:l,c:c,t:Date.now()});this.write(a);}
};
function bkHost(l){
  var forms=document.querySelectorAll('[data-form="book"]');
  for(var i=0;i<forms.length;i++){
    if(forms[i].dataset.listing!==l){continue;}
    var sec=forms[i].closest('section');
    if(!sec){return null;}
    var h=sec.previousElementSibling;
    if(h&&h.hasAttribute('data-bk-host')){return h;}
    h=document.createElement('div');h.setAttribute('data-bk-host','');h.hidden=true;
    sec.parentNode.insertBefore(h,sec);
    return h;
  }
  return null;
}
/* Hide the booking form of one listing while a pending/confirmed booking exists. */
function bkVis(l,hide){
  var forms=document.querySelectorAll('[data-form="book"]');
  for(var i=0;i<forms.length;i++){
    var form=forms[i];
    if(form.dataset.listing!==l){continue;}
    var sec=form.closest('section');
    if(!sec){continue;}
    var was=sec.hidden;sec.hidden=hide;
    if(was&&!hide){setState(form,'fields');}
  }
}
function bkForget(x){
  bookStore.write(bookStore.read().filter(function(y){return y.c!==x.c;}));
  var h=bkHost(x.l);if(h){h.textContent='';h.hidden=true;}
  bkVis(x.l,false);
}
function bkEl(tag,cls,text){var e=document.createElement(tag);if(cls){e.className=cls;}if(text){e.textContent=text;}return e;}
function bkCallHref(){
  var a=document.querySelector('a[data-action="call"][href^="tel:"]')||document.querySelector('[data-broker-card] a[href^="tel:"]');
  return a?a.getAttribute('href'):'';
}
function bkDraw(x,mode,r){
  var host=bkHost(x.l);if(!host){return;}
  host.textContent='';host.hidden=false;
  bkVis(x.l,mode==='ok'&&(r.state==='pending'||(r.state==='confirmed'&&r.can_cancel!==false&&!x.late)));
  var card=bkEl('section','card-b card-pad bk-card');
  card.setAttribute('data-bk-card',mode==='ok'?r.state:mode);
  card.setAttribute('role','status');
  if(mode==='loading'){
    card.appendChild(bkEl('p','meta',msg('loading')));
  }else if(mode==='error'){
    card.appendChild(bkEl('p','bk-card__t',msg('net-title')));
    var rb=bkEl('button','btn btn--sub bk-card__btn',msg('retry'));rb.type='button';rb.setAttribute('data-bk-retry','');
    card.appendChild(rb);
  }else{
    card.appendChild(bkEl('p','bk-card__t',r.text||''));
    if(x.ask&&r.can_cancel){
      var ask=bkEl('p','meta',msg('cancel-confirm'));ask.setAttribute('data-cancel-confirm','');card.appendChild(ask);
      var row=bkEl('div','bk-card__row');
      var yes=bkEl('button','btn bk-card__btn bk-card__btn--bad',msg('cancel'));yes.type='button';yes.setAttribute('data-bk-cancel-yes','');
      var no=bkEl('button','btn btn--sub bk-card__btn',msg('keep'));no.type='button';no.setAttribute('data-bk-cancel-no','');
      row.appendChild(yes);row.appendChild(no);card.appendChild(row);
    }else{
      if(x.late){card.appendChild(bkEl('p','meta bk-card__late',msg('cancel-too-late')));}
      if(r.show_call&&r.state!=='cancelled'){
        var href=bkCallHref();
        if(href){
          var ca=bkEl('a','btn btn--sub bk-card__btn',r.call_hint||'');ca.setAttribute('href',href);ca.setAttribute('data-bk-call','');
          card.appendChild(ca);
        }else if(r.call_hint){card.appendChild(bkEl('p','meta',r.call_hint));}
      }
      if(r.can_cancel&&!x.late){
        var cb=bkEl('button','btn btn--sub bk-card__btn',msg('cancel'));cb.type='button';cb.setAttribute('data-bk-cancel','');
        card.appendChild(cb);
      }
    }
  }
  host.appendChild(card);
  host._bk={x:x,r:r,mode:mode};
}
function bkLoad(x,quiet){
  var host=bkHost(x.l);
  if(!quiet||!host||!host.firstChild){bkDraw(x,'loading');}
  postStatus({code:x.c,lang:document.documentElement.lang}).then(function(r){
    if(r.s===200){bkDraw(x,'ok',r.j);}
    else if(r.s===404||r.s===401){bkForget(x);}
    else{bkDraw(x,'error');}
  },function(){bkDraw(x,'error');});
}
function bkCancel(x){
  postCancel({code:x.c,lang:document.documentElement.lang}).then(function(r){
    if(r.s===200){bkDraw(x,'ok',r.j);}
    else if(r.s===409){
      postStatus({code:x.c,lang:document.documentElement.lang}).then(function(s){
        var j=s.s===200?s.j:{state:'confirmed',text:'',show_call:false};
        x.late=true;bkDraw(x,'ok',Object.assign({},j,{can_cancel:false}));
      },function(){x.late=true;bkDraw(x,'ok',{state:'confirmed',text:'',show_call:false,can_cancel:false});});
    }
    else if(r.s===404||r.s===401){bkForget(x);}
    else{bkDraw(x,'error');}
  },function(){bkDraw(x,'error');});
}
function refreshBookings(quiet){
  var seen={};
  bookStore.read().forEach(function(x){
    if(seen[x.l]){return;}
    seen[x.l]=1;bkLoad(x,quiet);
  });
}
function setState(form,which){
  var fields=form.querySelector('[data-fields]');
  var sent=form.querySelector('[data-state="sent"]');
  var err=form.querySelector('[data-state="error"]');
  if(fields){fields.hidden=which!=='fields';}
  if(sent){sent.hidden=which!=='sent';}
  if(err){err.hidden=which!=='error';}
}
function failText(r){return (r.j&&r.j.message)||msg('failed');}
function clearBandError(form){var be=form.querySelector('[data-error="band"]');if(be){be.textContent='';}}
function pickDay(form,day){
  clearBandError(form);
  form.querySelectorAll('[data-day]:not([data-band])').forEach(function(c){
    var on=c.dataset.day===day;c.setAttribute('aria-pressed',on?'true':'false');c.classList.toggle('chip--sel',on);
  });
  var more=form.querySelector('[data-day-more]'),quick=form.querySelector('[data-day="'+day+'"]:not([data-band])');
  if(more){var other=!quick;more.setAttribute('aria-pressed',other?'true':'false');more.classList.toggle('chip--sel',other);more.textContent=more.dataset.label+(other?' '+day.slice(8,10)+'/'+day.slice(5,7):'');}
  form.querySelectorAll('[data-slots-for]').forEach(function(g){g.hidden=g.dataset.slotsFor!==day;});
  form.querySelectorAll('[data-band]').forEach(function(b){b.setAttribute('aria-pressed','false');});
}
function pickChannel(form,btn){
  form.querySelectorAll('[data-channel]').forEach(function(c){
    var on=c===btn;c.setAttribute('aria-checked',on?'true':'false');c.classList.toggle('chip--sel',on);
  });
}
function pickBand(form,btn){
  clearBandError(form);
  form.querySelectorAll('[data-band]').forEach(function(b){b.setAttribute('aria-pressed',b===btn?'true':'false');});
}
function submitBooking(form){
  var out=form.querySelector('.form-msg');
  var fd=new FormData(form);
  var phone=(fd.get('phone')||'').replace(/[^0-9+]/g,'');
  form.querySelectorAll('.field-error').forEach(function(x){x.textContent='';});
  out.className='form-msg';out.textContent='';
  if(!(fd.get('name')||'').trim()){form.querySelector('[data-error="name"]').textContent=msg('name');return;}
  if(phone.replace(/[^0-9]/g,'').length<8){form.querySelector('[data-error="phone"]').textContent=msg('phone');return;}
  var ch=form.querySelector('[data-channel][aria-checked="true"]');
  var body={listing_id:form.dataset.listing,name:fd.get('name'),phone:fd.get('phone'),note:fd.get('note'),contact_channel:ch?ch.dataset.channel:'',lang:document.documentElement.lang,consent:true};
  var band=form.querySelector('[data-band][aria-pressed="true"]');
  var lack=false;
  if(!band){var be=form.querySelector('[data-error="band"]');if(be){be.textContent=msg('band');}lack=true;}
  if(!ch){form.querySelector('[data-error="contact_channel"]').textContent=msg('channel_required');lack=true;}
  var consent=form.querySelector('input[name="consent"]');
  if(!consent||!consent.checked){form.querySelector('[data-error="consent"]').textContent=msg('consent_required');lack=true;}
  if(lack){return;}
  if(band){body.preferred_date=band.dataset.day;body.band=band.dataset.band;}
  out.textContent=msg('sending');
  postBook(body).then(function(r){
    if(r.s===200){
      if(r.j&&r.j.booking_code){bookStore.add(form.dataset.listing,r.j.booking_code);refreshBookings(true);}
      var d=form.querySelector('[data-slot="day"]'),b=form.querySelector('[data-slot="band"]');
      if(band){
        var chip=form.querySelector('[data-day="'+band.dataset.day+'"]:not([data-band])');
        d.textContent=chip?chip.textContent:band.dataset.day;
        b.textContent=band.dataset.label+(band.dataset.from?' '+band.dataset.from:'');
      }else{d.textContent='';b.textContent='';}
      setState(form,'sent');
    }else if(r.s>=500){setState(form,'error');}
    else{
      var fe=r.j&&r.j.field&&form.querySelector('[data-error="'+r.j.field+'"]');
      if(fe){fe.textContent=failText(r);}else{out.className='form-msg err';out.textContent=failText(r);}
    }
  },function(){setState(form,'error');});
}
function submitReport(form){
  var out=form.querySelector('.form-msg');
  var sel=form.querySelector('input[type="radio"]:checked');
  out.className='form-msg';
  if(!sel){out.className='form-msg err';out.textContent=msg('choose');return;}
  out.textContent=msg('sending');
  postReport({listing_id:form.dataset.listing,reason:sel.value,lang:document.documentElement.lang}).then(function(r){
    if(r.s===200){setState(form,'sent');}
    else if(r.s>=500){setState(form,'error');}
    else{out.className='form-msg err';out.textContent=failText(r);}
  },function(){setState(form,'error');});
}
/* Views inside one page: list, one detail per listing, comparison. */
(function(){
  var views=document.querySelectorAll('.view');
  var single=views.length===1;
  var saved={}, current='';
  function viewFor(hash){
    var h=(hash||'').replace(/^#/,'');
    if(single){return views[0].id;}
    if(h==='so-sanh'&&document.getElementById('v-so-sanh')){return 'v-so-sanh';}
    if(/^can-\\d+$/.test(h)&&document.getElementById('v-'+h)){return 'v-'+h;}
    return document.getElementById('v-list')?'v-list':views[0].id;
  }
  function fitDesc(){
    document.querySelectorAll('.desc').forEach(function(p){
      var m=p.nextElementSibling;
      if(m&&m.classList.contains('more')&&!p.classList.contains('open')){m.hidden=p.scrollHeight<=p.clientHeight+1;}
    });
  }
  function show(){
    var id=viewFor(location.hash);
    if(current){saved[current]=window.pageYOffset;}
    views.forEach(function(v){v.hidden=v.id!==id;});
    window.scrollTo(0,id===current?window.pageYOffset:(saved[id]||0));
    current=id;
    fitDesc();
  }
  function go(h){
    var from=current;
    history.pushState({tn:1,from:from},'',h?('#'+h):(location.pathname+location.search));
    show();
  }
  document.addEventListener('click',function(e){
    var t=e.target;
    var link=t.closest('[data-go]');
    if(link&&!(single&&link.dataset.go==='list')){
      e.preventDefault();
      var h=link.dataset.go;
      if(h==='list'){
        var st=history.state;
        if(st&&st.tn&&st.from==='v-list'){history.back();}else{go('');}
      }else{go(h);}
      return;
    }
    var day=t.closest('[data-day]:not([data-band])');
    if(day&&!day.disabled){pickDay(day.closest('form'),day.dataset.day);return;}
    var dayMore=t.closest('[data-day-more]');
    if(dayMore){
      var form=dayMore.closest('form'),labels={};try{labels=JSON.parse(form.dataset.pickerLabels||'{}');}catch(ignore){}
      TrueNestDayPicker.open({today:form.dataset.today,min:form.dataset.today,max:form.dataset.last,
        allowedDays:(form.dataset.usableDays||'').split(',').filter(Boolean),
        value:(form.querySelector('[data-slots-for]:not([hidden])')||{}).dataset&&form.querySelector('[data-slots-for]:not([hidden])').dataset.slotsFor,
        labels:labels,onPick:function(chosen){pickDay(form,chosen);}});return;
    }
    var band=t.closest('[data-band]');
    if(band&&!band.disabled){pickBand(band.closest('form'),band);return;}
    var chan=t.closest('[data-channel]');
    if(chan){pickChannel(chan.closest('form'),chan);return;}
    var act=t.closest('[data-action]');
    if(act&&act.dataset.action==='book'){
      var box=document.querySelector('.view:not([hidden]) [data-form="book"]');
      if(box){box.scrollIntoView({behavior:'smooth',block:'start'});}
      return;
    }
    var bkb=t.closest('[data-bk-cancel],[data-bk-cancel-yes],[data-bk-cancel-no],[data-bk-retry]');
    if(bkb){
      var bh=bkb.closest('[data-bk-host]'),bx=bh&&bh._bk&&bh._bk.x;
      if(bx){
        if(bkb.hasAttribute('data-bk-cancel')){bx.ask=true;bkDraw(bx,'ok',bh._bk.r);}
        else if(bkb.hasAttribute('data-bk-cancel-no')){bx.ask=false;bkDraw(bx,'ok',bh._bk.r);}
        else if(bkb.hasAttribute('data-bk-cancel-yes')){bx.ask=false;bkb.disabled=true;bkCancel(bx);}
        else{bkLoad(bx);}
      }
      return;
    }
    if(act&&act.dataset.action==='retry'){setState(act.closest('form'),'fields');return;}
    var rep=t.closest('[data-report-open]');
    if(rep){
      var panel=document.getElementById('report-'+rep.dataset.reportOpen);
      if(panel){panel.hidden=!panel.hidden;if(!panel.hidden){panel.scrollIntoView({behavior:'smooth',block:'nearest'});}}
      return;
    }
    var more=t.closest('.more');
    if(more){
      var p=more.previousElementSibling, o=p.classList.toggle('open');
      more.textContent=o?msg('less'):msg('more');
    }
  });
  document.addEventListener('submit',function(e){
    var form=e.target.closest('form[data-form]');
    if(!form){return;}
    e.preventDefault();
    if(form.dataset.form==='book'){submitBooking(form);}else{submitReport(form);}
  });
  window.addEventListener('popstate',show);
  document.addEventListener('visibilitychange',function(){if(!document.hidden){refreshBookings(true);}});
  refreshBookings(false);
  /* SREDESIGN: the strip of small photos follows the big photo and moves it back (tap a small photo, swipe the big one). */
  document.querySelectorAll('.gal').forEach(function(g){
    var strip=g.parentElement.querySelector('.gal-strip');
    if(!strip){return;}
    var ts=strip.querySelectorAll('.gal-t');
    function mark(i){
      for(var k=0;k<ts.length;k++){if(k===i){ts[k].setAttribute('aria-current','true');}else{ts[k].removeAttribute('aria-current');}}
      var t=ts[i];
      if(t&&strip.scrollTo){strip.scrollTo({left:t.offsetLeft-(strip.clientWidth-t.offsetWidth)/2,behavior:'smooth'});}
    }
    var last=0;
    g.addEventListener('scroll',function(){
      var i=Math.round(g.scrollLeft/(g.clientWidth||1));
      if(i!==last&&i>=0&&i<ts.length){last=i;mark(i);}
    },{passive:true});
    strip.addEventListener('click',function(e){
      var b=e.target.closest&&e.target.closest('.gal-t');
      if(!b){return;}
      var i=parseInt(b.getAttribute('data-i'),10)||0;
      last=i;mark(i);
      if(g.scrollTo){g.scrollTo({left:i*g.clientWidth,behavior:'smooth'});}else{g.scrollLeft=i*g.clientWidth;}
    });
  });
  show();
})();
"""


def _browser_language(header):
    """First supported page language named by an Accept-Language header ('ru-RU,ru;q=0.9' -> 'ru'), else None."""
    from db.send_message import LANGS
    for part in str(header or "").split(","):
        code = part.split(";", 1)[0].strip().lower().split("-", 1)[0]
        if code in LANGS:
            return code
    return None


def _state_language(page, requested_lang, accept_language):
    """RWFIX 3: one order for every /s/ page, valid or not: ?lang=, the language stored on the link (when the link is
    known), the browser's Accept-Language, then vi. An unknown token has no stored language, so it skips that step."""
    from db.send_message import LANGS
    if requested_lang in LANGS:
        return requested_lang
    stored = (page or {}).get("lang")
    if stored in LANGS:
        return stored
    return _browser_language(accept_language) or "vi"


def _top(lang, nav="", sub=True):
    """Page head (SREDESIGN 07/12): Rc logo 36px (light / dark file), «TrueNest», the one-line tagline (may wrap, never touches
    the language button) and the language control on the right."""
    logo = ('<img class="s2-logo s2-logo--l" src="/static/brand/truenest-mark-small.svg" alt="" width="36" height="36">'
            '<img class="s2-logo s2-logo--d" src="/static/brand/truenest-mark-small-dark.svg" alt="" width="36" height="36">')
    small = f'<small>{_esc(share_text.text(lang, "top"))}</small>' if sub else ""
    return (f'<header class="rt-top s2-top"><div class="rt-brand s2-brand">{logo}'
            f'<span class="rt-bt s2-bt"><b>{_WORDMARK}</b>{small}</span></div>{nav}</header>')


def _contact_tuple(broker, lang, visible=True):
    """(name, phone, plain Zalo number, extra channels) of the broker who owns the link or the page.
    visible=False (PHONEGATE 05/12, db.broker_contacts.share_contact_visible): only the name; the card then shows the
    booking button in place of the number and the channels."""
    bname = (broker.get("display_name") or broker.get("name")
             or share_text.text(lang, "broker_default"))
    if not visible:
        return (bname, "", "", [])
    bphone = broker.get("phone") or ""
    # CONTACTSET 29/11: this link is the broker's own, so every channel the broker switched on shows (Telegram / Zalo /
    # WhatsApp). A broker who never saved the contact screen keeps the old rule: Zalo only, when a number exists.
    from db import broker_contacts
    chans = broker_contacts.public_channels(broker)
    zc = next((c for c in chans if c["channel"] == "zalo"), None)
    plain_zalo = bool(zc) and not zc.get("qr") and re.fullmatch(r"https://zalo\.me/[0-9]+", zc["href"])
    bzalo = zc["href"].rsplit("/", 1)[-1] if plain_zalo else ""
    # A Zalo with a link or a QR goes through the extras (it needs its own href / frame); a plain number keeps the old chip.
    return (bname, bphone, bzalo, [c for c in chans if c["channel"] != "zalo" or (zc and not plain_zalo)])


# Messages PAGE_JS reads from data-m-* on .rt-app (shared by /s/ and the /m/ detail).
_JS_MESSAGES = (
    ("sending", "js_sending"), ("name", "err_name"), ("phone", "js_bad_phone"),
    ("failed", "js_failed"), ("choose", "js_choose"), ("more", "more"), ("less", "less"),
    ("band", "r_err_band_required"), ("channel_required", "err_channel_required"),
    ("consent_required", "consent_required"),
    ("cancel", "r_bk_cancel"),
    ("cancel-confirm", "r_bk_cancel_confirm"), ("cancel-too-late", "r_bk_cancel_too_late"),
    ("keep", "r_bk_keep"), ("loading", "r_bk_loading"), ("retry", "r_retry"), ("net-title", "r_bk_net"))


def _page_rows(page):
    """Listings a /s/ page shows, in order. Deleted/withdrawn ones stay hidden; rented ones remain visible so the
    page can offer the tenant another home."""
    rows = []
    for lid in page.get("listing_ids") or []:
        row = db.get_listing(lid)
        if row and row.get("status") in ("submitted", "uncertain", "rented"):
            rows.append(row)
    return rows


EARLIER_MAX = 20     # SENTALL 08/12: most homes the "sent earlier" section draws (newest first)


def _earlier_rows(page):
    """SENTALL 08/12: homes this broker sent the same client through OTHER links that a renter may still see: same
    visibility as _page_rows minus rented (a rented or deposited, hidden, deleted or withdrawn home is left out), and
    only this broker's own. Newest link first, at most EARLIER_MAX. A link with no client has none."""
    rows = []
    for lid in share_db.earlier_listing_ids(page):
        row = db.get_listing(lid)
        if row and row.get("broker_id") == page["broker_id"] and row.get("status") in ("submitted", "uncertain"):
            rows.append(row)
            if len(rows) >= EARLIER_MAX:
                break
    return rows


def _link_listing_ids(page):
    """Homes a page may book, report and count taps for: its own plus (client link) the earlier ones it shows."""
    return [str(x) for x in (page.get("listing_ids") or [])] + share_db.earlier_listing_ids(page)


# ---- OGIMG 07/12: link preview (og tags + 1200x630 card, mock C:/tmp/sdesign-0707/mock/og/, phuong an 1) ----
OG_RENDER_WAIT = 1.0       # seconds a page load may wait for a missing card; past it the old photo is used
OG_LANGS = ("vi", "en")    # the preview speaks vi or en; other page languages fall back to en


def _og_lang(lang):
    return lang if lang in OG_LANGS else "en"


def _og_status(row, lang):
    state = ("rented" if row.get("status") == "rented" else
             "uncertain" if row.get("status") == "uncertain" else "open")
    key = {"rented": "rented_status", "uncertain": "uncertain", "open": "available"}[state]
    return state, share_text.text(lang, key)


def _og_card(row, lang):
    """What the preview needs from one listing, in the preview language (no new text: page labels only)."""
    p = master_schema.normalize_parsed(row.get("parsed") or {})
    ptype = str(p.get("property_type") or "").lower().strip()
    studio = ptype == "studio"
    price_range = money.shown_range(p)
    num, unit = _price_parts(p.get("price_vnd"), lang, price_range)
    try:
        price_vnd = float(p.get("price_vnd") or 0)
    except (TypeError, ValueError):
        price_vnd = 0
    return {
        "title": _public_title(p, lang),
        "area_label": public_area_label(p, lang),
        "price_num": num, "price_unit": unit, "price_vnd": price_vnd,
        "price_text": _price_text(p.get("price_vnd"), lang, price_range),
        "studio": studio,
        "studio_label": ("Studio" if lang == "vi" else listing_label("property_type", "studio", lang)),
        "bedrooms": "" if studio else _int_text(p.get("bedrooms")) if p.get("bedrooms") not in (None, "") else "",
        "bathrooms": _int_text(p.get("bathrooms")) if p.get("bathrooms") not in (None, "") else "",
        "area": _num_text(p.get("area_m2")),
        "status": _og_status(row, lang),
        "photos": [url for entry in list_entries(row) if (url := web_url(entry))],
    }


def _og_one(card, lang):
    """(title, description, image spec) of a one-listing link."""
    t = lambda key: share_text.text(lang, key)
    bed_short = card["studio_label"] if card["studio"] else (
        f'{card["bedrooms"]} {t("bedroom_short")}' if card["bedrooms"] else "")
    area = f'{card["area"]} m²' if card["area"] else ""
    desc = " · ".join(x for x in (bed_short, area, card["area_label"], card["status"][1]) if x)
    name = card["title"]
    if card["area_label"] and card["area_label"].lower() not in name.lower():
        name = f'{name} · {card["area_label"]}'
    if card["studio"]:
        bed = card["studio_label"]
    elif card["bedrooms"]:
        # vi: «2 Phòng ngủ» like the mock; en: «2 BR» (the page's short label, «Bedrooms» would read «1 Bedrooms»)
        bed = f'{card["bedrooms"]} {t("bedrooms") if lang == "vi" else t("bedroom_short")}'
    else:
        bed = ""
    bath = (f'{card["bathrooms"]} {t("bathrooms")}' if lang == "vi" else card["bathrooms"]) if card["bathrooms"] else ""
    spec = {"lang": lang, "kind": "one", "photos": card["photos"][:1],
            "price_big": card["price_num"],
            "price_small": f'{card["price_unit"]} {t("unit_month")}' if card["price_num"] else "",
            "name": name, "specs": [["bed", bed], ["area", area], ["bath", bath]],
            "status": list(card["status"])}
    return f'{card["title"]} · {card["price_text"]}', desc, spec


def _og_many(cards, lang, broker_name, pronoun):
    """(title, description, image spec) of a link with several listings."""
    n = len(cards)
    title = share_text.text(lang, "selected", n=n, client_pronoun=pronoun)
    prices = sorted(c["price_vnd"] for c in cards if c["price_vnd"] > 0)
    big = unit = ""
    if prices:
        lo, unit = share_text.money(prices[0], lang, "rent")
        hi, unit_hi = share_text.money(prices[-1], lang, "rent")
        big = lo if lo == hi or unit != unit_hi else f"{lo} – {hi}"
    price_text = (f'{share_text.rent_cluster(big, unit, lang)} {share_text.text(lang, "unit_month")}' if big else "")
    areas = list(dict.fromkeys(c["area_label"] for c in cards if c["area_label"]))[:3]
    desc = " · ".join(x for x in [broker_name, price_text, *areas] if x)
    slots = 3 if n <= 3 else 4
    firsts = [c["photos"][0] for c in cards if c["photos"]]
    rest = [u for c in cards for u in c["photos"][1:]]
    pics = list(dict.fromkeys(firsts + rest))[:slots]
    spec = {"lang": lang, "kind": "many", "photos": pics, "price_big": big,
            "price_small": f'{unit} {share_text.text(lang, "unit_month")}' if big else "",
            "name": title, "specs": [["home", " · ".join(areas)]] if n <= 3 and areas else [],
            "status": None}
    return title, desc, spec


def _og_tags(token, page, lang, broker_name, pronoun, wait=OG_RENDER_WAIT, rows=None):
    """og fields for a /s/ page: site name, title, description and, when the card exists or is drawn within *wait*
    seconds, its /media/og/ URL. wait=0 only starts the drawing (link creation)."""
    from webapp import og_image
    lang = _og_lang(lang)
    cards = [_og_card(r, lang) for r in (rows if rows is not None else _page_rows(page))]
    if not cards:
        return {}
    if len(cards) == 1:
        title, desc, spec = _og_one(cards[0], lang)
    else:
        title, desc, spec = _og_many(cards, lang, broker_name, pronoun)
    out = {"site_name": "TrueNest", "title": title, "description": desc or None}
    rendered = og_image.ensure(token, spec, wait=wait)
    if rendered:
        out["rendered"] = rendered
    return out


def prerender_og(token):
    """Start drawing the preview card of a new link in the background (OGIMG 07/12). Never raises.
    Off under pytest unless OG_PRERENDER is set (OG_PRERENDER=sync draws in this thread, for tests)."""
    mode = os.environ.get("OG_PRERENDER") or ("off" if os.environ.get("PYTEST_CURRENT_TEST") else "thread")
    if mode in ("0", "off"):
        return None
    try:
        page = db.get_share_page(token, bump_view=False)
        if not page:
            return None
        broker = db.get_broker(page["broker_id"]) or {}
        lang = share_db.page_language(page, None) or "vi"
        out = _og_tags(token, page, lang, _contact_tuple(broker, lang, visible=False)[0],
                       share_db.page_client_pronoun(page), wait=None if mode == "sync" else 0)
        return out.get("rendered")
    except Exception:
        log.warning("og prerender failed", exc_info=True)
        return None


def render_share_page(token, requested_lang=None, client_ip=None, accept_language=None, user_agent=None, own=False):
    """(html, status). Public — no auth. An unknown token has no stored language: ?lang=, then the browser's, then vi.

    H7 07/12: a served page is one open of the broker's funnel (db.funnel), except a link-preview bot / crawler
    (db.kho_metrics.BOT_UA, or no User-Agent) and the broker's own open from the mini app (?own=1). The old counter
    share_pages.view_count keeps counting every served page."""
    page = db.get_share_page(token, bump_view=True)
    lang = share_db.page_language(page, requested_lang) if page else "vi"
    from db.send_message import LANGS
    if page and requested_lang not in LANGS and page.get("lang") == "":
        lang = _browser_language(accept_language) or "vi"     # INLINEMODE: a link made from @bot pins no language
    if not page:
        old = share_db.get_share_page_any(token)
        if old:
            # cancelled by the broker or past its 30-day TTL: same screen, both 410 (Q12)
            return _error_page("expired", _state_language(old, requested_lang, accept_language)), 410
        return _error_page("not_found", _state_language(None, requested_lang, accept_language)), 404
    if share_db.page_closed_by_group_gate(page):     # REMINDGATE2b: broker outside the test group, existing screen
        return _error_page("not_found", _state_language(None, requested_lang, accept_language)), 404

    broker = db.get_broker(page["broker_id"]) or {}
    from db import broker_contacts
    contact = _contact_tuple(broker, lang, visible=broker_contacts.share_contact_visible(
        page["broker_id"], page.get("client_id")))

    client = (db.get_client(page["client_id"], broker_id=page["broker_id"]) or {}) if page.get("client_id") else {}
    facts = []
    rows = _page_rows(page)
    for row in rows:
        from ai import translate
        with translate.public_visitor(client_ip, token=token):    # SECFIX15b M7: /s/ ledger + per-IP limit
            localized = translate.listing_for_public_render(row, lang)
        facts.append(_facts(localized, len(facts) + 1, lang))
        facts[-1].update(_client_notes(row, client, lang))
        # BWFIX2 G (broker-walk 28/11): a link made for one client fills his name in the booking form.
        facts[-1]["prefill_name"] = str(client.get("name") or "").strip()[:80]
    if not facts:
        return _error_page("empty", lang), 410
    earlier = []     # SENTALL 08/12: facts of homes sent before through other links of this client
    for row in _earlier_rows(page):
        from ai import translate
        with translate.public_visitor(client_ip, token=token):
            localized = translate.listing_for_public_render(row, lang)
        earlier.append(_facts(localized, len(facts) + len(earlier) + 1, lang))
        earlier[-1].update(_client_notes(row, client, lang))
        earlier[-1]["prefill_name"] = str(client.get("name") or "").strip()[:80]
    _add_distinguishing_lines(earlier, lang)

    default_title = not page["title"] or page["title"] == _DEFAULT_TITLE
    title = (share_text.text(lang, "default_title") if default_title else page["title"])
    if page.get("client_id"):
        client_name = str(client.get("name") or "").strip()
        if client_name and page["title"] == f"Căn cho {client_name}":
            title = share_text.text(lang, "homes_for", name=client_name)
    n = len(facts)
    _add_distinguishing_lines(facts, lang)
    views = []
    # Five small round chips (EN VI RU ZH KO, mau B); the native name stays as the accessible label.
    switches = "".join(
        (f'<span class="lang" aria-current="true" title="{_esc(NATIVE[code])}">{code.upper()}</span>'
         if code == lang else
         f'<a class="lang" href="/s/{_esc(token)}?lang={code}" lang="{code}" '
         f'aria-label="{_esc(NATIVE[code])}" title="{_esc(NATIVE[code])}">{code.upper()}</a>')
        for code in ("en", "vi", "ru", "zh", "ko") if code in NATIVE
    )
    language_aria = ("Language" if lang == "vi"
                     else share_text.text(lang, "language_aria"))
    cur = (f'<summary class="rt-langcur" aria-label="{_esc(language_aria)}">{_ic("globe")}'
           f'<span>{lang.upper()}</span><svg class="ic rt-chev" aria-hidden="true" viewBox="0 0 24 24"><path d="m6 9 6 6 6-6"/></svg></summary>')
    top = _top(lang, f'<nav class="langsw rt-langdd" aria-label="{_esc(language_aria)}"><details>{cur}'
                     f'<div class="rt-langmenu">{switches}</div></details></nav>')
    pronoun = share_db.page_client_pronoun(page)
    earlier_block = ""
    if earlier:
        earlier_block = (f'<section class="s2-earlier"><div class="s2-mh"><h2>'
                         f'{_esc(share_text.text(lang, "earlier_sent"))}</h2></div>'
                         f'<div class="s2-rows">{"".join(_row_card(f, lang) for f in earlier)}</div></section>')
    if n == 1:
        if facts[0]["rented"]:
            # A rented single-link page is a status card, not a booking form.
            views.append(f'<div class="view" id="v-can-1">{top}{_rented_card(facts[0], contact, lang)}'
                         f'{earlier_block}</div>')
        else:
            views.append(f'<div class="view" id="v-can-1">{top}'
                         f'{_detail(facts[0], 1, lang, contact, pronoun)}{earlier_block}</div>')
    else:
        selected = share_text.text(lang, "selected", n=n, client_pronoun=pronoun)
        heading = (selected if default_title
                   else title)
        sub = "" if default_title else f'<p class="s2-mh__sub">{_esc(selected)}</p>'
        days = (max(1, -(-int((page.get("expires_at") or 0) - time.time()) // 86400))
                if page.get("expires_at") else None)
        views.append(
            f'<div class="view" id="v-list">{top}<div class="s2-mh"><h1>{_esc(heading)}</h1>{sub}</div>'
            f'{_picked_block(contact, lang, days)}'
            f'<div class="s2-rows">{"".join(_row_card(f, lang) for f in facts)}</div>'
            f'<button class="cmpbtn" type="button" data-go="so-sanh">{_ic("area")}'
            f' {_esc(share_text.compare_n(lang, n))}</button>{earlier_block}</div>')
        back = _esc(share_text.text(lang, "back"))
        for f in facts:
            views.append(
                f'<div class="view" id="v-can-{f["n"]}" hidden>{top}'
                f'<div class="backbar"><button type="button" data-go="list">{back}</button>'
                f'<span>{_esc(share_text.text(lang, "listing", n=f["n"]))}/{n}</span></div>'
                f'{_detail(f, n, lang, contact, pronoun)}</div>')
        views.append(
            f'<div class="view" id="v-so-sanh" hidden>{top}'
            f'<div class="backbar"><button type="button" data-go="list">{back}</button></div>'
            f'{_compare_table(facts, lang)}</div>')
    if earlier:
        back = _esc(share_text.text(lang, "back"))
        for f in earlier:      # same detail as a home of this link; back returns to the page's first view
            views.append(
                f'<div class="view" id="v-can-{f["n"]}" hidden>{top}'
                f'<div class="backbar"><button type="button" data-go="list">{back}</button>'
                f'<span>{_esc(share_text.text(lang, "listing", n=f["n"]))}</span></div>'
                f'{_detail(f, n + len(earlier), lang, contact, pronoun)}</div>')
    tl = lambda key: _esc(share_text.text(lang, key))
    msgs = " ".join(f'data-m-{k}="{tl(key)}"' for k, key in _JS_MESSAGES)
    body = f"""{_SPRITE}
    <div class="wrap" data-token="{_esc(token)}"></div>
    <div class="rt-app" data-token="{_esc(token)}" {msgs}>
      <main>{"".join(views)}</main>
      <div class="rt-foot"><b>TrueNest</b><br>{tl("foot")}</div>
    </div>"""
    og = {"title": facts[0]["title"] if n == 1 else title,
          "description": facts[0].get("price_text") if n == 1 else None,
          "images": list(facts[0].get("photos") or [])}
    try:      # OGIMG 07/12: preview text + drawn image; any error keeps the old tags above
        og.update(_og_tags(token, page, lang, contact[0], pronoun, wait=OG_RENDER_WAIT, rows=rows))
    except Exception:
        log.warning("og tags failed", exc_info=True)
    _count_open(dict(page, token=token), client_ip, user_agent, own)
    return _page(title, body, lang, client_pronoun=pronoun, og=og), 200


def _count_open(page, client_ip, user_agent, own):
    """H7: one open of /s/<token> into db.funnel; a one-home link counts for that home, a several-home link only for the
    link (spec 2.2). Never raises."""
    try:
        from db import funnel, kho_metrics
        if own or kho_metrics.is_crawler(user_agent):
            return False
        ids = [str(x) for x in (page.get("listing_ids") or [])]
        key = funnel.visitor_key(client_ip, user_agent)
        return funnel.record_open(page["token"], page["broker_id"], listing_id=ids[0] if len(ids) == 1 else None,
                                  source="s", visitor_key=key)
    except Exception:
        log.warning("funnel open not counted", exc_info=True)
        return False



def render_stock_detail(broker_id, row, lang, *, self_href, back_href, palette="cl", noindex=False, client_ip=None,
                        save=None):
    """BROKERKHO-DETAIL (04/12/2026): one listing of the broker's public page /m/<name>, drawn with the /s/ detail.

    The caller (webapp/broker_page.py) has already checked the page is open and the listing is on it. No share page is
    made (a visitor of /m/ is not a client the broker sent); no building, map at ward level. The /s/ booking and report
    forms post to <self_href>/book|report (Khanh 04/12): webapp/broker_page.stock_action runs the /s/ handlers on a hidden
    share page of the listing, so the token never reaches the page (data-token is only the browser's booking-memory key).
    """
    broker = db.get_broker(broker_id) or {}
    contact = _contact_tuple(broker, lang)
    from ai import translate
    with translate.public_visitor(client_ip, token="m:%s" % broker_id):
        localized = translate.listing_for_public_render(row, lang)
    f = _facts(localized, 1, lang, stock=True)
    switches = "".join(
        (f'<span class="lang" aria-current="true" title="{_esc(NATIVE[code])}">{code.upper()}</span>'
         if code == lang else
         f'<a class="lang" href="{_esc(self_href)}?lang={code}" lang="{code}" '
         f'aria-label="{_esc(NATIVE[code])}" title="{_esc(NATIVE[code])}">{code.upper()}</a>')
        for code in ("en", "vi") if code in NATIVE)
    language_aria = "Language" if lang == "vi" else share_text.text(lang, "language_aria")
    top = _top(lang, f'<nav class="langsw" aria-label="{_esc(language_aria)}">{switches}</nav>')
    save_btn = save_js = ""
    if save:
        # BROKERKHO-SHORTLIST (04/12): «Lưu căn» keeps the home in the visitor's saved list of /m/<name> (on this device)
        save_btn = (f'<button type="button" class="m-save" data-m-save="{_esc(save["lid"])}" data-slug="{_esc(save["slug"])}"'
                    f' data-on="{_esc(save["on"])}" data-off="{_esc(save["off"])}" aria-pressed="false">{_esc(save["off"])}</button>')
        save_js = '<script src="/static/m/m-data.js"></script><script src="/static/m/m-save.js"></script>'
    back = (f'<div class="backbar"><a href="{_esc(back_href)}">{_esc(share_text.text(lang, "back"))}</a>{save_btn}</div>')
    tl = lambda key: _esc(share_text.text(lang, key))
    msgs = " ".join(f'data-m-{k}="{tl(key)}"' for k, key in _JS_MESSAGES)
    body = f"""{_SPRITE}
    <div class="rt-app" data-token="{_esc(self_href)}" data-path="{_esc(self_href)}" data-stock {msgs}>
      <main><div class="view" id="v-can-1">{top}{back}{_detail(f, 1, lang, contact)}</div></main>
      <div class="rt-foot"><b>TrueNest</b><br>{_esc(share_text.text(lang, "foot"))}</div>
    </div>{save_js}"""
    og = {"title": f["title"], "description": f.get("price_text"), "images": list(f.get("photos") or [])}
    return _page(f["title"], body, lang, og=og, palette=palette, noindex=noindex)

def render_stock_compare(broker_id, rows, lang, *, detail_hrefs, back_href, self_href, ids, palette="cl", client_ip=None):
    """BROKERKHO-COMPARE (Khanh 04/12/2026): the /s/ compare table for homes picked on /m/<name>. The caller checked the
    page is open and every listing is on it. Same privacy as the /m/ detail (no building, no post phone); always noindex."""
    from ai import translate
    facts = []
    for row in rows:
        with translate.public_visitor(client_ip, token="m:%s" % broker_id):
            localized = translate.listing_for_public_render(row, lang)
        facts.append(_facts(localized, len(facts) + 1, lang, stock=True))
    switches = "".join(
        (f'<span class="lang" aria-current="true" title="{_esc(NATIVE[code])}">{code.upper()}</span>'
         if code == lang else
         f'<a class="lang" href="{_esc(self_href)}?ids={_esc(ids)}&amp;lang={code}" lang="{code}" '
         f'aria-label="{_esc(NATIVE[code])}" title="{_esc(NATIVE[code])}">{code.upper()}</a>')
        for code in ("en", "vi") if code in NATIVE)
    language_aria = "Language" if lang == "vi" else share_text.text(lang, "language_aria")
    top = _top(lang, f'<nav class="langsw" aria-label="{_esc(language_aria)}">{switches}</nav>')
    back = f'<div class="backbar"><a href="{_esc(back_href)}">{_esc(share_text.text(lang, "back"))}</a></div>'
    title = share_text.compare_n(lang, len(facts))
    body = f"""{_SPRITE}
    <div class="rt-app" data-token="" data-path="" data-stock>
      <main><div class="view" id="v-so-sanh">{top}{back}{_compare_table(facts, lang, links=detail_hrefs)}</div></main>
      <div class="rt-foot"><b>TrueNest</b><br>{_esc(share_text.text(lang, "foot"))}</div>
    </div>"""
    return _page(title, body, lang, palette=palette, noindex=True)


# Page-only styles for the B look of the list (mau B s1-list); colours come from tokens only.
PAGE_CSS = """@font-face{font-family:'Be Vietnam Pro';font-style:normal;font-weight:400;font-display:swap;src:url(/static/v2/fonts/be-vietnam-pro-400-vietnamese.woff2) format('woff2')}
[data-renter] .hd-b{padding:var(--s-4) var(--gutter) 0}
[data-renter] .hd-b h1{font:var(--t-h1);margin:12px 0 0}
[data-renter] .hd-b__sub{font:var(--t-quiet);color:var(--c-muted);margin-top:2px}
[data-renter] .hd-b__row{display:flex;justify-content:space-between;align-items:center;gap:8px;padding-top:var(--s-2)}
[data-renter] .langsw .ic{width:16px;height:16px;margin-right:2px}
[data-renter] .langsw .lang{height:26px;min-width:30px;padding:0 7px;border-radius:var(--r-pill);font:var(--t-mono-sm);text-decoration:none}
[data-renter] .langsw .lang[aria-current]{text-decoration:none}
[data-renter] a.hero{display:block}
[data-renter] .hero img{display:block;width:100%;height:100%;object-fit:cover}
[data-renter] .feat-b .pstrip{margin:0 8px;border-radius:14px;background:transparent}
[data-renter] .price,[data-renter] .noprice{color:var(--c-text)}
[data-renter] .price__per{color:var(--c-muted)}
[data-renter] .spec .ic,[data-renter] .offer-spec svg{color:var(--c-muted)}
[data-renter] .chip--blue{background:var(--c-surface);color:var(--c-text);border-color:var(--c-border)}
[data-renter] .chip--blue .ic{color:var(--c-muted)}
[data-renter] .langsw{flex-wrap:nowrap}
[data-renter] .langsw .lang{flex:none;font-weight:600}
[data-renter] .spec-grid--3{grid-template-columns:repeat(3,1fr)}
[data-renter] .feat-b__t{font:var(--t-card);margin-bottom:10px}
[data-renter] .feat-b__n{font:var(--t-meta);color:var(--c-muted);margin:-6px 0 10px}
[data-renter] .sec{padding:var(--s-4) var(--gutter) 0}
[data-renter] .sec .sec__h{margin-bottom:0}
[data-renter] .backbar .m-save{display:inline-flex;align-items:center;padding:0 14px;min-height:34px;height:auto;border:1px solid var(--c-border);border-radius:999px;background:var(--c-surface)}
[data-renter] .backbar .m-save[aria-pressed="true"]{border-color:var(--c-accent-text)}
[data-renter] .cmp thead th small{display:block;margin-top:2px;font:var(--t-quiet);color:var(--c-muted)}
[data-renter] .backbar a{display:inline-flex;align-items:center;min-height:var(--tap);color:var(--c-accent-text);font:var(--t-meta);text-decoration:none}
[data-renter] .bk-card{display:flex;flex-direction:column;gap:10px;margin-top:var(--s-3)}
[data-renter] .bk-card__t{font:var(--t-card);margin:0;overflow-wrap:anywhere}
[data-renter] .bk-card .meta{margin:0;overflow-wrap:anywhere}
[data-renter] .bk-card__row{display:flex;gap:8px}
[data-renter] .bk-card__btn{white-space:normal;text-align:center;line-height:1.25;padding:10px 14px;text-decoration:none;flex:1}
[data-renter] .bk-card__btn--bad{background:var(--c-bad);color:var(--c-on-primary)}
[data-renter] .zqr{position:fixed;inset:0;z-index:var(--z-sticky);display:flex;align-items:center;justify-content:center;padding:var(--gutter);background:var(--c-overlay)}
[data-renter] .zqr[hidden]{display:none}
[data-renter] .zqr__box{display:flex;flex-direction:column;align-items:center;gap:10px;width:100%;max-width:320px;padding:16px;border-radius:var(--r-sheet);background:var(--c-surface);border:1px solid var(--c-border);color:var(--c-text);text-align:center}
[data-renter] .zqr__img{display:block;width:100%;max-width:240px;height:auto;aspect-ratio:1/1;object-fit:contain;padding:8px;border-radius:12px;background:white}
[data-renter] .zqr__t{margin:0;font:var(--t-card)}
[data-renter] button.chip{font-family:inherit;cursor:pointer}
[data-renter] .bk-card{margin-bottom:var(--s-3)}
[data-renter] .spec-grid .spec{min-width:0}
[data-renter] .spec-grid .spec__v{max-width:100%;overflow-wrap:anywhere}
[data-renter] .spec-grid .spec__l{max-width:100%;overflow-wrap:anywhere}"""


# BRAND 06/12: favicon logo Rc (tep xuat boi ui/mock-brand-2026-12-05/export_brand.py)
FAVICON_LINKS = ('<link rel="icon" type="image/svg+xml" href="/static/brand/favicon.svg">'
                 '<link rel="icon" href="/static/brand/favicon.ico" sizes="48x48">'
                 '<link rel="apple-touch-icon" href="/static/brand/apple-touch-icon.png">')
# anh og cua landing (logo + Daisy + Ember), dung cho /gioi-thieu, /kho va /m/ khi trang khong co anh can
LANDING_OG_IMAGE = "/static/landing/og.jpg"


def _og_meta(og):
    """INLINEMODE: Open Graph tags so Telegram builds a link preview (big photo) from a /s/ link."""
    if not og:
        return ""
    out = ['<meta property="og:type" content="website">']
    if og.get("site_name"):
        out.append(f'<meta property="og:site_name" content="{_esc(og["site_name"])}">')
    out.append(f'<meta property="og:title" content="{_esc(og.get("title") or "")}">')
    if og.get("description"):
        out.append(f'<meta property="og:description" content="{_esc(og["description"])}">')
    # OGIMG 07/12: the drawn card (/media/og/...) first; the listing photo stays the fallback
    cands = ([og["rendered"]] if og.get("rendered") else []) + list(og.get("images") or []) + (
        [og["image"]] if og.get("image") else [])
    image = next((str(c) for c in cands if str(c).startswith("/media/") or str(c) == LANDING_OG_IMAGE), "")
    if image:
        from db import send_rules
        base = send_rules.public_base_url()
        image = base + image if base else ""
    if image.startswith("https://"):
        out.append(f'<meta property="og:image" content="{_esc(image)}">')
        if og.get("rendered") and image.endswith(og["rendered"]):
            out.append('<meta property="og:image:width" content="1200">')
            out.append('<meta property="og:image:height" content="630">')
        out.append('<meta name="twitter:card" content="summary_large_image">')
    return "\n".join(out) + "\n"


def _page(title, body, lang="vi", protected=(), client_pronoun="bạn", og=None, palette="cl", noindex=False):
    robots = '<meta name="robots" content="noindex">\n' if noindex else ""
    return f"""<!DOCTYPE html><html lang="{lang}" data-renter data-palette="{_esc(palette)}"><head><meta charset="utf-8">
{robots}{_og_meta(og)}<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<meta name="color-scheme" content="light dark">
{FAVICON_LINKS}
<script data-role="scheme">{SCHEME_JS}</script>
<title>{_esc(title)} · TrueNest</title>
<link rel="stylesheet" href="/static/v3/tokens.css">
<link rel="stylesheet" href="/static/v3/share3.css">
<link rel="stylesheet" href="/static/v2/renter.css">
<link rel="stylesheet" href="/static/shared/day-picker.css"><style>{PAGE_CSS}</style>
<link rel="stylesheet" href="/static/v3/wide-share.css"></head>
<body>{body}<script src="/static/shared/day-picker.js"></script>
<script src="https://telegram.org/js/telegram-web-app.js"></script><script>{PAGE_JS}</script></body></html>"""


_STATE_ICON = {"expired": "clock", "not_found": "map", "empty": "home"}
_STATE_KEYS = {"expired": ("r_state_exp_title", "r_state_exp_body"),
               "not_found": ("r_state_nf_title", "r_state_nf_body"),
               "empty": ("r_state_empty_title", "r_state_empty_body")}


def _error_page(kind, lang="vi"):
    """Page-level state screen: expired (cancelled or past TTL), not_found, empty (all listings removed)."""
    head_key, body_key = _STATE_KEYS[kind]
    heading = share_text.text(lang, head_key)
    sub = share_text.text(lang, body_key)
    return _page(heading, f"""{_SPRITE}
    <div class="rt-app">{_top(lang, sub=False)}
      <div class="card-b"><div class="st" data-page-state="{kind}"><div class="st__ic">{_ic(_STATE_ICON[kind])}</div>
        <h1>{_esc(heading)}</h1><p>{_esc(sub)}</p></div></div>
      <div class="rt-foot"><b>TrueNest</b></div></div>""", lang)


_BAND_ERROR_VI = {
    viewing_bands.ERR_INVALID_BAND: share_text.TEXT["vi"]["r_err_band"],
    viewing_bands.ERR_INVALID_DATE: share_text.TEXT["vi"]["r_err_band"],
    viewing_bands.ERR_OUT_OF_RANGE: share_text.TEXT["vi"]["r_err_range"],
    viewing_bands.ERR_TOO_SOON: share_text.TEXT["vi"]["r_err_soon"],
}


def canonical_phone_check(value):
    """(stored phone or None, reason). Logic lives in db.client_rules (R24); this only passes the typed value."""
    from db import client_rules
    return client_rules.check_phone(value)


def _handle_booking_raw(token, data, client_ip=None, telegram_user_id=None):
    """POST /s/<token>/book — {listing_id,name,phone,preferred_date,note}."""
    page = db.get_share_page(token, bump_view=False)
    if not page or share_db.page_closed_by_group_gate(page):     # REMINDGATE2b: same answer, no new words
        return {"error": "invalid_token",
                "error_vi": "Trang này đã hết hạn."}, 404
    name_value = data.get("name")
    phone_value = data.get("phone")
    name = name_value.strip()[:80] if isinstance(name_value, str) else ""
    phone, phone_reason = canonical_phone_check(phone_value)
    channel = share_db.clean_contact_channel(data.get("contact_channel"))
    def invalid(payload):
        if _invalid_rate_limited("booking", token, client_ip):
            return {"error": "rate_limited",
                    "error_vi": "Bạn thao tác quá nhanh, vui lòng thử lại sau ít phút."}, 429
        return payload, 400
    if data.get("consent") is not True:
        return invalid({"error": "consent_required", "field": "consent"})
    if not name:
        return invalid({"error": "invalid_name", "field": "name",
                        "error_vi": "Vui lòng nhập họ tên."})
    if phone is None:
        bad = {"error": "invalid_phone", "field": "phone",
               "error_vi": "Vui lòng nhập số điện thoại đúng."}
        if phone_reason == "missing_country_code":
            bad["reason"] = phone_reason
        return invalid(bad)
    if channel == "channel_required":
        return invalid({"error": "channel_required", "field": "contact_channel",
                        "error_vi": share_text.TEXT["vi"]["err_channel_required"]})
    if channel is None:
        return invalid({"error": "invalid_channel", "field": "contact_channel",
                        "error_vi": "Vui lòng chọn cách liên lạc."})
    listing_id = data.get("listing_id")
    # BOOKALL 08/12: listing_ids = several homes in ONE booking (one viewing); listing_id (one home) keeps working.
    wanted = data.get("listing_ids")
    if isinstance(wanted, list):
        on_link = _link_listing_ids(page)
        listing_ids = [x for x in dict.fromkeys(wanted) if isinstance(x, str) and x in on_link]
        if not listing_ids and wanted:
            return invalid({"error": "booking_failed", "error_vi": _share_booking_error({"kind": "not_found"},
                                                                                       share_db.page_client_pronoun(page))})
    else:
        listing_ids = []
    if listing_id and listing_id not in _link_listing_ids(page):      # SENTALL 08/12: earlier homes count
        listing_id = None
    if listing_ids:
        listing_id = listing_ids[0]
    preferred_date = data.get("preferred_date") or ""
    if not isinstance(preferred_date, str):
        preferred_date = ""
    preferred_date = preferred_date[:20]
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", preferred_date):
        preferred_date = ""
    band, preferred_from, code = viewing_bands.resolve_booking_band(preferred_date, data.get("band"))
    if code:
        error_vi = (share_text.TEXT["vi"]["r_err_band_required"] if code == "band_required"
                    else _BAND_ERROR_VI[code])
        return invalid({"error": code, "field": "band", "error_vi": error_vi})
    for each_id in (listing_ids or ([listing_id] if listing_id else [])):
        listing = db.get_listing(each_id)
        allowed_statuses = listing_rules.AVAILABLE_LISTING_STATUSES + (
            "negotiating", "deposited")
        if not listing or listing.get("status") not in allowed_statuses:
            p = share_db.page_client_pronoun(page)
            return invalid({"error": "booking_failed", "error_vi": f"Tin này không còn khả dụng. {p[:1].upper()+p[1:]} liên hệ trực tiếp môi giới giúp em nhé."})
    if _rate_limited("booking", token, client_ip):
        return {"error": "rate_limited",
                "error_vi": "Bạn thao tác quá nhanh, vui lòng thử lại sau ít phút."}, 429
    note = data.get("note") or ""
    if not isinstance(note, str):
        note = ""
    note = note[:300]
    created = share_db.create_share_booking_with_pending(
        page, token, name, phone, listing_id=listing_id, listing_ids=listing_ids or None,
        preferred_date=preferred_date, note=note,
        preferred_band=band, preferred_from=preferred_from, contact_channel=channel,
        telegram_user_id=telegram_user_id,
        consent_version=__import__("db.consent", fromlist=["PRIVACY_VERSION"]).PRIVACY_VERSION,
        consent_at=time.time(), consent_lang=data.get("lang") if data.get("lang") in share_text.LANGS else "vi",
    )
    if created.get("pending", {}).get("kind") == "duplicate":
        return {"ok": True, "duplicate": True, "booking_id": created["booking_id"],
                "booking_code": created["booking_code"]}, 200
    if created.get("pending", {}).get("kind") == "booking_exists":
        # Khanh 24/11: one open booking per renter per listing; the old one must be cancelled first.
        return {"error": "booking_exists", "field": "booking",
                "error_vi": share_text.TEXT["vi"]["r_err_exists"]}, 409
    if not created.get("ok"):
        return {"error": "booking_failed",
                "error_vi": _share_booking_error(created.get("pending"), share_db.page_client_pronoun(page))}, 400
    bid, pending = created["booking_id"], created["pending"]
    listing = db.get_listing(listing_id) if listing_id else None
    added_ids = created.get("added_listing_ids") or ([listing_id] if listing_id else [])
    listing_label = deals_db.deal_listing_label(page["broker_id"],
                                                 {"listing_id": listing_id}) if listing_id else ""
    # Queue real-time push to broker via bot (Khanh 2026-10-16)
    try:
        db.queue_notification(
            "booking_created", None,
            {"broker_id": page["broker_id"], "booking_id": bid,
             "name": name, "contact_channel": channel, "listing_id": listing_id,
             "preferred_date": preferred_date,
             "preferred_band": band, "preferred_from": preferred_from,
              "display_date": _share_date_text(preferred_date), "note": mask_phones(note),
              "listing_label": listing_label,
              "client_id": page.get("client_id"),
              "client_cancelled": bool(pending.get("client_cancelled")),
              "listing_status": listing.get("status") if listing else "",
              "listing_ids": added_ids, "added_listing_ids": added_ids,
              "merged": bool(created.get("merged")),
             "viewing_id": pending["viewing_id"]})
    except Exception:
        pass
    return {"ok": True, "booking_id": bid, "viewing_id": pending["viewing_id"],
            "booking_code": created["booking_code"], "merged": bool(created.get("merged")),
            "bookings": created.get("bookings") or [
                {"booking_id": bid, "booking_code": created["booking_code"], "listing_id": listing_id}]}, 200


def _handle_report_raw(token, data, client_ip=None):
    """POST /s/<token>/report — client reports incorrect listing.

    Body: {listing_id, reason}. Auto-checks against recent refresh claims;
    if the broker claimed 'available' within 7 days but client says rented,
    triggers the false-refresh penalty pipeline.
    """
    page = db.get_share_page(token, bump_view=False)
    if page and _rate_limited("report", token, client_ip):
        return {"error": "rate_limited",
                "error_vi": "Bạn thao tác quá nhanh, vui lòng thử lại sau ít phút."}, 429
    if not page:
        return {"error": "invalid_token",
                "error_vi": "Trang này đã hết hạn."}, 404
    listing_id = (data.get("listing_id") or "").strip()
    reason = (data.get("reason") or "").strip()
    if not listing_id or listing_id not in _link_listing_ids(page):
        return {"error": "invalid_listing",
                "error_vi": "Tin không hợp lệ."}, 400
    rid = db.create_listing_report(token, listing_id, page["broker_id"],
                                   reason)
    if not rid:
        return {"error": "invalid_reason",
                "error_vi": "Lý do không hợp lệ."}, 400
    # C-Q1/C-Q2: public reports only enter the review queue.  They never
    # invoke the false-refresh penalty pipeline automatically.
    return {"ok": True, "report_id": rid}, 200


def _reply_language(token, data):
    page = db.get_share_page(token, bump_view=False)
    return share_db.page_language(page, (data or {}).get("lang"))


def _booking_not_found(lang):
    return {"error": "not_found", "message": share_text.text(lang, "r_bk_not_found")}, 404


def _status_reply(state, lang):
    out = dict(state)
    key = share_db.STATUS_TEXT_KEYS[out["state"]]
    if out["state"] == "confirmed" and out.get("scheduled_at"):
        import datetime
        at = datetime.datetime.fromtimestamp(out["scheduled_at"], vntime.VN_TZ)
        label = f"{share_text.weekday_short(lang, at.weekday())} {at:%d/%m %H:%M}"
        out["text"] = share_text.text(lang, key, at=label)
    else:
        out["text"] = share_text.text(lang, key)
    out["call_hint"] = share_text.text(lang, "r_bk_call_hint")
    return out


def _handle_booking_status_raw(token, data):
    lang = _reply_language(token, data)
    state = share_db.booking_status(token, (data or {}).get("code"))
    return (_status_reply(state, lang), 200) if state else _booking_not_found(lang)


def _handle_booking_cancel_raw(token, data, client_ip=None):
    lang = _reply_language(token, data)
    result = share_db.cancel_booking_by_code(token, (data or {}).get("code"))
    if result.get("error") == "not_found":
        return _booking_not_found(lang)
    if result.get("error"):
        return {"error": result["error"],
                "message": share_text.text(lang, "r_bk_cancel_too_late")}, 409
    state = share_db.booking_status(token, (data or {}).get("code"))
    return dict(_status_reply(state, lang), ok=True), 200


def handle_booking(token, data, client_ip=None, telegram_user_id=None):
    payload, status = _handle_booking_raw(token, data, client_ip, telegram_user_id)
    return _localized_reply(payload, _reply_language(token, data)), status


def handle_booking_status(token, data, client_ip=None):
    return _handle_booking_status_raw(token, data)


def handle_booking_cancel(token, data, client_ip=None):
    return _handle_booking_cancel_raw(token, data, client_ip)


def handle_contact_click(token, data, client_ip=None):
    """POST /s/<token>/contact {channel} — one tap on a contact button; public, rate limited, answers 204-like {"ok": true}."""
    page = db.get_share_page(token, bump_view=False)
    if not page:
        return {"error": "invalid_token"}, 404
    channel = str((data or {}).get("channel") or "")
    if channel not in ("phone", "zalo", "whatsapp", "telegram"):
        return {"error": "invalid_channel"}, 400
    if _rate_limited("contact", token, client_ip):
        return {"error": "rate_limited"}, 429
    # H7 07/12: the home open on the page when the renter tapped. Only a home of this link is kept (anything else is
    # dropped silently, never an error); a one-home link names its home by itself.
    on_link = _link_listing_ids(page)
    own_ids = [str(x) for x in (page.get("listing_ids") or [])]
    listing_id = (data or {}).get("listing_id") if isinstance(data, dict) else None
    listing_id = str(listing_id) if listing_id not in (None, "") and str(listing_id) in on_link else None
    if listing_id is None and len(own_ids) == 1:
        listing_id = own_ids[0]
    from db import broker_contacts
    broker_contacts.log_click(token, page["broker_id"], channel, client_id=page.get("client_id"), listing_id=listing_id)
    return {"ok": True}, 200


def handle_report(token, data, client_ip=None):
    payload, status = _handle_report_raw(token, data, client_ip)
    return _localized_reply(payload, _reply_language(token, data)), status
