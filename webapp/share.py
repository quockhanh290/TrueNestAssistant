"""Public share pages: GET /s/<token> (no auth).

Standalone mobile-first pages a broker sends to clients via any channel
(Zalo/SMS/...). Vietnamese, light and dark, TrueNest branding + broker
attribution for commission tracking. One listing opens its detail view; two or
more open a compact list, a detail view per listing and a comparison table,
all inside the same page (views switch with history.pushState). Stdlib only.
"""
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
import market  # noqa: E402
import locations  # noqa: E402
import schema as master_schema  # noqa: E402
from listing_address import format_listing_address  # noqa: E402
from listing_labels import fields as listing_labels  # noqa: E402
from listing_codes import availability  # noqa: E402
from db import share as share_db  # noqa: E402
from db import vntime  # noqa: E402
from db import viewings as viewings_db  # noqa: E402
from db import listing_rules  # noqa: E402
from db import deals as deals_db  # noqa: E402
from db.viewings import format_share_booking_lines, _share_date_text  # noqa: E402
from listing_photos import list_entries, web_url  # noqa: E402
import photos  # noqa: E402
import map_service  # noqa: E402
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
                "booking_failed": "err_booking",
                "invalid_token": "err_token", "rate_limited": "err_rate",
                "invalid_listing": "err_listing", "invalid_reason": "err_report"}
    key = messages.get(payload.get("error"), "booking_bad")
    if payload.get("error") == "booking_failed" and "đã qua" in payload.get("error_vi", ""):
        key = "err_past"
    return dict(payload, message=share_text.text(lang, key))


def _translate_fixed(value, lang, protected=()):
    """Translate only fixed table strings; protected values are user data."""
    if lang == "vi":
        return value
    held = []
    for item in sorted({str(x) for x in protected if x}, key=len, reverse=True):
        marker = "\x00%s\x00" % len(held)
        value = value.replace(item, marker)
        held.append((marker, item))
    for key, vi in sorted(share_text.TEXT["vi"].items(), key=lambda pair: len(pair[1]), reverse=True):
        target = share_text.TEXT.get(lang, share_text.TEXT["vi"]).get(key, vi)
        if vi:
            value = value.replace(vi, target)
    for marker, item in held:
        value = value.replace(marker, item)
    value = re.sub(r"So sánh (\d+) căn", r"Compare \1 homes", value)
    value = value.replace("r.j.error_vi", "r.j.message")
    return value

_RATE_WINDOW = 10 * 60
_RATE_MAX = 3
_INVALID_RATE_MAX = 20
_rate_hits = defaultdict(deque)
_invalid_rate_hits = defaultdict(deque)
_rate_lock = threading.Lock()


def _rate_limited(kind, token, client_ip):
    """Limit each public POST by both share link and client IP."""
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
    "villa": "Villa", "room": "Phòng trọ",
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


def _price_parts(vnd):
    """('15,5', 'triệu') for 15_500_000; ('', '') when there is no price."""
    try:
        tr = float(vnd) / 1_000_000
    except (TypeError, ValueError):
        return "", ""
    if tr <= 0:
        return "", ""
    s = f"{tr:.2f}".rstrip("0").rstrip(".")
    return s.replace(".", ","), "triệu"


def _price_text(vnd):
    num, unit = _price_parts(vnd)
    return f"{num} {unit} / tháng" if num else "Liên hệ để biết giá"


def _money_text(v, suffix=""):
    try:
        n = float(v)
    except (TypeError, ValueError):
        return ""
    if n <= 0:
        return ""
    return f"{int(round(n)):,}".replace(",", ".") + " đ" + suffix


def _utility_text(v, suffix):
    """Electricity / water: a number per unit, or the state price."""
    if isinstance(v, str) and v.strip().lower() == "giá nhà nước":
        return "Giá nhà nước"
    return _money_text(v, suffix)


def _months_text(v):
    n = _num_text(v)
    return f"{n} tháng" if n else ""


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


def _facts(lst, number, lang="vi"):
    """Everything the page shows about one listing, privacy filtered.

    Never reads street, alley_info or any free address field: clients see the
    building name and the district only, until they choose the broker.
    """
    p = master_schema.normalize_parsed(lst.get("parsed") or {})
    labels = listing_labels(p, lst.get("status"))
    ptype = str(p.get("property_type") or "").lower().strip()
    br = ""
    if ptype == "studio":
        br = "Studio"
    elif p.get("bedrooms") not in (None, ""):
        br = _int_text(p.get("bedrooms"))
    district = str(p.get("district") or "").strip()
    building = str(p.get("building_name") or "").strip()
    type_label = _TYPE_LABEL.get(ptype, "Căn hộ")
    kicker_type = type_label
    if br and br != "Studio":
        kicker_type = f"{type_label} {br} phòng ngủ"
    title = building or (f"{type_label} {district}".strip() if district
                         else "Căn hộ cho thuê")
    floor = _int_text(p.get("floor_number")) or _int_text(p.get("house_floors"))
    direction = str(p.get("balcony_direction") or "").strip()
    desc = str(p.get("description") or "").strip()
    street = str(p.get("street") or "").strip()
    if desc and len(street) >= 3:
        desc = re.sub(re.escape(street), "", desc, flags=re.IGNORECASE)
    photos = [url for entry in list_entries(lst) if (url := web_url(entry))]
    # Area: the ward when there is one, else the old district (never both).
    levels = locations.area_levels(p.get("district"), p.get("ward"))
    area_label = format_listing_address(
        levels, ("ward", "district"), include_ward_written=False,
        first_only=True) or district
    price_num, price_unit = _price_parts(p.get("price_vnd"))
    return {
        "n": number, "id": lst["id"], "p": p, "title": title,
        "kicker_type": kicker_type, "district": district,
        "area_label": area_label, "building": building,
        "type_text": _TYPE_LABEL.get(ptype, ""),
        "available": _availability_text(p, lst.get("status"), lang),
        "deposit": _months_text(p.get("deposit_months")),
        "min_lease": _months_text(p.get("min_lease_months")),
        "pet": labels["pet_policy"],
        "electricity": _utility_text(p.get("electricity_price"), "/kWh"),
        "water": _utility_text(p.get("water_price"), "/m³"),
        "mgmt_fee": _money_text(p.get("management_fee"), "/tháng"),
        "price_num": price_num, "price_unit": price_unit,
        "price_text": _price_text(p.get("price_vnd")),
        "bedrooms": br,
        "bathrooms": _int_text(p.get("bathrooms")),
        "area": _num_text(p.get("area_m2")),
        "floor": floor,
        "floor_label": "Tầng" if p.get("floor_number") not in (None, "")
        else "Số tầng",
        "direction": _DIRECTION_VI.get(direction.lower(), direction),
        "view": ", ".join(labels["view"]),
        "furnishing": labels["furnishing"],
        "amenities": labels["amenities"],
        "highlights": _clean_list(p.get("highlights")),
        "description": desc.strip(),
        "photos": photos,
        "photo_thumbs": [photos_module_thumb_url(url) for url in photos],
        "rented": lst.get("status") == "rented",
        "uncertain": lst.get("status") == "uncertain",
        "insight": market.get_market_insight(p, exclude_id=lst.get("id")),
        "map": map_service.public_map_payload(lst, lang),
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
<symbol id="i-a-waves" viewBox="0 0 24 24"><path d="M2 6c.6.5 1.2 1 2.5 1C7 7 7 5 9.5 5c2.6 0 2.4 2 5 2 2.5 0 2.5-2 5-2 1.3 0 1.9.5 2.5 1"/><path d="M2 12c.6.5 1.2 1 2.5 1 2.5 0 2.5-2 5-2 2.6 0 2.4 2 5 2 2.5 0 2.5-2 5-2 1.3 0 1.9.5 2.5 1"/><path d="M2 18c.6.5 1.2 1 2.5 1 2.5 0 2.5-2 5-2 2.6 0 2.4 2 5 2 2.5 0 2.5-2 5-2 1.3 0 1.9.5 2.5 1"/></symbol>
<symbol id="i-a-dumbbell" viewBox="0 0 24 24"><path d="m6.5 6.5 11 11"/><path d="m21 21-1-1"/><path d="m3 3 1 1"/><path d="m18 22 4-4"/><path d="m2 6 4-4"/></symbol>
<symbol id="i-a-lock" viewBox="0 0 24 24"><rect width="18" height="11" x="3" y="11" rx="2" ry="2"/><path d="M7 11V7a5 5 0 0 1 10 0v4"/></symbol>
<symbol id="i-a-eye" viewBox="0 0 24 24"><path d="M2 12s3.6-7 10-7 10 7 10 7-3.6 7-10 7S2 12 2 12Z"/><circle cx="12" cy="12" r="3"/></symbol>
<symbol id="i-a-clock" viewBox="0 0 24 24"><circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/></symbol>
<symbol id="i-a-calendar" viewBox="0 0 24 24"><rect width="18" height="18" x="3" y="4" rx="2" ry="2"/><line x1="16" x2="16" y1="2" y2="6"/><line x1="8" x2="8" y1="2" y2="6"/><line x1="3" x2="21" y1="10" y2="10"/></symbol>
<symbol id="i-a-tick" viewBox="0 0 24 24"><path d="M20 6 9 17l-5-5"/></symbol>
</defs></svg>"""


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


def _insight_badge(insight):
    if insight.get("insufficient_data"):
        return ('<div class="insight insight-na">'
                'Chưa đủ dữ liệu thị trường để so sánh</div>')
    label = insight["label"]
    cls = ("good" if label in ("Rất tốt", "Tốt")
           else "fair" if label == "Hợp lý" else "high")
    text = market.insight_badge_text(insight)
    count = insight["count"]
    return (f'<div class="insight insight-{cls}"><b>Giá {_esc(label.lower())}</b>'
            f' — {_esc(text or "")}'
            f'<small>Dựa trên {_esc(count)} tin cùng khu vực · TrueNest phân tích</small></div>')


def _status_pill(f, lang="vi"):
    if f.get("rented"):
        return (f'<i class="pill pill-rented">'
                f'{_esc(share_text.text(lang, "rented_status"))}</i>')
    if f.get("uncertain"):
        return '<i class="pill pill-warn">Chưa xác nhận</i>'
    return '<i class="pill">Còn trống</i>'


def _compact_card(f, lang="vi"):
    photos = f["photos"]
    if photos:
        thumb = (f'<img src="{_esc(f["photo_thumbs"][0])}" data-full="{_esc(photos[0])}" alt="" loading="lazy"'
                 ' onerror="this.src=this.dataset.full;this.removeAttribute(\'data-full\');this.onerror=function(){this.remove()}" >')
    else:
        thumb = _ic("home")
    meta_bits = []
    if f["bedrooms"]:
        meta_bits.append("Studio" if f["bedrooms"] == "Studio"
                         else f'{f["bedrooms"]} PN')
    if f["area"]:
        meta_bits.append(f'{f["area"]} m²')
    if f["area_label"]:
        meta_bits.append(f["area_label"])
    if f["available"]:
        meta_bits.append(f["available"])
    meta = " · ".join(meta_bits)
    price = (f'<span class="num">{_esc(f["price_num"])} '
             f'<small>{_esc(f["price_unit"])} / tháng</small></span>'
             if f["price_num"] else
             '<span class="noprice">Liên hệ để biết giá</span>')
    warn = (f' <i class="pill pill-rented">{_esc(share_text.text(lang, "rented_status"))}</i>'
            if f["rented"] else
            (' <i class="pill pill-warn">Chưa xác nhận</i>' if f["uncertain"] else ""))
    rented_attr = ' data-rented="1"' if f["rented"] else ''
    distinction = (f'<span class="dist">{_esc(f["distinguishing_line"])}</span>'
                   if f.get("distinguishing_line") else "")
    rented_note = (f'<small class="rented-note">{_esc(share_text.text(lang, "rented_note"))}</small>'
                   if f["rented"] else "")
    return (
        f'<a class="mc"{rented_attr} href="#can-{f["n"]}" data-go="can-{f["n"]}">'
        f'<span class="th">{thumb}</span>'
        f'<div class="t"><span class="nn">Căn {f["n"]}{warn}</span>'
        f'<h2>{_esc(f["title"])}</h2>{price}{distinction}{rented_note}'
        f'<span class="m">{_esc(meta)}</span></div>'
        f'<svg class="go" viewBox="0 0 24 24" fill="none" stroke="currentColor"'
        f' stroke-width="2" stroke-linecap="round" aria-hidden="true">'
        f'<path d="M9 5l7 7-7 7"/></svg></a>')


def _tiles(rows):
    """Icon tiles in the page's own spec style; empty values are skipped."""
    tiles = [f'<li>{_ica(icon[2:]) if icon.startswith("a:") else _ic(icon)}'
             f'<span class="k">{key}</span>'
             f'<b class="v">{_esc(value)}</b></li>'
             for icon, key, value in rows if value]
    return f'<ul class="specs">{"".join(tiles)}</ul>' if tiles else ""


def _block(title, rows):
    """A titled group of tiles; no tile at all means no title either."""
    tiles = _tiles(rows)
    return f"<h3>{title}</h3>{tiles}" if tiles else ""


def _spec_tiles(f):
    return _tiles([
        ("bed", "Phòng ngủ", f["bedrooms"]),
        ("bath", "Phòng tắm", f["bathrooms"]),
        ("area", "Diện tích", f'{f["area"]} m²' if f["area"] else ""),
        ("floor", f["floor_label"], f["floor"]),
        ("sofa", "Nội thất", f["furnishing"]),
    ])


def _info_blocks(f):
    """Location, rent terms and monthly costs (client-safe fields only).

    The price is already at the top of the page, so it is not repeated here;
    the building is only listed when it is not already the page title.
    """
    building = f["building"]
    if building.casefold() == f["title"].casefold():
        building = ""
    return (
        _block("Vị trí", [
            ("a:map", "Khu vực", f["area_label"]),
            ("a:building", "Toà nhà", building),
            ("a:home", "Loại hình", f["type_text"]),
            ("a:compass", "Hướng ban công", f["direction"]),
            ("a:eye", "View", f["view"]),
        ])
        + _block("Điều kiện thuê", [
            ("a:calendar", "Ngày vào ở", f["available"]),
            ("a:lock", "Tiền cọc", f["deposit"]),
            ("a:clock", "Thuê tối thiểu", f["min_lease"]),
            ("a:paw", "Thú cưng", f["pet"]),
        ])
        + _block("Chi phí hằng tháng", [
            ("a:bolt", "Điện", f["electricity"]),
            ("a:droplet", "Nước", f["water"]),
            ("a:receipt", "Phí quản lý", f["mgmt_fee"]),
        ]))


def _chips(title, items, icon, per_item=None):
    if not items:
        return ""
    chips = "".join(
        f'<li>{_ica(per_item(x)) if per_item else _ic(icon)}{_esc(x)}</li>'
        for x in items)
    return f'<h3>{title}</h3><ul class="chips chips-{icon}">{chips}</ul>'


def _detail(f, total, lang="vi"):
    k = f["n"]
    photos = f["photos"]
    if photos:
        lazy = lambda i: "" if (i == 1 and total == 1) else ' loading="lazy"'
        defer = total > 1
        imgs = "".join(
            f'<img src="{("data:image/gif;base64,R0lGODlhAQABAIAAAAAAAP///ywAAAAAAQABAAACAUwAOw==" if defer else (u if i == 1 else f["photo_thumbs"][i-1]))}"'
            f' data-src="{_esc(f["photo_thumbs"][i-1])}" data-full="{_esc(u)}" alt="Ảnh {i} của {_esc(f["title"])}"'
            f'{lazy(i)} onclick="this.src=this.dataset.full;this.removeAttribute(\'data-full\');this.removeAttribute(\'data-src\')"'
            ' onerror="this.src=this.dataset.full;this.removeAttribute(\'data-full\');this.onerror=function(){this.remove()}" >'
            for i, u in enumerate(photos, 1))
        gallery = (f'<div class="galwrap"><div class="gal">{imgs}</div>'
                   f'<span class="cnt">1/{len(photos)}</span></div>')
    else:
        gallery = f'<div class="galwrap"><div class="gal-ph">{_ic("home")}</div></div>'

    kick_no = f"Căn {k}/{total}" if total > 1 else f"Căn {k}"
    warning = ""
    if f["uncertain"]:
        from db.matching import UNCERTAIN_WARNING_LABEL
        warning = f'<div class="avail-warn">{_esc(UNCERTAIN_WARNING_LABEL)}</div>'

    if f["price_num"]:
        price = (f'<p class="price"><span class="num">{_esc(f["price_num"])}</span>'
                 f'<span class="u">{_esc(f["price_unit"])}</span>'
                 '<small>/ tháng</small></p>')
    else:
        price = '<p class="price"><span class="u">Liên hệ để biết giá</span></p>'

    loc = (f'<p class="loc">{_ic("pin")} {_esc(f["area_label"])}, Đà Nẵng</p>'
           if f["area_label"] else "")

    public_map = f.get("map")
    map_block = ""
    if public_map:
        map_block = (
            f'<section class="map-block map-level-{_esc(public_map["level"])}" data-map-level="{_esc(public_map["level"])}"><div class="map-media">'
            f'<img class="map" src="{_esc(public_map["url"])}" loading="lazy" '
            'onerror="this.closest(\'.map-block\').remove()">'
            '<span class="map-ring" data-map-ring aria-hidden="true"></span>'
            f'<b class="map-chip">{_esc(public_map["label"])}</b>'
            f'<small class="map-credit">{_esc(public_map["attribution"])}</small></div>'
            f'<a href="{_esc(public_map["maps_url"])}" target="_blank" rel="noopener noreferrer">'
            f'{_esc(share_text.text(lang, "open_maps"))}</a></section>')

    desc = ""
    if f["description"]:
        desc = (f'<h3>Mô tả</h3><p class="desc">{_esc(f["description"])}</p>'
                '<button class="more" type="button">Xem thêm</button>')

    lid = _esc(f["id"])
    booking_section = f'''<section class="book">
      <div class="brow">
        <div class="t"><b>{_esc(f["title"])}</b><small>{_esc(f["price_text"])}</small></div>
        <button class="btn2" type="button" onclick="toggleForm({k})">{_ic("cal")} Đặt lịch xem</button>
        <button class="rep" type="button" onclick="openReport({k}, '{lid}')">Báo tin sai</button>
      </div>
      <form class="book-form" id="form-{k}" onsubmit="return submitBooking(event, {k}, '{lid}')">
        <input name="name" placeholder="Họ tên của bạn *" required maxlength="80"><small class="field-error" data-error="name"></small>
        <input name="phone" placeholder="Số điện thoại *" required maxlength="20" inputmode="tel"><small class="field-error" data-error="phone"></small>
        <input name="date" type="date" placeholder="Ngày muốn xem"><small class="field-error" data-error="date"></small>
        <textarea name="note" placeholder="Ghi chú thêm (khung giờ, yêu cầu...)" rows="2" maxlength="300"></textarea>
        <button type="submit">Gửi yêu cầu →</button>
        <div class="form-msg" id="msg-{k}"></div>
      </form>'''
    if f["rented"]:
        booking_section = f'''<section class="book rented-book"><div class="brow">
          <div class="t"><b>{_esc(f["title"])}</b><small>{_esc(share_text.text(lang, "rented_note"))}</small></div>
          <button class="rep" type="button" onclick="openReport({k}, '{lid}')">Báo tin sai</button>
        </div>'''
    return f"""
    <section class="detail" id="detail-{k}">
      {gallery}
      <div class="pad">
        <p class="kick">{kick_no} · {_esc(f["kicker_type"])} {_status_pill(f, lang)}</p>
        <h1>{_esc(f["title"])}</h1>
        {price}
        {loc}
        {warning}
        {_spec_tiles(f)}
        {map_block}
        {_insight_badge(f["insight"])}
        {_info_blocks(f)}
        {_chips("Tiện ích", f["amenities"], "check", amenity_icon)}
        {_chips("Điểm nổi bật", f["highlights"], "star")}
        {desc}
      </div>
    </section>
    {booking_section}
      <div class="report-modal" id="report-{k}" style="display:none">
        <div class="report-box">
          <h3>Tin này có vấn đề gì?</h3>
          <label><input type="radio" name="rr-{k}" value="rented"> Đã cho thuê rồi</label>
          <label><input type="radio" name="rr-{k}" value="price_wrong"> Giá không đúng</label>
          <label><input type="radio" name="rr-{k}" value="photo_wrong"> Ảnh không đúng thực tế</label>
          <label><input type="radio" name="rr-{k}" value="address_wrong"> Địa chỉ sai</label>
          <label><input type="radio" name="rr-{k}" value="amenity_wrong"> Tiện ích không đúng thực tế</label>
          <div class="report-actions">
            <button onclick="submitReport(event, {k}, '{lid}')">Gửi báo cáo</button>
            <button onclick="closeReport({k})" class="cancel">Hủy</button>
          </div>
          <div class="form-msg" id="rmsg-{k}"></div>
        </div>
      </div>
    </section>"""


def _compare_table(facts, lang="vi"):
    def row(label, key, num=False):
        vals = [f[key] for f in facts]
        if not any(vals):
            return ""
        cls = ' class="num"' if num else ""
        cells = "".join(
            f'<td{cls}>{_esc(v) if v else "—"}</td>'
            for v in vals)
        return f"<tr><th>{label}</th>{cells}</tr>"

    def compare_head(f):
        image = (f'<img class="cmp-thumb" src="{_esc(f["photo_thumbs"][0])}" '
                 f'data-full="{_esc(f["photos"][0])}" loading="lazy" alt="" '
                 'onerror="this.src=this.dataset.full;this.removeAttribute(\'data-full\');this.onerror=function(){this.remove()}" >' if f["photos"] else "")
        rented = (f'<i class="pill pill-rented">'
                  f'{_esc(share_text.text(lang, "rented_status"))}</i>'
                  if f["rented"] else "")
        return (f'<th><a href="#can-{f["n"]}" data-go="can-{f["n"]}">'
                f'{image}{_esc(f["title"])}</a>{rented}'
                f'<small>{_esc(f["area_label"])}</small></th>')
    head = "".join(compare_head(f) for f in facts)
    for f in facts:
        f["price_cell"] = f'{f["price_num"]} {f["price_unit"]}' if f["price_num"] else ""
        f["area_cell"] = f'{f["area"]} m²' if f["area"] else ""
    labels = {key: share_text.text(lang, key) for key in (
        "rent", "bedrooms", "bathrooms", "size", "floor", "direction_compare", "view",
        "furnishing", "area", "type", "move_in", "deposit", "min_lease", "pets",
        "electricity", "water", "management")}
    rows = "".join([
        row(labels["rent"], "price_cell", num=True), row(labels["bedrooms"], "bedrooms"),
        row(labels["bathrooms"], "bathrooms"), row(labels["size"], "area_cell"),
            row(labels["floor"], "floor"), row(labels["direction_compare"], "direction"),
        row(labels["view"], "view"), row(labels["furnishing"], "furnishing"),
        row(labels["area"], "area_label"), row(labels["type"], "type_text"),
        row(labels["move_in"], "available"), row(labels["deposit"], "deposit"),
        row(labels["min_lease"], "min_lease"), row(labels["pets"], "pet"),
        row(labels["electricity"], "electricity"), row(labels["water"], "water"),
        row(labels["management"], "mgmt_fee"),
    ])
    return (f'<section class="cmp"><h2>{_esc(share_text.text(lang, "compare"))}</h2>'
            f'<p class="hint">{_esc(share_text.text(lang, "compare_hint"))}</p>'
            f'<div class="cmpw"><table><thead><tr><th></th>{head}</tr></thead>'
            f'<tbody>{rows}</tbody></table></div></section>')


def _contact_bar(bname, bphone, bzalo, lang="vi"):
    initial = (bname.strip()[:1] or "T").upper()
    phone_digits = re.sub(r"[^0-9+]", "", bphone or "")
    zalo_digits = re.sub(r"[^0-9]", "", bzalo or "")
    sub = share_text.text(lang, "broker_you") + (f" · {bphone}" if bphone else "")
    buttons = []
    if zalo_digits:
        buttons.append(f'<a class="cta s" href="https://zalo.me/{zalo_digits}">'
                       f'{_ic("chat")} Zalo</a>')
    if phone_digits:
        buttons.append(f'<a class="cta p" href="tel:{_esc(phone_digits)}">'
                       f'{_ic("phone")} {_esc(share_text.text(lang, "call"))}</a>')
    row = f'<div class="row">{"".join(buttons)}</div>' if buttons else ""
    if not buttons:
        sub = share_text.text(lang, "contact")
    return (f'<nav class="bar" id="bar"><div class="who"><span class="av">{_esc(initial)}</span>'
            f'<div>{_esc(bname)}<small>{_esc(sub)}</small></div></div>{row}</nav>')


PAGE_CSS = """
.map-block{display:grid;margin-top:14px;overflow:hidden;border-radius:12px;background:var(--tile)}.map-media{position:relative;aspect-ratio:2/1;overflow:hidden}.map-block img{display:block;width:100%;height:100%;object-fit:cover}.map-ring{position:absolute;left:50%;top:50%;width:40.841%;aspect-ratio:1;transform:translate(-50%,-50%);border:2px solid var(--acc-blue);border-radius:999px;background:color-mix(in srgb,var(--acc-blue) 14%,transparent)}.map-level-building .map-ring{width:54.455%}.map-level-ward .map-ring{width:34.034%}.map-chip{position:absolute;left:10px;top:10px;max-width:calc(100% - 20px);padding:5px 8px;border-radius:999px;background:color-mix(in srgb,var(--tile) 88%,transparent);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}.map-credit{position:absolute;right:6px;bottom:5px;padding:1px 4px;border-radius:4px;background:color-mix(in srgb,var(--tile) 82%,transparent);color:var(--muted);font-size:9px}.map-block>a{min-height:44px;display:flex;align-items:center;padding:0 12px;color:var(--acc-blue);font-weight:600}
/* vietnamese */
@font-face { font-family:'Be Vietnam Pro'; font-style:normal; font-weight:400; font-display:swap; src:url(/static/v2/fonts/be-vietnam-pro-400-vietnamese.woff2) format('woff2'); unicode-range: U+0102-0103, U+0110-0111, U+0128-0129, U+0168-0169, U+01A0-01A1, U+01AF-01B0, U+0300-0301, U+0303-0304, U+0308-0309, U+0323, U+0329, U+1EA0-1EF9, U+20AB; }
/* latin-ext */
@font-face { font-family:'Be Vietnam Pro'; font-style:normal; font-weight:400; font-display:swap; src:url(/static/v2/fonts/be-vietnam-pro-400-latin-ext.woff2) format('woff2'); unicode-range: U+0100-02BA, U+02BD-02C5, U+02C7-02CC, U+02CE-02D7, U+02DD-02FF, U+0304, U+0308, U+0329, U+1D00-1DBF, U+1E00-1E9F, U+1EF2-1EFF, U+2020, U+20A0-20AB, U+20AD-20C4, U+2113, U+2C60-2C7F, U+A720-A7FF; }
/* latin */
@font-face { font-family:'Be Vietnam Pro'; font-style:normal; font-weight:400; font-display:swap; src:url(/static/v2/fonts/be-vietnam-pro-400-latin.woff2) format('woff2'); unicode-range: U+0000-00FF, U+0131, U+0152-0153, U+02BB-02BC, U+02C6, U+02DA, U+02DC, U+0304, U+0308, U+0329, U+2000-206F, U+20AC, U+2122, U+2191, U+2193, U+2212, U+2215, U+FEFF, U+FFFD; }
/* vietnamese */
@font-face { font-family:'Be Vietnam Pro'; font-style:normal; font-weight:500; font-display:swap; src:url(/static/v2/fonts/be-vietnam-pro-500-vietnamese.woff2) format('woff2'); unicode-range: U+0102-0103, U+0110-0111, U+0128-0129, U+0168-0169, U+01A0-01A1, U+01AF-01B0, U+0300-0301, U+0303-0304, U+0308-0309, U+0323, U+0329, U+1EA0-1EF9, U+20AB; }
/* latin-ext */
@font-face { font-family:'Be Vietnam Pro'; font-style:normal; font-weight:500; font-display:swap; src:url(/static/v2/fonts/be-vietnam-pro-500-latin-ext.woff2) format('woff2'); unicode-range: U+0100-02BA, U+02BD-02C5, U+02C7-02CC, U+02CE-02D7, U+02DD-02FF, U+0304, U+0308, U+0329, U+1D00-1DBF, U+1E00-1E9F, U+1EF2-1EFF, U+2020, U+20A0-20AB, U+20AD-20C4, U+2113, U+2C60-2C7F, U+A720-A7FF; }
/* latin */
@font-face { font-family:'Be Vietnam Pro'; font-style:normal; font-weight:500; font-display:swap; src:url(/static/v2/fonts/be-vietnam-pro-500-latin.woff2) format('woff2'); unicode-range: U+0000-00FF, U+0131, U+0152-0153, U+02BB-02BC, U+02C6, U+02DA, U+02DC, U+0304, U+0308, U+0329, U+2000-206F, U+20AC, U+2122, U+2191, U+2193, U+2212, U+2215, U+FEFF, U+FFFD; }
/* vietnamese */
@font-face { font-family:'Be Vietnam Pro'; font-style:normal; font-weight:600; font-display:swap; src:url(/static/v2/fonts/be-vietnam-pro-600-vietnamese.woff2) format('woff2'); unicode-range: U+0102-0103, U+0110-0111, U+0128-0129, U+0168-0169, U+01A0-01A1, U+01AF-01B0, U+0300-0301, U+0303-0304, U+0308-0309, U+0323, U+0329, U+1EA0-1EF9, U+20AB; }
/* latin-ext */
@font-face { font-family:'Be Vietnam Pro'; font-style:normal; font-weight:600; font-display:swap; src:url(/static/v2/fonts/be-vietnam-pro-600-latin-ext.woff2) format('woff2'); unicode-range: U+0100-02BA, U+02BD-02C5, U+02C7-02CC, U+02CE-02D7, U+02DD-02FF, U+0304, U+0308, U+0329, U+1D00-1DBF, U+1E00-1E9F, U+1EF2-1EFF, U+2020, U+20A0-20AB, U+20AD-20C4, U+2113, U+2C60-2C7F, U+A720-A7FF; }
/* latin */
@font-face { font-family:'Be Vietnam Pro'; font-style:normal; font-weight:600; font-display:swap; src:url(/static/v2/fonts/be-vietnam-pro-600-latin.woff2) format('woff2'); unicode-range: U+0000-00FF, U+0131, U+0152-0153, U+02BB-02BC, U+02C6, U+02DA, U+02DC, U+0304, U+0308, U+0329, U+2000-206F, U+20AC, U+2122, U+2191, U+2193, U+2212, U+2215, U+FEFF, U+FFFD; }
/* vietnamese */
@font-face { font-family:'Space Grotesk'; font-style:normal; font-weight:700; font-display:swap; src:url(/static/v2/fonts/space-grotesk-700-vietnamese.woff2) format('woff2'); unicode-range: U+0102-0103, U+0110-0111, U+0128-0129, U+0168-0169, U+01A0-01A1, U+01AF-01B0, U+0300-0301, U+0303-0304, U+0308-0309, U+0323, U+0329, U+1EA0-1EF9, U+20AB; }
/* latin */
@font-face { font-family:'Space Grotesk'; font-style:normal; font-weight:700; font-display:swap; src:url(/static/v2/fonts/space-grotesk-700-latin.woff2) format('woff2'); unicode-range: U+0000-00FF, U+0131, U+0152-0153, U+02BB-02BC, U+02C6, U+02DA, U+02DC, U+0304, U+0308, U+0329, U+2000-206F, U+20AC, U+2122, U+2191, U+2193, U+2212, U+2215, U+FEFF, U+FFFD; }
:root{--f-num:"Space Grotesk","Be Vietnam Pro",system-ui,sans-serif}
/* COLOR VARIABLES START: the only place with hex colours.
   Each value is copied from webapp/static/v2/tokens.css (light = data-scheme light, dark = default). */
:root{
  --acc-blue:var(--soon-fg);
  --bg:#ffffff;            /* --fb-bg */
  --tile:#efeff4;          /* --fb-secondary */
  --ink:#000000;           /* --fb-text */
  --muted:#6d7176;         /* --fb-hint */
  --line:#d9d9de;          /* --fb-separator */
  --brand:#12928b;         /* --acc-teal */
  --brand-ink:#ffffff;     /* --fb-button-text */
  --ok-fg:#2e7d32;         /* --st-open-fg */
  --ok-bg:rgba(46,125,50,.1);   /* --st-open-bg */
  --soon-fg:#1c6fb0;       /* --st-soon-fg */
  --soon-bg:rgba(36,129,204,.1);/* --st-soon-bg */
  --attn-fg:#9a5b00;       /* --st-attn-fg */
  --attn-bg:rgba(176,108,0,.1); /* --st-attn-bg */
  --bad:#d93025;           /* --fb-destructive */
  --star:#d9731a;          /* --acc-orange */
  --check:#2b9a4b;         /* --acc-green */
  --scrim:rgba(0,0,0,.35); /* --c-scrim */
  --on-scrim:#ffffff;      /* --fb-button-text */
}
@media (prefers-color-scheme:dark){:root{
  --bg:#17212b;            /* --fb-bg */
  --tile:#0e1621;          /* --fb-secondary */
  --ink:#f5f5f5;          /* --fb-text */
  --muted:#8294a8;         /* --fb-hint */
  --line:#243140;          /* --fb-separator */
  --brand:#1fada5;         /* --acc-teal */
  --brand-ink:#0e1621;     /* --fb-secondary */
  --ok-fg:#7bdc75;         /* --st-open-fg */
  --ok-bg:rgba(76,175,80,.16);  /* --st-open-bg */
  --soon-fg:#8cc4f7;       /* --st-soon-fg */
  --soon-bg:rgba(106,179,243,.16);/* --st-soon-bg */
  --attn-fg:#ffb020;       /* --st-attn-fg */
  --attn-bg:rgba(255,176,32,.16);/* --st-attn-bg */
  --bad:#ff6b63;           /* --fb-destructive */
  --star:#e8872b;          /* --acc-orange */
  --check:#35ad56;         /* --acc-green */
  --scrim:rgba(0,0,0,.6);  /* --c-scrim */
  --on-scrim:#ffffff;      /* --fb-button-text */
}.map-media>img{filter:brightness(.8)}}
/* COLOR VARIABLES END */
*{box-sizing:border-box;margin:0;padding:0}
html{-webkit-text-size-adjust:100%;color-scheme:light dark}
body{font-family:"Be Vietnam Pro",-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,sans-serif;background:var(--bg);color:var(--ink);line-height:1.5;font-size:14px}
ul{list-style:none}a{color:inherit;text-decoration:none}
button{font:inherit;cursor:pointer;border:0}
.wrap{max-width:520px;margin:0 auto}
.ic{width:20px;height:20px;flex:none}
.num{font-family:var(--f-num);font-weight:700;font-variant-numeric:tabular-nums}
.top{display:flex;align-items:baseline;justify-content:space-between;padding:12px 20px;min-height:48px}
.top b{font-size:15px;letter-spacing:.02em}.top span{font-size:12px;color:var(--muted)}
.langs{display:flex;align-items:stretch;justify-content:space-between;gap:4px;margin:0 16px;white-space:nowrap}
.langs a,.langs span{display:inline-flex;align-items:center;justify-content:center;min-height:32px;font-size:11px;font-weight:400}
.langs [aria-current="true"]{font-weight:600;text-decoration:underline;text-underline-offset:3px}
.view[hidden]{display:none}
.intro{padding:2px 20px 10px}.intro h1{font-size:22px;line-height:1.25;font-weight:600;margin:0}.intro p{color:var(--muted);font-size:13px;margin-top:2px}
.cards{padding:0 16px;display:flex;flex-direction:column;gap:8px}
.mc{display:flex;gap:12px;background:var(--bg);border:1px solid var(--line);border-radius:16px;padding:6px;text-align:left;width:100%;color:var(--ink);align-items:stretch}
.mc .th{width:96px;height:96px;border-radius:12px;flex:none;background:var(--tile);color:var(--muted);display:flex;align-items:center;justify-content:center;overflow:hidden}
.mc .th img{width:96px;height:96px;object-fit:cover;display:block}
.mc .t{flex:1;min-width:0;display:flex;flex-direction:column;justify-content:center;gap:2px;padding-right:4px}
.mc .nn{font-size:12px;color:var(--brand);font-weight:600}
.mc h2{font-size:16px;font-weight:600;line-height:1.25}
.mc .num{font-size:22px;line-height:1.15}.mc .num small{font-family:"Be Vietnam Pro",sans-serif;font-size:12px;font-weight:400;color:var(--muted)}
.mc .noprice{font-size:13px;color:var(--muted)}
.mc .m{font-size:12px;color:var(--muted);white-space:normal}
.mc .go{align-self:center;color:var(--muted);width:18px;height:18px;flex:none}
.cmpbtn{margin:10px 16px 0;width:calc(100% - 32px);padding:14px;border-radius:14px;background:var(--ink);color:var(--bg);font-weight:600;font-size:15px;display:flex;gap:8px;align-items:center;justify-content:center}
.backbar{position:sticky;top:0;z-index:6;background:var(--bg);border-bottom:1px solid var(--line);padding:10px 12px;display:flex;align-items:center;gap:4px}
.backbar button{background:transparent;color:var(--brand);font-weight:600;font-size:15px;padding:6px 8px;display:flex;align-items:center;gap:2px}
.backbar span{margin-left:auto;font-size:12px;color:var(--muted);padding-right:8px}
.galwrap{position:relative}
.gal{display:flex;overflow-x:auto;scroll-snap-type:x mandatory;scrollbar-width:none}
.gal::-webkit-scrollbar{display:none}
.gal img{flex:0 0 100%;width:100%;aspect-ratio:4/3;object-fit:cover;scroll-snap-align:center;display:block;background:var(--line)}
.gal-ph{aspect-ratio:4/3;background:var(--tile);color:var(--muted);display:flex;align-items:center;justify-content:center}
.gal-ph .ic{width:48px;height:48px}
.cnt{position:absolute;right:12px;bottom:12px;background:var(--scrim);color:var(--on-scrim);font-size:12px;font-weight:600;padding:3px 10px;border-radius:99px;font-variant-numeric:tabular-nums}
.pad{padding:20px 20px 8px}
.kick{font-size:12px;letter-spacing:.08em;text-transform:uppercase;color:var(--brand);font-weight:600;display:flex;gap:8px;align-items:center;flex-wrap:wrap}
.pill{font-style:normal;background:var(--ok-bg);color:var(--ok-fg);padding:1px 8px;border-radius:99px;text-transform:none;letter-spacing:0;font-size:11px;font-weight:600}
.pill-warn{background:var(--attn-bg);color:var(--attn-fg)}
.pill-rented{background:var(--tile);color:var(--muted)}
.mc[data-rented="1"]{opacity:.68}.rented-book{opacity:.82}.rented-note{background:transparent;color:var(--muted)}
h1{font-size:28px;line-height:1.2;font-weight:600;margin-top:6px;letter-spacing:-.01em}
.price{margin-top:10px;display:flex;align-items:baseline;gap:8px}
.price .num{font-size:44px;line-height:1;color:var(--ink);letter-spacing:-.02em}
.price .u{font-size:16px;font-weight:500}.price small{font-size:13px;color:var(--muted)}
.loc{display:flex;gap:6px;align-items:center;color:var(--muted);margin-top:10px;font-size:14px}.loc .ic{width:18px;height:18px;color:var(--brand)}
.avail-warn{margin-top:10px;background:var(--attn-bg);color:var(--attn-fg);border-radius:12px;padding:8px 12px;font-size:13px;font-weight:500}
.specs{display:grid;grid-template-columns:repeat(3,1fr);gap:8px;margin-top:18px}
.specs li{background:var(--tile);border-radius:14px;padding:12px 10px;display:flex;flex-direction:column;gap:1px;min-width:0}
.specs .ic{color:var(--brand);margin-bottom:4px}
.specs .k{font-size:11px;color:var(--muted)}.specs .v{font-size:15px;font-weight:600;overflow-wrap:anywhere}
.insight{margin-top:18px;border-radius:14px;padding:12px 14px;font-size:13px;font-weight:500}
.insight small{display:block;color:var(--muted);font-weight:400;margin-top:2px}
.insight-good{background:var(--ok-bg);color:var(--ok-fg)}
.insight-fair{background:var(--soon-bg);color:var(--soon-fg)}
.insight-high{background:var(--attn-bg);color:var(--attn-fg)}
.insight-na{background:var(--tile);color:var(--muted);font-weight:400}
h3{font-size:12px;letter-spacing:.08em;text-transform:uppercase;color:var(--muted);font-weight:600;margin:24px 0 10px}
.chips{display:flex;flex-wrap:wrap;gap:8px}
.chips li{display:flex;gap:6px;align-items:center;background:var(--tile);border-radius:99px;padding:6px 12px 6px 10px;font-size:13px}
.chips .ic{width:16px;height:16px}
.chips-check .ic{color:var(--check)}.chips-star .ic{color:var(--star)}
.desc{font-size:15px;line-height:1.6;white-space:pre-line;display:-webkit-box;-webkit-box-orient:vertical;-webkit-line-clamp:4;overflow:hidden}
.desc.open{-webkit-line-clamp:unset;display:block}
.more{background:transparent;color:var(--brand);font-weight:600;font-size:14px;margin-top:6px;padding:4px 0}
.book{padding:20px 20px 0}
.brow{display:flex;align-items:center;gap:12px;padding:12px 0;border-top:1px solid var(--line);border-bottom:1px solid var(--line);flex-wrap:wrap}
.brow .t{flex:1;min-width:0;font-size:14px;line-height:1.3}.brow .t small{display:block;color:var(--muted);font-size:12px}
.btn2{flex:none;border:1.5px solid var(--ink);color:var(--ink);background:transparent;border-radius:12px;padding:10px 14px;font-weight:600;font-size:14px;display:flex;gap:8px;align-items:center;justify-content:center}
.rep{background:transparent;color:var(--muted);font-size:12px;text-decoration:underline;padding:6px 2px;flex:none}
.book-form{display:none;margin-top:12px}
.book-form.open{display:block}
.book-form input,.book-form textarea{width:100%;padding:10px 12px;margin-bottom:8px;border:1px solid var(--line);border-radius:10px;font-size:16px;font-family:inherit;background:var(--bg);color:var(--ink)}
.book-form button{width:100%;padding:12px;border-radius:12px;background:var(--ink);color:var(--bg);font-size:14px;font-weight:600}
.form-msg{font-size:13px;margin-top:6px;min-height:18px}
.form-msg.ok{color:var(--ok-fg)}
.form-msg.err{color:var(--bad)}
.field-error{display:block;color:var(--bad);font-size:12px;min-height:0;margin:-4px 0 5px}
.cmp-thumb{display:block;width:64px;height:42px;object-fit:cover;border-radius:8px;margin-bottom:5px}
.report-modal{position:fixed;top:0;left:0;right:0;bottom:0;background:var(--scrim);z-index:100;align-items:center;justify-content:center;padding:20px}
.report-box{background:var(--bg);color:var(--ink);border-radius:16px;padding:20px;max-width:360px;width:100%}
.report-box h3{font-size:16px;letter-spacing:0;text-transform:none;color:var(--ink);margin:0 0 12px}
.report-box label{display:block;padding:10px 0;font-size:14px;border-bottom:1px solid var(--line);cursor:pointer}
.report-box label input{margin-right:8px}
.report-actions{display:flex;gap:8px;margin-top:16px}
.report-actions button{flex:1;padding:11px;border-radius:10px;background:var(--brand);color:var(--brand-ink);font-size:14px;font-weight:600}
.report-actions button.cancel{background:var(--tile);color:var(--ink)}
.cmp{padding:8px 0 0}
.cmp h2{font-size:22px;font-weight:600;padding:0 20px}.cmp .hint{padding:2px 20px 12px;color:var(--muted);font-size:12px}
.cmpw{overflow-x:auto;padding:0 0 4px;-webkit-overflow-scrolling:touch;scroll-snap-type:x mandatory;scroll-padding-left:92px}
.cmpw table{border-collapse:separate;border-spacing:0;font-size:13px;min-width:100%;table-layout:fixed}
.cmpw th,.cmpw td{padding:11px 12px;border-top:1px solid var(--line);text-align:left;vertical-align:top;width:calc((min(100vw,520px) - 92px) / 2);min-width:calc((min(100vw,520px) - 92px) / 2)}
.cmpw td,.cmpw thead th+th{scroll-snap-align:start}
.cmpw thead th{border-top:0;font-weight:600;font-size:13px;color:var(--ink)}
.cmpw thead th small{display:block;font-weight:400;color:var(--muted);font-size:11px}
.cmpw tbody th,.cmpw thead th:first-child{position:sticky;left:0;background:var(--bg);width:92px;min-width:92px;max-width:92px;z-index:2;border-right:1px solid var(--line);scroll-snap-align:none}
.cmpw tbody th{color:var(--muted);font-weight:400;padding-right:6px}
.foot{padding:28px 20px 24px;text-align:center;color:var(--muted);font-size:12px}
.foot b{color:var(--ink)}
.bar{position:fixed;left:0;right:0;bottom:0;background:var(--bg);border-top:1px solid var(--line);padding:10px 16px calc(12px + env(safe-area-inset-bottom));z-index:5}
.bar .who{display:flex;align-items:center;gap:10px;margin-bottom:8px}
.av{width:32px;height:32px;border-radius:50%;background:var(--brand);color:var(--brand-ink);display:flex;align-items:center;justify-content:center;font-weight:600;font-size:14px;flex:none}
.bar .who div{font-size:13px;line-height:1.25;font-weight:600}.bar .who small{color:var(--muted);display:block;font-size:11px;font-weight:400}
.bar .row{display:flex;gap:10px}
.cta{flex:1;display:flex;align-items:center;justify-content:center;gap:8px;border-radius:14px;padding:13px;font-weight:600;font-size:15px}
.cta.p{background:var(--brand);color:var(--brand-ink);flex:1.4}
.cta.s{background:var(--tile);color:var(--ink)}
.error-wrap{padding:60px 24px;text-align:center}
.error-wrap .big{color:var(--muted);margin-bottom:12px}.error-wrap .big .ic{width:48px;height:48px}
.error-wrap h1{font-size:18px;margin:0 0 8px}
.error-wrap p{color:var(--muted);font-size:14px}
"""


PAGE_JS = """
var shareToken=document.querySelector('.wrap').dataset.token;
var sharePath='/s/'+encodeURIComponent(shareToken);
/* Convenience only: the server remains the authority for Vietnam today. */
(function(){
  try{
    var now=new Date(), parts=new Intl.DateTimeFormat('en-CA',{timeZone:'Asia/Ho_Chi_Minh',year:'numeric',month:'2-digit',day:'2-digit'}).formatToParts(now), vals={};
    parts.forEach(function(p){if(p.type!=='literal'){vals[p.type]=p.value;}});
    var min=vals.year+'-'+vals.month+'-'+vals.day;
    document.querySelectorAll('input[name="date"]').forEach(function(input){input.min=min;});
  }catch(_err){}
})();
function toggleForm(i){
  var f=document.getElementById('form-'+i);
  f.classList.toggle('open');
  if(f.classList.contains('open')){f.querySelector('input').focus();}
}
function submitBooking(e,i,listingId){
  e.preventDefault();
  var f=e.target, msg=document.getElementById('msg-'+i);
  var fd=new FormData(f);
  var phone=(fd.get('phone')||'').replace(/[^0-9+]/g,'');
  f.querySelectorAll('.field-error').forEach(function(x){x.textContent='';});
  if(!(fd.get('name')||'').trim()){var ne=f.querySelector('[data-error="name"]');ne.textContent='Vui lòng nhập họ tên.';return false;}
  if(phone.replace(/[^0-9]/g,'').length<8){var pe=f.querySelector('[data-error="phone"]');pe.textContent='Số điện thoại chưa đúng.';return false;}
  msg.className='form-msg';msg.textContent='Đang gửi...';
  fetch(sharePath+'/book',{method:'POST',headers:{'Content-Type':'application/json'},
    body:JSON.stringify({listing_id:listingId,name:fd.get('name'),phone:fd.get('phone'),preferred_date:fd.get('date'),note:fd.get('note'),lang:document.documentElement.lang})})
  .then(function(r){return r.json().then(function(j){return {s:r.status,j:j};});})
  .then(function(r){
    if(r.s===200){msg.className='form-msg ok';msg.textContent='✅ Đã gửi! Môi giới sẽ liên hệ lại sớm.';f.querySelector('button').disabled=true;}
    else{var fe=r.j.field&&f.querySelector('[data-error="'+r.j.field+'"]');if(fe){fe.textContent=r.j.message||r.j.error_vi||'';}msg.className='form-msg err';msg.textContent=fe?'':'⚠️ '+(r.j.message||r.j.error_vi||'Gửi thất bại, thử lại sau.');}
  }).catch(function(){msg.className='form-msg err';msg.textContent='⚠️ Lỗi mạng, thử lại sau.';});
  return false;
}
function openReport(i,listingId){
  document.getElementById('report-'+i).style.display='flex';
}
function closeReport(i){
  document.getElementById('report-'+i).style.display='none';
}
function submitReport(e,i,listingId){
  e.preventDefault();
  var sel=document.querySelector('input[name="rr-'+i+'"]:checked');
  var msg=document.getElementById('rmsg-'+i);
  if(!sel){msg.className='form-msg err';msg.textContent='Vui lòng chọn lý do.';return false;}
  msg.className='form-msg';msg.textContent='Đang gửi...';
  fetch(sharePath+'/report',{method:'POST',headers:{'Content-Type':'application/json'},
    body:JSON.stringify({listing_id:listingId,reason:sel.value,lang:document.documentElement.lang})})
  .then(function(r){return r.json().then(function(j){return {s:r.status,j:j};});})
  .then(function(r){
    if(r.s===200){msg.className='form-msg ok';msg.textContent='✅ Cảm ơn! Chúng tôi sẽ kiểm tra lại tin này.';closeReport(i);}
    else{msg.className='form-msg err';msg.textContent='⚠️ '+(r.j.error_vi||'Gửi thất bại.');}
  }).catch(function(){msg.className='form-msg err';msg.textContent='⚠️ Lỗi mạng, thử lại sau.';});
  return false;
}
/* Views inside one page: list, one detail per listing, comparison. */
(function(){
  var views=document.querySelectorAll('.view');
  var single=views.length===1;
  var saved={}, current='';
  function viewFor(hash){
    var h=(hash||'').replace(/^#/,'');
    if(single){return 'v-can-1';}
    if(h==='so-sanh'&&document.getElementById('v-so-sanh')){return 'v-so-sanh';}
    if(/^can-\\d+$/.test(h)&&document.getElementById('v-'+h)){return 'v-'+h;}
    return 'v-list';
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
    var active=document.getElementById(id);
    if(active){active.querySelectorAll('img[data-src]').forEach(function(img){
      if(img.src.indexOf('data:image/gif')===0){img.src=img.dataset.src;}
    });}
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
    var a=e.target.closest('[data-go]');
    if(!a||single&&a.dataset.go==='list'){return;}
    e.preventDefault();
    var h=a.dataset.go;
    if(h==='list'){
      var st=history.state;
      if(st&&st.tn&&st.from==='v-list'){history.back();}else{go('');}
      return;
    }
    go(h);
  });
  window.addEventListener('popstate',show);
  document.querySelectorAll('.more').forEach(function(m){
    m.addEventListener('click',function(){
      var p=m.previousElementSibling, o=p.classList.toggle('open');
      m.textContent=o?'Thu gọn':'Xem thêm';
    });
  });
  document.querySelectorAll('.gal').forEach(function(g){
    var c=g.parentElement.querySelector('.cnt');
    g.addEventListener('scroll',function(){
      c.textContent=(Math.round(g.scrollLeft/g.clientWidth)+1)+'/'+g.children.length;
    },{passive:true});
  });
  function pad(){
    var b=document.getElementById('bar');
    if(b){document.body.style.paddingBottom=b.offsetHeight+'px';}
  }
  window.addEventListener('resize',pad);
  pad();
  show();
})();
"""


def render_share_page(token, requested_lang=None):
    """(html, status). Public — no auth."""
    page = db.get_share_page(token, bump_view=True)
    lang = share_db.page_language(page, requested_lang) if page else "vi"
    if not page:
        old = share_db.get_share_page_any(token)
        if old and old.get("cancelled_at"):
            return _error_page(
                "Liên kết không còn hiệu lực",
                "Hãy liên hệ môi giới để nhận link mới."
            ), 410
        return _error_page(
            "Không tìm thấy trang này",
            "Liên kết có thể đã hết hạn hoặc không đúng. Hãy liên hệ môi giới để nhận link mới."
        ), 404

    broker = db.get_broker(page["broker_id"]) or {}
    bname = broker.get("display_name") or broker.get("name") or "Môi giới TrueNest"
    bphone = broker.get("phone") or ""
    bzalo = broker.get("zalo") or ""

    facts = []
    for lid in page["listing_ids"] or []:
        row = db.get_listing(lid)
        if not row:
            continue
        # Deleted/withdrawn listings stay hidden; rented listings remain visible
        # so the page can offer the tenant another home.
        if row.get("status") not in ("submitted", "uncertain", "rented"):
            continue
        import translate
        localized = translate.listing_for_public_render(row, lang)
        facts.append(_facts(localized, len(facts) + 1, lang))
    if not facts:
        return _error_page(
            "Các tin trong trang này đã gỡ",
            "Môi giới đã cập nhật danh sách. Hãy liên hệ trực tiếp để nhận gợi ý mới."
        ), 410

    title = page["title"] or _DEFAULT_TITLE
    n = len(facts)
    _add_distinguishing_lines(facts, lang)
    views = []
    switches = "".join(
        (f'<span aria-current="true">{_esc(name)}</span>' if code == lang else
         f'<a href="/s/{_esc(token)}?lang={code}">{_esc(name)}</a>')
        for code, name in NATIVE.items()
    )
    top = ('<header class="top"><b>TrueNest</b>'
           '<span>Thuê nhà Đà Nẵng tin cậy</span></header>'
           f'<nav class="langs">{switches}</nav>')
    if n == 1:
        if facts[0]["rented"]:
            # A rented single-link page is a status card, not a booking form.
            views.append(f'<div class="view" id="v-can-1">{top}<div class="cards">{_compact_card(facts[0], lang)}</div></div>')
        else:
            views.append(f'<div class="view" id="v-can-1">{top}{_detail(facts[0], 1, lang)}</div>')
    else:
        pronoun = share_db.page_client_pronoun(page)
        selected = share_text.text(lang, "selected", n=n, client_pronoun=pronoun)
        tap_detail = share_text.text(lang, "tap_detail")
        heading = (selected if title == _DEFAULT_TITLE
                   else title)
        sub = (tap_detail if title == _DEFAULT_TITLE
               else f"{selected} · {tap_detail}")
        views.append(
            f'<div class="view" id="v-list">{top}<div class="intro"><h1>{_esc(heading)}</h1>'
            f'<p>{_esc(sub)}</p></div>'
            f'<div class="cards">{"".join(_compact_card(f, lang) for f in facts)}</div>'
            f'<button class="cmpbtn" type="button" data-go="so-sanh">{_ic("area")}'
            f' So sánh {n} căn</button></div>')
        for f in facts:
            views.append(
                f'<div class="view" id="v-can-{f["n"]}" hidden>'
                f'<div class="backbar"><button type="button" data-go="list">‹ Danh sách</button>'
                f'<span>Căn {f["n"]}/{n}</span></div>{_detail(f, n, lang)}</div>')
        views.append(
            f'<div class="view" id="v-so-sanh" hidden>'
            f'<div class="backbar"><button type="button" data-go="list">‹ Danh sách</button></div>'
            f'{_compare_table(facts, lang)}</div>')
    contact = _contact_bar(bname, bphone, bzalo, lang) if any(not f["rented"] for f in facts) else ""
    body = f"""{_SPRITE}
    <div class="wrap" data-token="{_esc(token)}">
      <main>{"".join(views)}</main>
      <div class="foot"><b>TrueNest</b><br>Nền tảng thuê nhà tin cậy tại Đà Nẵng</div>
    </div>
    {contact}"""
    dynamic = [bname]
    for f in facts:
        dynamic.extend([f.get("building"), f.get("description"), f.get("area_label")])
        dynamic.extend(f.get("highlights") or [])
        dynamic.extend(f.get("amenities") or [])
    return _page(title, body, lang, dynamic,
                 share_db.page_client_pronoun(page)), 200


def _page(title, body, lang="vi", protected=(), client_pronoun="bạn"):
    # The table owns the tenant-facing form label; fill its slot before the
    # fixed-string translator runs so no replacement is performed over data.
    body = body.replace(
        "Họ tên của bạn *",
        share_text.text(lang, "name", client_pronoun=client_pronoun))
    return f"""<!DOCTYPE html><html lang="{lang}"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<meta name="color-scheme" content="light dark">
<title>{_esc(_translate_fixed(title, lang, protected))} · TrueNest</title>
<style>{PAGE_CSS}</style></head>
<body>{_translate_fixed(body, lang, protected)}<script>{_translate_fixed(PAGE_JS, lang)}</script></body></html>"""


def _error_page(heading, sub):
    return _page(heading, f"""{_SPRITE}
    <div class="wrap"><header class="top"><b>TrueNest</b></header>
      <div class="error-wrap"><div class="big">{_ic("link")}</div>
        <h1>{_esc(heading)}</h1><p>{_esc(sub)}</p></div>
      <div class="foot"><b>TrueNest</b></div></div>""")


def _handle_booking_raw(token, data, client_ip=None):
    """POST /s/<token>/book — {listing_id,name,phone,preferred_date,note}."""
    page = db.get_share_page(token, bump_view=False)
    if not page:
        return {"error": "invalid_token",
                "error_vi": "Trang này đã hết hạn."}, 404
    name = (data.get("name") or "").strip()[:80]
    phone = (data.get("phone") or "").strip()[:20]
    digits = re.sub(r"[^0-9]", "", phone)
    def invalid(payload):
        if _invalid_rate_limited("booking", token, client_ip):
            return {"error": "rate_limited",
                    "error_vi": "Bạn thao tác quá nhanh, vui lòng thử lại sau ít phút."}, 429
        return payload, 400
    if not name:
        return invalid({"error": "invalid_name", "field": "name",
                        "error_vi": "Vui lòng nhập họ tên."})
    if len(digits) < 8:
        return invalid({"error": "invalid_phone", "field": "phone",
                        "error_vi": "Vui lòng nhập số điện thoại đúng."})
    listing_id = data.get("listing_id")
    if listing_id and listing_id not in (page["listing_ids"] or []):
        listing_id = None
    preferred_date = data.get("preferred_date") or ""
    if not isinstance(preferred_date, str):
        preferred_date = ""
    preferred_date = preferred_date[:20]
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", preferred_date):
        preferred_date = ""
    if preferred_date:
        import datetime
        try:
            requested_day = datetime.date.fromisoformat(preferred_date)
        except ValueError:
            p = share_db.page_client_pronoun(page)
            return invalid({"error": "invalid_date", "field": "date", "error_vi": f"Ngày hẹn không hợp lệ. {p[:1].upper()+p[1:]} kiểm tra lại giúp em nhé."})
        if requested_day < vntime.today():
            p = share_db.page_client_pronoun(page)
            return invalid({"error": "booking_failed", "field": "date", "error_vi": f"Ngày hẹn đã qua rồi ạ. {p[:1].upper()+p[1:]} chọn ngày khác giúp em nhé."})
    if listing_id:
        listing = db.get_listing(listing_id)
        allowed_statuses = listing_rules.AVAILABLE_LISTING_STATUSES + (
            "negotiating", "deposited")
        if not listing or listing.get("status") not in allowed_statuses:
            p = share_db.page_client_pronoun(page)
            return invalid({"error": "booking_failed", "error_vi": f"Tin này không còn khả dụng. {p[:1].upper()+p[1:]} liên hệ trực tiếp môi giới giúp em nhé."})
    if page and _rate_limited("booking", token, client_ip):
        return {"error": "rate_limited",
                "error_vi": "Bạn thao tác quá nhanh, vui lòng thử lại sau ít phút."}, 429
    note = data.get("note") or ""
    if not isinstance(note, str):
        note = ""
    note = note[:300]
    created = share_db.create_share_booking_with_pending(
        page, token, name, phone, listing_id=listing_id,
        preferred_date=preferred_date, note=note,
    )
    if created.get("pending", {}).get("kind") == "duplicate":
        return {"ok": True, "duplicate": True}, 200
    if not created.get("ok"):
        return {"error": "booking_failed",
                "error_vi": _share_booking_error(created.get("pending"), share_db.page_client_pronoun(page))}, 400
    bid, pending = created["booking_id"], created["pending"]
    listing = db.get_listing(listing_id) if listing_id else None
    listing_label = deals_db.deal_listing_label(page["broker_id"],
                                                 {"listing_id": listing_id}) if listing_id else ""
    # Queue real-time push to broker via bot (Khanh 2026-10-16)
    try:
        db.queue_notification(
            "booking_created", None,
            {"broker_id": page["broker_id"], "booking_id": bid,
             "name": name, "phone": phone, "listing_id": listing_id,
             "preferred_date": preferred_date,
              "display_date": _share_date_text(preferred_date), "note": note,
              "listing_label": listing_label,
              "client_id": page.get("client_id"),
              "client_cancelled": bool(pending.get("client_cancelled")),
              "listing_status": listing.get("status") if listing else "",
             "viewing_id": pending["viewing_id"]})
    except Exception:
        pass
    return {"ok": True, "booking_id": bid, "viewing_id": pending["viewing_id"]}, 200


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
    if not listing_id or listing_id not in (page["listing_ids"] or []):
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


def handle_booking(token, data, client_ip=None):
    payload, status = _handle_booking_raw(token, data, client_ip)
    return _localized_reply(payload, _reply_language(token, data)), status


def handle_report(token, data, client_ip=None):
    payload, status = _handle_report_raw(token, data, client_ip)
    return _localized_reply(payload, _reply_language(token, data)), status
