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
from collections import defaultdict, deque

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import db  # noqa: E402
import market  # noqa: E402
import schema as master_schema  # noqa: E402
from db import share as share_db  # noqa: E402

_RATE_WINDOW = 10 * 60
_RATE_MAX = 3
_rate_hits = defaultdict(deque)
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
_FURNISHING_VI = {"full": "Đầy đủ", "basic": "Cơ bản", "empty": "Trống"}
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


def _facts(lst, number):
    """Everything the page shows about one listing, privacy filtered.

    Never reads street, alley_info or any free address field: clients see the
    building name and the district only, until they choose the broker.
    """
    p = master_schema.normalize_parsed(lst.get("parsed") or {})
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
    furnishing = str(p.get("furnishing") or "").strip()
    desc = str(p.get("description") or "").strip()
    street = str(p.get("street") or "").strip()
    if desc and len(street) >= 3:
        desc = re.sub(re.escape(street), "", desc, flags=re.IGNORECASE)
    photos = [u for u in (lst.get("photo_urls") or []) if u]
    price_num, price_unit = _price_parts(p.get("price_vnd"))
    return {
        "n": number, "id": lst["id"], "p": p, "title": title,
        "kicker_type": kicker_type, "district": district,
        "price_num": price_num, "price_unit": price_unit,
        "price_text": _price_text(p.get("price_vnd")),
        "bedrooms": br,
        "bathrooms": _int_text(p.get("bathrooms")),
        "area": _num_text(p.get("area_m2")),
        "floor": floor,
        "floor_label": "Tầng" if p.get("floor_number") not in (None, "")
        else "Số tầng",
        "direction": _DIRECTION_VI.get(direction.lower(), direction),
        "view": str(p.get("view") or "").strip(),
        "furnishing": _FURNISHING_VI.get(furnishing.lower(), furnishing),
        "amenities": _clean_list(p.get("amenities")),
        "highlights": _clean_list(p.get("highlights")),
        "description": desc.strip(),
        "photos": photos,
        "uncertain": lst.get("status") == "uncertain",
        "insight": market.get_market_insight(p, exclude_id=lst.get("id")),
    }


def _clean_list(v):
    if not isinstance(v, list):
        return []
    return [str(x).strip() for x in v if str(x or "").strip()]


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
</defs></svg>"""


def _ic(name):
    return f'<svg {_ICON_ATTRS}><use href="#i-{name}"/></svg>'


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


def _status_pill(f):
    if f["uncertain"]:
        return '<i class="pill pill-warn">Chưa xác nhận</i>'
    return '<i class="pill">Còn trống</i>'


def _compact_card(f):
    photos = f["photos"]
    if photos:
        thumb = (f'<img src="{_esc(photos[0])}" alt="" loading="lazy"'
                 ' onerror="this.remove()">')
    else:
        thumb = _ic("home")
    count = f" · {len(photos)} ảnh" if photos else ""
    meta_bits = []
    if f["bedrooms"]:
        meta_bits.append("Studio" if f["bedrooms"] == "Studio"
                         else f'{f["bedrooms"]} PN')
    if f["area"]:
        meta_bits.append(f'{f["area"]} m²')
    if f["district"]:
        meta_bits.append(f["district"])
    meta = " · ".join(meta_bits)
    price = (f'<span class="num">{_esc(f["price_num"])} '
             f'<small>{_esc(f["price_unit"])} / tháng</small></span>'
             if f["price_num"] else
             '<span class="noprice">Liên hệ để biết giá</span>')
    warn = ' <i class="pill pill-warn">Chưa xác nhận</i>' if f["uncertain"] else ""
    return (
        f'<a class="mc" href="#can-{f["n"]}" data-go="can-{f["n"]}">'
        f'<span class="th">{thumb}</span>'
        f'<div class="t"><span class="nn">Căn {f["n"]}{count}{warn}</span>'
        f'<h2>{_esc(f["title"])}</h2>{price}'
        f'<span class="m">{_esc(meta)}</span></div>'
        f'<svg class="go" viewBox="0 0 24 24" fill="none" stroke="currentColor"'
        f' stroke-width="2" stroke-linecap="round" aria-hidden="true">'
        f'<path d="M9 5l7 7-7 7"/></svg></a>')


def _spec_tiles(f):
    tiles = []

    def add(icon, key, value):
        if value:
            tiles.append(f'<li>{_ic(icon)}<span class="k">{key}</span>'
                         f'<b class="v">{_esc(value)}</b></li>')

    add("bed", "Phòng ngủ", f["bedrooms"])
    add("bath", "Phòng tắm", f["bathrooms"])
    add("area", "Diện tích", f'{f["area"]} m²' if f["area"] else "")
    add("floor", f["floor_label"], f["floor"])
    add("compass", "Hướng", f["direction"])
    add("view", "View", f["view"])
    add("sofa", "Nội thất", f["furnishing"])
    return f'<ul class="specs">{"".join(tiles)}</ul>' if tiles else ""


def _chips(title, items, icon):
    if not items:
        return ""
    chips = "".join(f'<li>{_ic(icon)}{_esc(x)}</li>' for x in items)
    return f'<h3>{title}</h3><ul class="chips chips-{icon}">{chips}</ul>'


def _detail(f, total):
    k = f["n"]
    photos = f["photos"]
    if photos:
        lazy = lambda i: "" if (i == 1 and total == 1) else ' loading="lazy"'
        imgs = "".join(
            f'<img src="{_esc(u)}" alt="Ảnh {i} của {_esc(f["title"])}"'
            f'{lazy(i)}'
            ' onerror="this.remove()">'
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

    loc = (f'<p class="loc">{_ic("pin")} {_esc(f["district"])}, Đà Nẵng</p>'
           if f["district"] else "")

    desc = ""
    if f["description"]:
        desc = (f'<h3>Mô tả</h3><p class="desc">{_esc(f["description"])}</p>'
                '<button class="more" type="button">Xem thêm</button>')

    lid = _esc(f["id"])
    return f"""
    <section class="detail" id="detail-{k}">
      {gallery}
      <div class="pad">
        <p class="kick">{kick_no} · {_esc(f["kicker_type"])} {_status_pill(f)}</p>
        <h1>{_esc(f["title"])}</h1>
        {price}
        {loc}
        {warning}
        {_spec_tiles(f)}
        {_insight_badge(f["insight"])}
        {_chips("Tiện ích", f["amenities"], "check")}
        {_chips("Điểm nổi bật", f["highlights"], "star")}
        {desc}
      </div>
    </section>
    <section class="book">
      <div class="brow">
        <div class="t"><b>{_esc(f["title"])}</b><small>{_esc(f["price_text"])}</small></div>
        <button class="btn2" type="button" onclick="toggleForm({k})">{_ic("cal")} Đặt lịch xem</button>
        <button class="rep" type="button" onclick="openReport({k}, '{lid}')">Báo tin sai</button>
      </div>
      <form class="book-form" id="form-{k}" onsubmit="return submitBooking(event, {k}, '{lid}')">
        <input name="name" placeholder="Họ tên của bạn *" required maxlength="80">
        <input name="phone" placeholder="Số điện thoại *" required maxlength="20" inputmode="tel">
        <input name="date" type="date" placeholder="Ngày muốn xem">
        <textarea name="note" placeholder="Ghi chú thêm (khung giờ, yêu cầu...)" rows="2" maxlength="300"></textarea>
        <button type="submit">Gửi yêu cầu →</button>
        <div class="form-msg" id="msg-{k}"></div>
      </form>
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


def _compare_table(facts):
    def row(label, key, num=False):
        vals = [f[key] for f in facts]
        if not any(vals):
            return ""
        cls = ' class="num"' if num else ""
        cells = "".join(
            f'<td{cls}>{_esc(v) if v else "—"}</td>'
            for v in vals)
        return f"<tr><th>{label}</th>{cells}</tr>"

    head = "".join(
        f'<th><a href="#can-{f["n"]}" data-go="can-{f["n"]}">{_esc(f["title"])}</a>'
        f'<small>{_esc(f["district"])}</small></th>' for f in facts)
    for f in facts:
        f["price_cell"] = f'{f["price_num"]} {f["price_unit"]}' if f["price_num"] else ""
        f["area_cell"] = f'{f["area"]} m²' if f["area"] else ""
    rows = "".join([
        row("Giá thuê", "price_cell", num=True),
        row("Phòng ngủ", "bedrooms"),
        row("Phòng tắm", "bathrooms"),
        row("Diện tích", "area_cell"),
        row("Tầng", "floor"),
        row("Hướng", "direction"),
        row("View", "view"),
        row("Nội thất", "furnishing"),
        row("Khu vực", "district"),
    ])
    return (f'<section class="cmp"><h2>So sánh nhanh</h2>'
            f'<p class="hint">Vuốt ngang để xem hết các căn</p>'
            f'<div class="cmpw"><table><thead><tr><th></th>{head}</tr></thead>'
            f'<tbody>{rows}</tbody></table></div></section>')


def _contact_bar(bname, bphone, bzalo):
    initial = (bname.strip()[:1] or "T").upper()
    phone_digits = re.sub(r"[^0-9+]", "", bphone or "")
    zalo_digits = re.sub(r"[^0-9]", "", bzalo or "")
    sub = "Môi giới của bạn" + (f" · {bphone}" if bphone else "")
    buttons = []
    if zalo_digits:
        buttons.append(f'<a class="cta s" href="https://zalo.me/{zalo_digits}">'
                       f'{_ic("chat")} Zalo</a>')
    if phone_digits:
        buttons.append(f'<a class="cta p" href="tel:{_esc(phone_digits)}">'
                       f'{_ic("phone")} Gọi ngay</a>')
    row = f'<div class="row">{"".join(buttons)}</div>' if buttons else ""
    if not buttons:
        sub = "Liên hệ qua TrueNest"
    return (f'<nav class="bar" id="bar"><div class="who"><span class="av">{_esc(initial)}</span>'
            f'<div>{_esc(bname)}<small>{_esc(sub)}</small></div></div>{row}</nav>')


PAGE_CSS = """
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
}}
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
.mc .m{font-size:12px;color:var(--muted);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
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
  if(phone.replace(/[^0-9]/g,'').length<8){msg.className='form-msg err';msg.textContent='Số điện thoại chưa đúng.';return false;}
  msg.className='form-msg';msg.textContent='Đang gửi...';
  fetch(sharePath+'/book',{method:'POST',headers:{'Content-Type':'application/json'},
    body:JSON.stringify({listing_id:listingId,name:fd.get('name'),phone:fd.get('phone'),preferred_date:fd.get('date'),note:fd.get('note')})})
  .then(function(r){return r.json().then(function(j){return {s:r.status,j:j};});})
  .then(function(r){
    if(r.s===200){msg.className='form-msg ok';msg.textContent='✅ Đã gửi! Môi giới sẽ liên hệ lại sớm.';f.querySelector('button').disabled=true;}
    else{msg.className='form-msg err';msg.textContent='⚠️ '+(r.j.error_vi||'Gửi thất bại, thử lại sau.');}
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
    body:JSON.stringify({listing_id:listingId,reason:sel.value})})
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


def render_share_page(token):
    """(html, status). Public — no auth."""
    page = db.get_share_page(token, bump_view=True)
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
        # Only show active listings on the public page.
        if row.get("status") not in ("submitted", "uncertain"):
            continue
        facts.append(_facts(row, len(facts) + 1))
    if not facts:
        return _error_page(
            "Các tin trong trang này đã gỡ",
            "Môi giới đã cập nhật danh sách. Hãy liên hệ trực tiếp để nhận gợi ý mới."
        ), 410

    title = page["title"] or _DEFAULT_TITLE
    n = len(facts)
    views = []
    top = ('<header class="top"><b>TrueNest</b>'
           '<span>Thuê nhà Đà Nẵng tin cậy</span></header>')
    if n == 1:
        views.append(f'<div class="view" id="v-can-1">{top}{_detail(facts[0], 1)}</div>')
    else:
        heading = (f"{n} căn chọn riêng cho bạn" if title == _DEFAULT_TITLE
                   else title)
        sub = ("Chạm một căn để xem chi tiết" if title == _DEFAULT_TITLE
               else f"{n} căn chọn riêng cho bạn · Chạm một căn để xem chi tiết")
        views.append(
            f'<div class="view" id="v-list">{top}<div class="intro"><h1>{_esc(heading)}</h1>'
            f'<p>{_esc(sub)}</p></div>'
            f'<div class="cards">{"".join(_compact_card(f) for f in facts)}</div>'
            f'<button class="cmpbtn" type="button" data-go="so-sanh">{_ic("area")}'
            f' So sánh {n} căn</button></div>')
        for f in facts:
            views.append(
                f'<div class="view" id="v-can-{f["n"]}" hidden>'
                f'<div class="backbar"><button type="button" data-go="list">‹ Danh sách</button>'
                f'<span>Căn {f["n"]}/{n}</span></div>{_detail(f, n)}</div>')
        views.append(
            f'<div class="view" id="v-so-sanh" hidden>'
            f'<div class="backbar"><button type="button" data-go="list">‹ Danh sách</button></div>'
            f'{_compare_table(facts)}</div>')
    body = f"""{_SPRITE}
    <div class="wrap" data-token="{_esc(token)}">
      <main>{"".join(views)}</main>
      <div class="foot"><b>TrueNest</b><br>Nền tảng thuê nhà tin cậy tại Đà Nẵng</div>
    </div>
    {_contact_bar(bname, bphone, bzalo)}"""
    return _page(title, body), 200


def _page(title, body):
    return f"""<!DOCTYPE html><html lang="vi"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<meta name="color-scheme" content="light dark">
<title>{_esc(title)} · TrueNest</title>
<style>{PAGE_CSS}</style></head>
<body>{body}<script>{PAGE_JS}</script></body></html>"""


def _error_page(heading, sub):
    return _page(heading, f"""{_SPRITE}
    <div class="wrap"><header class="top"><b>TrueNest</b></header>
      <div class="error-wrap"><div class="big">{_ic("link")}</div>
        <h1>{_esc(heading)}</h1><p>{_esc(sub)}</p></div>
      <div class="foot"><b>TrueNest</b></div></div>""")


def handle_booking(token, data, client_ip=None):
    """POST /s/<token>/book — {listing_id,name,phone,preferred_date,note}."""
    page = db.get_share_page(token, bump_view=False)
    if page and _rate_limited("booking", token, client_ip):
        return {"error": "rate_limited",
                "error_vi": "Bạn thao tác quá nhanh, vui lòng thử lại sau ít phút."}, 429
    if not page:
        return {"error": "invalid_token",
                "error_vi": "Trang này đã hết hạn."}, 404
    name = (data.get("name") or "").strip()[:80]
    phone = (data.get("phone") or "").strip()[:20]
    digits = re.sub(r"[^0-9]", "", phone)
    if not name or len(digits) < 8:
        return {"error": "invalid_input",
                "error_vi": "Vui lòng nhập họ tên và số điện thoại đúng."}, 400
    listing_id = data.get("listing_id")
    if listing_id and listing_id not in (page["listing_ids"] or []):
        listing_id = None
    preferred_date = data.get("preferred_date") or ""
    if not isinstance(preferred_date, str):
        preferred_date = ""
    preferred_date = preferred_date[:20]
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", preferred_date):
        preferred_date = ""
    created = share_db.create_share_booking_with_pending(
        page, token, name, phone, listing_id=listing_id,
        preferred_date=preferred_date, note=(data.get("note") or "")[:300],
    )
    if created.get("pending", {}).get("kind") == "duplicate":
        return {"ok": True, "duplicate": True}, 200
    if not created.get("ok"):
        return {"error": "booking_failed",
                "error_vi": "Chưa đặt được lịch, anh/chị liên hệ trực tiếp môi giới giúp em nhé."}, 400
    bid, pending = created["booking_id"], created["pending"]
    # Queue real-time push to broker via bot (Khanh 2026-10-16)
    try:
        db.queue_notification(
            "booking_created", None,
            {"broker_id": page["broker_id"], "booking_id": bid,
             "name": name, "phone": phone, "listing_id": listing_id,
              "preferred_date": preferred_date, "viewing_id": pending["viewing_id"]})
    except Exception:
        pass
    return {"ok": True, "booking_id": bid, "viewing_id": pending["viewing_id"]}, 200


def handle_report(token, data, client_ip=None):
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
    if reason == "amenity_wrong":
        try:
            # Reuse the broker's real-time notification transport.  The
            # payload kind makes feat_notify render a report, never a booking.
            db.queue_notification(
                "booking_created", None,
                {"kind": "amenity_report", "listing_id": listing_id,
                 "report_id": rid, "broker_id": page["broker_id"]})
        except Exception:
            pass
    return {"ok": True, "report_id": rid}, 200
