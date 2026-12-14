"""Public share pages: GET /s/<token> (no auth).

Standalone mobile-first pages a broker sends to clients via any channel
(Zalo/SMS/...). Vietnamese, light and dark, TrueNest branding + broker
attribution for commission tracking. One listing opens its detail view; two or
more open a compact list, a detail view per listing and a comparison table,
all inside the same page (views switch with history.pushState). Stdlib only.
"""
import os as _lo, sys as _ls  # repo root on sys.path when run as a script
_ls.path.insert(0, _lo.path.abspath(_lo.path.join(_lo.path.dirname(__file__), "..")))
import hashlib
import html
import json
import math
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
from db import availability as avail_db  # noqa: E402 (AVAIL L1; "availability" is listing_codes above)
from db import vntime  # noqa: E402
from db import viewings as viewings_db  # noqa: E402
from db import broker_page as bp_db  # noqa: E402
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
SEEN_RATE_MAX = 60          # LISTINGREPORT L1: home-screen beacons per link and per IP in the same window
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
<symbol id="i-bed" viewBox="0 0 24 24"><path d="M2 20v-8a2 2 0 0 1 2-2h16a2 2 0 0 1 2 2v8"/><path d="M4 10V6a2 2 0 0 1 2-2h12a2 2 0 0 1 2 2v4"/><path d="M12 4v6"/><path d="M2 18h20"/></symbol>
<symbol id="i-bath" viewBox="0 0 24 24"><path d="M10 4 8 6"/><path d="M17 19v2"/><path d="M2 12h20"/><path d="M7 19v2"/><path d="M9 5 7.621 3.621A2.121 2.121 0 0 0 4 5v12a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-5"/></symbol>
<symbol id="i-area" viewBox="0 0 24 24"><path d="M15 3h6v6"/><path d="m21 3-7 7"/><path d="m3 21 7-7"/><path d="M9 21H3v-6"/></symbol>
<symbol id="i-floor" viewBox="0 0 24 24"><path d="M10 12h4"/><path d="M10 8h4"/><path d="M14 21v-3a2 2 0 0 0-4 0v3"/><path d="M6 10H4a2 2 0 0 0-2 2v7a2 2 0 0 0 2 2h16a2 2 0 0 0 2-2V9a2 2 0 0 0-2-2h-2"/><path d="M6 21V5a2 2 0 0 1 2-2h8a2 2 0 0 1 2 2v16"/></symbol>
<symbol id="i-compass" viewBox="0 0 24 24"><circle cx="12" cy="12" r="10"/><path d="m16.24 7.76-1.804 5.411a2 2 0 0 1-1.265 1.265L7.76 16.24l1.804-5.411a2 2 0 0 1 1.265-1.265z"/></symbol>
<symbol id="i-view" viewBox="0 0 24 24"><path d="M2 12q2.5 2 5 0t5 0 5 0 5 0"/><path d="M2 19q2.5 2 5 0t5 0 5 0 5 0"/><path d="M2 5q2.5 2 5 0t5 0 5 0 5 0"/></symbol>
<symbol id="i-sofa" viewBox="0 0 24 24"><path d="M20 9V6a2 2 0 0 0-2-2H6a2 2 0 0 0-2 2v3"/><path d="M2 16a2 2 0 0 0 2 2h16a2 2 0 0 0 2-2v-5a2 2 0 0 0-4 0v1.5a.5.5 0 0 1-.5.5h-11a.5.5 0 0 1-.5-.5V11a2 2 0 0 0-4 0z"/><path d="M4 18v2"/><path d="M20 18v2"/><path d="M12 4v9"/></symbol>
<symbol id="i-pin" viewBox="0 0 24 24"><path d="M20 10c0 4.993-5.539 10.193-7.399 11.799a1 1 0 0 1-1.202 0C9.539 20.193 4 14.993 4 10a8 8 0 0 1 16 0"/><circle cx="12" cy="10" r="3"/></symbol>
<symbol id="i-phone" viewBox="0 0 24 24"><path d="M13.832 16.568a1 1 0 0 0 1.213-.303l.355-.465A2 2 0 0 1 17 15h3a2 2 0 0 1 2 2v3a2 2 0 0 1-2 2A18 18 0 0 1 2 4a2 2 0 0 1 2-2h3a2 2 0 0 1 2 2v3a2 2 0 0 1-.8 1.6l-.468.351a1 1 0 0 0-.292 1.233 14 14 0 0 0 6.392 6.384"/></symbol>
<symbol id="i-chat" viewBox="0 0 24 24"><path d="M22 17a2 2 0 0 1-2 2H6.828a2 2 0 0 0-1.414.586l-2.202 2.202A.71.71 0 0 1 2 21.286V5a2 2 0 0 1 2-2h16a2 2 0 0 1 2 2z"/></symbol>
<symbol id="i-check" viewBox="0 0 24 24"><path d="M20 6 9 17l-5-5"/></symbol>
<symbol id="i-star" viewBox="0 0 24 24"><path d="M11.525 2.295a.53.53 0 0 1 .95 0l2.31 4.679a2.12 2.12 0 0 0 1.595 1.16l5.166.756a.53.53 0 0 1 .294.904l-3.736 3.638a2.12 2.12 0 0 0-.611 1.878l.882 5.14a.53.53 0 0 1-.771.56l-4.618-2.428a2.12 2.12 0 0 0-1.973 0L6.396 21.01a.53.53 0 0 1-.77-.56l.881-5.139a2.12 2.12 0 0 0-.611-1.879L2.16 9.795a.53.53 0 0 1 .294-.906l5.165-.755a2.12 2.12 0 0 0 1.597-1.16z"/></symbol>
<symbol id="i-cal" viewBox="0 0 24 24"><path d="M8 2v3"/><path d="M16 2v3"/><rect x="3" y="3" width="18" height="18" rx="2"/><path d="M3 9h18"/></symbol>
<symbol id="i-flag" viewBox="0 0 24 24"><path d="M4 22V4a1 1 0 0 1 .4-.8A6 6 0 0 1 8 2c3 0 5 2 7.333 2q2 0 3.067-.8A1 1 0 0 1 20 4v10a1 1 0 0 1-.4.8A6 6 0 0 1 16 16c-3 0-5-2-8-2a6 6 0 0 0-4 1.528"/></symbol>
<symbol id="i-home" viewBox="0 0 24 24"><path d="M15 21v-8a1 1 0 0 0-1-1h-4a1 1 0 0 0-1 1v8"/><path d="M3 10a2 2 0 0 1 .709-1.528l7-6a2 2 0 0 1 2.582 0l7 6A2 2 0 0 1 21 10v9a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/></symbol>
<symbol id="i-list" viewBox="0 0 24 24"><path d="M3 5h.01"/><path d="M3 12h.01"/><path d="M3 19h.01"/><path d="M8 5h13"/><path d="M8 12h13"/><path d="M8 19h13"/></symbol>
<symbol id="i-link" viewBox="0 0 24 24"><path d="m11 6 1.5-1.5a5 5 0 0 1 8.415 3.51A5 5 0 0 1 19.5 11.5L18 13"/><path d="m13 18-1.5 1.5a5 5 0 0 1-8.415-3.51A5 5 0 0 1 4.5 12.5L6 11"/><path d="m9 15 6-6"/></symbol>
<symbol id="i-globe" viewBox="0 0 24 24"><circle cx="12" cy="12" r="10"/><path d="M12 2a14.5 14.5 0 0 0 0 20 14.5 14.5 0 0 0 0-20"/><path d="M2 12h20"/></symbol>
<symbol id="i-alert" viewBox="0 0 24 24"><path d="m21.73 18-8-14a2 2 0 0 0-3.48 0l-8 14A2 2 0 0 0 4 21h16a2 2 0 0 0 1.73-3"/><path d="M12 9v4"/><path d="M12 17h.01"/></symbol>
<symbol id="i-clock" viewBox="0 0 24 24"><circle cx="12" cy="12" r="10"/><path d="M12 6v6l4 2"/></symbol>
<symbol id="i-chevron" viewBox="0 0 24 24"><path d="m9 18 6-6-6-6"/></symbol>
<symbol id="i-send" viewBox="0 0 24 24"><path d="M10.03 15.76a3 3 0 0 0-1.8-1.8l-5.71-2.08a1 1 0 0 1 .1-1.8l17-7a1 1 0 0 1 1.3 1.3l-7 17a1 1 0 0 1-1.86-.04z"/><path d="M20.7 3.3 9.34 14.66"/></symbol>
<symbol id="i-wa" viewBox="0 0 24 24"><path d="M17.472 14.382c-.297-.149-1.758-.867-2.03-.967-.273-.099-.471-.148-.67.15-.197.297-.767.966-.94 1.164-.173.199-.347.223-.644.075-.297-.15-1.255-.463-2.39-1.475-.883-.788-1.48-1.761-1.653-2.059-.173-.297-.018-.458.13-.606.134-.133.298-.347.446-.52.149-.174.198-.298.298-.497.099-.198.05-.371-.025-.52-.075-.149-.669-1.612-.916-2.207-.242-.579-.487-.5-.669-.51-.173-.008-.371-.01-.57-.01-.198 0-.52.074-.792.372-.272.297-1.04 1.016-1.04 2.479 0 1.462 1.065 2.875 1.213 3.074.149.198 2.096 3.2 5.077 4.487.709.306 1.262.489 1.694.625.712.227 1.36.195 1.871.118.571-.085 1.758-.719 2.006-1.413.248-.694.248-1.289.173-1.413-.074-.124-.272-.198-.57-.347m-5.421 7.403h-.004a9.87 9.87 0 01-5.031-1.378l-.361-.214-3.741.982.998-3.648-.235-.374a9.86 9.86 0 01-1.51-5.26c.001-5.45 4.436-9.884 9.888-9.884 2.64 0 5.122 1.03 6.988 2.898a9.825 9.825 0 012.893 6.994c-.003 5.45-4.437 9.884-9.885 9.884m8.413-18.297A11.815 11.815 0 0012.05 0C5.495 0 .16 5.335.157 11.892c0 2.096.547 4.142 1.588 5.945L.057 24l6.305-1.654a11.882 11.882 0 005.683 1.448h.005c6.554 0 11.89-5.335 11.893-11.893a11.821 11.821 0 00-3.48-8.413Z" style="fill:var(--brand-wa)" stroke="none"></path></symbol>
<symbol id="i-zalo" viewBox="0 0 24 24"><path d="M12.49 10.2722v-.4496h1.3467v6.3218h-.7704a.576.576 0 01-.5763-.5729l-.0006.0005a3.273 3.273 0 01-1.9372.6321c-1.8138 0-3.2844-1.4697-3.2844-3.2823 0-1.8125 1.4706-3.2822 3.2844-3.2822a3.273 3.273 0 011.9372.6321l.0006.0005zM6.9188 7.7896v.205c0 .3823-.051.6944-.2995 1.0605l-.03.0343c-.0542.0615-.1815.206-.2421.2843L2.024 14.8h4.8948v.7682a.5764.5764 0 01-.5767.5761H0v-.3622c0-.4436.1102-.6414.2495-.8476L4.8582 9.23H.1922V7.7896h6.7266zm8.5513 8.3548a.4805.4805 0 01-.4803-.4798v-7.875h1.4416v8.3548H15.47zM20.6934 9.6C22.52 9.6 24 11.0807 24 12.9044c0 1.8252-1.4801 3.306-3.3066 3.306-1.8264 0-3.3066-1.4808-3.3066-3.306 0-1.8237 1.4802-3.3044 3.3066-3.3044zm-10.1412 5.253c1.0675 0 1.9324-.8645 1.9324-1.9312 0-1.065-.865-1.9295-1.9324-1.9295s-1.9324.8644-1.9324 1.9295c0 1.0667.865 1.9312 1.9324 1.9312zm10.1412-.0033c1.0737 0 1.945-.8707 1.945-1.9453 0-1.073-.8713-1.9436-1.945-1.9436-1.0753 0-1.945.8706-1.945 1.9436 0 1.0746.8697 1.9453 1.945 1.9453z" style="fill:var(--brand-zalo)" stroke="none"></path></symbol>
<symbol id="i-tg" viewBox="0 0 24 24"><path d="M11.944 0A12 12 0 0 0 0 12a12 12 0 0 0 12 12 12 12 0 0 0 12-12A12 12 0 0 0 12 0a12 12 0 0 0-.056 0zm4.962 7.224c.1-.002.321.023.465.14a.506.506 0 0 1 .171.325c.016.093.036.306.02.472-.18 1.898-.962 6.502-1.36 8.627-.168.9-.499 1.201-.82 1.23-.696.065-1.225-.46-1.9-.902-1.056-.693-1.653-1.124-2.678-1.8-1.185-.78-.417-1.21.258-1.91.177-.184 3.247-2.977 3.307-3.23.007-.032.014-.15-.056-.212s-.174-.041-.249-.024c-.106.024-1.793 1.14-5.061 3.345-.48.33-.913.49-1.302.48-.428-.008-1.252-.241-1.865-.44-.752-.245-1.349-.374-1.297-.789.027-.216.325-.437.893-.663 3.498-1.524 5.83-2.529 6.998-3.014 3.332-1.386 4.025-1.627 4.476-1.635z" style="fill:var(--brand-tg)" stroke="none"></path></symbol>
<symbol id="i-map" viewBox="0 0 24 24"><path d="M14.106 5.553a2 2 0 0 0 1.788 0l3.659-1.83A1 1 0 0 1 21 4.619v12.764a1 1 0 0 1-.553.894l-4.553 2.277a2 2 0 0 1-1.788 0l-4.212-2.106a2 2 0 0 0-1.788 0l-3.659 1.83A1 1 0 0 1 3 19.381V6.618a1 1 0 0 1 .553-.894l4.553-2.277a2 2 0 0 1 1.788 0z"/><path d="M15 5.764v15"/><path d="M9 3.236v15"/></symbol>
<symbol id="i-a-building" viewBox="0 0 24 24"><path d="M10 12h4"/><path d="M10 8h4"/><path d="M14 21v-3a2 2 0 0 0-4 0v3"/><path d="M6 10H4a2 2 0 0 0-2 2v7a2 2 0 0 0 2 2h16a2 2 0 0 0 2-2V9a2 2 0 0 0-2-2h-2"/><path d="M6 21V5a2 2 0 0 1 2-2h8a2 2 0 0 1 2 2v16"/></symbol>
<symbol id="i-a-map" viewBox="0 0 24 24"><path d="M14.106 5.553a2 2 0 0 0 1.788 0l3.659-1.83A1 1 0 0 1 21 4.619v12.764a1 1 0 0 1-.553.894l-4.553 2.277a2 2 0 0 1-1.788 0l-4.212-2.106a2 2 0 0 0-1.788 0l-3.659 1.83A1 1 0 0 1 3 19.381V6.618a1 1 0 0 1 .553-.894l4.553-2.277a2 2 0 0 1 1.788 0z"/><path d="M15 5.764v15"/><path d="M9 3.236v15"/></symbol>
<symbol id="i-a-door" viewBox="0 0 24 24"><path d="M10 21H2"/><path d="M10 3H7a2 2 0 0 0-2 2v16"/><path d="M14 12h.01"/><path d="M19 21V5a2 2 0 0 0-1.675-1.974l-6.163-1.013A1 1 0 0 0 10 3v18a1 1 0 0 0 1.124.992z"/><path d="M22 21h-3"/></symbol>
<symbol id="i-a-home" viewBox="0 0 24 24"><path d="M15 21v-8a1 1 0 0 0-1-1h-4a1 1 0 0 0-1 1v8"/><path d="M3 10a2 2 0 0 1 .709-1.528l7-6a2 2 0 0 1 2.582 0l7 6A2 2 0 0 1 21 10v9a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/></symbol>
<symbol id="i-a-compass" viewBox="0 0 24 24"><circle cx="12" cy="12" r="10"/><path d="m16.24 7.76-1.804 5.411a2 2 0 0 1-1.265 1.265L7.76 16.24l1.804-5.411a2 2 0 0 1 1.265-1.265z"/></symbol>
<symbol id="i-a-paw" viewBox="0 0 24 24"><circle cx="11" cy="4" r="2"/><circle cx="18" cy="8" r="2"/><circle cx="20" cy="16" r="2"/><path d="M9 10a5 5 0 0 1 5 5v3.5a3.5 3.5 0 0 1-6.84 1.045q-.64-2.065-2.7-2.705A3.5 3.5 0 0 1 5.5 10Z"/></symbol>
<symbol id="i-a-bolt" viewBox="0 0 24 24"><path d="M15.914 4a1.5 1.5 0 0 0-2.474-1.561l-9 9A1.5 1.5 0 0 0 5.5 14h4.002a.5.5 0 0 1 .471.666L8.086 20a1.5 1.5 0 0 0 2.475 1.56l9-9A1.5 1.5 0 0 0 18.5 10h-3.997a.5.5 0 0 1-.472-.667z"/></symbol>
<symbol id="i-a-droplet" viewBox="0 0 24 24"><path d="M12 22a7 7 0 0 0 7-7c0-2-1-3.9-3-5.5s-3.5-4-4-6.5c-.5 2.5-2 4.9-4 6.5S5 13 5 15a7 7 0 0 0 7 7"/></symbol>
<symbol id="i-a-receipt" viewBox="0 0 24 24"><path d="M12 17V7"/><path d="M16 8h-6a2 2 0 0 0 0 4h4a2 2 0 0 1 0 4H8"/><path d="M4 3a1 1 0 0 1 1-1 1.3 1.3 0 0 1 .7.2l.933.6a1.3 1.3 0 0 0 1.4 0l.934-.6a1.3 1.3 0 0 1 1.4 0l.933.6a1.3 1.3 0 0 0 1.4 0l.933-.6a1.3 1.3 0 0 1 1.4 0l.934.6a1.3 1.3 0 0 0 1.4 0l.933-.6A1.3 1.3 0 0 1 19 2a1 1 0 0 1 1 1v18a1 1 0 0 1-1 1 1.3 1.3 0 0 1-.7-.2l-.933-.6a1.3 1.3 0 0 0-1.4 0l-.934.6a1.3 1.3 0 0 1-1.4 0l-.933-.6a1.3 1.3 0 0 0-1.4 0l-.933.6a1.3 1.3 0 0 1-1.4 0l-.934-.6a1.3 1.3 0 0 0-1.4 0l-.933.6a1.3 1.3 0 0 1-.7.2 1 1 0 0 1-1-1z"/></symbol>
<symbol id="i-a-car" viewBox="0 0 24 24"><path d="M19 17h2c.6 0 1-.4 1-1v-3c0-.9-.7-1.7-1.5-1.9C18.7 10.6 16 10 16 10s-1.3-1.4-2.2-2.3c-.5-.4-1.1-.7-1.8-.7H5c-.6 0-1.1.4-1.4.9l-1.4 2.9A3.7 3.7 0 0 0 2 12v4c0 .6.4 1 1 1h2"/><circle cx="7" cy="17" r="2"/><path d="M9 17h6"/><circle cx="17" cy="17" r="2"/></symbol>
<symbol id="i-a-sea" viewBox="0 0 24 24"><path d="M10 2v15"/><path d="M7 22a4 4 0 0 1-4-4 1 1 0 0 1 1-1h16a1 1 0 0 1 1 1 4 4 0 0 1-4 4z"/><path d="M9.159 2.46a1 1 0 0 1 1.521-.193l9.977 8.98A1 1 0 0 1 20 13H4a1 1 0 0 1-.824-1.567z"/></symbol>
<symbol id="i-a-city" viewBox="0 0 24 24"><path d="M10 12h4"/><path d="M10 8h4"/><path d="M14 21v-3a2 2 0 0 0-4 0v3"/><path d="M6 10H4a2 2 0 0 0-2 2v7a2 2 0 0 0 2 2h16a2 2 0 0 0 2-2V9a2 2 0 0 0-2-2h-2"/><path d="M6 21V5a2 2 0 0 1 2-2h8a2 2 0 0 1 2 2v16"/></symbol>
<symbol id="i-a-shield" viewBox="0 0 24 24"><path d="M20 13c0 5-3.5 7.5-7.66 8.95a1 1 0 0 1-.67-.01C7.5 20.5 4 18 4 13V6a1 1 0 0 1 1-1c2 0 4.5-1.2 6.24-2.72a1.17 1.17 0 0 1 1.52 0C14.51 3.81 17 5 19 5a1 1 0 0 1 1 1z"/></symbol>
<symbol id="i-a-laundry" viewBox="0 0 24 24"><path d="M3 6h3"/><path d="M17 6h.01"/><rect width="18" height="20" x="3" y="2" rx="2"/><circle cx="12" cy="13" r="5"/><path d="M12 18a2.5 2.5 0 0 0 0-5 2.5 2.5 0 0 1 0-5"/></symbol>
<symbol id="i-a-kitchen" viewBox="0 0 24 24"><path d="M2 12h20"/><path d="M20 12v8a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2v-8"/><path d="m4 8 16-4"/><path d="m8.86 6.78-.45-1.81a2 2 0 0 1 1.45-2.43l1.94-.48a2 2 0 0 1 2.43 1.46l.45 1.8"/></symbol>
<symbol id="i-a-snowflake" viewBox="0 0 24 24"><path d="m10 20-1.25-2.5L6 18"/><path d="M10 4 8.75 6.5 6 6"/><path d="m14 20 1.25-2.5L18 18"/><path d="m14 4 1.25 2.5L18 6"/><path d="m17 21-3-6h-4"/><path d="m17 3-3 6 1.5 3"/><path d="M2 12h6.5L10 9"/><path d="m20 10-1.5 2 1.5 2"/><path d="M22 12h-6.5L14 15"/><path d="m4 10 1.5 2L4 14"/><path d="m7 21 3-6-1.5-3"/><path d="m7 3 3 6h4"/></symbol>
<symbol id="i-a-cleaning" viewBox="0 0 24 24"><path d="M11.017 2.814a1 1 0 0 1 1.966 0l1.051 5.558a2 2 0 0 0 1.594 1.594l5.558 1.051a1 1 0 0 1 0 1.966l-5.558 1.051a2 2 0 0 0-1.594 1.594l-1.051 5.558a1 1 0 0 1-1.966 0l-1.051-5.558a2 2 0 0 0-1.594-1.594l-5.558-1.051a1 1 0 0 1 0-1.966l5.558-1.051a2 2 0 0 0 1.594-1.594z"/><path d="M20 2v4"/><path d="M22 4h-4"/><circle cx="4" cy="20" r="2"/></symbol>
<symbol id="i-a-elevator" viewBox="0 0 24 24"><path d="m21 16-4 4-4-4"/><path d="M17 20V4"/><path d="m3 8 4-4 4 4"/><path d="M7 4v16"/></symbol>
<symbol id="i-a-wifi" viewBox="0 0 24 24"><path d="M12 20h.01"/><path d="M2 8.82a15 15 0 0 1 20 0"/><path d="M5 12.859a10 10 0 0 1 14 0"/><path d="M8.5 16.429a5 5 0 0 1 7 0"/></symbol>
<symbol id="i-a-sofa" viewBox="0 0 24 24"><path d="M20 9V6a2 2 0 0 0-2-2H6a2 2 0 0 0-2 2v3"/><path d="M2 16a2 2 0 0 0 2 2h16a2 2 0 0 0 2-2v-5a2 2 0 0 0-4 0v1.5a.5.5 0 0 1-.5.5h-11a.5.5 0 0 1-.5-.5V11a2 2 0 0 0-4 0z"/><path d="M4 18v2"/><path d="M20 18v2"/><path d="M12 4v9"/></symbol>
<symbol id="i-a-waves" viewBox="0 0 24 24"><path d="M2 12q2.5 2 5 0t5 0 5 0 5 0"/><path d="M2 19q2.5 2 5 0t5 0 5 0 5 0"/><path d="M2 5q2.5 2 5 0t5 0 5 0 5 0"/></symbol>
<symbol id="i-a-dumbbell" viewBox="0 0 24 24"><path d="M17.596 12.768a2 2 0 1 0 2.829-2.829l-1.768-1.767a2 2 0 0 0 2.828-2.829l-2.828-2.828a2 2 0 0 0-2.829 2.828l-1.767-1.768a2 2 0 1 0-2.829 2.829z"/><path d="m2.5 21.5 1.4-1.4"/><path d="m20.1 3.9 1.4-1.4"/><path d="M5.343 21.485a2 2 0 1 0 2.829-2.828l1.767 1.768a2 2 0 1 0 2.829-2.829l-6.364-6.364a2 2 0 1 0-2.829 2.829l1.768 1.767a2 2 0 0 0-2.828 2.829z"/><path d="m9.6 14.4 4.8-4.8"/></symbol>
<symbol id="i-a-lock" viewBox="0 0 24 24"><rect width="18" height="11" x="3" y="11" rx="2" ry="2"/><path d="M7 11V7a5 5 0 0 1 10 0v4"/></symbol>
<symbol id="i-a-eye" viewBox="0 0 24 24"><path d="M2.062 12.348a1 1 0 0 1 0-.696 10.75 10.75 0 0 1 19.876 0 1 1 0 0 1 0 .696 10.75 10.75 0 0 1-19.876 0"/><circle cx="12" cy="12" r="3"/></symbol>
<symbol id="i-a-clock" viewBox="0 0 24 24"><circle cx="12" cy="12" r="10"/><path d="M12 6v6l4 2"/></symbol>
<symbol id="i-a-calendar" viewBox="0 0 24 24"><path d="M8 2v3"/><path d="M16 2v3"/><rect x="3" y="3" width="18" height="18" rx="2"/><path d="M3 9h18"/></symbol>
<symbol id="i-a-tick" viewBox="0 0 24 24"><path d="M20 6 9 17l-5-5"/></symbol>
</defs></svg>"""


# Brand wordmark: plain text (a house/pill logo was tried 1/12 and rejected by the owner).
_WORDMARK = 'TrueNest'


def _ic(name):
    if name in ("wa", "zalo", "tg"):      # S3 badge: brand logo on a white circle (class in v3/tokens.css)
        attrs = _ICON_ATTRS.replace('class="ic"', 'class="ic brand-badge"')
        return f'<svg {attrs}><use href="#i-{name}"/></svg>'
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


_BM_PATH = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="m19 21-7-4-7 4V5a2 2 0 0 1 2-2h10a2 2 0 0 1 2 2v16z"/></svg>'   # bookmark (Khanh 12/12: thay tim)


def _fresh_info(row, now=None):
    """FRESH-LABEL 11/12: {"days": n, "old": bool} for the «xác nhận còn trống n ngày trước» line, or None.
    One source: db.availability._own_age_days (the age own_state uses), so the line always agrees with the chip.
    Availability off or a not-live row -> None."""
    try:
        # Khanh 11/12 «Thiếu dòng xác nhận»: a home under negotiation is still shown «Còn trống» to the client, so it
        # carries the line too (own_state never hides it; the age is the same confirmed/shared age)
        if not row or row.get("status") not in (avail_db.LIVE, "uncertain", "negotiating") or not avail_db.enabled():
            return None
        now = time.time() if now is None else now
        raw = max(0.0, avail_db._own_age_days(row, now))        # old = the chip's own test (raw days > limit), n = whole days
        return {"days": int(raw), "old": raw > avail_db._int("AVAIL_UNCERTAIN_DAYS")}
    except Exception:
        return None


_FRESH_OK = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M20 6 9 17l-5-5"/></svg>'
_FRESH_OLD = '<svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/></svg>'


def fresh_text(fresh, lang="vi"):
    """The line for a fresh dict: (text, old). Within the limit: today / yesterday / n days; older: last confirmed."""
    n = int(fresh["days"])
    if fresh.get("old"):
        return share_text.text(lang, "fresh_last", n=n), True
    key = "fresh_today" if n <= 0 else "fresh_yday" if n == 1 else "fresh_days"
    return share_text.text(lang, key, n=n), False


def fresh_icon(old):
    return _FRESH_OLD if old else _FRESH_OK


def _fresh_span(f, lang):
    fr = f.get("fresh")
    if not fr:
        return ""
    text, old = fresh_text(fr, lang)
    return f'<span class="fr{" fr--old" if old else ""}">{fresh_icon(old)}{_esc(text)}</span>'


def _row_card(f, lang="vi", pick=False):
    """One home of the many-homes page: surface row, photo left, price, name, one line of facts with icons (v3 .v3-sp),
    status chip. No availability line (the chip carries «Từ dd/mm»).
    pick (BOOKALL 08/12): the row carries what the confirm step needs (data-*) and, unless rented, a small bookmark on the
    photo's top-right corner that adds / removes the home to the viewing list."""
    photos = f["photos"]
    thumb = _img(f["photo_thumbs"][0], photos[0], "", 208, 208) if photos else _ic("home")
    if pick and not f["rented"]:
        word = _esc(share_text.text(lang, "bk_add"))
        thumb += (f'<span class="bk2-bm gl gl--l" role="button" tabindex="0" data-bm="{_esc(f["id"])}" aria-pressed="false" '
                  f'aria-label="{word}">{_BM_PATH}</span>')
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
    pick_attrs = ""
    if pick:
        number, unit, _per = _price_parts3(f, lang)
        price_s = (number + " " + unit).strip() if f["price_num"] else ""
        pick_attrs = (f' data-lid="{_esc(f["id"])}" data-title="{_esc(f["title"])}" data-price-s="{_esc(price_s)}"'
                      f' data-thumb="{_esc(f["photo_thumbs"][0] if photos else "")}"')
    return (
        f'<a class="lrow s2-lrow"{rented_attr}{pick_attrs} href="#can-{f["n"]}" data-go="can-{f["n"]}">'
        f'<span class="lrow__img">{thumb}</span>'
        f'<span class="s2-lrow__bd">{_price_row(f, lang)}'
        f'<span class="s2-lrow__n">{_esc(f["title"])}</span>'
        f'<span class="s2-lrow__l">{"".join(bits)}</span>{extra}'
        f'{_fresh_span(f, lang)}{_status_chip(f, lang)}</span></a>')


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
    icons = {"zalo": "zalo", "whatsapp": "wa", "telegram": "tg"}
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
    summary = broker[4] if len(broker) > 4 else None
    rating = ""
    if summary:
        avg = summary["avg_text"]["vi" if lang in ("vi", "ru") else "en"]
        rating = (f'<div class="broker-b__rate" data-rate>{_ic("star")}'
                  f'<span>{_esc(share_text.rating_line(lang, avg, summary["n"]))}</span></div>')
    qr_dialog = ""
    qr_item = next((m for m in methods if m["ch"] == "zalo" and m["qr"]), None)
    if qr_item:
        # CONTACTSET 30/11: the broker uploaded a Zalo QR, so the Zalo way opens a frame with the code (and the link).
        qr_dialog = (f'<div class="zqr" data-zqr hidden role="dialog" aria-modal="true" aria-label="{_esc(share_text.text(lang, "r_zalo_qr"))}">'
                     f'<div class="zqr__box"><img src="{_esc(qr_item["qr"])}" alt="{_esc(share_text.text(lang, "r_zalo_qr"))}" '
                     f'class="zqr__img"><p class="zqr__t">{_esc(share_text.text(lang, "r_zalo_qr"))}</p>'
                     f'<a class="chip chip--blue" data-contact="zalo" href="{_esc(qr_item["href"])}" rel="noopener">'
                     f'{_ic("zalo")}{_esc(share_text.text(lang, "r_zalo_qr_link"))}</a>'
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
            f'<div class="broker-b__t"><b>{_esc(bname)}</b>{rating}{phone_line}</div>{action}{sheet}{qr_dialog}</section>')


def _picked_block(broker, lang, days, line_key="r_broker_picked"):
    """Many-homes page: surface block with the broker's avatar, name, the «picked these homes for you» line and, when the
    link expires, a count box (days left, big number + small word). days=None (no expiry): no count box."""
    bname = broker[0]
    initial = (bname.strip()[:1] or "T").upper()
    count = (f'<span class="s2-mb__cnt" data-expires><span class="n">{days}</span>'
             f'<small>{_esc(_lt(lang, "days_left_l"))}</small></span>' if days is not None else "")
    return (f'<section class="s2-mb"><span class="avatar">{_esc(initial)}</span>'
            f'<span class="s2-mb__t"><b>{_esc(bname)}</b>{_esc(share_text.text(lang, line_key))}</span>'
            f'{count}</section>')


def _day_label(day, lang):
    import datetime
    d = datetime.date.fromisoformat(day)
    return f"{share_text.weekday_short(lang, d.weekday())} {d.day:02d}/{d.month:02d}"


def _booking_form(f, lang="vi", nested=False, client_pronoun="bạn", multi=False):
    """Three quick days plus the shared calendar; all seven slot groups stay in the form.
    multi (BOOKALL 08/12): the one form of the many-homes page (confirm step): no single home, the homes come from the
    viewing list the page script keeps; data-form="bookall" so the single-home submit handler leaves it alone."""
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
    phone_key = "bk_phn" if multi else "phone_note"
    phone_note = f'<p class="meta" data-phone-note>{t(phone_key)}</p>' if t(phone_key) else ""
    cls = "detail-segment card-pad" if nested else "card-b card-pad"
    sec_title = t("bk_c_day") if multi else t("book")
    form_kind, section_id = ("bookall", "book-all") if multi else ("book", f"book-{k}")
    if multi:
        lid = ""
    submit_label = t("bk_submit", n=1) if multi else t("send")
    submit_raw = f' data-label="{_esc(share_text.TEXT[lang]["bk_submit"])}"' if multi else ""
    name_value = f' value="{_esc(f["prefill_name"])}"' if f.get("prefill_name") else ""
    return f'''<section class="{cls}" id="{section_id}">
      <div class="sec__h"><span>{sec_title}</span><small>{t("r_vn_time")}</small></div>
      <form data-form="{form_kind}" data-listing="{lid}" data-today="{choices[0]["date"]}" data-last="{choices[-1]["date"]}"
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
          <button type="submit" class="btn btn--block"{submit_raw}>{submit_label}</button>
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


def _pick_block(f, lang):
    """BOOKALL 08/12 (mock 02/03/04): on the detail of a many-homes link the booking form is gone; one button adds the home
    to the viewing list (or removes it) and one line tells what comes next. A rented home cannot be added (disabled
    button + why). The page script flips the texts (data-pick-*); a home that already has a request shows its state."""
    lid = _esc(f["id"])
    t = lambda key, **kw: _esc(share_text.text(lang, key, **kw))
    if f["rented"]:
        return (f'<section class="card-b card-pad bk2-pick" data-pick-block="{lid}">'
                f'<button type="button" class="btn btn--block bk2-dis" disabled aria-disabled="true">{t("bk_add")}</button>'
                f'<p class="meta bk2-pick__n"><b>{t("bk_r_b")}</b>{t("bk_r_s")}</p></section>')
    # P1 (Khanh 08/12): the add button lives in the pinned bottom bar (_book_bar); this block only shows the state of a home
    # that already has a request.
    return (f'<section class="card-b card-pad bk2-pick" data-pick-block="{lid}" hidden>'
            f'<span class="chip bk2-pick__chip" data-pick-state></span></section>')


def _detail_heart(f, lang, size="d"):
    """The small glass heart on the photo's top-right corner of a home's detail (size "d"); size "l" = the smaller one of a
    list row / grid cell (M-MAUD 11/12: /m/ rows, grid and featured cards use the same heart)."""
    word = _esc(share_text.text(lang, "bk_add"))
    return (f'<span class="bk2-bm gl gl--{"l" if size == "l" else "d"}" role="button" tabindex="0" data-bm="{_esc(f["id"])}" '
            f'aria-pressed="false" aria-label="{word}">{_BM_PATH}</span>')


def _book_bar(lang, two=False):
    """P1: the one thin bar pinned to the bottom of a link page. List: «Danh sách xem · N căn [Đặt lịch xem]»; a home's
    detail (M-MAUD 11/12, mẫu D-5a/D-5c, Khanh duyệt s-1/s-2): a small «Danh sách xem · N căn» line (only when N >= 1), then
    two buttons NOT split evenly: add / added (narrow, secondary) | «Đặt lịch xem» (wide, primary); a one-home link shows only
    «Đặt lịch xem». ONE markup for /s/ and /m/; the page script switches the mode (class p2bar) and fills the texts.
    two=True starts in the detail mode (the /m/ detail page, drawn by m-save.js)."""
    word = _esc(share_text.text(lang, "bk_bar_l"))
    return (f'<div class="fx bk2-fx" data-bk-bar hidden><div class="p1bar{" p2bar" if two else ""}">'
            f'<p class="p2n" data-bar-line hidden></p>'
            f'<button type="button" class="sum" data-bar-sum{" hidden" if two else ""}><span><small>{word}</small><b data-bar-n></b></span></button>'
            f'<div class="p2row"><button type="button" class="pill" data-bar-pill></button>'
            f'<button type="button" class="pill p2main" data-bar-book{"" if two else " hidden"}>'
            f'{_esc(share_text.text(lang, "bk_bar_book"))}</button></div></div></div>')


_VIEW_ICONS = {
    "list": '<path d="M3 5h.01"/><path d="M3 12h.01"/><path d="M3 19h.01"/><path d="M8 5h13"/><path d="M8 12h13"/><path d="M8 19h13"/>',
    "grid": '<rect width="7" height="7" x="3" y="3" rx="1"/><rect width="7" height="7" x="14" y="3" rx="1"/><rect width="7" height="7" x="14" y="14" rx="1"/><rect width="7" height="7" x="3" y="14" rx="1"/>',
    "map": '<path d="M20 10c0 4.993-5.539 10.193-7.399 11.799a1 1 0 0 1-1.202 0C9.539 20.193 4 14.993 4 10a8 8 0 0 1 16 0"/><circle cx="12" cy="10" r="3"/>',
}


def _view_bar(n, lang, has_map):
    """BOOKALL 12/13 + SMAP: «n homes» and the List / Grid / Map switch above the homes of a many-homes link."""
    modes = ("list", "grid") + (("map",) if has_map else ())
    chips = "".join(
        f'<button type="button" class="chip{" chip--sel" if m == "list" else ""}" data-view-set="{m}" '
        f'aria-pressed="{"true" if m == "list" else "false"}"><svg viewBox="0 0 24 24" aria-hidden="true">'
        f'{_VIEW_ICONS[m]}</svg>{_esc(share_text.text(lang, "bk_v_" + m))}</button>' for m in modes)
    return (f'<div class="bk2-bar" data-viewbar><span class="cnt">{_esc(share_text.text(lang, "bk_v_cnt", n=n))}</span>'
            f'<span class="seg" role="group">{chips}</span></div>')


def _confirm_view(top, lang, first, pronoun, one=False):
    """BOOKALL 06/06b/06c/07: the confirm step. The homes (a tick for each) come from the viewing list; one day + part of day;
    the renter's details; one send for all ticked homes. The sent screen replaces the form in place."""
    t = lambda key, **kw: _esc(share_text.text(lang, key, **kw))
    form = _booking_form(first, lang, nested=False, client_pronoun=pronoun, multi=True)
    return (f'<div class="view" id="v-bk" hidden>{top}'
            f'<div class="backbar"><button type="button" data-go="list">'
            f'{_esc(share_text.text(lang, "bk_back_one" if one else "back"))}</button><span></span></div>'   # one-home link: back = its detail
            f'<div class="s2-mh" data-bk-hide-sent><h1>{t("bk_c_h")}</h1><p class="s2-mh__sub">{t("bk_c_sub")}</p></div>'
            f'<section class="card-b card-pad" data-bk-hide-sent><h2 class="bk2-t" data-bk-homes-t>{t("bk_c_card", n=0)}</h2>'
            f'<p class="bk2-sub">{t("bk_c_hint")}</p><div data-bk-homes></div></section>'
            f'{form}</div>')


# SMAP 08/12: pins closer than this many px (at the 366 px frame of a 390 px screen) are one group; a group is laid on a ring.
_PIN_FRAME_W = 366.0
_PIN_GROUP_PX = 30.0
_PIN_RING_PX = 15.0


def _spread_pins(spots):
    """[(left %, top %, dx px, dy px)] for map pins at spots [(left %, top %)]. Pins less than 30 px apart (chained) form a
    group; a group of 2+ sits on a 15 px ring around its centre, the first at the top, the rest clockwise. The % stay the
    group centre (so a resize keeps the pins together); the ring offset is in px."""
    count = len(spots)
    px = [(x / 100 * _PIN_FRAME_W, y / 100 * _PIN_FRAME_W * 0.75) for x, y in spots]
    parent = list(range(count))

    def root(i):
        while parent[i] != i:
            i = parent[i]
        return i
    for i in range(count):
        for j in range(i + 1, count):
            if math.hypot(px[i][0] - px[j][0], px[i][1] - px[j][1]) < _PIN_GROUP_PX:
                parent[root(j)] = root(i)
    out = [(spots[i][0], spots[i][1], 0.0, 0.0) for i in range(count)]
    for g in {root(i) for i in range(count)}:
        members = [i for i in range(count) if root(i) == g]
        if len(members) < 2:
            continue
        cx = sum(spots[i][0] for i in members) / len(members)
        cy = sum(spots[i][1] for i in members) / len(members)
        for k, i in enumerate(members):
            angle = -math.pi / 2 + 2 * math.pi * k / len(members)
            out[i] = (round(cx, 2), round(cy, 2), round(_PIN_RING_PX * math.cos(angle), 1),
                      round(_PIN_RING_PX * math.sin(angle), 1))
    return out


def _map_panel(facts, rows, lang):
    """SMAP 08/12: the «Map» mode of a many-homes link: ONE signed Google Static image (made on the server, never an
    interactive map), a numbered pin per home of THIS link at the approximate spot (geo.map_geo.resolve_map_target, the same
    blurred target the detail map uses), the approximate-position note, then every home as a card (the ones with no spot
    included, they just have no pin). Returns "" when no home has a spot or the map keys are missing (the Map switch is
    then not offered)."""
    try:
        from geo import map_geo, map_google
        catalog = map_geo.load_catalog()
        located = []
        for f, row in zip(facts, rows):
            target = map_geo.resolve_map_target(row.get("parsed") or {}, catalog=catalog)
            if target:
                located.append((f, target))
        built = map_google.area_map([(t["lat"], t["lon"]) for _f, t in located], lang=lang) if located else None
    except Exception:
        log.warning("share map failed", exc_info=True)
        built = None
    if not built:
        return ""
    pins = []
    for (f, _t), (left, top, dx, dy) in zip(located, _spread_pins(built["spots"])):
        off = " off" if f["rented"] else ""
        pins.append(f'<a class="sm-pin{off}" href="#can-{f["n"]}" data-go="can-{f["n"]}" data-pin="{_esc(f["id"])}" '
                    f'style="left:{left}%;top:{top}%;--dx:{dx}px;--dy:{dy}px" '
                    f'aria-label="{_esc(share_text.text(lang, "listing", n=f["n"]))}: {_esc(f["title"])}">{f["n"]}</a>')
    placed = {f["id"] for f, _t in located}
    cards = []
    for f in facts:
        number, unit, _per = _price_parts3(f, lang)
        price_s = (number + " " + unit).strip() if f["price_num"] else ""
        small = " · ".join(x for x in (price_s, f["area_label"]) if x)
        chip = (f'<span class="chip chip--rented">{_esc(share_text.text(lang, "rented_status"))}</span>' if f["rented"] else
                f'<span class="chip chip--open" data-sel-chip="{_esc(f["id"])}" hidden>{_esc(share_text.text(lang, "bk_chip"))}</span>')
        thumb = (f'<img src="{_esc(f["photo_thumbs"][0])}" alt="" width="44" height="44" loading="lazy">'
                 if f["photos"] else f'<span class="sm-card__ph">{_ic("home")}</span>')
        cards.append(f'<a class="sm-card{" off" if f["rented"] else ""}" href="#can-{f["n"]}" data-go="can-{f["n"]}">'
                     f'<span class="no">{f["n"]}</span>{thumb}<span class="t"><b>{_esc(f["title"])}</b>'
                     f'<small>{_esc(small)}</small>{chip}</span></a>')
    missing = sum(1 for f in facts if f["id"] not in placed)
    miss = (f'<p class="sm-miss" data-map-miss>{_esc(share_text.text(lang, "bk_m_miss1" if missing == 1 else "bk_m_miss", n=missing))}</p>'
            if missing else "")
    return (f'<section class="sm-panel" data-map-panel>'
            f'<div class="sm-wrap"><div class="sm-frame" data-mapframe><picture>'
            f'<source media="(prefers-color-scheme: dark)" srcset="{_esc(built["url_dark"])}">'
            f'<img class="sm-img" src="{_esc(built["url"])}" alt="" loading="lazy" referrerpolicy="no-referrer" '
            f'onerror="this.remove()"></picture>'
            f'<b class="sm-chip">{_esc(share_text.text(lang, "bk_m_chip"))}</b>{"".join(pins)}</div></div>'
            f'<p class="sm-note">{_esc(share_text.text(lang, "bk_m_note"))}</p>'
            f'<div class="sm-cards">{"".join(cards)}</div>{miss}</section>')


def _late_contact(broker, lang):
    """BOOKALL 11: the broker's own ways to reach him as buttons (Call / Zalo / Telegram ...), kept in a template the page
    script copies into the «not confirmed yet» card. Empty when the broker's contact is hidden (PHONEGATE)."""
    names = {"phone": "r_ch_call", "zalo": "r_ch_zalo", "telegram": "r_ch_telegram", "whatsapp": "r_ch_whatsapp"}
    links = []
    for i, m in enumerate(_contact_methods(broker, lang)):
        cls = "btn" if i == 0 else "btn btn--sub"
        links.append(f'<a class="{cls}" data-contact="{m["ch"]}" href="{_esc(m["href"])}" rel="noopener">'
                     f'{_esc(share_text.text(lang, names[m["ch"]]))}</a>')
    return f'<template data-late-contact>{"".join(links)}</template>' if links else ""


_BK_JS_KEYS = tuple(k for k in share_text.TEXT["vi"] if k.startswith("bk_")) + (
    "r_bk_cancel", "r_bk_cancel_confirm", "r_bk_cancel_too_late", "r_bk_keep", "r_bk_loading", "r_bk_net", "r_retry",
    "r_bk_expired", "r_bk_declined", "r_bk_call_hint", "r_zalo_qr_close", "r_band_from", "rented_status")


def _bk_texts(lang):
    """Raw sentences for the many-homes page script (placeholders {n} {y} {name} {hour} {at} stay for the script to fill)
    plus the short weekday names; one JSON attribute on the app frame."""
    table = share_text.TEXT.get(lang, share_text.TEXT["vi"])
    data = {k: table.get(k, share_text.TEXT["vi"].get(k, "")) for k in _BK_JS_KEYS}
    data["wd"] = [share_text.weekday_short(lang, i) for i in range(7)]
    return _esc(json.dumps(data, ensure_ascii=False))


_SQ_PRESETS = ("Q1", "Q2", "Q3", "Q4", "Q5", "Q6")
_SQ_JS_KEYS = tuple(k for k in share_text.TEXT["vi"] if k.startswith("sq_")) + ("sending", "network", "send_failed")


def _sq_texts(lang):
    """The words of the ask block for the page script, one JSON attribute on the app frame."""
    table = share_text.TEXT.get(lang, share_text.TEXT["vi"])
    return _esc(json.dumps({k: table.get(k, share_text.TEXT["vi"].get(k, "")) for k in _SQ_JS_KEYS}, ensure_ascii=False))


def _sq_quick(f, lang):
    """«From the listing» answers the page gives at once, only from the home's own data (mock 02). Q4 is not answered:
    the data holds a fee, not whether the rent includes it. Q6 is not answered either: the move-in state changes often
    and is already shown in the terms block, so «when can I move in» goes to the agent. Missing data -> no entry -> the question goes to the agent."""
    t = lambda key: share_text.text(lang, key)
    out = {}
    if f.get("deposit"):
        out["Q1"] = share_text.text(lang, "sq_a1", v=f["deposit"])
    if f.get("min_lease"):
        out["Q2"] = f'{t("min_lease")}: {f["min_lease"]}'
    util = [f'{t(label)}: {f[field]}' for label, field in (("electricity", "electricity"), ("water", "water")) if f.get(field)]
    if util:
        out["Q3"] = " · ".join(util)
    if f.get("pet"):
        out["Q5"] = f'{t("pets")}: {f["pet"]}'
    return out


def _ask_block(f, lang):
    """SASKQ 09/12 (mock 01b-07): the question block of a home's detail. The page script fills the list of the guest's
    questions, the «from the listing» card, the counters and the states."""
    t = lambda key: _esc(share_text.text(lang, key))
    chips = "".join(
        f'<button type="button" class="chip" data-preset="{p}" aria-pressed="false">{t("sq_q" + p[1])}</button>'
        for p in _SQ_PRESETS)
    qa = _esc(json.dumps(_sq_quick(f, lang), ensure_ascii=False))
    return (f'<section class="card-b card-pad sq" data-ask="{_esc(f["id"])}" data-qa="{qa}">'
            f'<h2 class="sq-t">{t("sq_t")}</h2>'
            f'<p class="sq-ok" data-sq-ok role="status" hidden></p>'
            f'<div data-sq-list></div>'
            f'<p class="sq-sub">{t("sq_sub")}</p>'
            f'<div class="sq-chips">{chips}</div>'
            f'<div data-sq-quick></div>'
            f'<label class="field"><textarea rows="3" maxlength="300" data-sq-text placeholder="{t("sq_ph")}" '
            f'aria-label="{t("sq_t")}"></textarea>'
            f'<small class="field-error" data-sq-err role="alert"></small></label>'
            f'<p class="sq-cnt" data-sq-cnt></p>'
            f'<p class="sq-lock" data-sq-lock role="status" hidden></p>'
            f'<button type="button" class="btn btn--block" data-sq-send disabled aria-disabled="true">{t("sq_send")}</button>'
            f'</section>')


def _detail(f, total, lang="vi", broker=("", "", ""), client_pronoun="bạn", pick=False, ask=False, one_bar=False):
    k = f["n"]
    gallery = _gallery(f, total, lang)

    warning = ""
    fr = f.get("fresh")
    if f["uncertain"]:
        stale = (share_text.text(lang, "fresh_stale", n=int(fr["days"])) if fr and fr.get("old")
                 else share_text.text(lang, "uncertain_warning"))
        warning = f'<div class="avail-warn">{_esc(stale)}</div>'
    elif fr and not fr.get("old"):
        text, _old = fresh_text(fr, lang)
        warning = f'<div class="frd">{fresh_icon(False)}{_esc(text)}</div>'
    elif fr:        # old but the chip flag is off (/m/ has no chip): same frame
        warning = f'<div class="avail-warn">{_esc(share_text.text(lang, "fresh_stale", n=int(fr["days"])))}</div>'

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
    if pick:
        # many-homes link: no form here, the booking is made once on the list page (BOOKALL 08/12)
        tail = f'<section class="card-b detail-actions">{_report_form(f, lang, nested=True)}</section>'
    elif one_bar and not f["rented"]:
        # M-MAUD 11/12 (Khanh duyệt s-2): a one-home link has no booking form in the page; one bottom button «Đặt lịch xem»
        # opens the BOOKALL confirm step. The empty anchor is where the request's status card is drawn (bkHost).
        tail = f'<section class="card-b detail-actions">{_report_form(f, lang, nested=True)}</section>'
    elif f["rented"]:
        tail = (f'<section class="card-b detail-actions"><section class="detail-segment card-pad">'
                f'<p class="meta">{_esc(share_text.text(lang, "rented_note"))}</p></section>'
                f'{_report_form(f, lang, nested=True)}</section>')
    else:
        tail = (f'<section class="card-b detail-actions">'
                f'{_booking_form(f, lang, nested=True, client_pronoun=client_pronoun)}'
                f'{_report_form(f, lang, nested=True)}</section>')
        # SNOBAR 07/12 (Khanh: "Sao có 2 nút vậy? Vậy bỏ nút ở đáy đi"): no pinned bar; the in-page form's
        # «Gửi yêu cầu» is the only way to book.
    pick_block = _pick_block(f, lang) if pick else ""
    if one_bar and not f["rented"]:
        # Điều phối 11/12: the status card of a booked one-home link sits right under the price/specs (first 390x844 frame)
        pick_block = f'<div class="bk1-slot"><section data-bk-anchor="{_esc(f["id"])}" hidden></section></div>'
    if pick and not f["rented"]:
        head = head.replace('<div class="s2-ph" data-gallery>', '<div class="s2-ph" data-gallery>' + _detail_heart(f, lang), 1)
    return f"""
    <section class="detail" id="detail-{k}">
      {head}
      {pick_block}
      {_broker_card(broker, lang)}
      {map_block}
      {_info_blocks(f, lang)}
      {_ask_block(f, lang) if ask and not f["rented"] else ""}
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
var a=e.target.closest&&e.target.closest('[data-contact]'); if(!a||!sharePath||app.hasAttribute('data-own')) return;
var v=a.closest('.view')||document.querySelector('.view:not([hidden])'), f=v&&v.querySelector('[data-listing]');
var raw=JSON.stringify({channel:a.getAttribute('data-contact'),listing_id:(f&&f.getAttribute('data-listing'))||'',src:app.getAttribute('data-src')||''});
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
var bkHook=null;   /* BOOKALL: the many-homes script listens to every status answer */
/* SCARD 12/12: data-bk-seed = this renter's bookings when the page was opened from the renter bot (/s/<token>?b=<code>,
   checked by the server). They join the stored list; blocked storage keeps them in memory for the visit, and a seed the
   page forgets (cancelled, unknown) stays forgotten until the next open. */
var bkSeed=[],bkSeedGone={};
try{bkSeed=JSON.parse(app.getAttribute('data-bk-seed')||'[]');if(!Array.isArray(bkSeed)){bkSeed=[];}}catch(e){bkSeed=[];}
var bookStore={
  key:'tn_bk_'+shareToken,
  read:function(){
    var a=[];try{a=JSON.parse(localStorage.getItem(this.key)||'[]');if(!Array.isArray(a)){a=[];}}catch(e){a=[];}
    var add=[];   /* the bot's booking first: one card per home, the newest request wins */
    bkSeed.forEach(function(s){
      if(s&&s.l&&s.c&&!bkSeedGone[s.c]&&!a.some(function(x){return x&&x.c===s.c;})){add.push({l:s.l,c:s.c,v:s.v||'',t:0});}
    });
    return add.concat(a);
  },
  write:function(items){
    bkSeed.forEach(function(s){if(s&&!items.some(function(x){return x&&x.c===s.c;})){bkSeedGone[s.c]=1;}});
    try{localStorage.setItem(this.key,JSON.stringify(items.slice(0,20)));}catch(e){}
  },
  add:function(l,c,extra){
    var a=this.read().filter(function(x){return x.c!==c;});
    var e={l:l,c:c,t:Date.now()};
    if(extra){for(var k in extra){if(extra.hasOwnProperty(k)){e[k]=extra[k];}}}
    a.unshift(e);this.write(a);
  }
};
var bkLook=app.getAttribute('data-bk-look')||'';   /* SCARD2 12/12: card look option (BK_LOOK); "" = the card as before */
function bkHost(l){
  var an=document.querySelector('[data-bk-anchor="'+l+'"]');   /* M-MAUD 11/12: one-home link without its form */
  if(an&&bkLook==='3'){   /* SCARD2 option 3: the card sits above the photo, the first thing under the header */
    var gal=an.closest('.detail');gal=gal&&gal.querySelector('[data-gallery]');
    if(gal){
      var gh=gal.previousElementSibling;
      if(gh&&gh.hasAttribute('data-bk-host')){return gh;}
      gh=document.createElement('div');gh.setAttribute('data-bk-host','');gh.hidden=true;gal.parentNode.insertBefore(gh,gal);return gh;
    }
  }
  if(an){
    var ah=an.previousElementSibling;
    if(ah&&ah.hasAttribute('data-bk-host')){return ah;}
    ah=document.createElement('div');ah.setAttribute('data-bk-host','');ah.hidden=true;an.parentNode.insertBefore(ah,an);return ah;
  }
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
  /* M-MAUD 11/12: a one-home link has no form; the same rule hides / shows its bottom «Dat lich xem» */
  (window.tnBkHide=window.tnBkHide||{})[l]=!!hide;if(window.tnBkBar){window.tnBkBar();}
}
function bkForget(x){
  bookStore.write(bookStore.read().filter(function(y){return y.c!==x.c;}));
  var h=bkHost(x.l);if(h){h.textContent='';h.hidden=true;}
  bkVis(x.l,false);
  if(bkHook){bkHook(x,'gone',null);}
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
  }else if(bkLook&&(r.state==='pending'||r.state==='confirmed')){
    /* SCARD2 12/12: the look options add a status icon in front of the sentence (no new words) */
    var hd=bkEl('div','bk-card__hd'),ic=bkEl('span','bk-card__ic');ic.setAttribute('aria-hidden','true');
    ic.innerHTML='<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><use href="#i-'+(r.state==='pending'?'clock':'check')+'"/></svg>';
    var t=r.text||'',lab=r.at_label||'',at=lab?t.indexOf(lab):-1;
    var split=bkLook==='4'&&r.at_time&&at>0&&/^[\\s.。!]*$/.test(t.slice(at+lab.length));
    hd.appendChild(ic);hd.appendChild(bkEl('p','bk-card__t',split?t.slice(0,at).replace(/\\s+$/,''):t));card.appendChild(hd);
    if(split||(bkLook==='4'&&r.state==='pending'&&r.at_time)){   /* SCARD2 PA4: the time on its own line, big, number font: hour first, then the day */
      var wn=bkEl('p','bk-card__when');wn.setAttribute('data-bk-when','');
      /* only the digits take the number font (Space Grotesk has no full Vietnamese marks); words stay Be Vietnam Pro */
      var bkNum=function(cls,s){var e=bkEl(cls==='bk-card__hm'?'b':'span',cls);
        String(s||'').split(/(\\d[\\d:\\/.]*)/).forEach(function(p,i){if(p){e.appendChild(bkEl('span',i%2?'bk-n':'',p));}});return e;};
      wn.appendChild(bkNum('bk-card__hm',r.at_time));wn.appendChild(bkNum('bk-card__day',r.at_day));
      card.appendChild(wn);
    }
  }else{
    card.appendChild(bkEl('p','bk-card__t',r.text||''));
  }
  if(mode==='ok'){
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
    if(r.s===200){bkDraw(x,'ok',r.j);if(bkHook){bkHook(x,'ok',r.j);}}
    else if(r.s===404||r.s===401){bkForget(x);}
    else{bkDraw(x,'error');if(bkHook){bkHook(x,'err',null);}}
  },function(){bkDraw(x,'error');if(bkHook){bkHook(x,'err',null);}});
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
    if(h==='dat-lich'&&document.getElementById('v-bk')){return 'v-bk';}
    if(/^can-\\d+$/.test(h)&&document.getElementById('v-'+h)){return 'v-'+h;}
    var vl=document.getElementById('v-list');
    if(vl&&vl.hasAttribute('data-bk-one')){return 'v-can-1';}   /* M-MAUD 11/12: a one-home link opens on its detail */
    return vl?'v-list':views[0].id;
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
    if(window.bkShown){window.bkShown(id);}
    seenHome(id);
  }
  /* LISTINGREPORT L1: the screen of one home of a several-home link opened -> one beacon, never from the broker's own open. */
  var seenSent={};
  function seenHome(id){
    if(single||!sharePath||app.hasAttribute('data-own')||!/^v-can-/.test(id)||seenSent[id]){return;}
    var lid=document.getElementById(id).getAttribute('data-lid');
    if(!lid){return;}
    seenSent[id]=1;
    var raw=JSON.stringify({listing_id:lid,src:app.getAttribute('data-src')||''});
    try{ if(!(navigator.sendBeacon&&navigator.sendBeacon(sharePath+'/seen',new Blob([raw],{type:'application/json'})))) fetch(sharePath+'/seen',{method:'POST',headers:{'Content-Type':'application/json'},body:raw,keepalive:true}); }catch(_){}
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
      else{var bb1=document.querySelector('[data-bk-bar]:not([hidden]) [data-bar-book]:not([hidden])');if(bb1){bb1.click();}}   /* M-MAUD 11/12: no form -> the bottom «Đặt lịch xem» */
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


# BOOKALL + SMAP 08/12: the many-homes page script. Runs only on a page that has [data-bk-multi] (the list view of a link
# with two or more homes). Keeps the viewing list in localStorage (tn_sel_<token>, the booking codes stay in tn_bk_<token>
# like the single-home page), books all ticked homes in ONE request, draws the request / confirmed / not-confirmed-yet
# cards on top of the list from /booking-status, and switches List / Grid / Map. Storage that throws (blocked) never stops
# the page: the list then lives in memory for the visit.
# Khanh 11/12 «một lần đặt = một thẻ»: the request card of ONE viewing (pending / late / confirmed / declined, one cancel
# for the whole viewing), shared by /s/ (BOOKALL renderGroups) and /m/ (m-save.js). Draws only; each page owns its clicks
# ([data-g-cancel] [data-g-cancel-yes] [data-g-cancel-no] [data-g-close] [data-g-retry]) and its data. ctx: res (code ->
# /booking-status answer | 'err' | undefined while loading), ask/gmsg (per group), T (bk texts), msg (net-title, loading,
# retry, cancel, cancel-confirm, keep), brokerName, callHref(), lateTpl (<template> with contact buttons or null),
# row(x) -> {title, thumb}, wd (short weekday names).
BKGROUP_JS = r"""
var tnBk=(function(){
function pad(n){return (n<10?'0':'')+n;}
function bkEl(tag,cls,text){var e=document.createElement(tag);if(cls){e.className=cls;}if(text){e.textContent=text;}return e;}
function isoOfTs(ts){var d=new Date((ts+25200)*1000);return d.getUTCFullYear()+'-'+pad(d.getUTCMonth()+1)+'-'+pad(d.getUTCDate());}
function timeOfTs(ts){var d=new Date((ts+25200)*1000);return pad(d.getUTCHours())+':'+pad(d.getUTCMinutes());}
function dayLabel(iso,T,wdn){
  var p=iso.split('-'),y=+p[0],m=+p[1],d=+p[2];
  var n=new Date(Date.now()+25200000);
  var base=Date.UTC(n.getUTCFullYear(),n.getUTCMonth(),n.getUTCDate());
  var diff=Math.round((Date.UTC(y,m-1,d)-base)/86400000);
  var dm=pad(d)+'/'+pad(m);
  if(diff>=0&&diff<=2){return T('dw_'+diff)+' '+dm;}
  var wd=(new Date(Date.UTC(y,m-1,d)).getUTCDay()+6)%7;
  return ((wdn&&wdn[wd])||'')+' '+dm;
}
function pillRow_(x,cls,txt,off,c){
  var info=c.row(x)||{},row=bkEl('div','bk2-li'+(off?' bk2-off':''));
  var th=info.thumb;
  if(th){var im=document.createElement('img');im.src=th;im.alt='';im.width=40;im.height=40;row.appendChild(im);}
  var t=bkEl('span','t');t.appendChild(bkEl('b','',info.title||''));row.appendChild(t);
  row.appendChild(bkEl('span','chip'+(cls?' '+cls:''),txt));return row;
}
function btnEl(cls,text,attr){var b=bkEl('button','btn '+cls,text);b.type='button';b.setAttribute(attr,'');return b;}
function drawGroup(g,c){
  var res=c.res,ask=c.ask,gmsg=c.gmsg,T=c.T,msg=c.msg;
  function msg_(k){return T(k);}
  function pillRow(x,cls,txt,off){return pillRow_(x,cls,txt,off,c);}
  var rs=g.items.map(function(x){return {x:x,r:res[x.c]};});
  var card=bkEl('section','card-b card-pad bk2-stat');card.setAttribute('data-bk-group',g.k);card.setAttribute('role','status');
  function mk(kind){card.setAttribute('data-bk-card',kind);}
  if(rs.some(function(o){return o.r===undefined;})){
    mk('loading');card.appendChild(bkEl('p','meta',msg('loading')));return card;
  }
  if(rs.some(function(o){return o.r==='err';})){
    mk('error');card.appendChild(bkEl('p','bk2-t',msg('net-title')));
    var rb=btnEl('btn--sub btn--block',msg('retry'),'data-g-retry');rb.style.marginTop='8px';card.appendChild(rb);return card;
  }
  var live=rs.filter(function(o){return o.r.state!=='cancelled';});
  if(!live.length){return null;}
  var conf_=live.filter(function(o){return o.r.state==='confirmed';}),pend=live.filter(function(o){return o.r.state==='pending';});
  var dec=live.filter(function(o){return o.r.state==='declined';}),n=live.length;
  var canCancel=live.every(function(o){return o.r.can_cancel!==false;})&&!gmsg[g.k];
  function cancelBlock(label,kept){
    if(ask[g.k]){
      var p=bkEl('p','meta',msg('cancel-confirm'));p.setAttribute('data-cancel-confirm','');card.appendChild(p);
      var row=bkEl('div','bk-card__row');
      row.appendChild(btnEl('bk-card__btn bk-card__btn--bad',msg('cancel'),'data-g-cancel-yes'));
      row.appendChild(btnEl('btn--sub bk-card__btn',msg('keep'),'data-g-cancel-no'));card.appendChild(row);
    }else if(gmsg[g.k]){card.appendChild(bkEl('p','meta bk-card__late',gmsg[g.k]));}
    else if(canCancel){var b=btnEl(kept,label,'data-g-cancel');b.style.marginTop='10px';card.appendChild(b);}
  }
  if(!live.some(function(o){return o.r.state==='confirmed'||o.r.state==='pending';})){
    mk(dec.length?'declined':'expired');
    card.appendChild(bkEl('p','bk2-t',dec.length?msg_('r_bk_declined'):msg_('r_bk_expired')));
    var cb=btnEl('btn--sub btn--block',T('r_zalo_qr_close'),'data-g-close');cb.style.marginTop='8px';card.appendChild(cb);return card;
  }
  if(conf_.length){
    mk('confirmed');card.className='card-b card-pad bk2-hero';card.removeAttribute('data-bk-group');card.setAttribute('data-bk-group',g.k);
    var ts=conf_[0].r.scheduled_at,title;
    if(dec.length){title=T('k2_t',{y:conf_.length,n:n});}else if(pend.length){title=T('k3_t');}else{title=T('k_t',{n:n});}
    card.appendChild(bkEl('p','k',title));
    card.appendChild(bkEl('p','d',ts?dayLabel(isoOfTs(ts),T,c.wd)+' \· '+timeOfTs(ts):''));
    card.appendChild(bkEl('p','m',T('k_agent',{name:c.brokerName||''})));
    var inner=bkEl('div','bk2-inner');
    live.forEach(function(o){
      var st=o.r.state;
      inner.appendChild(pillRow(o.x,st==='confirmed'?'chip--open':(st==='declined'?'chip--rented':''),st==='confirmed'?T('pl_y'):(st==='declined'?T('pl_n'):T('pl_w')),st==='declined'));
    });
    card.appendChild(inner);
    var notes=[];if(pend.length){notes.push(T('k3_n'));}
    if(notes.length){card.appendChild(bkEl('p','n',notes.join(' ')));}
    var callOn=live.filter(function(o){return o.r.show_call;})[0],href=callOn&&c.callHref?c.callHref():'';
    if(callOn&&href){var ca=bkEl('a','btn btn--block',callOn.r.call_hint||'');ca.setAttribute('href',href);ca.setAttribute('data-bk-call','');ca.style.marginTop='10px';card.appendChild(ca);}
    cancelBlock(T('k_b'),'btn--block');return card;
  }
  /* only pending homes: the request card, or (waiting over 2 awake hours) the contact card */
  var late=pend.some(function(o){return o.r.late;});
  if(late){
    mk('late');card.className='card-b card-pad bk2-stat bk2-late bk2-short';
    card.appendChild(bkEl('b','bk2-t',T('l_t')));
    card.appendChild(bkEl('p','bk2-lp',T('l_p',{n:n})));
    var tpl=c.lateTpl;
    if(tpl&&tpl.content&&tpl.content.childNodes.length){var rw=bkEl('div','bk2-row2');rw.appendChild(tpl.content.cloneNode(true));card.appendChild(rw);}
    card.appendChild(bkEl('p','meta bk2-ln',T('l_n')));
    cancelBlock(T('p_b'),'btn--sub btn--block');return card;
  }
  mk('pending');
  card.appendChild(bkEl('b','bk2-t',T('p_t',{n:n})));
  var line=g.s?g.s+(g.a?' \· '+T('sent_at',{at:timeOfTs(g.a/1000)}):''):'';
  if(line){var lp=bkEl('p','bk2-sub',line);lp.style.margin='0 0 6px';card.appendChild(lp);}
  live.forEach(function(o){card.appendChild(pillRow(o.x,'',T('pl_w')));});
  var np=bkEl('p','meta',T('p_n',{n:n}));np.style.marginTop='8px';card.appendChild(np);
  cancelBlock(T('p_b'),'btn--sub btn--block');return card;
}
return {drawGroup:drawGroup,isoOfTs:isoOfTs,timeOfTs:timeOfTs,dayLabel:dayLabel};
})();
"""

BOOKALL_JS = """
(function(){
var list=document.getElementById('v-list');
if(!list||!list.hasAttribute('data-bk-multi')){return;}
var BT={};try{BT=JSON.parse(app.getAttribute('data-bk-t')||'{}');}catch(e){BT={};}
var MAX=5, brokerName=app.getAttribute('data-broker')||'';
function T(k,v){var s=BT['bk_'+k];if(s===undefined){s=BT[k]||'';}if(v){for(var n in v){if(v.hasOwnProperty(n)){s=s.split('{'+n+'}').join(String(v[n]));}}}return s;}
function $(s,r){return (r||document).querySelector(s);}
function $$(s,r){return [].slice.call((r||document).querySelectorAll(s));}
function store(){try{return window.localStorage;}catch(e){return null;}}
function pad(n){return (n<10?'0':'')+n;}
var selKey='tn_sel_'+shareToken, viewKey='tn_vw_'+shareToken, sel=null, bkFirst='';
var one=list.hasAttribute('data-bk-one');   /* M-MAUD 11/12: a one-home link: hidden list, the detail is the page */
function selGet(){
  if(sel===null){
    sel=[];
    try{var st=store();var a=JSON.parse((st&&st.getItem(selKey))||'[]');if(Array.isArray(a)){sel=a;}}catch(e){sel=[];}
  }
  return sel;
}
function selSet(a){
  sel=a.slice();   /* M-MAUD 11/12 (Khanh «Tach luu va dat»): the viewing list has no cap; MAX is per viewing (confirm step) */
  try{var st=store();if(st){st.setItem(selKey,JSON.stringify(sel));}}catch(e){}
}
function rowOf(l){var r=$$('.s2-lrow[data-lid]',list);for(var i=0;i<r.length;i++){if(r[i].getAttribute('data-lid')===l){return r[i];}}return null;}
function isRented(l){var r=rowOf(l);return !!(r&&r.getAttribute('data-rented')==='1');}
/* ---- booking state per code (answers of /booking-status) ---- */
var res={}, ask={}, gmsg={}, busy={};
function entries(){
  var seen={},out=[];
  bookStore.read().forEach(function(x){if(x&&x.l&&x.c&&!seen[x.l]&&rowOf(x.l)){seen[x.l]=1;out.push(x);}});
  return out;
}
function stateOf(x){var r=res[x.c];return r&&r!=='err'?r.state:'';}
function bookedMap(){
  var o={};
  entries().forEach(function(x){var s=stateOf(x);if(res[x.c]===undefined||res[x.c]==='err'||s==='pending'||s==='confirmed'){o[x.l]=x;}});
  return o;
}
function blocked(l,b){
  /* one-home link: the single-home rule (pending / confirmed and still cancellable hides the booking way; loading,
     network error, declined, expired, too late keep it); many homes: any request not known to be over */
  if(one){return !!(window.tnBkHide&&window.tnBkHide[l]);}
  return !!(b||bookedMap())[l];
}
function curSel(){
  var b=bookedMap();
  return selGet().filter(function(l){return rowOf(l)&&!isRented(l)&&!blocked(l,b);});
}
var toastTimer=null;
function toast(text){
  var t=$('[data-bk-toast]');if(!t){return;}
  t.textContent=text;t.hidden=false;
  if(toastTimer){clearTimeout(toastTimer);}
  toastTimer=setTimeout(function(){t.hidden=true;},2600);
}
/* ---- dates (Vietnam time, UTC+7) ---- */
function isoOfTs(ts){return tnBk.isoOfTs(ts);}
function timeOfTs(ts){return tnBk.timeOfTs(ts);}
function dayLabelIso(iso){return tnBk.dayLabel(iso,T,BT.wd);}
/* ---- the pinned bottom bar (P1) ---- */
function curViewId(){
  var el=document.querySelector('#v-list:not([hidden]),[id^="v-can-"]:not([hidden]),#v-bk:not([hidden]),#v-so-sanh:not([hidden])');
  return el?el.id:'';
}
function bar(){
  var el=$('[data-bk-bar]');if(!el){return;}
  var id=curViewId(),cs=curSel(),n=cs.length,b=bookedMap(),any=Object.keys(b).length>0,show=false,mode='';
  if(id==='v-list'){show=!(n===0&&any);mode='book';}
  else if(/^v-can-/.test(id)){
    var vw=document.getElementById(id),blk=$('[data-pick-block]',vw)||$('[data-bk-anchor]',vw);
    var lid=blk&&(blk.getAttribute('data-pick-block')||blk.getAttribute('data-bk-anchor'));
    if(lid&&!isRented(lid)&&!(one&&blocked(lid))){show=true;mode=lid;}   /* one-home link with a booking: the status card only */
  }
  el.hidden=!show;
  if(!show){return;}
  var box=el.firstElementChild,pill=$('[data-bar-pill]',el),nn=$('[data-bar-n]',el),sum=$('[data-bar-sum]',el);
  var line=$('[data-bar-line]',el),book=$('[data-bar-book]',el);
  nn.textContent=T(n===1?'bar_n1':'bar_n',{n:n});
  pill.removeAttribute('data-bm');pill.removeAttribute('data-bk-sel-b');pill.removeAttribute('aria-pressed');
  pill.className='pill';pill.disabled=false;pill.hidden=false;
  /* M-MAUD 11/12 (Khanh duyet s-1/s-2): a home's detail has 2 buttons NOT split evenly (add | Book a viewing); a one-home
     link has only «Book a viewing»; a home that already has a request keeps its state pill */
  box.classList.toggle('p2bar',mode!=='book');sum.hidden=mode!=='book';line.hidden=true;book.hidden=true;
  if(mode==='book'){
    pill.setAttribute('data-bk-sel-b','');pill.textContent=T('bar_book');
    if(!n){pill.classList.add('mute');}
    sum.removeAttribute('data-go');
  }else{
    var bx=one?null:b[mode],on=cs.indexOf(mode)>=0;
    if(bx){pill.textContent=stateOf(bx)==='confirmed'?T('pl_y'):T('pl_w');pill.classList.add('done');pill.disabled=true;return;}
    book.hidden=false;book.setAttribute('data-bar-book',mode);
    if(one){pill.hidden=true;return;}
    pill.setAttribute('data-bm',mode);pill.setAttribute('aria-pressed',on?'true':'false');pill.textContent=on?T('bar_done'):T('bar_add');if(on){pill.classList.add('done');}
    if(n){line.hidden=false;line.textContent=T('bar_l')+' · '+T(n===1?'bar_n1':'bar_n',{n:n});}
  }
}
document.addEventListener('focusin',function(e){var el=$('[data-bk-bar]');if(el&&/^(INPUT|TEXTAREA|SELECT)$/.test(e.target.tagName)){el.setAttribute('data-kb','1');}});
document.addEventListener('focusout',function(){var el=$('[data-bk-bar]');if(el){el.removeAttribute('data-kb');}});
/* ---- paint: hearts, pins, cards, the bar ---- */
window.tnBkBar=function(){paint();};
function paint(){
  var cs=curSel(), b=bookedMap(), n=cs.length;
  $$('.bk2-bm[data-bm]').forEach(function(e){
    var l=e.getAttribute('data-bm'), is=cs.indexOf(l)>=0||!!b[l];
    e.classList.toggle('on',is);e.setAttribute('aria-pressed',is?'true':'false');
    e.setAttribute('aria-label',is?T('added'):T('add'));
  });
  $$('[data-pick-block]').forEach(function(blk){
    var chip=$('[data-pick-state]',blk);
    if(!chip){return;}
    var bx=b[blk.getAttribute('data-pick-block')];
    blk.hidden=!bx;
    if(bx){chip.textContent=stateOf(bx)==='confirmed'?T('pl_y'):T('pl_w');}
  });
  $$('.sm-pin[data-pin]').forEach(function(p){var l=p.getAttribute('data-pin');p.classList.toggle('saved',cs.indexOf(l)>=0||!!b[l]);});
  $$('[data-sel-chip]').forEach(function(c){var l=c.getAttribute('data-sel-chip');c.hidden=!(cs.indexOf(l)>=0||!!b[l]);});
  bar();
}
function toggle(l){
  if(!rowOf(l)||isRented(l)||bookedMap()[l]){return;}
  var cs=curSel(),i=cs.indexOf(l);
  if(i>=0){cs.splice(i,1);}
  else{cs.push(l);}
  selSet(cs);paint();
}
/* ---- List / Grid / Map ---- */
function setView(v){
  if(v==='map'&&!$('[data-map-panel]',list)){v='list';}
  if(v!=='grid'&&v!=='map'){v='list';}
  list.setAttribute('data-view',v);
  $$('[data-view-set]',list).forEach(function(b){var on=b.getAttribute('data-view-set')===v;b.classList.toggle('chip--sel',on);b.setAttribute('aria-pressed',on?'true':'false');});
  try{var st=store();if(st){st.setItem(viewKey,v);}}catch(e){}
}
/* ---- the confirm step ---- */
var form=$('#v-bk form[data-form="bookall"]'), conf=document.getElementById('v-bk');
function homeItem(l,mode){
  var r=rowOf(l),lab=bkEl('label','bk2-li'+(mode==='gone'?' gone':''));
  var cb=document.createElement('input');cb.type='checkbox';cb.setAttribute('data-bk-tick',l);
  if(mode==='gone'){cb.disabled=true;}else{cb.checked=mode!=='off';}
  lab.appendChild(cb);
  var th=r&&r.getAttribute('data-thumb');
  if(th){var im=document.createElement('img');im.src=th;im.alt='';im.width=48;im.height=48;lab.appendChild(im);}
  var t=bkEl('span','t');t.appendChild(bkEl('b','',r?r.getAttribute('data-title'):''));
  t.appendChild(bkEl('small','',r?r.getAttribute('data-price-s'):''));
  if(mode==='gone'){t.appendChild(bkEl('span','why',T('gone')));}
  lab.appendChild(t);return lab;
}
function ticked(){return $$('[data-bk-tick]',conf).filter(function(c){return c.checked&&!c.disabled;}).map(function(c){return c.getAttribute('data-bk-tick');});}
function tickCount(){
  var n=ticked().length;
  var h=$('[data-bk-homes-t]',conf);if(h){h.textContent=T('c_card',{n:n});}
  var sb=$('button[type="submit"]',form);if(sb){sb.textContent=T('submit',{n:n});}
}
function renderConfirm(){
  if(!conf||!form){return;}
  conf.removeAttribute('data-sent');setState(form,'fields');
  var box=$('[data-bk-homes]',conf);box.textContent='';
  /* ticked: the home the renter booked from (bkFirst) + the homes added last, at most MAX; the rest of the list unticked */
  var csA=curSel(),first=bkFirst,tick;bkFirst='';
  if(first&&csA.indexOf(first)>=0){tick=[first].concat(csA.filter(function(l){return l!==first;}).slice(-(MAX-1)));}
  else{tick=csA.slice(-MAX);}
  tick.forEach(function(l){box.appendChild(homeItem(l,'chk'));});
  csA.filter(function(l){return tick.indexOf(l)<0;}).forEach(function(l){box.appendChild(homeItem(l,'off'));});
  if(app.hasAttribute('data-m-sent')){
    /* M-MAUD 11/12 (Khanh «Tach luu va dat»): a page made from /m/ lists the other homes of the viewing list unticked, so
       a renter can swap homes; at most MAX ticked for ONE viewing (the change handler below). */
    var cs0=curSel(),bk0=bookedMap();
    $$('.s2-lrow[data-lid]',list).forEach(function(r){var l=r.getAttribute('data-lid');if(cs0.indexOf(l)<0&&!isRented(l)&&!bk0[l]){box.appendChild(homeItem(l,'off'));}});
  }
  selGet().filter(function(l){return rowOf(l)&&isRented(l);}).forEach(function(l){box.appendChild(homeItem(l,'gone'));});
  $$('.field-error,.form-msg',form).forEach(function(x){x.textContent='';});
  tickCount();window.scrollTo(0,0);
}
function showSentM(s,ids,j){
  /* M-MAUD 11/12 (mau D-7): the sent card, the broker's card, «Mo trong Telegram» (the homes just sent
     -> renter bot, /m/<name>/shortlist), «Ve danh sach». Every sentence is an approved one (bk_sent_*, K41). */
  var top=bkEl('div','bk2-sentbox'),ic=bkEl('div','sent__ic');
  ic.innerHTML='<svg width="30" height="30" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"><path d="M20 6 9 17l-5-5"/></svg>';
  top.appendChild(ic);top.appendChild(bkEl('h2','',T('sent_h',{n:ids.length})));
  top.appendChild(bkEl('p','sent__sum',T('sent_p',{n:ids.length})));top.appendChild(bkEl('p','meta',T('sent_n')));
  s.appendChild(top);
  /* Khanh 11/12 «The MG theo luat trang»: the page's own broker card (same visibility as the rest of the page: number +
     contact buttons, or the name only for a TrueNest renter before the time is fixed); the name block as a fallback */
  var bc=document.querySelector('[data-broker-card]'),mb=$('.s2-mb',list);
  if(bc){var c=bc.cloneNode(true);c.classList.add('bk2-sentmb');$$('[data-zqr]',c).forEach(function(z){z.hidden=true;});s.appendChild(c);}
  else if(mb){var c2=mb.cloneNode(true);var cnt=$('[data-expires]',c2);if(cnt){cnt.parentNode.removeChild(cnt);}c2.classList.add('bk2-sentmb');s.appendChild(c2);}
  /* WEBNOTIFY 12/12: a renter on the web gets «Nhận báo qua Telegram» + the private tracking link (share_track.SENT_JS) */
  var nt=window.tnNotify?window.tnNotify(s,j):false;
  var acts=bkEl('div','bk2-sentacts'),url=app.getAttribute('data-m-tg');
  if(url&&!nt){
    var tg=bkEl('button','btn btn--sub btn--block',app.getAttribute('data-m-tg-t')||'');tg.type='button';tg.setAttribute('data-m-tg-go','');
    tg.addEventListener('click',function(){
      tg.disabled=true;
      fetch(app.getAttribute('data-m-tg'),{method:'POST',credentials:'omit',headers:{'Content-Type':'application/json'},body:JSON.stringify({ids:ids})})
        .then(function(r){return r.ok?r.json():Promise.reject(r.status);})
        .then(function(d){if(d&&d.url){location.href=d.url;}else{tg.disabled=false;}},function(){tg.disabled=false;toast(msg('net-title'));});
    });
    acts.appendChild(tg);
  }
  var mback=app.getAttribute('data-m-back'),back;
  if(mback){back=bkEl('a','btn btn--block',T('sent_b'));back.setAttribute('href',mback);}   /* a page made from /m/: back to /m/<name> */
  else{back=bkEl('button','btn btn--block',T('sent_b'));back.type='button';back.setAttribute('data-go','list');}
  back.setAttribute('data-sent-back','');acts.appendChild(back);
  s.appendChild(acts);
}
function showSent(ids,sum,j){
  /* M-MAUD 11/12 (Khanh duyet s-4): every link uses the D-7 sent screen */
  var s=$('[data-state="sent"]',form);s.textContent='';
  showSentM(s,ids,j);conf.setAttribute('data-sent','');setState(form,'sent');window.scrollTo(0,0);
}
function submitAll(f){
  var out=$('.form-msg',f),fd=new FormData(f),ids=ticked();
  var phone=(fd.get('phone')||'').replace(/[^0-9+]/g,'');
  $$('.field-error',f).forEach(function(x){x.textContent='';});
  out.className='form-msg';out.textContent='';
  if(!ids.length){out.className='form-msg err';out.textContent=T('pick_one');return;}
  if(!(fd.get('name')||'').trim()){$('[data-error="name"]',f).textContent=msg('name');return;}
  if(phone.replace(/[^0-9]/g,'').length<8){$('[data-error="phone"]',f).textContent=msg('phone');return;}
  var ch=$('[data-channel][aria-checked="true"]',f),band=$('[data-band][aria-pressed="true"]',f),lack=false;
  if(!band){var be=$('[data-error="band"]',f);if(be){be.textContent=msg('band');}lack=true;}
  if(!ch){$('[data-error="contact_channel"]',f).textContent=msg('channel_required');lack=true;}
  var consent=$('input[name="consent"]',f);
  if(!consent||!consent.checked){$('[data-error="consent"]',f).textContent=msg('consent_required');lack=true;}
  if(lack){return;}
  var body={listing_ids:ids,name:fd.get('name'),phone:fd.get('phone'),note:fd.get('note'),contact_channel:ch.dataset.channel,
    lang:document.documentElement.lang,consent:true,preferred_date:band.dataset.day,band:band.dataset.band};
  var sum=dayLabelIso(band.dataset.day)+' \\u00b7 '+band.dataset.label+(band.dataset.from?', '+T('r_band_from',{hour:band.dataset.from}):'');
  out.textContent=msg('sending');
  postBook(body).then(function(r){
    if(r.s===200){
      var j=r.j||{},bks=j.bookings||[];
      if(!bks.length&&j.booking_code){bks=[{listing_id:ids[0],booking_code:j.booking_code}];}
      /* n/h: the home's name + thumb, so /m/ can draw the same viewing card without this page's rows */
      bks.forEach(function(b){var rw=rowOf(b.listing_id);bookStore.add(b.listing_id,b.booking_code,{v:j.viewing_id||'',s:sum,a:Date.now(),
        n:rw?rw.getAttribute('data-title')||'':'',h:rw?rw.getAttribute('data-thumb')||'':''});});
      selSet(curSel().filter(function(l){return ids.indexOf(l)<0;}));
      bks.forEach(function(b){delete res[b.booking_code];});
      showSent(ids,sum,j);refreshBookings(true);paint();renderGroups();
    }else if(r.s>=500){setState(f,'error');}
    else{
      var fe=r.j&&r.j.field&&$('[data-error="'+r.j.field+'"]',f);
      if(fe){fe.textContent=failText(r);}else{out.className='form-msg err';out.textContent=failText(r);}
    }
  },function(){setState(f,'error');});
}
/* ---- request cards on top of the list ---- */
function groupsOf(){
  var map={},order=[];
  entries().forEach(function(x){
    var k=x.v||('c'+x.c);
    if(!map[k]){map[k]={k:k,items:[],s:x.s||'',a:x.a||0};order.push(k);}
    map[k].items.push(x);
  });
  var all=$$('.s2-lrow[data-lid]',list).map(function(r){return r.getAttribute('data-lid');});
  return order.map(function(k){
    map[k].items.sort(function(a,b){return all.indexOf(a.l)-all.indexOf(b.l);});
    return map[k];
  });
}
function forgetGroup(g){
  var cs={};g.items.forEach(function(x){cs[x.c]=1;delete res[x.c];});
  bookStore.write(bookStore.read().filter(function(y){return !cs[y.c];}));
  delete ask[g.k];delete gmsg[g.k];
  renderGroups();paint();
}
function drawGroup(g){
  /* Khanh 11/12: one viewing = one card; the card is drawn by the shared tnBk (BKGROUP_JS), also used by /m/ */
  return tnBk.drawGroup(g,{res:res,ask:ask,gmsg:gmsg,T:T,msg:msg,brokerName:brokerName,callHref:bkCallHref,
    lateTpl:$('template[data-late-contact]'),
    row:function(x){var r=rowOf(x.l);return r?{title:r.getAttribute('data-title'),thumb:r.getAttribute('data-thumb')}:{title:x.n||'',thumb:x.h||''};}});
}
function msg_(k){return T(k);}
function renderGroups(){
  var host=$('[data-bk-groups]',list);if(!host||one){return;}   /* one-home link: the single-home card on its detail */
  host.textContent='';
  groupsOf().forEach(function(g){var c=drawGroup(g);if(c){host.appendChild(c);}else{forgetQuiet(g);}});
}
function forgetQuiet(g){
  var cs={};g.items.forEach(function(x){cs[x.c]=1;});
  bookStore.write(bookStore.read().filter(function(y){return !cs[y.c];}));
}
function cancelGroup(g,btn){
  var items=g.items.filter(function(x){var s=stateOf(x);return s==='pending'||s==='confirmed';});
  var tooLate=false;
  function next(i){
    if(i>=items.length){
      if(tooLate){gmsg[g.k]=T('r_bk_cancel_too_late');}
      busy[g.k]=false;refreshBookings(true);renderGroups();paint();return;
    }
    postCancel({code:items[i].c,lang:document.documentElement.lang}).then(function(r){
      if(r.s===409){tooLate=true;}
      next(i+1);
    },function(){next(i+1);});
  }
  busy[g.k]=true;next(0);
}
bkHook=function(x,kind,j){
  if(kind==='ok'){res[x.c]=j;}else if(kind==='err'){res[x.c]='err';}else{delete res[x.c];}
  renderGroups();paint();
};
/* ---- events ---- */
document.addEventListener('click',function(e){
  var t=e.target;if(!t||!t.closest){return;}
  var bm=t.closest('[data-bm]');
  if(bm){e.preventDefault();e.stopImmediatePropagation();toggle(bm.getAttribute('data-bm'));return;}
  var vs=t.closest('[data-view-set]');
  if(vs){e.preventDefault();setView(vs.getAttribute('data-view-set'));return;}
  var mb2=app.getAttribute('data-m-back');
  if(mb2&&t.closest('#v-bk .backbar [data-go]')){e.preventDefault();e.stopImmediatePropagation();location.href=mb2;return;}
  var bb=t.closest('[data-bar-book]');
  if(bb&&list.contains(bb)===false&&bb.getAttribute('data-bar-book')){
    /* «Book a viewing» on a home's detail: add the home + open the confirm step (1 tap), the home ticked first */
    e.preventDefault();var bl=bb.getAttribute('data-bar-book');
    if(!rowOf(bl)||isRented(bl)||blocked(bl)){return;}
    if(selGet().indexOf(bl)<0){selSet(selGet().concat([bl]));}
    bkFirst=bl;paint();
    var a2=document.createElement('a');a2.setAttribute('data-go','dat-lich');document.body.appendChild(a2);a2.click();document.body.removeChild(a2);return;
  }
  if(t.closest('[data-bk-sel-b]')){
    e.preventDefault();
    if(!curSel().length){toast(T('pick_one'));return;}
    var a=document.createElement('a');a.setAttribute('data-go','dat-lich');document.body.appendChild(a);a.click();document.body.removeChild(a);return;
  }
  var gc=t.closest('[data-g-cancel],[data-g-cancel-yes],[data-g-cancel-no],[data-g-close],[data-g-retry]');
  if(gc){
    var card=gc.closest('[data-bk-group]'),key=card&&card.getAttribute('data-bk-group'),g=null;
    groupsOf().forEach(function(x){if(x.k===key){g=x;}});
    if(!g){return;}
    if(gc.hasAttribute('data-g-cancel')){ask[g.k]=true;renderGroups();}
    else if(gc.hasAttribute('data-g-cancel-no')){ask[g.k]=false;renderGroups();}
    else if(gc.hasAttribute('data-g-cancel-yes')){ask[g.k]=false;gc.disabled=true;cancelGroup(g,gc);}
    else if(gc.hasAttribute('data-g-close')){forgetGroup(g);}
    else{g.items.forEach(function(x){delete res[x.c];});renderGroups();refreshBookings(false);}
  }
},true);
document.addEventListener('keydown',function(e){
  if(e.key!=='Enter'&&e.key!==' '){return;}
  var t=e.target;if(!t||!t.closest){return;}
  var bm=t.closest('.bk2-bm[data-bm]');
  if(bm){e.preventDefault();toggle(bm.getAttribute('data-bm'));}
},true);
document.addEventListener('change',function(e){
  if(e.target&&e.target.hasAttribute&&e.target.hasAttribute('data-bk-tick')){
    if(e.target.checked&&ticked().length>MAX){e.target.checked=false;toast(T('max'));}   /* one viewing: at most 5 homes */
    tickCount();
  }
});
document.addEventListener('submit',function(e){
  var f=e.target&&e.target.closest&&e.target.closest('form[data-form="bookall"]');
  if(!f){return;}
  e.preventDefault();e.stopImmediatePropagation();submitAll(f);
},true);
window.bkShown=function(id){
  if(id==='v-bk'){renderConfirm();}
  paint();
};
window.bkSelCount=function(){return curSel().length;};
var savedView='list';try{var st0=store();savedView=(st0&&st0.getItem(viewKey))||'list';}catch(e){}
setView(savedView);
paint();renderGroups();
if(/dat-lich/.test(location.hash)&&!curSel().length){
  history.replaceState({},'',location.pathname+location.search);window.dispatchEvent(new Event('popstate'));
}else if(curViewId()==='v-bk'){renderConfirm();paint();}   /* M-MAUD 11/12: /m/ opens /s/<token>#dat-lich straight on the confirm step */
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


def _contact_tuple(broker, lang, visible=True, broker_id=None):
    """(name, phone, plain Zalo number, extra channels) of the broker who owns the link or the page.
    visible=False (PHONEGATE 05/12, db.broker_contacts.share_contact_visible): only the name; the card then shows the
    booking button in place of the number and the channels."""
    bname = (broker.get("display_name") or broker.get("name")
             or share_text.text(lang, "broker_default"))
    summary = None
    if broker_id is not None:
        from renter import broker_review
        summary = broker_review.public_summary(broker_id)
    if not visible:
        return (bname, "", "", [], summary) if broker_id is not None else (bname, "", "", [])
    bphone = broker.get("phone") or ""
    # CONTACTSET 29/11: this link is the broker's own, so every channel the broker switched on shows (Telegram / Zalo /
    # WhatsApp). A broker who never saved the contact screen keeps the old rule: Zalo only, when a number exists.
    from db import broker_contacts
    chans = broker_contacts.public_channels(broker)
    zc = next((c for c in chans if c["channel"] == "zalo"), None)
    plain_zalo = bool(zc) and not zc.get("qr") and re.fullmatch(r"https://zalo\.me/[0-9]+", zc["href"])
    bzalo = zc["href"].rsplit("/", 1)[-1] if plain_zalo else ""
    # A Zalo with a link or a QR goes through the extras (it needs its own href / frame); a plain number keeps the old chip.
    contact = (bname, bphone, bzalo, [c for c in chans if c["channel"] != "zalo" or (zc and not plain_zalo)])
    return contact + (summary,) if broker_id is not None else contact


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
            if avail_db.own_state(row) == "hidden":     # AVAIL L1: own age > AVAIL_HIDE_DAYS (spec 5)
                continue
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
            if avail_db.own_state(row) == "hidden":     # AVAIL L1 (spec 5)
                continue
            rows.append(row)
            if len(rows) >= EARLIER_MAX:
                break
    return rows


def _link_listing_ids(page):
    """Homes a page may book, report and count taps for: its own plus (client link) the earlier ones it shows."""
    return [str(x) for x in (page.get("listing_ids") or [])] + share_db.earlier_listing_ids(page)


# ---- OGIMG 07/12: link preview (og tags + 1200x630 card, mock C:/tmp/sdesign-0707/mock/og/, phuong an 1) ----
# SCARD2 12/12 (Khanh: «Thẻ lịch xem xác nhận/chờ xác nhận làm nổi bật hơn đi»): look of the /s/ booking card in the
# «chờ» / «đã xác nhận» states. "" = the old white card; default "4" (Khanh 12/12); "1" = tinted card + status icon;
# "2" = solid status-colour card + icon disc; "3" = tinted card + icon disc, moved above the photo;
# "4" (Khanh 12/12 «Thẻ màu cam truenest đi») = PA2 in the brand clay (--b-primary) for both states. CSS: PAGE_CSS «SCARD2».
BK_LOOK = "4"   # Khanh chọn 12/12 «PA4b + thẻ chờ hiện giờ»
OG_RENDER_WAIT = 1.0       # seconds a page load may wait for a missing card; past it the old photo is used
OG_LANGS = ("vi", "en")    # the preview speaks vi or en; other page languages fall back to en


def _og_lang(lang):
    return lang if lang in OG_LANGS else "en"


def _og_status(row, lang):
    state = ("rented" if row.get("status") == "rented" else
             "uncertain" if row.get("status") == "uncertain" else "open")
    key = {"rented": "rented_status", "uncertain": "uncertain", "open": "available"}[state]
    return state, share_text.text(lang, key)


def _og_card(row, lang, stock=False):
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
        "title": _public_title(p, lang, stock),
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
    from_m = bp_db.is_ask_page(token)      # MASKMANY 10/12: homes saved on /m/ keep /m/'s privacy (no building name)
    cards = [_og_card(r, lang, from_m) for r in (rows if rows is not None else _page_rows(page))]
    if not cards:
        return {}
    if len(cards) == 1:
        title, desc, spec = _og_one(cards[0], lang)
    else:
        title, desc, spec = _og_many(cards, lang, broker_name, pronoun)
        if from_m:
            title = spec["name"] = share_text.text(lang, "m_saved_title")   # MASKMANY 10/12: the renter saved them
    out = {"site_name": "TrueNest", "title": title, "description": desc or None}
    rendered = og_image.ensure(token, spec, wait=wait)
    if rendered:
        out["rendered"] = rendered
    return out


def stock_og_key(broker_id, listing_ids):
    """OGAUDIT 11/12: the drawn-card file key of a /m/ detail or compare page (og_image wants [A-Za-z0-9_-]{4,64}; '-'
    ends the key, so ids keep only [A-Za-z0-9_]). Never the shape of a /s/ token (12 chars), so no clash with them."""
    tail = "_".join(re.sub(r"[^A-Za-z0-9_]", "_", str(i)) for i in listing_ids)
    key = "m_%s_%s" % (re.sub(r"\D", "", str(broker_id)), tail)
    if len(key) > 64:
        key = "m_%s_%s" % (re.sub(r"\D", "", str(broker_id))[:20],
                           hashlib.sha256(tail.encode("utf-8")).hexdigest()[:24])
    return key


def stock_og(broker_id, rows, lang, *, title=None, wait=0):
    """OGAUDIT 11/12 (Khanh: a home shared from /m/ had no preview card): og fields of /m/<name>/<listing> and
    /m/<name>/so-sanh, the same card as /s/ (option 1 of 07/12: photo full width, price on it). /m/ privacy: no building
    name (_og_card stock=True). *title* replaces the several-homes title (the compare page names itself). Never raises:
    any error -> {} and the caller keeps its own tags."""
    try:
        from webapp import og_image
        lang = _og_lang(lang)
        cards = [_og_card(r, lang, stock=True) for r in rows]
        if not cards:
            return {}
        if len(cards) == 1:
            t, desc, spec = _og_one(cards[0], lang)
        else:
            # Khanh 11/12 «không làm chậm app»: no broker read on the page path -> the description leaves out the name
            t, desc, spec = _og_many(cards, lang, "", "bạn")
            if title:
                t = spec["name"] = title
        out = {"site_name": "TrueNest", "title": t, "description": desc or None}
        key = stock_og_key(broker_id, [r.get("id") for r in rows])
        # wait None/0 = a person: use the card only if a preview bot already had it drawn (no drawing on their request)
        rendered = og_image.ensure(key, spec, wait=wait) if wait else og_image.cached(key, spec)
        if rendered:
            out["rendered"] = rendered
        return out
    except Exception:
        log.warning("stock og failed", exc_info=True)
        return {}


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


def _m_sent_attrs(broker_id, lang):
    """M-MAUD 11/12 (mẫu D-7): on a /s/ page made from /m/ «Đặt lịch xem», the sent screen is drawn like D-7 (sent card, the
    broker's card, «Mở trong Telegram» (K41, approved), «Về danh sách»). data-m-sent switches that layout on; data-m-tg is
    the /m/<name>/shortlist call that turns the homes just sent into a renter-bot link (only with a renter bot configured)."""
    out = ' data-m-sent=""'
    bot = (os.environ.get("RENTER_BOT_USERNAME") or "").strip().lstrip("@")
    try:
        page = bp_db.get_page(broker_id) or {}
    except Exception:
        log.warning("m sent: broker page not read", exc_info=True)
        page = {}
    slug = str(page.get("slug") or "")
    if re.fullmatch(r"[A-Za-z0-9_-]{1,40}", slug):
        # Khanh 11/12 «/m/ nhớ lịch đã đặt»: «‹ Danh sách» of the confirm step and «Về danh sách» go back to /m/<name>
        out += f' data-m-back="/m/{_esc(slug.lower())}{"?lang=en" if lang == "en" else ""}"'
    if bot and re.fullmatch(r"[A-Za-z0-9_-]{1,40}", slug):
        from webapp import broker_page_copy
        out += (f' data-m-tg="/m/{_esc(slug.lower())}/shortlist"'
                f' data-m-tg-t="{_esc(broker_page_copy.text("K41", lang))}"')
    return out


def _tg_entry_card(token, broker_id, contact, lang):
    """SHAREENTRY 09/12: the «Continue on Telegram» card at the end of /s/ (mau A, Khanh 09/12). Order inside: the
    broker's page row (hidden unless his /m/ page opens and has homes), «Tạo yêu cầu thuê nhà» -> the renter bot with
    /start s_<token> (one button, no kho button: Khanh 09/12); the note only for a browser (initData empty; TGS_JS hides it
    inside Telegram). Empty when no renter bot is configured."""
    bot = (os.environ.get("RENTER_BOT_USERNAME") or "").strip().lstrip("@")     # same variable as /kho and the landing
    if not bot:
        return ""
    t = lambda key, **kw: _esc(share_text.text(lang, key, **kw))
    arrow = ('<svg class="tgs-arrow" data-tgs-arrow width="16" height="16" viewBox="0 0 24 24" fill="none" '
             'stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
             '<path d="M7 7h10v10"/><path d="M7 17 17 7"/></svg>')
    agent = ""
    try:
        from db import broker_page
        page = broker_page.get_page(broker_id)
        homes = broker_page.counts(broker_id)["shown"] if page else 0
        if page and homes and broker_page.resolve_public(page["slug"]) == "ok":
            name = str(contact[0] or "").strip()
            initial = _esc((name[:1] or "T").upper())
            agent = (f'<a class="tgs-ag" data-tgs-agent href="/m/{_esc(page["slug"])}"><i aria-hidden="true">{initial}</i>'
                     f'<span><b>{t("tgs_agent")}</b><small>{t("tgs_agent_n", n=homes)}</small></span>'
                     f'<s aria-hidden="true">&rsaquo;</s></a>')
    except Exception:
        log.warning("tg entry card: broker page row skipped", exc_info=True)
    start_url = f"https://t.me/{_esc(bot)}?start=s_{_esc(token)}"
    return (f'<section class="tgs" data-tgs><h2>{t("tgs_title")}</h2><p>{t("tgs_sub")}</p>{agent}'
            f'<a class="tgs-b tgs-b1" data-tgs-tg href="{start_url}" target="_blank" rel="noopener">'
            f'{t("tgs_btn_new")}{arrow}</a>'
            f'<p class="tgs-note" data-tgs-note>{t("tgs_note")}</p></section>')


def render_share_page(token, requested_lang=None, client_ip=None, accept_language=None, user_agent=None, own=False,
                      referer=None, query=None):
    # PERF5 13/12: _facts prices every home of the link against the market, and each price read grouped the whole
    # market again (12 homes: 12 x 0.18 s). One read for the page, as the kho and the offers page already do.
    with market.cells_scope():
        return _render_share_page(token, requested_lang, client_ip, accept_language, user_agent, own, referer, query)


def _render_share_page(token, requested_lang=None, client_ip=None, accept_language=None, user_agent=None, own=False,
                       referer=None, query=None):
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
        page["broker_id"], page.get("client_id")), broker_id=page["broker_id"])

    client = (db.get_client(page["client_id"], broker_id=page["broker_id"]) or {}) if page.get("client_id") else {}
    facts = []
    rows = _page_rows(page)
    # MASKMANY 10/12: a page the renter made from /m/ shows the homes the way /m/ does (stock: no building name, ward-level map)
    from_m = bp_db.is_ask_page(token)
    for row in rows:
        from ai import translate
        with translate.public_visitor(client_ip, token=token):    # SECFIX15b M7: /s/ ledger + per-IP limit
            localized = translate.listing_for_public_render(row, lang)
        facts.append(_facts(localized, len(facts) + 1, lang, stock=from_m))
        if avail_db.own_state(row) == "uncertain":      # AVAIL L1: own age > AVAIL_UNCERTAIN_DAYS -> chip
            facts[-1]["uncertain"] = True
        facts[-1]["fresh"] = _fresh_info(row)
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
        if avail_db.own_state(row) == "uncertain":      # AVAIL L1 (spec 5)
            earlier[-1]["uncertain"] = True
        earlier[-1]["fresh"] = _fresh_info(row)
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
    multi = False       # BOOKALL 08/12: a many-homes link books all its homes at once from the list page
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
    # M-MAUD 11/12 (mẫu D-6): a page made from /m/ «Đặt lịch xem» always uses the BOOKALL list + confirm step, even with
    # ONE home (the confirm step «Các căn sẽ xem (1/5)»); only a broker's own one-home link keeps the one-home detail.
    if n == 1 and not from_m:
        if facts[0]["rented"]:
            # A rented single-link page is a status card, not a booking form.
            views.append(f'<div class="view" id="v-can-1">{top}{_rented_card(facts[0], contact, lang)}'
                         f'{earlier_block}</div>')
        else:
            # M-MAUD 11/12 (Khanh duyệt s-2/s-4): the detail is the page; a hidden list (data-bk-one) carries the home's data
            # for the BOOKALL script; «Đặt lịch xem» opens the same confirm step + sent screen as a many-homes link.
            multi = True
            views.append(f'<div class="view" id="v-can-1">{top}'
                         f'{_detail(facts[0], 1, lang, contact, pronoun, ask=True, one_bar=True)}{earlier_block}</div>')
            views.append(f'<div class="view" id="v-list" data-view="list" data-bk-multi data-bk-one hidden>'
                         f'{_picked_block(contact, lang, None)}<div data-bk-groups></div>'
                         f'<div class="s2-rows">{_row_card(facts[0], lang, pick=True)}</div></div>')
            views.append(_confirm_view(top, lang, facts[0], pronoun, one=True))
    else:
        selected = share_text.text(lang, "selected", n=n, client_pronoun=pronoun)
        heading = (selected if default_title
                   else title)
        sub = "" if default_title else f'<p class="s2-mh__sub">{_esc(selected)}</p>'
        picked_key = "r_broker_picked"
        if from_m:
            # MASKMANY 10/12 (Khanh, câu duyệt nguyên văn): the renter saved these homes on /m/, the broker did not pick them
            title = heading = share_text.text(lang, "m_saved_title")
            sub = f'<p class="s2-mh__sub">{_esc(share_text.text(lang, "m_saved_sub", n=n, broker=contact[0]))}</p>'
            picked_key = "m_saved_agent"
        days = (max(1, -(-int((page.get("expires_at") or 0) - time.time()) // 86400))
                if page.get("expires_at") else None)
        multi = True
        map_html = _map_panel(facts, rows, lang)
        views.append(
            f'<div class="view" id="v-list" data-view="list" data-bk-multi>{top}<div class="s2-mh"><h1>{_esc(heading)}</h1>{sub}</div>'
            f'{_picked_block(contact, lang, days, picked_key)}<div data-bk-groups></div>'
            f'{_view_bar(n, lang, bool(map_html))}{map_html}'
            f'<div class="s2-rows">{"".join(_row_card(f, lang, pick=True) for f in facts)}</div>'
            + (f'<button class="cmpbtn" type="button" data-go="so-sanh">{_ic("area")}'
               f' {_esc(share_text.compare_n(lang, n))}</button>' if n >= 2 else "")
            + f'{earlier_block}</div>')
        back = _esc(share_text.text(lang, "back"))
        for f in facts:
            views.append(
                f'<div class="view" id="v-can-{f["n"]}" data-lid="{_esc(f["id"])}" hidden>{top}'
                f'<div class="backbar"><button type="button" data-go="list">{back}</button>'
                f'<span>{_esc(share_text.text(lang, "listing", n=f["n"]))}/{n}</span></div>'
                f'{_detail(f, n, lang, contact, pronoun, pick=True, ask=True)}</div>')
        views.append(_confirm_view(top, lang, facts[0], pronoun))
        views.append(
            f'<div class="view" id="v-so-sanh" hidden>{top}'
            f'<div class="backbar"><button type="button" data-go="list">{back}</button></div>'
            f'{_compare_table(facts, lang)}</div>')
    if earlier:
        back = _esc(share_text.text(lang, "back"))
        for f in earlier:      # same detail as a home of this link; back returns to the page's first view
            views.append(
                f'<div class="view" id="v-can-{f["n"]}" data-lid="{_esc(f["id"])}" hidden>{top}'
                f'<div class="backbar"><button type="button" data-go="list">{back}</button>'
                f'<span>{_esc(share_text.text(lang, "listing", n=f["n"]))}</span></div>'
                f'{_detail(f, n + len(earlier), lang, contact, pronoun)}</div>')
    tl = lambda key: _esc(share_text.text(lang, key))
    msgs = " ".join(f'data-m-{k}="{tl(key)}"' for k, key in _JS_MESSAGES)
    msgs += f' data-sq-t="{_sq_texts(lang)}" data-lang="{_esc(lang)}"'
    visit_src = _visit_src(page, token, user_agent, referer, query)
    if own:
        msgs += " data-own"      # LISTINGREPORT L1: the broker opened his own link, so the page sends no beacon
    msgs += f' data-src="{_esc(visit_src)}"'
    if multi:
        msgs += f' data-bk-t="{_bk_texts(lang)}" data-broker="{_esc(contact[0])}"'
        if from_m:
            msgs += _m_sent_attrs(page["broker_id"], lang)
        from webapp import share_track       # WEBNOTIFY 12/12: the two blocks of the sent screen (Vietnamese only for now)
        msgs += share_track.sent_attrs(lang)
    if (query or {}).get("b"):
        try:      # SCARD 12/12: opened from the renter bot's button: this renter's booking card (code checked server side)
            from webapp import share_track
            msgs += share_track.seed_attrs(token, (query or {}).get("b"))
        except Exception:  # noqa: BLE001 - the card is a courtesy; the page itself must still open
            log.warning("share page: booking seed skipped", exc_info=True)
    if BK_LOOK in ("1", "2", "3", "4"):
        msgs += f' data-bk-look="{BK_LOOK}"'
    body = f"""{_SPRITE}
    <div class="wrap" data-token="{_esc(token)}"></div>
    <div class="rt-app" data-token="{_esc(token)}" {msgs}>
      <main>{"".join(views)}</main>{_tg_entry_card(token, page["broker_id"], contact, lang)}{_late_contact(contact, lang) if multi else ""}
      {'<div class="bk2-toast" data-bk-toast role="status" hidden></div>' + _book_bar(lang) if multi else ""}
      <div class="rt-foot"><b>TrueNest</b><br>{tl("foot")}</div>
    </div>"""
    og = {"title": facts[0]["title"] if n == 1 else title,
          "description": facts[0].get("price_text") if n == 1 else None,
          "images": list(facts[0].get("photos") or [])}
    try:      # OGIMG 07/12: preview text + drawn image; any error keeps the old tags above
        og.update(_og_tags(token, page, lang, contact[0], pronoun, wait=OG_RENDER_WAIT, rows=rows))
    except Exception:
        log.warning("og tags failed", exc_info=True)
    _count_open(dict(page, token=token), client_ip, user_agent, own, src=visit_src)
    return _page(title, body, lang, client_pronoun=pronoun, og=og), 200


def _visit_src(page, token, user_agent, referer=None, query=None):
    """LISTINGREPORT L1: the label of where this visit came from (db.kho_metrics.classify_visit), then the link-preview
    attribution (a link only one app previewed). Never raises."""
    try:
        from db import funnel, kho_metrics
        src = kho_metrics.classify_visit(user_agent, referer, query, page.get("origin"))
        return funnel.attribute_src(token, src, "s")
    except Exception:
        log.warning("visit source not classified", exc_info=True)
        return "unknown"


def _count_open(page, client_ip, user_agent, own, src="unknown"):
    """H7: one open of /s/<token> into db.funnel; a one-home link counts for that home, a several-home link only for the
    link (spec 2.2). A preview bot is not an open: it is kept as a «lượt dán» of its app (LISTINGREPORT L1). Never raises."""
    try:
        from db import funnel, kho_metrics
        if own:
            return False
        if kho_metrics.is_crawler(user_agent):
            app = kho_metrics.preview_app(user_agent)
            if app:
                funnel.record_preview("s", page["token"], app)
            return False
        ids = [str(x) for x in (page.get("listing_ids") or [])]
        key = funnel.visitor_key(client_ip, user_agent)
        return funnel.record_open(page["token"], page["broker_id"], listing_id=ids[0] if len(ids) == 1 else None,
                                  source="s", visitor_key=key, src=src)
    except Exception:
        log.warning("funnel open not counted", exc_info=True)
        return False



def render_stock_detail(broker_id, row, lang, *, self_href, back_href, palette="cl", noindex=False, client_ip=None,
                        m_slug=None, og_wait=0, own=False, src="", queue_translation=True):
    """BROKERKHO-DETAIL (04/12/2026): one listing of the broker's public page /m/<name>, drawn with the /s/ detail.

    The caller (webapp/broker_page.py) has already checked the page is open and the listing is on it. No share page is
    made (a visitor of /m/ is not a client the broker sent); no building, map at ward level. The /s/ booking and report
    forms post to <self_href>/book|report (Khanh 04/12): webapp/broker_page.stock_action runs the /s/ handlers on a hidden
    share page of the listing, so the token never reaches the page (data-token is only the browser's booking-memory key).
    """
    broker = db.get_broker(broker_id) or {}
    contact = _contact_tuple(broker, lang, broker_id=broker_id)
    from ai import translate
    with translate.public_visitor(client_ip, token="m:%s" % broker_id):
        localized = translate.listing_for_public_render(row, lang, schedule_missing=queue_translation)
    f = _facts(localized, 1, lang, stock=True)
    f["fresh"] = _fresh_info(row)
    switches = "".join(
        (f'<span class="lang" aria-current="true" title="{_esc(NATIVE[code])}">{code.upper()}</span>'
         if code == lang else
         f'<a class="lang" href="{_esc(self_href)}?lang={code}" lang="{code}" '
         f'aria-label="{_esc(NATIVE[code])}" title="{_esc(NATIVE[code])}">{code.upper()}</a>')
        for code in ("en", "vi") if code in NATIVE)
    language_aria = "Language" if lang == "vi" else share_text.text(lang, "language_aria")
    top = _top(lang, f'<nav class="langsw" aria-label="{_esc(language_aria)}">{switches}</nav>')
    back = f'<div class="backbar"><a href="{_esc(back_href)}">{_esc(share_text.text(lang, "back"))}</a></div>'
    tl = lambda key: _esc(share_text.text(lang, key))
    msgs = " ".join(f'data-m-{k}="{tl(key)}"' for k, key in _JS_MESSAGES)
    bar = bar_js = ""
    if m_slug:
        # M-MAUD 11/12 (Khanh duyệt mẫu D-3..D-5c): the /s/ many-homes detail (heart on the photo, no one-home booking form)
        # and the two-button bar «Thêm vào danh sách | Đặt lịch xem»; the viewing list lives in tn_m_saved_<name> on this
        # device (m-data.js); «Đặt lịch xem» adds this home and opens the BOOKALL confirm step of a /s/ page (askmany).
        msgs += f' data-bk-t="{_bk_texts(lang)}" data-m-bar data-slug="{_esc(m_slug)}" data-broker="{_esc(contact[0])}"'
        bar = '<div class="bk2-toast" data-bk-toast role="status" hidden></div>' + _book_bar(lang, two=True)
        bar_js = (f'<script>{BKGROUP_JS}</script>'
                  '<script src="/static/m/m-data.js"></script><script src="/static/m/m-save.js"></script>')
    detail = _detail(f, 1, lang, contact, pick=bool(m_slug))
    own_attr = " data-own" if own else ""      # LISTINGREPORT L2: the broker's own look sends no contact beacon
    src_attr = f' data-src="{_esc(src)}"' if src else ""
    body = f"""{_SPRITE}
    <div class="rt-app" data-token="{_esc(self_href)}" data-path="{_esc(self_href)}" data-stock{own_attr}{src_attr} {msgs}>
      <main><div class="view" id="v-can-1">{top}{back}{detail}</div></main>
      <div class="rt-foot"><b>TrueNest</b><br>{_esc(share_text.text(lang, "foot"))}</div>
      {bar}
    </div>{bar_js}"""
    og = {"title": f["title"], "description": f.get("price_text"), "images": list(f.get("photos") or [])}
    # OGAUDIT 11/12: the /s/ drawn card; the photo stays the fallback. og_wait: only a link-preview bot waits for a card
    # being drawn (Khanh 11/12 «không làm chậm app»: a person never waits, the card is drawn in the background)
    og.update(stock_og(broker_id, [row], lang, wait=og_wait))
    return _page(f["title"], body, lang, og=og, palette=palette, noindex=noindex)

def render_stock_compare(broker_id, rows, lang, *, detail_hrefs, back_href, self_href, ids, palette="cl", client_ip=None,
                         og_wait=0, queue_translation=True):
    """BROKERKHO-COMPARE (Khanh 04/12/2026): the /s/ compare table for homes picked on /m/<name>. The caller checked the
    page is open and every listing is on it. Same privacy as the /m/ detail (no building, no post phone); always noindex."""
    from ai import translate
    facts = []
    for row in rows:
        with translate.public_visitor(client_ip, token="m:%s" % broker_id):
            localized = translate.listing_for_public_render(row, lang, schedule_missing=queue_translation)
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
    # OGAUDIT 11/12: the compare page had no og tags at all -> the /s/ several-homes card, named like the page
    og = {"title": title, "images": [p for f in facts for p in (f.get("photos") or [])[:1]]}
    og.update(stock_og(broker_id, rows, lang, title=title, wait=og_wait))
    return _page(title, body, lang, og=og, palette=palette, noindex=True)


# Page-only styles for the B look of the list (mau B s1-list); colours come from tokens only.
# M-MAUD 11/12: the glass heart, the pinned «Danh sách xem · N căn [Đặt lịch xem]» bar (one-button list form and the
# two-button /m/ detail form) and the toast of BOOKALL, ONE copy for /s/ (PAGE_CSS, prefix [data-renter]) and /m/<name>
# (webapp/broker_page.py inlines it, no prefix). Colours only via tokens.
BOOKALL_BAR_CSS = """.bk2-toast{position:fixed;left:50%;bottom:calc(24px + var(--safe-bottom));transform:translateX(-50%);z-index:var(--z-sticky);max-width:90%;padding:10px 16px;border-radius:var(--r-pill);background:var(--c-text);color:var(--c-bg);font:var(--t-meta);text-align:center}
.bk2-bm{cursor:pointer;z-index:3}
.bk2-bm svg{fill:none;stroke:currentColor;stroke-width:2;stroke-linecap:round;stroke-linejoin:round;display:block}
.bk2-bm.on svg{fill:currentColor}
.gl{position:absolute;display:grid;place-items:center;border-radius:50%;border:1px solid color-mix(in srgb,var(--c-on-primary) 45%,transparent);background:color-mix(in srgb,var(--c-text) 28%,transparent);-webkit-backdrop-filter:blur(10px);backdrop-filter:blur(10px);color:var(--c-on-primary);padding:0}
.gl.on{background:color-mix(in srgb,var(--c-primary) 82%,transparent);border-color:transparent}
.gl--d{right:12px;top:12px;width:36px;height:36px}
.gl--d svg{width:20px;height:20px}
.gl--l{right:6px;top:6px;width:28px;height:28px}
.gl--l svg{width:15px;height:15px}
.fx{position:fixed;left:0;right:0;bottom:0;z-index:var(--z-sticky)}
.fx[hidden],[data-renter] .fx[data-kb]{display:none}
.p1bar{display:flex;align-items:center;gap:12px;max-width:var(--app-max);margin:0 auto;padding:10px 16px calc(10px + max(var(--safe-bottom),env(safe-area-inset-bottom,0px)));background:var(--c-bg);border-top:1px solid var(--c-border)}
.p1bar button{font-family:inherit;cursor:pointer}
.p1bar .sum{white-space:nowrap;flex:1;min-width:0;display:flex;align-items:center;font:600 14px/18px var(--f-body);color:var(--c-text);border:0;background:none;padding:0;text-align:left}
.p1bar .sum small{display:block;font:400 12px/16px var(--f-body);color:var(--c-muted)}
.p1bar .sum b{font:600 17px/22px var(--f-body)}
.p1bar .pill{flex:0 0 auto;height:44px;padding:0 20px;border-radius:999px;border:0;background:var(--c-primary);color:var(--c-on-primary);font:600 15px/20px var(--f-body)}
.p1bar .pill.done{background:var(--c-surface);color:var(--c-primary);border:1.5px solid var(--c-primary)}
.p1bar .pill.mute{opacity:.55}
.p2bar{flex-direction:column;align-items:stretch;gap:6px}
.p2bar .p2n{margin:0;text-align:center;font:400 13px/18px var(--f-body);color:var(--c-muted)}
.p2bar .p2row{display:flex;gap:10px}
.p2bar .pill{height:46px;border-radius:14px;padding:0 14px;white-space:nowrap}
.p2bar [data-bar-pill]{flex:0 0 auto;font:600 14px/18px var(--f-body);background:var(--c-surface);color:var(--c-primary);border:1.5px solid var(--c-primary)}
.p2bar .p2main{flex:1 1 auto;min-width:0}
.p1bar .p2row{display:flex;gap:10px;flex:0 0 auto}
.p2bar .p2row{flex:1 1 auto}
.p1bar [hidden]{display:none!important}
"""


# Khanh 11/12 «một lần đặt = một thẻ»: the rules of the viewing card (BKGROUP_JS), shared by /s/ (prefixed) and the /m/
# list page (unprefixed, broker_page._doc).
BKGROUP_CSS = """
.bk-card__t{font:var(--t-card);margin:0;overflow-wrap:anywhere}
.bk-card__row{display:flex;gap:8px}
.bk-card__btn{white-space:normal;text-align:center;line-height:1.25;padding:10px 14px;text-decoration:none;flex:1}
.bk-card__btn--bad{background:var(--c-bad);color:var(--c-on-primary)}
.bk2-t{font:var(--t-h2);margin:0 0 4px;display:block}
.bk2-sub{font:var(--t-meta);color:var(--c-muted);margin:0 0 10px}
.bk2-li{display:flex;gap:10px;align-items:center;padding:8px 0;border-top:1px solid var(--c-border)}
.bk2-li:first-child{border-top:0}
.bk2-li input{flex:0 0 22px;width:22px;height:22px;margin:0;accent-color:var(--c-primary)}
.bk2-li img{width:48px;height:48px;border-radius:10px;object-fit:cover;flex:0 0 48px}
.bk2-li .t{flex:1;min-width:0;width:auto;font:var(--t-card);color:var(--c-text)}
.bk2-li .t small{display:block;font:var(--t-meta);color:var(--c-muted)}
.bk2-li .t .why{display:block;color:var(--st-rented-fg);font-weight:600}
.bk2-li .ok{flex:0 0 22px;width:22px;height:22px;border-radius:50%;display:grid;place-items:center;background:var(--c-primary);color:var(--c-on-primary);font:700 13px/1 var(--f-num)}
.bk2-li.gone{opacity:.6}
.bk2-li.gone .t b{text-decoration:line-through;font-weight:600}
.bk2-stat{border:1px solid var(--c-border)}
.bk2-late{border:2px solid var(--c-primary)}
.bk2-lp{margin:4px 0 0}
.bk2-ln{margin-top:10px}
.bk2-row2{display:flex;gap:8px;margin-top:10px}
.bk2-row2 .btn{flex:1;min-height:40px;padding:0 8px;font-size:14px;text-decoration:none;text-align:center;display:flex;align-items:center;justify-content:center;margin:0}
.bk2-hero{background:var(--c-primary);color:var(--c-on-primary);border:0}
.bk2-hero .k{font:600 13px/18px var(--f-body);opacity:.9;margin:0}
.bk2-hero .d{font:700 30px/34px var(--f-num);letter-spacing:-.5px;margin:4px 0 2px;font-variant-numeric:tabular-nums}
.bk2-hero .m{font:600 15px/20px var(--f-body);margin:0}
.bk2-hero .n{font:400 13px/18px var(--f-body);opacity:.92;margin:8px 0 0}
.bk2-hero .meta{color:var(--c-on-primary)}
.bk2-inner{background:var(--c-surface);color:var(--c-text);border-radius:12px;padding:2px 10px;margin-top:10px}
.bk2-inner .bk2-li img{width:40px;height:40px;flex:0 0 40px}
.bk2-inner .chip{font-size:12px;white-space:nowrap}
.bk2-hero .btn{background:var(--c-surface);color:var(--c-accent-text);margin-top:10px}
.bk2-hero .bk-card__btn--bad{background:var(--c-bad);color:var(--c-on-primary)}
.bk2-off .t b{font-weight:500;color:var(--c-muted)}
"""


def bkgroup_css(prefix=""):
    return "".join(prefix + line + "\n" for line in BKGROUP_CSS.splitlines() if line.strip())


def bookall_bar_css(prefix=""):
    """BOOKALL_BAR_CSS with `prefix` put before every rule (one rule per line)."""
    return "".join(prefix + line + "\n" for line in BOOKALL_BAR_CSS.splitlines() if line.strip())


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
[data-renter] .cmp thead th small{display:block;margin-top:2px;font:var(--t-quiet);color:var(--c-muted)}
[data-renter] .backbar a{display:inline-flex;align-items:center;min-height:var(--tap);color:var(--c-accent-text);font:var(--t-meta);text-decoration:none}
[data-renter] .bk-card{display:flex;flex-direction:column;gap:10px;margin-top:var(--s-3)}
""" + bkgroup_css("[data-renter] ") + """
[data-renter] .bk-card .meta{margin:0;overflow-wrap:anywhere}
[data-renter] .zqr{position:fixed;inset:0;z-index:var(--z-sticky);display:flex;align-items:center;justify-content:center;padding:var(--gutter);background:var(--c-overlay)}
[data-renter] .zqr[hidden]{display:none}
[data-renter] .zqr__box{display:flex;flex-direction:column;align-items:center;gap:10px;width:100%;max-width:320px;padding:16px;border-radius:var(--r-sheet);background:var(--c-surface);border:1px solid var(--c-border);color:var(--c-text);text-align:center}
[data-renter] .zqr__img{display:block;width:100%;max-width:240px;height:auto;aspect-ratio:1/1;object-fit:contain;padding:8px;border-radius:12px;background:white}
[data-renter] .zqr__t{margin:0;font:var(--t-card)}
[data-renter] button.chip{font-family:inherit;cursor:pointer}
[data-renter] .bk-card{margin-bottom:var(--s-3)}
/* SCARD2 12/12: booking card look options (BK_LOOK); colours only via tokens: the status pair soon (chờ) / open (đã xác nhận) */
[data-renter] .bk-card__hd{display:flex;align-items:center;gap:10px}
[data-renter] .bk-card__ic{flex:none;display:grid;place-items:center}
[data-renter] .bk-card__ic svg{width:22px;height:22px}
[data-renter] [data-bk-look] .bk-card[data-bk-card="pending"]{--bk-c:var(--b-soon);--bk-soft:var(--st-soon-soft);--bk-bd:var(--st-soon-bd)}
[data-renter] [data-bk-look] .bk-card[data-bk-card="confirmed"]{--bk-c:var(--b-open);--bk-soft:var(--st-open-soft);--bk-bd:var(--st-open-bd)}
[data-renter] [data-bk-look="1"] .bk-card[data-bk-card="pending"],[data-renter] [data-bk-look="1"] .bk-card[data-bk-card="confirmed"]{background:var(--bk-soft);border:1.5px solid var(--bk-bd)}
[data-renter] [data-bk-look="1"] .bk-card__ic{color:var(--bk-c)}
[data-renter] [data-bk-look="1"] .bk-card__t{font:600 16px/22px var(--f-body)}
[data-renter] [data-bk-look="2"] .bk-card[data-bk-card="pending"],[data-renter] [data-bk-look="2"] .bk-card[data-bk-card="confirmed"]{background:var(--bk-c);color:var(--b-surface)}
[data-renter] [data-bk-look="2"] .bk-card__ic{width:40px;height:40px;border-radius:50%;background:var(--b-surface);color:var(--bk-c)}
[data-renter] [data-bk-look="2"] .bk-card__t{font:600 16px/22px var(--f-body);color:var(--b-surface)}
[data-renter] [data-bk-look="2"] .bk-card .btn--sub{border-color:var(--b-surface)}
[data-renter] [data-bk-look="4"] .bk-card[data-bk-card="pending"],[data-renter] [data-bk-look="4"] .bk-card[data-bk-card="confirmed"]{background:var(--b-primary);color:var(--b-on-primary)}
[data-renter] [data-bk-look="4"] .bk-card__ic{width:40px;height:40px;border-radius:50%;background:var(--b-surface);color:var(--b-primary)}
[data-renter] [data-bk-look="4"] .bk-card__t{font:600 16px/22px var(--f-body);color:var(--b-on-primary)}
[data-renter] [data-bk-look="4"] .bk-card .btn--sub{border-color:var(--b-surface)}
[data-renter] [data-bk-look="4"] .bk-card__when{display:flex;flex-wrap:wrap;align-items:baseline;gap:4px 12px;margin:-4px 0 2px;padding-left:50px;color:var(--b-on-primary);font-variant-numeric:tabular-nums}
[data-renter] [data-bk-look="4"] .bk-card__hm{font:600 34px/38px var(--f-body)}
[data-renter] [data-bk-look="4"] .bk-card__day{font:600 18px/24px var(--f-body)}
[data-renter] [data-bk-look="4"] .bk-card__when .bk-n{font-family:var(--f-num);font-weight:700}
[data-renter] [data-bk-look="4"] .bk-card__hm .bk-n{letter-spacing:-.5px}
[data-renter] [data-bk-look="3"] .bk-card[data-bk-card="pending"],[data-renter] [data-bk-look="3"] .bk-card[data-bk-card="confirmed"]{background:var(--bk-soft);border:1.5px solid var(--bk-bd);margin:0 0 var(--s-3)}
[data-renter] [data-bk-look="3"] .bk-card__ic{width:40px;height:40px;border-radius:50%;background:var(--bk-c);color:var(--b-surface)}
[data-renter] [data-bk-look="3"] .bk-card__t{font:600 16px/22px var(--f-body)}
[data-renter] .spec-grid .spec{min-width:0}
[data-renter] .spec-grid .spec__v{max-width:100%;overflow-wrap:anywhere}
[data-renter] .spec-grid .spec__l{max-width:100%;overflow-wrap:anywhere}
/* SHAREENTRY 09/12: the «Continue on Telegram» card (ui mock A, share-tg-entry-09-12); colours only via tokens */
[data-renter] .tgs{margin:20px var(--gutter) 12px;padding:16px;border:1px solid var(--c-border);border-radius:16px;background:var(--c-surface)}
[data-renter] .tgs h2{margin:0 0 6px;font:var(--t-h2);color:var(--c-text)}
[data-renter] .tgs p{margin:0 0 14px;font:var(--t-meta);color:var(--c-muted)}
[data-renter] .tgs-ag{display:flex;align-items:center;gap:12px;padding:10px 12px;margin:0 0 12px;border:1px solid var(--c-border);border-radius:14px;background:var(--c-bg);text-decoration:none;color:var(--c-text)}
[data-renter] .tgs-ag i{flex:0 0 40px;height:40px;border-radius:50%;background:var(--c-border);display:flex;align-items:center;justify-content:center;font:600 16px var(--f-body);font-style:normal}
[data-renter] .tgs-ag span{flex:1;min-width:0}
[data-renter] .tgs-ag b{display:block;font:var(--t-card);overflow-wrap:anywhere}
[data-renter] .tgs-ag small{display:block;font:var(--t-meta);color:var(--c-muted)}
[data-renter] .tgs-ag s{text-decoration:none;color:var(--c-muted);font-size:22px}
[data-renter] .tgs-b{display:flex;align-items:center;justify-content:center;gap:8px;width:100%;min-height:48px;padding:10px 14px;border-radius:var(--r-pill);border:0;font:var(--t-card);margin-bottom:10px;text-decoration:none;box-sizing:border-box;text-align:center}
[data-renter] .tgs-b1{background:var(--c-primary);color:var(--c-on-primary)}
[data-renter] .tgs .tgs-note{margin:2px 0 0;font:var(--t-quiet);color:var(--c-muted);text-align:center}
[data-renter] .tgs[data-in-tg] .tgs-note,[data-renter] .tgs[data-in-tg] .tgs-arrow{display:none}
/* BOOKALL + SMAP 08/12: viewing list, grid, map (ui/mock-bookall-2026-12-08, ui/mock-smap-2026-12-08); colours only via tokens */
[data-renter] .bk2-dis{opacity:.5;cursor:not-allowed}
[data-renter] .bk2-sentbox{text-align:center;padding:8px 0}
[data-renter] .bk2-sentbox .sent__ic{margin:0 auto 10px}
[data-renter] .bk2-sentmb{margin:12px 0 0;align-self:stretch;text-align:left}
[data-renter] .bk2-sentacts{align-self:stretch;display:flex;flex-direction:column;gap:10px;margin-top:12px}
[data-renter] .bk2-sentacts .btn{margin:0;width:100%;box-sizing:border-box}
[data-renter] .bk2-sentmb{border-radius:14px}
[data-renter] .bk2-pick{margin-top:12px}
[data-renter] .bk2-pick__chip{margin-bottom:4px}
[data-renter] #v-bk[data-sent] [data-bk-hide-sent],[data-renter] #v-bk[data-sent] .sec__h{display:none}
[data-renter] .bk2-bar{display:flex;align-items:center;justify-content:space-between;gap:8px;margin:12px var(--gutter) 0}
[data-renter] .bk2-bar .cnt{font:var(--t-meta);color:var(--c-muted)}
[data-renter] .bk2-bar .seg{display:flex;gap:6px}
[data-renter] .bk2-bar .chip{display:inline-flex;align-items:center;gap:5px;min-height:32px;padding:0 12px}
[data-renter] .bk2-bar .chip svg{width:16px;height:16px;fill:none;stroke:currentColor;stroke-width:2;stroke-linecap:round;stroke-linejoin:round}
[data-renter] .lrow__img{position:relative}
[data-renter] .rt-app[data-bk-t]{padding-bottom:calc(88px + var(--safe-bottom))}
[data-renter] .rt-app[data-m-bar]{padding-bottom:calc(128px + var(--safe-bottom))}
""" + bookall_bar_css("[data-renter] ") + """[data-renter] .bk2-off img{filter:grayscale(1);opacity:.55}
[data-renter] #v-list[data-view="grid"] > .s2-rows{display:grid!important;grid-template-columns:1fr 1fr!important;gap:10px!important;margin:10px 0 0!important;padding:0 var(--gutter)!important;box-sizing:border-box}
[data-renter] #v-list[data-view="grid"] > .s2-rows .s2-lrow{flex-direction:column;margin:0!important;width:auto!important;min-width:0;align-self:start;padding:0;gap:0;position:relative;overflow:hidden}
[data-renter] #v-list[data-view="grid"] > .s2-rows .lrow__img{display:block;width:100%!important;height:auto!important;max-width:none!important;aspect-ratio:1/1}
[data-renter] #v-list[data-view="grid"] > .s2-rows .lrow__img img{width:100%;height:100%;object-fit:cover;border-radius:0}
[data-renter] #v-list[data-view="grid"] > .s2-rows .price small{display:block}
[data-renter] #v-list[data-view="grid"] > .s2-rows .price{font-size:18px}
[data-renter] #v-list[data-view="grid"] > .s2-rows .price--m{font-size:inherit}
[data-renter] #v-list[data-view="grid"] > .s2-rows .s2-lrow__bd{padding:10px}
[data-renter] #v-list[data-view="grid"] > .s2-rows .s2-lrow__l,[data-renter] #v-list[data-view="grid"] > .s2-rows .s2-lrow__d,[data-renter] #v-list[data-view="grid"] > .s2-rows .s2-lrow__bd>.chip--open{display:none}
[data-renter] #v-list[data-view="map"] > .s2-rows,[data-renter] #v-list[data-view="map"] > .cmpbtn{display:none!important}
[data-renter] #v-list:not([data-view="map"]) [data-map-panel]{display:none}
[data-renter] .sm-wrap{margin:10px var(--gutter) 0}
[data-renter] .sm-frame{position:relative;width:100%;aspect-ratio:4/3;border-radius:14px;overflow:hidden;border:1px solid var(--c-border);background:var(--c-surface-quiet)}
[data-renter] .sm-img{position:absolute;inset:0;width:100%;height:100%;object-fit:cover}
[data-renter] .sm-chip{position:absolute;left:8px;top:8px;background:var(--c-surface);color:var(--c-text);font:600 12px/16px var(--f-body);padding:3px 8px;border-radius:var(--r-pill);border:1px solid var(--c-border)}
[data-renter] .sm-pin{position:absolute;transform:translate(calc(-50% + var(--dx,0px)),calc(-50% + var(--dy,0px)));width:28px;height:28px;border-radius:50%;background:var(--c-primary);color:var(--c-on-primary);display:grid;place-items:center;font:700 14px/1 var(--f-num);border:2px solid var(--c-surface);text-decoration:none}
[data-renter] .sm-pin.saved::after{content:"\\2665";position:absolute;right:-8px;top:-10px;width:16px;height:16px;border-radius:50%;background:var(--c-primary);color:var(--c-on-primary);border:1.5px solid var(--c-surface);font:700 10px/13px var(--f-num);text-align:center}
[data-renter] .sm-pin.off{background:var(--c-muted);color:var(--c-surface)}
[data-renter] .sm-note{font:var(--t-meta);color:var(--c-muted);margin:8px var(--gutter) 0}
[data-renter] .sm-cards{margin:8px var(--gutter) 0;display:flex;flex-direction:column;gap:6px}
[data-renter] .sm-card{display:flex;align-items:center;gap:10px;padding:8px;border:1px solid var(--c-border);border-radius:12px;background:var(--c-surface);color:inherit;text-decoration:none}
[data-renter] .sm-card .no{flex:0 0 26px;height:26px;border-radius:50%;background:var(--c-primary);color:var(--c-on-primary);display:grid;place-items:center;font:700 13px/1 var(--f-num)}
[data-renter] .sm-card.off .no{background:var(--c-muted)}
[data-renter] .sm-card img,[data-renter] .sm-card__ph{width:44px;height:44px;border-radius:9px;object-fit:cover;flex:0 0 44px}
[data-renter] .sm-card .t{flex:1;min-width:0;font:var(--t-card)}
[data-renter] .sm-card .t b{display:block;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
[data-renter] .sm-card .t small{display:block;font:var(--t-meta);color:var(--c-muted)}
[data-renter] .sm-card .t .chip{display:inline-block;margin-top:3px;font-size:12px;white-space:nowrap}
[data-renter] .sm-card.off{opacity:.62}
[data-renter] .sm-card.off .t b{text-decoration:line-through;font-weight:600}
[data-renter] .sm-miss{font:var(--t-meta);color:var(--c-muted);margin:8px var(--gutter) 0}
/* SASKQ 09/12: «Ask more about this home» (ui/mock-saskq-2026-12-08); colours only via tokens, taps >= 44 px */
[data-renter] .sq-t{font:var(--t-h2);margin:0 0 4px}
[data-renter] .sq-sub{font:var(--t-meta);color:var(--c-muted);margin:0 0 12px}
[data-renter] .sq-lt{font:var(--t-card);margin:14px 0 2px}
[data-renter] .sq-chips{display:flex;flex-wrap:wrap;gap:8px;margin:0 0 12px}
[data-renter] .sq-chips .chip{min-height:44px;padding:0 14px;font-size:14px;white-space:normal;text-align:left;cursor:pointer;font-family:inherit}
[data-renter] .sq-chips .chip[aria-pressed="true"]{background:var(--c-primary);border-color:transparent;color:var(--c-on-primary)}
[data-renter] .sq-ans{border:1px solid var(--c-border);border-radius:12px;padding:10px 12px;margin:0 0 12px;background:var(--c-surface)}
[data-renter] .sq-ans .k{font:var(--t-meta);color:var(--c-muted);margin:0}
[data-renter] .sq-ans .v{font:var(--t-card);margin:2px 0 0}
[data-renter] .sq-ans .btn{margin-top:10px;min-height:44px}
[data-renter] .sq-cnt{font:var(--t-meta);color:var(--c-muted);text-align:right;margin:4px 0 0}
[data-renter] .sq-ok{border-radius:12px;padding:10px 12px;margin:0 0 12px;background:var(--st-open-soft);color:var(--c-text);font:var(--t-meta)}
[data-renter] .sq-lock{font:var(--t-meta);color:var(--c-muted);margin:0 0 8px}
[data-renter] .sq-q{border-top:1px solid var(--c-border);padding:10px 0}
[data-renter] .sq-q:first-of-type{border-top:0}
[data-renter] .sq-q .row{display:flex;gap:8px;justify-content:space-between;align-items:flex-start}
[data-renter] .sq-q .q{font:var(--t-card);margin:0;overflow-wrap:anywhere}
[data-renter] .sq-q .a{margin:8px 0 0;padding:8px 10px;border-radius:10px;background:var(--c-surface);border:1px solid var(--c-border)}
[data-renter] .sq-q .a .k{font:var(--t-meta);color:var(--c-muted);margin:0}
[data-renter] .sq-q .a .v{font:var(--t-body);margin:2px 0 0;overflow-wrap:anywhere}
[data-renter] .sq-q .w,[data-renter] .sq-q .when{font:var(--t-meta);color:var(--c-muted);margin:2px 0 0}
[data-renter] .sq-q .w{margin-top:6px}
[data-renter] .sq-gap{margin-top:12px}
[data-renter] [data-sq-send]{min-height:44px}
[data-renter] [data-sq-send][disabled]{opacity:.5}"""

# SASKQ 09/12: the guest side of «Ask more about this home». Runs on a page with [data-ask] sections (one per home of a
# /s/ link). Asked ids live in localStorage (tn_ask_<token>; blocked storage -> in memory for the visit); each visit reads
# them back from POST /questions. Every sentence from the server (text, status_text, answer, labels) is shown as it comes.
SASKQ_JS = """
(function(){
var secs=[].slice.call(document.querySelectorAll('[data-ask]'));
if(!secs.length||!app.getAttribute('data-sq-t')){return;}
var ST={};try{ST=JSON.parse(app.getAttribute('data-sq-t')||'{}');}catch(e){ST={};}
var lang=app.getAttribute('data-lang')||'vi', MAXQ=3;
function T(k){return ST[k]||'';}
function $(s,r){return (r||document).querySelector(s);}
function el(t,c,x){var e=document.createElement(t);if(c){e.className=c;}if(x!==undefined&&x!==null){e.textContent=x;}return e;}
function pad(n){return (n<10?'0':'')+n;}
function store(){try{return window.localStorage;}catch(e){return null;}}
var key='tn_ask_'+shareToken, mem=null, items={}, pending=0, busy=false;
function stored(){
  if(mem===null){
    mem=[];
    try{var st=store();var a=JSON.parse((st&&st.getItem(key))||'[]');if(Array.isArray(a)){mem=a.filter(function(x){return typeof x==='string';}).slice(0,50);}}catch(e){mem=[];}
  }
  return mem;
}
function remember(id){
  var a=stored();
  if(a.indexOf(id)<0){a.unshift(id);mem=a.slice(0,50);try{var st=store();if(st){st.setItem(key,JSON.stringify(mem));}}catch(e){}}
}
function postAsk(body){
  body.lang=lang;
  return done(fetch(sharePath+'/ask',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)}));
}
function postQuestions(body){
  body.lang=lang;
  return done(fetch(sharePath+'/questions',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)}));
}
function whenText(ts){
  var off=7*3600, d=new Date((ts+off)*1000), n=new Date((Date.now()/1000+off)*1000);
  var hm=pad(d.getUTCHours())+':'+pad(d.getUTCMinutes()), diff=Math.floor(n.getTime()/86400000)-Math.floor(d.getTime()/86400000);
  if(diff===0){return T('sq_today')+' '+hm;}
  if(diff===1){return T('sq_yday')+' '+hm;}
  return pad(d.getUTCDate())+'/'+pad(d.getUTCMonth()+1)+' '+hm;
}
function itemNode(it){
  var w=el('div','sq-q'), row=el('div','row');
  row.appendChild(el('p','q','\\u00ab'+it.question+'\\u00bb'));
  if(it.status==='waiting'){row.appendChild(el('span','chip chip--rented',T('sq_wait')));}
  else if(it.status==='answered'){row.appendChild(el('span','chip chip--open',T('sq_done')));}
  w.appendChild(row);
  w.appendChild(el('p','when',whenText(it.created_at)));
  if(it.answer){
    var a=el('div','a');
    a.appendChild(el('p','k',it.answer_label||''));
    a.appendChild(el('p','v',it.answer));
    if(it.translation_label){a.appendChild(el('p','k',it.translation_label));}
    if(it.translation_note){a.appendChild(el('p','k',it.translation_note));}
    w.appendChild(a);
  }
  if(it.status_text&&it.state_hint!=='waiting'&&it.state_hint!=='answered'){w.appendChild(el('p','w',it.status_text));}
  return w;
}
function renderList(sec){
  var lid=sec.getAttribute('data-ask'), box=$('[data-sq-list]',sec);
  var mine=[];
  for(var id in items){if(items.hasOwnProperty(id)&&items[id].listing_id===lid){mine.push(items[id]);}}
  mine.sort(function(a,b){return a.created_at-b.created_at;});
  box.textContent='';
  if(!mine.length){return;}
  box.appendChild(el('h3','sq-lt',T('sq_list')));
  mine.forEach(function(it){box.appendChild(itemNode(it));});
  box.appendChild(el('div','sq-gap'));
}
function refresh(sec){
  var st=sec._st, qa=sec._qa, ta=$('[data-sq-text]',sec), txt=ta.value, has=txt.trim().length>0;
  $('[data-sq-cnt]',sec).textContent=has?txt.length+'/300':'';
  [].slice.call(sec.querySelectorAll('[data-preset]')).forEach(function(b){b.setAttribute('aria-pressed',b.getAttribute('data-preset')===st.sel?'true':'false');});
  var q=$('[data-sq-quick]',sec);q.textContent='';
  var quick=st.sel&&!has&&qa[st.sel]&&!st.forced;
  if(quick){
    var box=el('div','sq-ans');
    box.appendChild(el('p','k',T('sq_card')));
    box.appendChild(el('p','v',qa[st.sel]));
    var b=el('button','btn btn--sub btn--block',T('sq_still'));b.type='button';b.setAttribute('data-sq-still','1');
    b.addEventListener('click',function(){st.forced=true;refresh(sec);});
    box.appendChild(b);q.appendChild(box);
  }
  var locked=pending>=MAXQ, err=$('[data-sq-err]',sec).textContent;
  var lock=$('[data-sq-lock]',sec);lock.textContent=locked&&!err?T('sq_pending'):'';lock.hidden=!(locked&&!err);
  var can=!busy&&!locked&&(has||(st.sel&&(!qa[st.sel]||st.forced)));
  var btn=$('[data-sq-send]',sec);
  btn.disabled=!can;btn.setAttribute('aria-disabled',can?'false':'true');
  btn.textContent=busy?msg('sending'):T('sq_send');
}
function renderAll(){secs.forEach(function(s){renderList(s);refresh(s);});}
function poll(){
  var ids=stored();
  if(!ids.length){return Promise.resolve();}
  return postQuestions({ids:ids}).then(function(r){
    if(r.s===200&&r.j&&r.j.items){
      r.j.items.forEach(function(it){items[it.id]=it;});
      pending=r.j.pending||0;
      renderAll();
    }
  },function(){});
}
function anyWaiting(){for(var id in items){if(items.hasOwnProperty(id)&&items[id].status==='waiting'){return true;}}return false;}
function send(sec){
  var st=sec._st, ta=$('[data-sq-text]',sec), txt=ta.value.trim(), err=$('[data-sq-err]',sec);
  if(busy){return;}
  var body={listing_id:sec.getAttribute('data-ask')};
  if(txt){body.text=txt;}else if(st.sel){body.preset=st.sel;}else{return;}
  busy=true;err.textContent='';$('[data-sq-ok]',sec).textContent='';$('[data-sq-ok]',sec).hidden=true;
  renderAll();
  postAsk(body).then(function(r){
    busy=false;
    if(r.j&&r.j.ok&&r.j.item){
      remember(r.j.item.id);items[r.j.item.id]=r.j.item;
      ta.value='';st.sel='';st.forced=false;
      var ok=$('[data-sq-ok]',sec);ok.textContent=r.j.text||'';ok.hidden=!r.j.text;
      renderAll();poll();
    }else{
      if(r.s===409){pending=MAXQ;}
      err.textContent=(r.j&&r.j.text)||msg('failed');
      renderAll();
    }
  },function(){busy=false;err.textContent=T('network');renderAll();});
}
secs.forEach(function(sec){
  var qa={};try{qa=JSON.parse(sec.getAttribute('data-qa')||'{}');}catch(e){qa={};}
  sec._qa=qa;sec._st={sel:'',forced:false};
  var ta=$('[data-sq-text]',sec);
  [].slice.call(sec.querySelectorAll('[data-preset]')).forEach(function(b){
    b.addEventListener('click',function(){
      var p=b.getAttribute('data-preset');
      sec._st.sel=sec._st.sel===p?'':p;sec._st.forced=false;ta.value='';
      $('[data-sq-err]',sec).textContent='';$('[data-sq-ok]',sec).hidden=true;
      refresh(sec);
    });
  });
  ta.addEventListener('input',function(){
    sec._st.sel='';sec._st.forced=false;
    $('[data-sq-err]',sec).textContent='';$('[data-sq-ok]',sec).hidden=true;
    refresh(sec);
  });
  $('[data-sq-send]',sec).addEventListener('click',function(){send(sec);});
  refresh(sec);
});
poll();
setInterval(function(){if(!document.hidden&&anyWaiting()){poll();}},45000);
document.addEventListener('visibilitychange',function(){if(!document.hidden&&anyWaiting()){poll();}});
})();
"""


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


TGS_JS = """(function(){
  var box=document.querySelector('[data-tgs]');if(!box){return;}
  var webApp=null,inTg=false;
  try{webApp=window.Telegram&&window.Telegram.WebApp;inTg=!!(webApp&&typeof webApp.initData==='string'&&webApp.initData);}catch(e){}
  if(!inTg){return;}
  box.setAttribute('data-in-tg','');
  var link=box.querySelector('[data-tgs-tg]');
  if(link&&typeof webApp.openTelegramLink==='function'&&(!webApp.isVersionAtLeast||webApp.isVersionAtLeast('6.1'))){
    link.addEventListener('click',function(ev){ev.preventDefault();webApp.openTelegramLink(link.getAttribute('href'));});
  }
})();"""


def _share_track():
    from webapp import share_track
    return share_track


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
<link rel="stylesheet" href="/static/shared/day-picker.css"><style>{PAGE_CSS}{_share_track().SENT_CSS}</style>
<link rel="stylesheet" href="/static/v3/wide-share.css"></head>
<body>{body}<script src="/static/shared/day-picker.js"></script>
<script src="https://telegram.org/js/telegram-web-app.js"></script><script>{PAGE_JS}{BKGROUP_JS}{BOOKALL_JS}{SASKQ_JS}{TGS_JS}{_share_track().SENT_JS}</script></body></html>"""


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
      <div class="rt-foot"><b>TrueNest</b></div></div>""", lang,
                 # OGAUDIT 11/12: an expired / unknown link still previews (screen heading + landing image), not a bare URL
                 og={"site_name": "TrueNest", "title": heading, "description": sub, "image": LANDING_OG_IMAGE})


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
              "origin": "m" if bp_db.is_m_page(token) else "",
             "viewing_id": pending["viewing_id"]})
    except Exception as exc:
        # RENTERFIX 12/12: the booking is saved, but the broker would never hear of it; say so (no renter phone)
        log.exception("booking %s: broker push not queued", created.get("booking_code"))
        try:
            from tgkit import admin_notify
            from core.utils import viewing_detail_url, webapp_url
            from db import brokers as brokers_db
            # OPSBOOK 12/12 (Khanh duyet ban A): home, hour and broker name; no renter phone, no technical error
            home = listing_label or listing_rules.listing_display_name((listing or {}).get("parsed") or {}) or "một căn"
            when = _share_date_text(preferred_date)
            try:
                scheduled = (db.get_viewing(pending["viewing_id"]) or {}).get("scheduled_at")
                if scheduled:
                    at = vntime.from_ts(scheduled)
                    when = f"{at:%H:%M} " + _share_date_text(at.date().isoformat())
            except Exception:  # noqa: BLE001 - fall back to the date the renter picked
                pass
            broker_name = brokers_db.broker_display_name(db.get_broker(page["broker_id"])) or "môi giới"
            url = viewing_detail_url(pending["viewing_id"]) or webapp_url("/viewings", tab="pending")
            markup = ({"inline_keyboard": [[{"text": "📱 Mở buổi xem trong app", "web_app": {"url": url}}]]}
                      if url.startswith("https://") else None)
            admin_notify.send_sync(
                "⚠️ Khách đã đặt lịch xem %s lúc %s nhưng môi giới %s chưa nhận được tin báo. Nhắn môi giới giúp."
                % (home, when, broker_name),
                via="ops", reply_markup=markup)
        except Exception:  # noqa: BLE001 - telling ops never changes the renter's answer
            log.warning("booking %s: ops alert not sent", created.get("booking_code"), exc_info=True)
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
        # SCARD2 12/12 (Khanh «Cho thông tin ngày giờ nổi bật hơn đi»): the same label in parts, so the card can draw
        # the time big on its own line; no new words (the page draws it only when the sentence ends with the label)
        out["at_label"], out["at_time"] = label, f"{at:%H:%M}"
        out["at_day"] = f"{share_text.weekday_short(lang, at.weekday())} {at:%d/%m}"
    else:
        out["text"] = share_text.text(lang, key)
    if out["state"] == "pending" and out.get("pending_at") and out.get("band") in ("morning", "afternoon", "evening"):
        # SCARD2 12/12 (Khanh «PA4b + thẻ chờ hiện giờ»): the day and part of day the renter booked, in the words the
        # booking form showed («Chiều · từ 13:00»); the broker still picks the exact hour, so «từ», never a bare hour
        import datetime
        at = datetime.datetime.fromtimestamp(out["pending_at"], vntime.VN_TZ)
        out["at_time"] = share_text.text(lang, "r_band_from", hour=f"{at:%H:%M}")
        out["at_day"] = (f'{share_text.text(lang, "r_band_" + out["band"])} · '
                         f"{share_text.weekday_short(lang, at.weekday())} {at:%d/%m}")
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
    lang = _reply_language(token, data)
    if status == 200 and not telegram_user_id:
        # WEBNOTIFY 12/12 (Khanh duyet A+B): a renter on the web gets the «Nhận báo qua Telegram» code for the sent screen
        try:
            from webapp import share_track
            extra = share_track.web_notify(token, payload, lang)
            if extra is not None:
                payload = dict(payload, web_notify=extra)
        except Exception:  # noqa: BLE001 - the booking is saved; the sent screen then shows the old layout
            log.warning("booking %s: web notify code not made", payload.get("booking_code"), exc_info=True)
    return _localized_reply(payload, lang), status


def handle_booking_status(token, data, client_ip=None):
    return _handle_booking_status_raw(token, data)


def handle_booking_cancel(token, data, client_ip=None):
    return _handle_booking_cancel_raw(token, data, client_ip)


def _beacon_src(page, data, user_agent):
    """Source label for a beacon of the page: the one the page was served with (data-src) when it is a known label, else
    worked out again from the browser and the link's origin (a beacon's Referer is our own page, so it is not used)."""
    from db import funnel, kho_metrics
    sent = str((data or {}).get("src") or "") if isinstance(data, dict) else ""
    if sent in kho_metrics.VISIT_SOURCES and sent != "m":
        return sent
    return funnel.attribute_src(page["token"], kho_metrics.classify_visit(user_agent, None, None, page.get("origin")), "s")


def handle_contact_click(token, data, client_ip=None, user_agent=None):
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
    try:
        src = _beacon_src(page, data, user_agent)
    except Exception:
        log.warning("contact source not classified", exc_info=True)
        src = None
    broker_contacts.log_click(token, page["broker_id"], channel, client_id=page.get("client_id"), listing_id=listing_id,
                              src=src)
    return {"ok": True}, 200


def handle_listing_seen(token, data, client_ip=None, user_agent=None):
    """POST /s/<token>/seen {listing_id} — the visitor opened one home's screen of a several-home link (LISTINGREPORT L1,
    spec 3.1). Public, rate limited, always {"ok": true} except an unknown link (404) and the rate limit (429): a home that
    is not on the link, a preview bot, and a link with one home of its own (its open is counted when the page is served)
    are dropped silently. Same visitor + same home inside 30 minutes = one open."""
    page = db.get_share_page(token, bump_view=False)
    if not page:
        return {"error": "invalid_token"}, 404
    if _persisted_limited("share.", "seen", token, client_ip, SEEN_RATE_MAX):      # 3 per 10 min (_RATE_MAX) is too few for browsing homes
        return {"error": "rate_limited"}, 429
    listing_id = str((data or {}).get("listing_id") or "") if isinstance(data, dict) else ""
    own_ids = [str(x) for x in (page.get("listing_ids") or [])]
    if not listing_id or listing_id not in _link_listing_ids(page):
        return {"ok": True}, 200
    if len(own_ids) == 1 and listing_id == own_ids[0]:
        return {"ok": True}, 200
    try:
        from db import funnel, kho_metrics
        if kho_metrics.is_crawler(user_agent):
            return {"ok": True}, 200
        funnel.record_listing_open(token, page["broker_id"], listing_id, visitor_key=funnel.visitor_key(client_ip, user_agent),
                                   src=_beacon_src(dict(page, token=token), data, user_agent))
    except Exception:
        log.warning("listing open not counted", exc_info=True)
    return {"ok": True}, 200


def handle_report(token, data, client_ip=None):
    payload, status = _handle_report_raw(token, data, client_ip)
    return _localized_reply(payload, _reply_language(token, data)), status
