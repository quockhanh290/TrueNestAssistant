"""Client/lead management (CRUD, notes, matching, urgency)."""
import asyncio
import html
import logging
import random
import re
import secrets
import time

from telegram import InlineKeyboardButton, InlineKeyboardMarkup, InputMediaPhoto, Update, WebAppInfo
from tgkit.keyboard_policy import cap_rows, with_app_hint
from geo import cities
from telegram.ext import ContextTypes

from core import config
import db
from db import listing_history
import db.matching as matching
import db.client_rules as client_rules
import db.listing_rules as listing_rules
from intake import parser as listing_parser
from intake.normalize import normalize_phone

from core.utils import (
    menu_button_keyboard, STATUS_EMOJI, STATUS_LABEL, LIST_FILTERS,
    CLIENT_STATUS_EMOJI, CLIENT_STATUS_LABEL,
    COMPLETENESS_FIELDS, completeness_score, freshness_badge, get_pronoun,
    DISTRICT_CODES, PRICE_RANGES, BR_OPTIONS,
    _parse_filter_str, _build_filter_str, _filters_to_search,
    _describe_ui_filters, rel_time, parse_listing_cb,
    _buffers, COLLECT_WINDOW, _media_groups, MEDIA_GROUP_WINDOW,
    _addphoto_pending, ADD_PHOTO_WINDOW,
    natural_delay, PROCESSING_HINTS, react_heart,
    maybe_send_hint, maybe_send_hint_to_chat,
    fmt_price, listing_line, _confirm_summary,
)
from core.utils import webapp_url

log = logging.getLogger("linh")

CLIENT_URGENCY_EMOJI = {"urgent": "🔴", "normal": "🟡", "low": "🟢"}

CLIENT_URGENCY_LABEL = {"urgent": "Gấp", "normal": "Bình thường",
                        "low": "Tham khảo"}

CLIENT_STATUS_FILTERS = [("a", "Tất cả")] + [
    (status, client_rules.CLIENT_STATUS_LABEL[status])
    for status in client_rules._WRITABLE_STATUSES
]

CLIENT_URGENCY_FILTERS = [
    ("a", "Tất cả"), ("urgent", "🔴 Gấp"), ("normal", "🟡 Bth"),
    ("low", "🟢 TKhao"),
]

CLIENT_EDIT_FIELDS = [
    ("name", "👤 Tên"),
    ("phone", "📱 SĐT"),
    ("requirements", "💰 Nhu cầu"),
    ("urgency", "⏰ Mức gấp"),
    ("move_in_date", "📅 Ngày dọn vào"),
    ("pets", "🐾 Thú cưng"),
    ("lease_months", "📄 Thời hạn thuê"),
    ("gender", "🚻 Giới tính"),
]

CLIENT_MISSING_TEXT = "Khách này không còn nữa."


CLIENT_LANGUAGE_LABELS = {"vi": "Tiếng Việt", "en": "English", "ko": "한국어", "zh": "中文", "ru": "Русский"}


def req_area_choices(city=cities.DEFAULT_CITY):
    """[(label, callback code)] for the area buttons of the add-client flow."""
    return [(d, cities.district_slug(d)) for d in cities.button_districts(city)]


def req_area_label(code, city=cities.DEFAULT_CITY):
    """District name for an area callback code; None for unknown codes and "any"."""
    for label, slug in req_area_choices(city):
        if slug == code:
            return label
    return None


def client_html(value):
    """Escape a user-entered value before interpolating Telegram HTML."""
    return html.escape(str(value or ""), quote=False)


def _client_field_error_message(exc, broker_id=None):
    """A retryable Vietnamese prompt for validation on client bot flows."""
    pn = get_pronoun(broker_id)
    if exc.field in ("name", "requirements_raw", "notes", "bedrooms"):
        return client_rules.client_error_text(exc.field, exc.reason, broker_id)
    if exc.reason == "out_of_range":
        return f"Giá trị này ngoài khoảng cho phép: 1 triệu đến 200 triệu/tháng. {pn.capitalize()} nhập lại nhé."
    if exc.reason == "min_gt_max":
        return f"Ngân sách tối thiểu đang lớn hơn ngân sách tối đa. {pn.capitalize()} nhập lại giúp em nhé."
    if exc.reason == "price_maybe_millions":
        value = f"{exc.suggested_value / 1_000_000:g} triệu" if exc.suggested_value else ""
        return f"Ý {pn} là {value}?"
    return f"Thông tin này chưa đúng, {pn} nhập lại giúp em nhé."


async def require_owned_client(target, ctx, uid, client_id, *step_keys):
    """Return this broker's client or give the same opaque missing reply.

    ``target`` is a callback query or message.  Keeping this check shared
    makes button and subsequent text-step authorization identical.
    """
    c = db.get_client(client_id, broker_id=uid)
    if c:
        return c
    for key in step_keys:
        ctx.user_data.pop(key, None)
    send = (target.edit_message_text
            if hasattr(target, "edit_message_text")
            else target.reply_text)
    await send(CLIENT_MISSING_TEXT, reply_markup=menu_button_keyboard())
    return None


# Highlight options for the listing-enrichment flow (after match warnings).
# Display labels match parser.parse_highlights() output so toggling merges
# cleanly with parsed highlights.
ENRICH_CATEGORIES = [
    ("👁️ View",
     ["View biển trực diện", "Ban công view biển", "View biển",
      "View sông", "View thành phố", "View núi"]),
    ("🏊 Tiện ích",
     ["Hồ bơi vô cực", "Hồ bơi", "Phòng gym", "Spa", "Sân tennis",
      "Khu BBQ"]),
    ("📍 Vị trí",
     ["Sát biển", "Mặt tiền biển", "Gần biển", "Gần chợ",
      "Gần trường học", "Gần sân bay", "Gần cầu Rồng",
      "Vị trí trung tâm", "Gần công viên"]),
    ("🏠 Tiện nghi",
     ["Ban công rộng", "Sân thượng", "Có thang máy", "Chỗ đậu ô tô",
      "An ninh 24/7"]),
    ("✨ Tình trạng",
     ["Mới xây", "Mới renovate", "Vừa sơn mới", "Nội thất mới 100%",
      "Mới 100%", "Khu yên tĩnh", "Thoáng mát", "Nhiều cây xanh",
      "Nhiều ánh sáng tự nhiên"]),
]
ENRICH_ALL = [opt for _, opts in ENRICH_CATEGORIES for opt in opts]
ENRICH_QUEUE_CAP = 30  # max listings per enrichment session


def parse_client_cb(data, action):
    """Parse client callbacks. Client ids contain a colon (cli:<hex>).
    Returns (client_id, rest_parts)."""
    prefix = action + ":"
    rest = data[len(prefix):]
    parts = rest.split(":")
    client_id = parts[0] + ":" + parts[1]  # cli:<hex>
    return client_id, parts[2:]


def _client_req_summary(c):
    """'2PN Sơn Trà <15tr' — compact requirement summary."""
    return client_rules.client_req_summary(c) or "chưa rõ nhu cầu"


def _client_line(c):
    urg = CLIENT_URGENCY_EMOJI.get(c.get("urgency") or "normal", "🟡")
    st = CLIENT_STATUS_EMOJI.get(c.get("status") or "new", "🆕")
    sl = CLIENT_STATUS_LABEL.get(c.get("status") or "new", "mới")
    name = client_html(c.get("name") or client_rules.CLIENT_NAME_EMPTY_TEXT)
    phone = client_html(c.get("phone") or client_rules.CLIENT_PHONE_EMPTY_TEXT)
    return (f"👤 {name} {urg}\n"
            f"📱 {phone}\n"
            f"💰 {client_html(_client_req_summary(c))} | {st} {sl}")


CLIENT_BTN_MAX = 40  # BTNLABEL 02/12: nút một hàng rộng hết khung, dài hơn thì Telegram tự cắt


def _client_btn_label(i, c):
    """BTNLABEL (Khanh 02/12): nút ghi tên khách + nhu cầu, không còn «N. Chi tiết» phải dò số ở tin phía trên.
    Chữ trên nút là chữ thô (không HTML)."""
    name = (c.get("name") or "").strip() or client_rules.CLIENT_NAME_EMPTY_TEXT
    label = f"{i}. {name} · {_client_req_summary(c)}"
    if len(label) <= CLIENT_BTN_MAX:
        return label
    cut = label[:CLIENT_BTN_MAX - 1]
    if " " in cut[len(f"{i}. ") + 1:]:  # cắt ở ranh giới từ, không để «Sơn v…»
        cut = cut[:cut.rindex(" ")]
    return cut.rstrip(" ·") + "…"


def _clients_back_kb(page, s, u):
    return InlineKeyboardMarkup([[
        InlineKeyboardButton("⬅️ Danh sách",
                             callback_data=f"clients:list:{page}:{s}:{u}")]])


async def cmd_clients(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    u = update.effective_user
    from core.utils import start_if_new
    if await start_if_new(update, ctx):  # MENUGATE: chua /start thi di duong nguoi moi
        return
    # /clients explicitly starts a client flow.  Do not leave an earlier
    # listing question ahead of its next pasted client message in on_text.
    from core.utils import clear_pending_steps
    from intake.feat_intake import release_pending_steps
    await release_pending_steps(ctx, u.id, u.id)
    ctx.user_data["active_text_flow"] = "clients"
    db.get_or_create_broker(u.id, u.username, u.full_name)
    await natural_delay(update)
    await _send_client_list(update.message, u.id, page=0, s="a", u_="a",
                            edit=False)




async def client_filter_picker(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    parts = q.data.split(":")
    _, _, kind, s, u_ = parts[:5]
    page = int(parts[5]) if len(parts) > 5 and parts[5].isdigit() else 0
    if kind == "menu":
        rows = [[InlineKeyboardButton("Lọc theo trạng thái", callback_data=f"clients:filter:status:{s}:{u_}"),
                 InlineKeyboardButton("Lọc theo mức độ gấp", callback_data=f"clients:filter:urgency:{s}:{u_}")],
                [InlineKeyboardButton("⬅️ Danh sách", callback_data=f"clients:list:0:{s}:{u_}")]]
        await q.edit_message_text("Chọn loại bộ lọc:", reply_markup=InlineKeyboardMarkup(rows))
        return
    choices = CLIENT_STATUS_FILTERS if kind == "status" else CLIENT_URGENCY_FILTERS
    per_page = 3
    visible = choices[page * per_page:(page + 1) * per_page]
    rows = []
    for code, label in visible:
        selected = code == (s if kind == "status" else u_)
        callback = (f"clients:list:0:{code}:{u_}" if kind == "status"
                    else f"clients:list:0:{s}:{code}")
        rows.append([InlineKeyboardButton(("● " if selected else "") + label,
                                           callback_data=callback)])
    nav = []
    if page:
        nav.append(InlineKeyboardButton("⬅️", callback_data=f"clients:filter:{kind}:{s}:{u_}:{page - 1}"))
    if (page + 1) * per_page < len(choices):
        nav.append(InlineKeyboardButton("➡️ Xem thêm", callback_data=f"clients:filter:{kind}:{s}:{u_}:{page + 1}"))
    if nav:
        rows.append(nav)
    rows.append([InlineKeyboardButton("⬅️ Danh sách", callback_data=f"clients:list:0:{s}:{u_}")])
    await q.edit_message_text("Chọn bộ lọc:", reply_markup=InlineKeyboardMarkup(rows))


async def show_clients(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """callback: menu:clients | clients:list:{page}:{s}:{u}"""
    q = update.callback_query
    await q.answer()
    uid = q.from_user.id
    data = q.data
    if data == "menu:clients":
        page, s, u_ = 0, "a", "a"
    else:
        _, _, page_s, s, u_ = data.split(":")
        page = int(page_s) if page_s.isdigit() else 0
    await _send_client_list(q, uid, page, s, u_, edit=True)


OPEN_CLIENTS_PER_PAGE = 3


async def show_open_clients(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """callback: openclients:{page}. Same set and order as /api/today open_clients."""
    import db.today as today_db
    q = update.callback_query
    await q.answer()
    uid = q.from_user.id
    try:
        page = max(0, int(q.data.split(":")[1]))
    except (IndexError, ValueError):
        page = 0
    open_all = today_db.open_clients_for(uid)
    total = len(open_all)
    start = page * OPEN_CLIENTS_PER_PAGE
    visible = open_all[start:start + OPEN_CLIENTS_PER_PAGE]
    lines = [f"<b>Khách cần căn · {total}</b>"]
    rows = []
    for c in visible:
        name = c.get("name") or client_rules.CLIENT_NAME_EMPTY_TEXT
        n = matching.client_match_count(uid, c)
        suffix = f" — {n} căn hợp" if n else ""
        lines.append(f"• {client_html(name)}{suffix}")
        rows.append([InlineKeyboardButton(
            f"{name}{suffix}"[:60], callback_data=f"send2client:start:{c['id']}")])
    if not visible:
        lines.append("Chưa có khách nào đang cần căn.")
    if start + OPEN_CLIENTS_PER_PAGE < total:
        rows.append([InlineKeyboardButton(
            "➡️ Xem thêm", callback_data=f"openclients:{page + 1}")])
    rows.append([InlineKeyboardButton("⬅️ Quản lý khách", callback_data="menu:clients:menu")])
    await q.edit_message_text("\n".join(lines), parse_mode="HTML",
                              reply_markup=InlineKeyboardMarkup(rows))


# ---- add client (step-by-step) ----

# ---- free-text client intake ----

_MOVE_CUE = (r"(?:chuyển vào|chuyen vao|chuyển đến|chuyen den|dọn vào|don vao|dọn đến|don den|"
             r"nhận nhà|nhan nha|cần nhà|can nha|vào ở|vao o)")
_SOON_WORD = r"\b(?:sớm|som)\b"
# «sớm» is urgent only beside a move-in cue (CLIENTREAD2, Khanh 28/11): «sáng sớm», «tối sớm» are not.
_SOON_MOVE_RE = re.compile(_MOVE_CUE + r"(?:\s+\S+){0,4}?\s+" + _SOON_WORD
                           + r"|" + _SOON_WORD + r"(?:\s+\S+){0,3}?\s+" + _MOVE_CUE)


def _detect_client_urgency(text):
    """Detect urgency from free text. Returns 'urgent' | 'normal' | 'low'."""
    t = text.lower()
    if re.search(r"\bgấp\b|\bgap\b|asap|cần ngay|can ngay|trong tuần|trong tuan|"
                 r"tuần này|tuan nay|trong 1 tuần", t):
        return "urgent"
    if _SOON_MOVE_RE.search(t):
        return "urgent"
    if re.search(r"tham khảo|tham khao|chưa cần|chua can|chưa gấp|chua gap|"
                 r"xem chơi|xem choi", t):
        return "low"
    return "normal"


def parse_client_freetext(text):
    """Parse pasted client info into structured fields.

    Returns dict: name, phone, requirements (parse_query-style dict),
    requirements_raw, urgency.
    """
    phones = normalize_phone(text)
    phone = phones[0] if phones else ""
    req = client_rules.read_client_requirements(text)
    area_outside = client_rules.outside_area_place(req)
    from broker_clients.client_request import unknown_area_after_choice
    area_unknown = None if area_outside else unknown_area_after_choice(text)
    return {
        "area_unknown": area_unknown,
        "name": client_rules.extract_client_name(text, phone),
        "phone": phone,
        "requirements": req,
        "language": req.get("language"),
        "area_outside": area_outside,
        "requirements_raw": text.strip(),
        "urgency": _detect_client_urgency(text),
    }


def _req_dict_summary(req):
    """Compact summary for a parse_query-style requirements dict."""
    ptype = req.get("property_type")
    # avoid "Studio ... studio" duplication
    if req.get("bedrooms") == 0 and ptype == "studio":
        ptype = None
    pseudo = {
        "bedrooms": req.get("bedrooms"),
        "accepted_bedrooms": req.get("accepted_bedrooms"),
        "district": req.get("district"),
        "budget_min": req.get("min_price"),
        "budget_max": req.get("max_price"),
        "property_type": ptype,
    }
    return _client_req_summary(pseudo)


def _fmt_budget(req):
    """'dưới 15tr' / '8-15tr' / 'trên 20tr' / '(chưa rõ)'."""
    bmin = req.get("min_price")
    bmax = req.get("max_price")
    if bmin and bmax:
        return f"{fmt_price(bmin)}-{fmt_price(bmax)}"
    if bmax:
        if req.get("budget_approx"):
            return f"khoảng {fmt_price(bmax)}"
        return f"dưới {fmt_price(bmax)}"
    if bmin:
        return f"trên {fmt_price(bmin)}"
    return "(chưa rõ)"


def _fmt_bedrooms(req):
    label = client_rules.bedroom_choices_label(req.get("accepted_bedrooms") or [])
    if label:
        return label
    br = req.get("bedrooms")
    if br is None:
        return "(chưa rõ)"
    try:
        return "Studio" if float(br) == 0 else f"{int(float(br))}PN"
    except (TypeError, ValueError):
        return "(chưa rõ)"


def _paste_confirm_text(parsed, pronoun=None):
    req = parsed.get("requirements") or {}
    urg_e = CLIENT_URGENCY_EMOJI.get(parsed.get("urgency"), "🟡")
    urg_l = CLIENT_URGENCY_LABEL.get(parsed.get("urgency"), "Bình thường")
    lines = ["Em bóc được như này, đúng không ạ?"]
    lines.append(
        f"👤 Tên: <b>{client_html(parsed.get('name') or '(chưa rõ)')}</b>")
    lines.append(
        f"📱 Số điện thoại: <b>{client_html(parsed.get('phone') or '(chưa có)')}</b>")
    if req.get("contacts"):
        # CLIENTREAD (Khanh 28/11): how the renter asks to be reached (Telegram/Facebook/Zalo...).
        lines.append(f"💬 Liên hệ: <b>{client_html(', '.join(req['contacts']))}</b>")
    lines.append(f"🚻 Giới tính: <b>{client_rules.gender_label(req.get('gender'))}</b>")
    lines.append(f"🛏️ Phòng ngủ: <b>{_fmt_bedrooms(req)}</b>")
    lines.append(f"💰 Ngân sách: <b>{_fmt_budget(req)}</b>")
    if req.get("accepted_areas"):
        area_label = client_rules.client_area_label(req)
    else:
        area_label = req.get("district") or req.get("ward") or "(chưa rõ)"
    lines.append(f"📍 Khu vực: <b>{client_html(area_label)}</b>")
    if req.get("preferred_buildings"):
        lines.append(f"🏢 Tòa nhà ưu tiên: <b>{client_html(', '.join(req['preferred_buildings']))}</b>")
    excluded = client_rules.excluded_labels(req.get("excluded_areas"))
    if excluded:
        lines.append(f"🚫 Không nhận: <b>{client_html(', '.join(excluded))}</b>")
    lines.append(f"📅 Dọn vào: <b>{client_html(client_rules.move_in_text(req.get('move_in_date')))}</b>")
    if req.get("pets"):
        lines.append(f"🐾 Thú cưng: <b>{client_html(req['pets'])}</b>")
    if req.get("lease_months") is not None:
        lines.append(f"📆 Thuê: <b>{client_html(client_rules.lease_text(req))}</b>")
    wants = client_rules.client_wants_labels(req)
    if wants:
        lines.append(f"✨ Yêu cầu thêm: <b>{client_html(' · '.join(wants))}</b>")
    if req.get("soft_needs"):
        lines.append(f"📝 Ghi chú: <b>{client_html(' · '.join(req['soft_needs']))}</b>")
    if parsed.get("area_outside"):
        lines.append(client_html(client_rules.area_outside_text(
            parsed["area_outside"], pronoun)))
    if parsed.get("area_unknown"):
        lines.append(client_html(client_rules.area_unknown_text(parsed["area_unknown"], pronoun)))
    lines.append(f"{urg_e} Mức độ gấp: <b>{urg_l}</b>")
    return "\n".join(lines)


# APPLINK1 (Khanh 29/11): every saved-client message opens the mini-app edit screen in one tap.
EDIT_IN_APP_LABEL = "✏️ Sửa trong app"


def edit_in_app_button(client_id):
    """Web-app button that opens /clients/<id>/edit (the v3 form, pre-filled from the saved client)."""
    return InlineKeyboardButton(
        EDIT_IN_APP_LABEL, web_app=WebAppInfo(url=webapp_url(f"/clients/{client_id}/edit")))


def _paste_confirm_kb(parsed=None):
    rows = []
    if (parsed or {}).get("area_unknown"):
        # Khanh 17/11 (f): "Em chưa biết X ở khu nào" comes with the districts to pick from.
        from geo import locations
        names = list(locations.OLD_DISTRICTS)
        for i in range(0, len(names), 3):
            rows.append([InlineKeyboardButton(n, callback_data=f"clients:pastearea:{names.index(n)}")
                         for n in names[i:i + 3]])
    rows += [
        [InlineKeyboardButton("✅ Đúng rồi, tìm tin",
                              callback_data="clients:pasteok")],
        [InlineKeyboardButton("✏️ Có chỗ chưa đúng",
                              callback_data="clients:pastefix")],
        # APPLINK1 (a): a client has no draft state, so this saves the client first and the saved
        # message carries the web-app button to /clients/<id>/edit (one more tap).
        [InlineKeyboardButton("📱 Sửa trong app", callback_data="clients:pasteapp")],
        [InlineKeyboardButton("❌ Hủy", callback_data="clients:cancel")],
    ]
    return InlineKeyboardMarkup(
        cap_rows(rows, more_url=webapp_url("/clients"), keep_tail=1)
        if len(rows) > 6 else rows)


async def _open_paste_confirm(q, ctx, uid, text, t0=None):
    """Parse a renter message and show the normal paste confirmation (shared by "Thêm khách" and G2 "Khách mới")."""
    t0 = t0 or time.time()
    t_parse = time.time()
    parsed = parse_client_freetext(text)
    parse_ms = int((time.time() - t_parse) * 1000)
    ctx.user_data["adding_client"] = {
        "step": "paste_confirm", "parsed": parsed}
    ctx.user_data["active_text_flow"] = "clients"
    t_render = time.time()
    body = _paste_confirm_text(parsed, get_pronoun(uid))
    render_ms = int((time.time() - t_render) * 1000)
    t_send = time.time()
    await q.edit_message_text(
        body, parse_mode="HTML", reply_markup=_paste_confirm_kb(parsed))
    log.info("client-from-post timing uid=%s parse_ms=%s render_ms=%s send_ms=%s total_ms=%s",
             uid, parse_ms, render_ms, int((time.time() - t_send) * 1000),
             int((time.time() - t0) * 1000))


async def client_from_post_cb(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """Open the normal client paste confirmation from a renter request."""
    q = update.callback_query
    await q.answer()
    uid = q.from_user.id
    t0 = time.time()
    # BTNBIND: each renter message keeps its own text under its own token, so the button under
    # message 3 can never read message 4. Bare "clients:frompost" (old buttons) has no token -> expired.
    token = (q.data or "").partition("clients:frompost:")[2]
    posts = ctx.user_data.get("renter_posts") or {}
    text = posts.pop(token, None) if token else None
    if not text:
        log.info("client-from-post expired uid=%s token=%s", uid, token or "-")
        await q.edit_message_text(
            "Nội dung này đã hết hạn. Gửi lại bài tìm nhà giúp em nhé.",
            reply_markup=menu_button_keyboard())
        return
    await _open_paste_confirm(q, ctx, uid, text, t0=t0)




def _paste_fix_picker_kb(page=0):
    fields = [
        ("name", "👤 Tên"), ("phone", "📱 SĐT"),
        ("bedrooms", "🛏️ Phòng"), ("budget", "💰 Ngân sách"),
        ("district", "📍 Khu vực"), ("move_in", "📅 Dọn vào"),
        ("urgency", "🔴 Độ gấp"), ("gender", "🚻 Giới tính"),
    ]
    per_page = 4
    visible = fields[page * per_page:(page + 1) * per_page]
    rows = [[InlineKeyboardButton(label, callback_data=f"clients:fix:{field}")]
            for field, label in visible]
    nav = []
    if page:
        nav.append(InlineKeyboardButton("⬅️", callback_data=f"clients:fixpage:{page - 1}"))
    if (page + 1) * per_page < len(fields):
        nav.append(InlineKeyboardButton("➡️ Xem thêm", callback_data=f"clients:fixpage:{page + 1}"))
    if nav:
        rows.append(nav)
    rows.append([InlineKeyboardButton("⬅️ Về bản tóm tắt", callback_data="clients:fixback")])
    return InlineKeyboardMarkup(rows)


async def client_add_start(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    pn = get_pronoun(q.from_user.id)
    # Explicit flow switch: stale listing prompts must not take a pasted lead.
    from core.utils import clear_pending_steps
    from intake.feat_intake import release_pending_steps
    await release_pending_steps(ctx, q.from_user.id, q.from_user.id)
    ctx.user_data["active_text_flow"] = "clients"
    await q.edit_message_text(
        f"{pn.capitalize()} đã có thông tin khách viết sẵn chưa ạ?\n"
        f"(vd: copy từ Zalo/chat với khách rồi gửi em)",
        reply_markup=InlineKeyboardMarkup([
            [InlineKeyboardButton("✅ Có, em gửi luôn",
                                  callback_data="clients:addmode:paste")],
            [InlineKeyboardButton("❌ Chưa, hỏi từng câu",
                                  callback_data="clients:addmode:guided")],
            [InlineKeyboardButton("⬅️ Quay lại",
                                  callback_data="clients:list:0:a:a")],
        ]))


async def client_add_mode_cb(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """callback: clients:addmode:paste | clients:addmode:guided"""
    q = update.callback_query
    await q.answer()
    uid = q.from_user.id
    pn = get_pronoun(uid)
    data = q.data
    if data == "clients:addmode:paste":
        ctx.user_data["adding_client"] = {"step": "paste"}
        await q.edit_message_text(
            f"Ok {pn} gửi thông tin khách vào đây nhé 📋\n"
            f"(vd: \"Anh Tuấn 0901234567 cần 2PN dưới 15tr ở {cities.example_district()}, "
            f"cần gấp trong tuần này\")",
            reply_markup=InlineKeyboardMarkup([[
                InlineKeyboardButton("❌ Hủy",
                                     callback_data="clients:cancel")]]))
        return
    # guided: existing step-by-step flow
    ctx.user_data["adding_client"] = {"step": "name"}
    await q.edit_message_text(
        f"Khách tên gì ạ?",
        reply_markup=InlineKeyboardMarkup([[
            InlineKeyboardButton("❌ Hủy", callback_data="clients:cancel")]]))


async def client_add_cancel(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    ctx.user_data.pop("adding_client", None)
    pn = get_pronoun(q.from_user.id)
    await q.edit_message_text(f"Nếu đổi ý, {pn} có thể thêm sau nhé 😊",
                              reply_markup=menu_button_keyboard())


def _client_urgency_kb():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("🔴 Gấp — cần trong 1 tuần",
                              callback_data="clientadd:urg:urgent")],
        [InlineKeyboardButton("🟡 Bình thường — trong 1 tháng",
                              callback_data="clientadd:urg:normal")],
        [InlineKeyboardButton("🟢 Chỉ tham khảo",
                              callback_data="clientadd:urg:low")],
        [InlineKeyboardButton("❌ Hủy", callback_data="clients:cancel")],
    ])


async def _handle_add_client(update, ctx, addc, text):
    uid = update.effective_user.id
    pn = get_pronoun(uid)
    step = addc.get("step")

    if step == "paste_fix" and addc.get("fix_text"):
        field = addc.get("fixing_field")
        parsed = addc.get("parsed") or {}
        req = parsed.get("requirements") or {}
        t = text.strip()
        if field == "name":
            if t:
                parsed["name"] = t
        elif field == "phone":
            tl = t.lower()
            if tl in ("bỏ qua", "bo qua", "skip", "chưa có", "chua co", ""):
                parsed["phone"] = ""
            else:
                phones = normalize_phone(text)
                if not phones:
                    await update.message.reply_text(
                        "SĐT này chưa đúng định dạng, gõ lại giúp em nhé?")
                    return
                parsed["phone"] = phones[0]
        elif field == "district":
            parsed_area = listing_parser.parse_query(text, read_budget=True)
            req, outside = client_rules.apply_client_area(req, text, parsed_area)
            parsed["area_outside"] = outside
            parsed["area_unknown"] = None
        elif field == "move_in":
            from broker_clients.client_request import read_move_in_answer
            answer = read_move_in_answer(text)
            if answer == "__clear__":
                req.pop("move_in_date", None)
            elif answer:
                req["move_in_date"] = answer
            else:
                await update.message.reply_text("Em chưa hiểu ngày dọn vào, gõ lại giúp em nhé (vd: 15/11, 15/11/2026)?")
                return
        elif field == "budget":
            br = listing_parser.parse_query(text, read_budget=True)
            req.pop("min_price", None)
            req.pop("max_price", None)
            if br.get("min_price"):
                req["min_price"] = br["min_price"]
            if br.get("max_price"):
                req["max_price"] = br["max_price"]
            if not br.get("min_price") and not br.get("max_price"):
                await update.message.reply_text(
                    "Em chưa hiểu ngân sách, gõ lại giúp em nhé "
                    "(vd: 8-12tr, dưới 15tr)?")
                return
        parsed["requirements"] = req
        addc["parsed"] = parsed
        addc["step"] = "paste_confirm"
        addc.pop("fixing_field", None)
        addc.pop("fix_text", None)
        await update.message.reply_text(
            _paste_confirm_text(parsed, pn),
            parse_mode="HTML",
            reply_markup=_paste_confirm_kb(parsed))
        return

    if step == "paste":
        parsed = parse_client_freetext(text)
        addc["parsed"] = parsed
        addc["step"] = "paste_confirm"
        await update.message.reply_text(
            _paste_confirm_text(parsed, pn),
            parse_mode="HTML",
            reply_markup=_paste_confirm_kb(parsed))
        return

    if step == "paste_confirm":
        # user typed instead of tapping; re-parse
        parsed = parse_client_freetext(text)
        addc["parsed"] = parsed
        await update.message.reply_text(
            _paste_confirm_text(parsed, pn),
            parse_mode="HTML",
            reply_markup=_paste_confirm_kb(parsed))
        return

    if step == "name":
        t = text.strip().lower()
        if t in ("giữ nguyên", "giu nguyen", "giữ", "giu", "ok",
                 "giữ lại") and addc.get("name"):
            name = addc["name"]
        else:
            name = text.strip()
            if not name:
                await update.message.reply_text("Tên khách là gì ạ?")
                return
            addc["name"] = name
        if addc.pop("paste_missing_name", False):
            parsed = addc.get("parsed") or {}
            parsed["name"] = name
            addc["parsed"] = parsed
            addc["step"] = "paste_confirm"
            await update.message.reply_text(
                _paste_confirm_text(parsed, pn), parse_mode="HTML",
                reply_markup=_paste_confirm_kb(parsed))
            return
        addc["step"] = "phone"
        phone_hint = f" (em có \"{addc['phone']}\"" if addc.get("phone") else ""
        await update.message.reply_text(
            f"SĐT của {name}?{phone_hint} (gõ “bỏ qua” nếu chưa có, "
            f"“giữ nguyên” để giữ)",
            reply_markup=InlineKeyboardMarkup([[
                InlineKeyboardButton("Bỏ qua",
                                     callback_data="clientadd:skipphone")]]))
        return

    if step == "phone":
        t = text.strip().lower()
        if t in ("giữ nguyên", "giu nguyen", "giữ", "giu", "ok",
                 "giữ lại") and addc.get("phone"):
            pass  # keep pre-filled
        elif t in ("bỏ qua", "bo qua", "skip", ""):
            addc["phone"] = ""
        else:
            phones = normalize_phone(text)
            if not phones:
                await update.message.reply_text(
                    "SĐT này chưa đúng định dạng, kiểm tra lại giúp em nhé?")
                return
            addc["phone"] = phones[0]
        addc["step"] = "req"
        rows = [[InlineKeyboardButton(client_rules.bedroom_choice_text(v), callback_data=f"clients:reqbed:{client_rules.bedroom_choice_text(v)}")
                 for v in client_rules.BEDROOM_OPTIONS],
                [InlineKeyboardButton("Mở form trong app", web_app=WebAppInfo(url=webapp_url("/clients")))]]
        keep_hint = " — gõ “giữ nguyên” để giữ nhu cầu đã bóc" if addc.get("requirements") else ""
        await update.message.reply_text(
            f"Khách cần tìm gì? (vd: 2PN {cities.example_district()} dưới 15tr){keep_hint}",
            reply_markup=InlineKeyboardMarkup(rows))
        return

    if step in ("req", "req_area"):
        t = text.strip().lower()
        if (t in ("giữ nguyên", "giu nguyen", "giữ", "giu", "ok", "giữ lại")
                and addc.get("requirements")):
            pass  # keep pre-filled
        else:
            req = client_rules.merge_typed_requirements(
                addc.get("requirements"), text,
                preserve_bedroom=bool(addc.get("bed_from_button")))
            addc["requirements"] = req
            addc["requirements_raw"] = text.strip()
        addc["step"] = "urgency"
        urg_hint = ""
        if addc.get("prefill_urgency"):
            urg_l = CLIENT_URGENCY_LABEL.get(addc["prefill_urgency"], "")
            urg_hint = f" (em đoán: {urg_l} — bấm nút hoặc gõ “giữ nguyên”)"
        await update.message.reply_text(
            f"Mức độ gấp của khách này thế nào ạ?{urg_hint}",
            reply_markup=_client_urgency_kb())
        return

    if step == "urgency":
        # typed fallback for the urgency buttons
        t = text.strip().lower()
        if (t in ("giữ nguyên", "giu nguyen", "giữ", "giu", "ok", "giữ lại")
                and addc.get("prefill_urgency")):
            await _finish_add_client(update.message, ctx, uid, addc,
                                     addc["prefill_urgency"], pn)
            return
        urg = {"gấp": "urgent", "gap": "urgent", "urgent": "urgent",
               "bình thường": "normal", "binh thuong": "normal",
               "normal": "normal",
               "tham khảo": "low", "tham khao": "low", "low": "low"}.get(t)
        if not urg:
            await update.message.reply_text(
                "Chọn giúp em 1 mức nhé 👇",
                reply_markup=_client_urgency_kb())
            return
        await _finish_add_client(update.message, ctx, uid, addc, urg, pn)


def _duplicate_kb(duplicates):
    overflow = len(duplicates) > 5
    visible = duplicates[:4] if overflow else duplicates[:5]
    rows = [[InlineKeyboardButton(client_rules.duplicate_client_row(client),
                                  callback_data=f"client:{client['id']}:0:a:a")]
            for client in visible]
    rows.append([InlineKeyboardButton("Vẫn tạo mới", callback_data="clientadd:urg:dup:new")])
    if overflow:
        rows.append([InlineKeyboardButton("Xem thêm", web_app=WebAppInfo(url=webapp_url("/clients")))])
    return InlineKeyboardMarkup(cap_rows(rows))


async def _finish_add_client(update_or_msg, ctx, uid, addc, urgency, pn):
    addc["urgency"] = urgency
    errors = client_rules.validate_client_fields({
        "name": addc.get("name", ""),
        "requirements_raw": addc.get("requirements_raw", ""),
    }, creating=True)
    if errors:
        addc["step"] = "req"
        send = (update_or_msg.edit_message_text if hasattr(update_or_msg, "edit_message_text")
                else update_or_msg.reply_text)
        await send(_client_field_error_message(errors[0]))
        return
    duplicates = client_rules.find_duplicate_clients(uid, addc.get("phone", ""),
                                                     addc.get("name", ""))
    if duplicates and not addc.get("duplicate_action"):
        addc["duplicate_action"] = "ask"
        send = (update_or_msg.edit_message_text if hasattr(update_or_msg, "edit_message_text")
                else update_or_msg.reply_text)
        await send(client_rules.duplicate_client_text(uid),
                   reply_markup=_duplicate_kb(duplicates))
        return
    try:
        cid = db.create_client(
            uid, name=addc.get("name", ""), phone=addc.get("phone", ""),
            requirements_raw=addc.get("requirements_raw", ""),
            requirements=addc.get("requirements") or {},
            urgency=urgency, client_source=_new_client_source(uid, update_or_msg))
    except db.FieldError as exc:
        addc["step"] = "req"
        send = (update_or_msg.edit_message_text if hasattr(update_or_msg, "edit_message_text")
                else update_or_msg.reply_text)
        await send(_client_field_error_message(exc))
        return
    ctx.user_data.pop("adding_client", None)
    db.queue_client_match_notice(uid, cid)      # PILOTBUG D (T13)
    note = client_rules.paste_note_text(addc.get("requirements") or {})
    if note:
        db.add_note(cid, note, broker_id=uid)
    urg_e = CLIENT_URGENCY_EMOJI.get(urgency, "🟡")
    text = (f"Em đã lưu khách <b>{client_html(addc.get('name'))}</b> "
            f"{urg_e} ✓\n"
            f"💰 {client_html(_client_req_summary(db.get_client(cid)))}")
    if addc.get("area_outside"):
        text += "\n" + client_html(client_rules.area_outside_text(
            addc["area_outside"], pn, saved=True))
    kb = InlineKeyboardMarkup([
        [InlineKeyboardButton("🔍 Tìm tin phù hợp",
                              callback_data=f"client:match:{cid}")],
        [InlineKeyboardButton("👀 Xem khách",
                              callback_data=f"client:{cid}:0:a:a")],
        [edit_in_app_button(cid)],
        [InlineKeyboardButton("➕ Thêm khách khác",
                              callback_data="clients:new")],
        [InlineKeyboardButton("☰ Trang chính", callback_data="menu:back")],
    ])
    send = (update_or_msg.edit_message_text
            if hasattr(update_or_msg, "edit_message_text")
            else update_or_msg.reply_text)
    await send(text, parse_mode="HTML", reply_markup=kb)
    # proactive tip: 1st client milestone (exact count only)
    try:
        from core import hints as _hints  # lazy: avoid cycle
        n = db.count_clients(uid)
        tip = _hints.tip_after_client(n, pronoun=pn)
        if tip:
            chat_id = (update_or_msg.message.chat_id
                       if hasattr(update_or_msg, "message")
                       else update_or_msg.chat_id)
            if ctx.bot:
                await ctx.bot.send_message(
                    chat_id=chat_id, text=tip,
                    reply_markup=menu_button_keyboard(), parse_mode="HTML")
    except Exception:
        pass


async def client_add_urgency_cb(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """callback: clientadd:urg:{urg} | clientadd:skipphone"""
    q = update.callback_query
    await q.answer()
    uid = q.from_user.id
    pn = get_pronoun(uid)
    addc = ctx.user_data.get("adding_client")
    if not addc:
        await q.edit_message_text("Phiên thêm khách không còn hiệu lực. Làm lại thao tác thêm khách giúp em nhé. 😊",
                                  reply_markup=menu_button_keyboard())
        return
    data = q.data
    if data.startswith("clients:reqbed:"):
        value = data.rsplit(":", 1)[-1]
        if value in {client_rules.bedroom_choice_text(v) for v in client_rules.BEDROOM_OPTIONS}:
            addc["requirements"] = client_rules.read_client_requirements(value)
            addc["bed_from_button"] = True
            addc["step"] = "req_area"
            areas = req_area_choices()
            rows = [[InlineKeyboardButton(label, callback_data=f"clients:reqarea:{code}")]
                    for label, code in areas]
            rows.append([InlineKeyboardButton("Bất kỳ khu nào", callback_data="clients:reqarea:any")])
            await q.edit_message_text("Đã chọn số phòng ngủ. Khách muốn ở khu vực nào ạ?",
                                      reply_markup=InlineKeyboardMarkup(rows))
        return
    if data.startswith("clients:reqarea:"):
        if addc.get("step") != "req_area":
            return
        code = data.rsplit(":", 1)[-1]
        label = req_area_label(code)
        if code != "any" and label is None:
            return
        req = dict(addc.get("requirements") or {})
        if code == "any":
            req.pop("district", None)
            req.pop("ward", None)
            req.pop("accepted_areas", None)
        else:
            req, outside = client_rules.apply_client_area(req, label)
            addc["area_outside"] = outside
        addc["requirements"] = req
        addc["step"] = "req"
        await q.edit_message_text("Đã lưu khu vực. Nhập ngân sách (vd: dưới 10tr) nhé.")
        return
    if data == "clientadd:urg:dup:new":
        if not addc or addc.get("duplicate_action") != "ask":
            return
        addc["duplicate_action"] = "new"
        if addc.get("parsed"):
            parsed = addc["parsed"]
            addc.update({"name": parsed.get("name", ""),
                         "phone": parsed.get("phone", ""),
                         "requirements_raw": parsed.get("requirements_raw", ""),
                         "requirements": parsed.get("requirements") or {}})
        await _finish_add_client(q, ctx, uid, addc, addc.get("urgency") or "normal", pn)
        return
    if data == "clientadd:skipphone":
        addc["phone"] = ""
        addc["step"] = "req"
        await q.edit_message_text(
            f"Khách cần tìm gì? (vd: 2PN {cities.example_district()} dưới 15tr)")
        return
    urg = data.split(":")[-1]
    if urg not in ("urgent", "normal", "low"):
        return
    await _finish_add_client(q, ctx, uid, addc, urg, pn)


async def client_paste_confirm_cb(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """callback: clients:pasteok | clients:pastefix | clients:fixback (timing log only)."""
    t0 = time.time()
    q = update.callback_query
    try:
        return await _client_paste_confirm_impl(update, ctx)
    finally:
        log.info("client-paste-confirm timing uid=%s data=%s total_ms=%s",
                 getattr(q.from_user, "id", None), q.data, int((time.time() - t0) * 1000))


async def _client_paste_confirm_impl(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    uid = q.from_user.id
    pn = get_pronoun(uid)
    addc = ctx.user_data.get("adding_client")
    if not addc or addc.get("step") not in ("paste_confirm", "paste_fix"):
        await q.edit_message_text("Phiên thêm khách không còn hiệu lực. Làm lại thao tác thêm khách giúp em nhé. 😊",
                                  reply_markup=menu_button_keyboard())
        return
    parsed = addc.get("parsed") or {}
    data = q.data

    if data == "clients:pastefix":
        addc["step"] = "paste_fix"
        await q.edit_message_text(
            "Chỗ nào chưa đúng? 👇",
            reply_markup=_paste_fix_picker_kb())
        return

    if data.startswith("clients:pastearea:"):
        # Khanh 17/11 (f): the broker names the district of the place the bot did not know.
        from geo import locations
        try:
            district = list(locations.OLD_DISTRICTS)[int(data.rsplit(":", 1)[1])]
        except (ValueError, IndexError):
            district = None
        if district and parsed.get("area_unknown"):
            req = parsed.setdefault("requirements", {})
            areas = list(req.get("accepted_areas") or [x for x in (req.get("district"),) if x])
            if district not in areas:
                areas.append(district)
            req.pop("district", None)
            req["accepted_areas"] = areas
            parsed["area_unknown"] = None
        await q.edit_message_text(
            _paste_confirm_text(parsed, pn),
            parse_mode="HTML",
            reply_markup=_paste_confirm_kb(parsed))
        return

    if data == "clients:fixback":
        addc["step"] = "paste_confirm"
        addc.pop("fixing_field", None)
        await q.edit_message_text(
            _paste_confirm_text(parsed, pn),
            parse_mode="HTML",
            reply_markup=_paste_confirm_kb(parsed))
        return

    if data in ("clients:pasteok", "clients:pasteapp"):
        if data == "clients:pasteapp":
            addc["open_app"] = True
        if not (parsed.get("name") or "").strip():
            addc["step"] = "name"
            addc["paste_missing_name"] = True
            await q.edit_message_text("Tên khách là gì ạ?")
            return
        errors = client_rules.validate_client_fields({
            "name": parsed.get("name", ""),
            "requirements_raw": parsed.get("requirements_raw", ""),
        }, creating=True)
        if errors:
            await q.message.reply_text(_client_field_error_message(errors[0], uid))
            return
        duplicates = client_rules.find_duplicate_clients(uid, parsed.get("phone", ""),
                                                         parsed.get("name", ""))
        if duplicates and not addc.get("duplicate_action"):
            addc["duplicate_action"] = "ask"
            await q.edit_message_text(client_rules.duplicate_client_text(uid),
                                      reply_markup=_duplicate_kb(duplicates))
            return
        # Save the client, then ask for extra requirements before matching.
        try:
            cid = db.create_client(
                uid, name=parsed.get("name", ""), phone=parsed.get("phone", ""),
                requirements_raw=parsed.get("requirements_raw", ""),
                requirements=parsed.get("requirements") or {},
                urgency=parsed.get("urgency") or "normal",
                language=parsed.get("language"), client_source=_new_client_source(uid, q))
        except db.FieldError as exc:
            addc["step"] = "paste_confirm"
            await q.message.reply_text(_client_field_error_message(exc, uid))
            return
        ctx.user_data.pop("adding_client", None)
        db.queue_client_match_notice(uid, cid)      # PILOTBUG D (T13)
        # CLIENTREAD: contact, buildings, stay range and soft needs go to the client note (same as the web).
        note = client_rules.paste_note_text(parsed.get("requirements") or {})
        if note:
            db.add_note(cid, note, broker_id=uid)
        c = db.get_client(cid)
        ctx.user_data["client_extra_req"] = {"client_id": cid}
        rows = [[InlineKeyboardButton(
            "➡️ Bỏ qua, tìm luôn",
            callback_data=f"clients:extrareq:skip:{cid}")]]
        app_first = addc.get("open_app")
        if app_first:
            rows.insert(0, [edit_in_app_button(cid)])
        else:
            rows.append([edit_in_app_button(cid)])
        await q.edit_message_text(
            (f"Đã lưu khách <b>{client_html(c.get('name') or 'mới')}</b> ✓\n\n"
             + (f"{pn.capitalize()} bấm “{EDIT_IN_APP_LABEL}” để sửa thông tin khách.\n\n"
                if app_first else "")
             + (client_html(client_rules.area_outside_text(parsed["area_outside"], pn, saved=True)) + "\n\n"
                if parsed.get("area_outside") else "")
             + "Khách có yêu cầu đặc biệt gì thêm không ạ?\n"
             + "(vd: “cần view biển”, “không chung chủ”, "
             + "“có chỗ để ô tô”)") ,
            parse_mode="HTML",
            reply_markup=InlineKeyboardMarkup(rows))
        return


async def client_extrareq_skip_cb(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """callback: clients:extrareq:skip:<client_id> — skip extra requirements."""
    q = update.callback_query
    await q.answer()
    uid = q.from_user.id
    pn = get_pronoun(uid)
    er = ctx.user_data.pop("client_extra_req", None)
    # client ids look like "cli:<hex>" — rejoin everything after the prefix
    cid = ":".join(q.data.split(":")[3:])
    if not er or er.get("client_id") != cid:
        await q.edit_message_text("Thao tác này không còn hiệu lực. Làm lại giúp em nhé. 😊",
                                  reply_markup=menu_button_keyboard())
        return
    c = await require_owned_client(q, ctx, uid, cid, "client_extra_req")
    if not c:
        return
    await _show_match_results(q, ctx, uid, cid, c, pn, limit=8)


async def client_extrareq_pending_cb(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """callback: clients:extrareq:more:<token> | clients:extrareq:new:<token> (BTNBIND G2)."""
    q = update.callback_query
    await q.answer()
    uid = q.from_user.id
    parts = (q.data or "").split(":", 3)
    kind, token = (parts[2], parts[3]) if len(parts) == 4 else ("", "")
    text = (ctx.user_data.get("extra_req_pending") or {}).pop(token, None)
    if not text:
        await q.edit_message_text("Nội dung này không còn nữa, gửi lại giúp em nhé.",
                                  reply_markup=menu_button_keyboard())
        return
    if kind == "more":
        er = ctx.user_data.get("client_extra_req")
        if not er:
            await q.edit_message_text("Thao tác này không còn hiệu lực. Làm lại giúp em nhé. 😊",
                                      reply_markup=menu_button_keyboard())
            return
        await _handle_extra_req(update, ctx, er, text, trusted=True)
        return
    # "new": the previous client stays saved; this message runs the normal paste flow.
    ctx.user_data.pop("client_extra_req", None)
    await _open_paste_confirm(q, ctx, uid, text)


async def _handle_extra_req(update, ctx, er, text, *, trusted=False):
    """Text handler for the extra-requirements step (after paste confirm).

    Parses typed requirements, merges structured filters into the client,
    then runs the inventory match with highlight keywords.

    BTNBIND G2: a message the intake classifier takes for a NEW renter request is not appended
    to the previous client; the broker is asked first (trusted=True skips the check, used by the
    "extra for <name>" button).
    """
    uid = update.effective_user.id
    pn = get_pronoun(uid)
    cid = er.get("client_id")
    msg = update.message or update.callback_query.message
    c = await require_owned_client(msg, ctx, uid, cid,
                                   "client_extra_req")
    if not c:
        return
    if not trusted and listing_parser.intake_verdict(text)[0] == "renter_request":
        token = secrets.token_hex(4)
        pend = ctx.user_data.setdefault("extra_req_pending", {})
        pend[token] = text
        ctx.user_data["extra_req_pending"] = dict(list(pend.items())[-8:])
        log.info("extra-req looks like new client uid=%s cid=%s token=%s", uid, cid, token)
        name = c.get("name") or "vừa lưu"
        await msg.reply_text(
            f"Tin này giống một khách mới. {pn.capitalize()} muốn thêm nó làm yêu cầu cho khách "
            f"{name}, hay lưu thành khách mới ạ?",
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("Yêu cầu thêm cho khách này",
                                      callback_data=f"clients:extrareq:more:{token}")],
                [InlineKeyboardButton("Khách mới", callback_data=f"clients:extrareq:new:{token}")]]))
        return
    req = listing_parser.parse_query(text, read_budget=True)
    hls = listing_parser.parse_highlights(text)
    updates = {}
    # only fill in blanks — never overwrite what the broker confirmed
    if req.get("bedrooms") is not None and c.get("bedrooms") is None:
        updates["bedrooms"] = req["bedrooms"]
    if req.get("min_price") and not c.get("budget_min"):
        updates["budget_min"] = req["min_price"]
    if req.get("max_price") and not c.get("budget_max"):
        updates["budget_max"] = req["max_price"]
    if req.get("district") and not c.get("district"):
        updates["district"] = req["district"]
    if req.get("property_type") and not c.get("property_type"):
        updates["property_type"] = req["property_type"]
    if req.get("building_name"):
        # building isn't a client column; keep it in the raw text + keywords
        pass
    new_raw = ((c.get("requirements_raw") or "") + "\n+ " + text.strip()
               ).strip()
    updates["requirements_raw"] = new_raw
    try:
        db.update_client(cid, broker_id=uid, **updates)
    except db.FieldError as exc:
        await msg.reply_text(_client_field_error_message(exc, uid))
        return
    db.queue_client_match_notice(uid, cid)      # PILOTBUG D (T13)
    extra_keywords = list(hls) if hls else [text.strip()]
    ctx.user_data.pop("client_extra_req", None)
    c = db.get_client(cid, broker_id=uid)

    async def _deliver(t, kb):
        await msg.reply_text(t, parse_mode="HTML", reply_markup=kb)

    await _run_match_and_show(ctx, uid, cid, c, pn, 8, extra_keywords,
                              _deliver)


async def _bedroom_picker(q, addc):
    req = addc.setdefault("parsed", {}).setdefault("requirements", {})
    choices = client_rules.client_bedroom_choices(req)
    rows = []
    for index, value in enumerate(client_rules.BEDROOM_OPTIONS):
        label = client_rules.bedroom_choice_text(value)
        if value in choices:
            label = "✓ " + label
        rows.append([InlineKeyboardButton(label, callback_data=f"clients:bedpick:{index}")])
    rows.append([InlineKeyboardButton("✅ Xong", callback_data="clients:bedpick:done")])
    await q.edit_message_text(
        "Khách cần mấy phòng ngủ ạ? Chọn một hoặc nhiều 🛏️\n"
        f"Đang chọn: {_fmt_bedrooms(req)}",
        reply_markup=InlineKeyboardMarkup(rows))


async def client_bedroom_picker_cb(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    addc = ctx.user_data.get("adding_client")
    if not addc:
        return
    req = addc.setdefault("parsed", {}).setdefault("requirements", {})
    if q.data.endswith(":done"):
        addc["step"] = "paste_confirm"
        await q.edit_message_text(_paste_confirm_text(addc["parsed"], get_pronoun(q.from_user.id)),
                                  parse_mode="HTML", reply_markup=_paste_confirm_kb(addc["parsed"]))
        return
    index = int(q.data.rsplit(":", 1)[-1])
    choices = client_rules.toggle_bedroom_choice(
        client_rules.client_bedroom_choices(req), client_rules.BEDROOM_OPTIONS[index])
    req.update(client_rules.bedroom_choice_fields(choices, req))
    await _bedroom_picker(q, addc)


async def client_paste_fix_cb(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """callback: clients:fix:<field> — show fix options for one field."""
    q = update.callback_query
    await q.answer()
    uid = q.from_user.id
    addc = ctx.user_data.get("adding_client")
    if not addc or addc.get("step") not in ("paste_confirm", "paste_fix"):
        await q.edit_message_text("Phiên thêm khách không còn hiệu lực. Làm lại thao tác thêm khách giúp em nhé. 😊",
                                  reply_markup=menu_button_keyboard())
        return
    field = q.data.split(":")[-1]
    addc["step"] = "paste_fix"
    addc["fixing_field"] = field
    if field in ("bedrooms", "budget"):
        if field == "bedrooms":
            await _bedroom_picker(q, addc)
        else:
            await _paste_choice_page(q, field, 0)
        return
    back_kb = InlineKeyboardMarkup([[
        InlineKeyboardButton("⬅️ Quay lại", callback_data="clients:pastefix")]])

    if field == "name":
        addc["fix_text"] = True
        await q.edit_message_text(
            "Gõ tên đúng của khách vào đây nhé 👇",
            reply_markup=back_kb)
        return
    if field == "phone":
        addc["fix_text"] = True
        await q.edit_message_text(
            "Gõ SĐT đúng của khách vào đây nhé 👇\n(gõ “bỏ qua” nếu chưa có)",
            reply_markup=back_kb)
        return
    if field == "district":
        addc["fix_text"] = True
        await q.edit_message_text(
            f"Khách muốn ở khu vực nào ạ? (vd: {cities.example_district()})\n"
            "Gõ vào đây nhé 👇",
            reply_markup=back_kb)
        return
    if field == "move_in":
        addc["fix_text"] = True
        await q.edit_message_text(
            "Khách dọn vào ngày nào ạ? (vd: 15/11, 15/11/2026)\n"
            "Gõ “xóa” để bỏ. Gõ vào đây nhé 👇",
            reply_markup=back_kb)
        return
    addc["fix_text"] = False

    if field == "bedrooms":
        rows = [
            [InlineKeyboardButton("Studio", callback_data="clients:fixval:bedrooms:0"),
             InlineKeyboardButton("1PN", callback_data="clients:fixval:bedrooms:1"),
             InlineKeyboardButton("2PN", callback_data="clients:fixval:bedrooms:2")],
            [InlineKeyboardButton("3PN", callback_data="clients:fixval:bedrooms:3"),
             InlineKeyboardButton("4PN", callback_data="clients:fixval:bedrooms:4"),
             InlineKeyboardButton("5PN+", callback_data="clients:fixval:bedrooms:5")],
            [InlineKeyboardButton("❌ Bỏ chọn", callback_data="clients:fixval:bedrooms:none")],
            [InlineKeyboardButton("⬅️ Quay lại", callback_data="clients:pastefix")],
        ]
        kb = InlineKeyboardMarkup(
            cap_rows(rows, more_url=webapp_url("/clients"), keep_tail=2))
        await q.edit_message_text("Khách cần mấy phòng ngủ ạ? 🛏️",
                                  reply_markup=kb)
        return
    if field == "budget":
        rows = [
            [InlineKeyboardButton("Dưới 5tr", callback_data="clients:fixval:budget:5"),
             InlineKeyboardButton("Dưới 10tr", callback_data="clients:fixval:budget:10")],
            [InlineKeyboardButton("Dưới 15tr", callback_data="clients:fixval:budget:15"),
             InlineKeyboardButton("Dưới 20tr", callback_data="clients:fixval:budget:20")],
            [InlineKeyboardButton("Dưới 30tr", callback_data="clients:fixval:budget:30"),
             InlineKeyboardButton("Trên 30tr", callback_data="clients:fixval:budget:min30")],
            [InlineKeyboardButton("✏️ Tự nhập (ví dụ: 8-12tr)",
                                  callback_data="clients:fixval:budget:custom")],
            [InlineKeyboardButton("❌ Bỏ chọn", callback_data="clients:fixval:budget:none")],
            [InlineKeyboardButton("⬅️ Quay lại", callback_data="clients:pastefix")],
        ]
        kb = InlineKeyboardMarkup(
            cap_rows(rows, more_url=webapp_url("/clients"), keep_tail=2))
        await q.edit_message_text("Ngân sách của khách khoảng bao nhiêu ạ? 💰",
                                  reply_markup=kb)
        return
    if field == "urgency":
        kb = InlineKeyboardMarkup([
            [InlineKeyboardButton("🔴 Gấp — cần trong 1 tuần",
                                  callback_data="clients:fixval:urgency:urgent")],
            [InlineKeyboardButton("🟡 Bình thường — trong 1 tháng",
                                  callback_data="clients:fixval:urgency:normal")],
            [InlineKeyboardButton("🟢 Chỉ tham khảo",
                                  callback_data="clients:fixval:urgency:low")],
            [InlineKeyboardButton("⬅️ Quay lại", callback_data="clients:pastefix")],
        ])
        await q.edit_message_text("Khách cần tìm nhà gấp đến mức nào ạ? ⏰",
                                  reply_markup=kb)
        return
    if field == "gender":
        rows = [[InlineKeyboardButton("Nam", callback_data="clients:fixval:gender:male"),
                 InlineKeyboardButton("Nữ", callback_data="clients:fixval:gender:female")],
                [InlineKeyboardButton("Chưa rõ", callback_data="clients:fixval:gender:none")],
                [InlineKeyboardButton("⬅️ Quay lại", callback_data="clients:pastefix")]]
        await q.edit_message_text("Giới tính của khách:", reply_markup=InlineKeyboardMarkup(rows))
        return
    # unknown field — back to picker
    await q.edit_message_text("Chỗ nào chưa đúng? 👇",
                              reply_markup=_paste_fix_picker_kb())


async def client_paste_fixval_cb(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """callback: clients:fixval:<field>:<value> — apply a picked fix."""
    q = update.callback_query
    await q.answer()
    uid = q.from_user.id
    addc = ctx.user_data.get("adding_client")
    if not addc or addc.get("step") != "paste_fix":
        await q.edit_message_text("Phiên thêm khách không còn hiệu lực. Làm lại thao tác thêm khách giúp em nhé. 😊",
                                  reply_markup=menu_button_keyboard())
        return
    parts = q.data.split(":")
    field, value = parts[2], parts[3]
    parsed = addc.get("parsed") or {}
    req = parsed.get("requirements") or {}

    if field == "bedrooms":
        if value == "none":
            req.pop("bedrooms", None)
        else:
            req["bedrooms"] = float(value)
    elif field == "budget":
        req.pop("min_price", None)
        req.pop("max_price", None)
        if value == "custom":
            addc["fix_text"] = True
            addc["fixing_field"] = "budget"
            await q.edit_message_text(
                "Nhập ngân sách vào đây nhé (vd: 8-12tr, dưới 15tr) 👇",
                reply_markup=InlineKeyboardMarkup([[
                    InlineKeyboardButton("⬅️ Quay lại",
                                         callback_data="clients:pastefix")]]))
            return
        elif value == "min30":
            req["min_price"] = 30_000_000.0
        elif value != "none":
            req["max_price"] = float(value) * 1_000_000
    elif field == "urgency":
        parsed["urgency"] = value

    if field == "gender":
        if value == "none":
            req.pop("gender", None)
        else:
            req["gender"] = value
    parsed["requirements"] = req
    addc["parsed"] = parsed
    addc["step"] = "paste_confirm"
    addc.pop("fixing_field", None)
    # back to summary for re-confirmation
    await q.edit_message_text(
        _paste_confirm_text(parsed, get_pronoun(uid)),
        parse_mode="HTML",
        reply_markup=_paste_confirm_kb(parsed))


# ---- client detail ----

def _client_detail_text(c, pn):
    urg_e = CLIENT_URGENCY_EMOJI.get(c.get("urgency") or "normal", "🟡")
    urg_l = CLIENT_URGENCY_LABEL.get(c.get("urgency") or "normal", "Bình thường")
    st_e = CLIENT_STATUS_EMOJI.get(c.get("status") or "new", "🆕")
    st_l = CLIENT_STATUS_LABEL.get(c.get("status") or "new", "mới")
    lines = [
        f"👤 <b>{client_html(c.get('name') or '(chưa có tên)')}</b> {urg_e}",
        f"📱 SĐT: {client_html(c.get('phone') or 'chưa có')}",
        f"💰 Nhu cầu: {client_html(_client_req_summary(c))}",
    ]
    if c.get("language"):
        lines.append(f"🌐 Ngôn ngữ: {CLIENT_LANGUAGE_LABELS.get(c['language'], c['language'])}")
    if c.get("gender"):
        lines.insert(2, f"🚻 Giới tính: {client_rules.gender_label(c.get('gender'))}")
    if c.get("requirements_raw"):
        lines.append(f"   <i>“{client_html(c['requirements_raw'])}”</i>")
    lines.append(f"⏰ Mức gấp: {urg_e} {urg_l}")
    lines.append(f"📌 Trạng thái: {st_e} {st_l}")
    if c.get("notes"):
        lines.append(f"📝 Ghi chú:\n{client_html(c['notes'])}")
    from db import viewings as viewing_rules
    n_viewed = len(viewing_rules.seen_listing_ids(c))
    if n_viewed:
        lines.append(f"🏠 Đã gửi hoặc đã xem: {n_viewed} tin")
    viewings = db.client_viewings(c["id"], broker_id=c.get("broker_id"))
    upcoming = [(v, viewing_rules.viewing_state(v)) for v in viewings]
    upcoming = [(v, state) for v, state in upcoming
                if state in ("scheduled", "pending")]
    if upcoming:
        lines.append("📅 Lịch sắp tới: " + ", ".join(
            f"{viewing_rules.status_label(state)}"
            for _v, state in upcoming[:3]))
    return "\n".join(lines)




def _client_detail_kb(c, page, s, u_):
    cid = c["id"]
    if c.get("status") == "cancelled":
        return InlineKeyboardMarkup([
            [InlineKeyboardButton("Mở lại khách", callback_data=f"client:delconfirm:{cid}:reopen")],
            [InlineKeyboardButton("⬅️ Danh sách", callback_data=f"clients:list:{page}:{s}:{u_}")],
        ])
    rows = [
        [InlineKeyboardButton("🏠 Gợi ý tin", callback_data=f"client:match:{cid}"),
         InlineKeyboardButton("📤 Gửi tin cho khách", callback_data=f"send2client:start:{cid}")],
        # APPLINK1 (b): "Sửa trong app" on the card (was Thêm thao tác -> Sửa); the 6-button cap
        # moves "Mẫu tin nhắn" into Thêm thao tác, in place of the chat field editor.
        [InlineKeyboardButton("📅 Đặt lịch xem", callback_data=f"vw:c:{cid}"),
         edit_in_app_button(cid)],
        [InlineKeyboardButton("➕ Thêm thao tác", callback_data=f"client:more:{cid}")],
        [InlineKeyboardButton("⬅️ Danh sách", callback_data=f"clients:list:{page}:{s}:{u_}")],
    ]
    return InlineKeyboardMarkup(rows)


def _client_more_kb(c, page=0, s="a", u_="a"):
    cid = c["id"]
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("📢 Yêu cầu đã đăng", callback_data=f"client:reqs:{cid}")],
        [InlineKeyboardButton("🔄 Cập nhật trạng thái", callback_data=f"client:status:{cid}")],
        [InlineKeyboardButton("💬 Mẫu tin nhắn", callback_data=f"tpl:list:{cid}")],
        [InlineKeyboardButton("🗑 Xóa khách", callback_data=f"client:delete:{cid}")],
        [InlineKeyboardButton("📝 Thêm ghi chú", callback_data=f"client:note:{cid}")],
        [InlineKeyboardButton("⬅️ Về thẻ khách", callback_data=f"client:{cid}:{page}:{s}:{u_}")],
    ])


async def client_more_actions(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    cid = q.data[len("client:more:"):]
    c = await require_owned_client(q, ctx, q.from_user.id, cid)
    if c:
        await q.edit_message_text(_client_detail_text(c, get_pronoun(q.from_user.id)),
                                  parse_mode="HTML", reply_markup=_client_more_kb(c))


async def show_client_detail(update: Update, ctx: ContextTypes.DEFAULT_TYPE,
                             client_id=None, page=0, s="a", u_="a"):
    q = update.callback_query
    await q.answer()
    uid = q.from_user.id
    pn = get_pronoun(uid)
    if client_id is None:
        client_id, rest = parse_client_cb(q.data, "client")
        if len(rest) >= 3:
            page, s, u_ = int(rest[0]), rest[1], rest[2]
    c = await require_owned_client(q, ctx, uid, client_id)
    if not c:
        return
    await q.edit_message_text(_client_detail_text(c, pn), parse_mode="HTML",
                              reply_markup=_client_detail_kb(c, page, s, u_))


# ---- add note ----

async def client_note_prompt(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    uid = q.from_user.id
    client_id, _ = parse_client_cb(q.data, "client:note")
    c = await require_owned_client(q, ctx, uid, client_id, "adding_note")
    if not c:
        return
    from core.utils import clear_pending_steps
    from intake.feat_intake import release_pending_steps
    await release_pending_steps(ctx, uid, uid)
    ctx.user_data["active_text_flow"] = "clients"
    ctx.user_data["adding_note"] = {"client_id": client_id}
    await q.edit_message_text(
        f"Ghi chú cho <b>{client_html(c.get('name'))}</b>:\n"
        "(vd: khách thích view biển, không thích tầng thấp)",
        parse_mode="HTML",
        reply_markup=InlineKeyboardMarkup([[
            InlineKeyboardButton("❌ Hủy",
                                 callback_data=f"client:{client_id}:0:a:a")]]))


async def _handle_add_note(update, ctx, addn, text):
    uid = update.effective_user.id
    pn = get_pronoun(uid)
    t = text.strip()
    c = await require_owned_client(update.message, ctx, uid,
                                   addn.get("client_id"), "adding_note")
    if not c:
        return
    if t.lower() in ("hủy", "huy", "cancel"):
        ctx.user_data.pop("adding_note", None)
        await update.message.reply_text(
            _client_detail_text(c, pn), parse_mode="HTML",
            reply_markup=_client_detail_kb(c, 0, "a", "a"))
        return
    if not t:
        await update.message.reply_text("Nhập nội dung ghi chú giúp em nhé.")
        return
    errors = client_rules.validate_client_fields({"notes": t}, creating=False)
    if errors:
        await update.message.reply_text(_client_field_error_message(errors[0], uid))
        return
    db.add_note(addn["client_id"], t, broker_id=uid)
    ctx.user_data.pop("adding_note", None)
    c = db.get_client(addn["client_id"], broker_id=uid)
    await update.message.reply_text(
        f"Đã lưu ghi chú ✓\n\n{_client_detail_text(c, pn)}",
        parse_mode="HTML",
        reply_markup=_client_detail_kb(c, 0, "a", "a"))


# ---- change status ----



async def client_status_picker(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    uid = q.from_user.id
    client_id, rest = parse_client_cb(q.data, "client:status")
    c = await require_owned_client(q, ctx, uid, client_id)
    if not c:
        return
    page = int(rest[1]) if len(rest) >= 2 and rest[0] == "p" and rest[1].isdigit() else 0
    statuses = list(client_rules._WRITABLE_STATUSES)
    per_page = 3
    visible = statuses[page * per_page:(page + 1) * per_page]
    rows = [[InlineKeyboardButton(
        f"{'● ' if c.get('status') == st else ''}{CLIENT_STATUS_EMOJI[st]} {CLIENT_STATUS_LABEL[st]}",
        callback_data=f"client:setstatus:{client_id}:{st}")] for st in visible]
    nav = []
    if page:
        nav.append(InlineKeyboardButton("⬅️", callback_data=f"client:status:{client_id}:p:{page - 1}"))
    if (page + 1) * per_page < len(statuses):
        nav.append(InlineKeyboardButton("➡️ Xem thêm", callback_data=f"client:status:{client_id}:p:{page + 1}"))
    if nav:
        rows.append(nav)
    rows.append([InlineKeyboardButton("⬅️ Quay lại", callback_data=f"client:{client_id}:0:a:a")])
    await q.edit_message_text("Đổi trạng thái khách:", reply_markup=InlineKeyboardMarkup(rows))


async def client_set_status(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    uid = q.from_user.id
    pn = get_pronoun(uid)
    client_id, rest = parse_client_cb(q.data, "client:setstatus")
    new_status = rest[0] if rest else "new"
    c = await require_owned_client(q, ctx, uid, client_id)
    if not c:
        return
    result = client_rules.set_client_status(uid, client_id, new_status)
    if not result["ok"]:
        await q.edit_message_text(result.get("text_vi", "Trạng thái này không còn dùng được."),
                                  reply_markup=menu_button_keyboard())
        return
    c = db.get_client(client_id, broker_id=uid)
    st_e = CLIENT_STATUS_EMOJI.get(new_status, "•")
    st_l = CLIENT_STATUS_LABEL.get(new_status, new_status)
    await q.edit_message_text(
        f"Đã đổi trạng thái thành {st_e} {st_l} ✓\n\n"
        f"{_client_detail_text(c, pn)}",
        parse_mode="HTML",
        reply_markup=_client_detail_kb(c, 0, "a", "a"))
    # Auto-prompt for commission on contracted/rented.
    if result["ask_commission"]:
        try:
            from broker_clients import feat_deals
            await feat_deals.prompt_commission_for_client(
                uid, client_id, ctx, new_status)
        except Exception:
            log.exception("commission auto-prompt failed")


# ---- edit client ----



async def client_edit_picker(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    uid = q.from_user.id
    client_id, rest = parse_client_cb(q.data, "client:edit")
    c = await require_owned_client(q, ctx, uid, client_id, "editing_client")
    if not c:
        return
    if rest[:1] == ["need"]:
        # PRODFIX 19/11 viec 5: "Nới tiêu chí" on the no-match screen goes straight to the need step (the mini app
        # opens Sửa nhu cầu); it used to reuse the generic picker "Sửa thông tin gì?", a label/behaviour mismatch.
        return await _edit_field_prompt(q, ctx, uid, client_id, c, "requirements")
    page =int(rest[1]) if len(rest) >= 2 and rest[0] == "p" and rest[1].isdigit() else 0
    per_page = 3
    fields = CLIENT_EDIT_FIELDS[page * per_page:(page + 1) * per_page]
    rows = [[InlineKeyboardButton(label,
                                  callback_data=f"client:editfield:{client_id}:{field}")]
            for field, label in fields]
    nav = []
    if page:
        nav.append(InlineKeyboardButton("⬅️", callback_data=f"client:edit:{client_id}:p:{page - 1}"))
    if (page + 1) * per_page < len(CLIENT_EDIT_FIELDS):
        nav.append(InlineKeyboardButton("➡️ Xem thêm", callback_data=f"client:edit:{client_id}:p:{page + 1}"))
    if nav:
        rows.append(nav)
    rows.append([InlineKeyboardButton("⬅️ Quay lại", callback_data=f"client:{client_id}:0:a:a")])
    await q.edit_message_text("Sửa thông tin gì?", reply_markup=InlineKeyboardMarkup(rows))


async def client_edit_field(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    uid = q.from_user.id
    client_id, rest = parse_client_cb(q.data, "client:editfield")
    field = rest[0] if rest else ""
    c = await require_owned_client(q, ctx, uid, client_id, "editing_client")
    if not c:
        return
    return await _edit_field_prompt(q, ctx, uid, client_id, c, field)


async def _edit_field_prompt(q, ctx, uid, client_id, c, field):
    if field == "urgency":
        kb = [
            [InlineKeyboardButton(
                f"{CLIENT_URGENCY_EMOJI[u]} {CLIENT_URGENCY_LABEL[u]}",
                callback_data=f"client:seturg:{client_id}:{u}")]
            for u in ("urgent", "normal", "low")
        ]
        kb.append([InlineKeyboardButton(
            "⬅️ Quay lại", callback_data=f"client:edit:{client_id}")])
        await q.edit_message_text("Chọn mức độ gấp:",
                                  reply_markup=InlineKeyboardMarkup(kb))
        return
    if field == "gender":
        rows = [[InlineKeyboardButton("Nam", callback_data=f"client:setgender:{client_id}:male"),
                 InlineKeyboardButton("Nữ", callback_data=f"client:setgender:{client_id}:female")],
                [InlineKeyboardButton("Chưa rõ", callback_data=f"client:setgender:{client_id}:none")],
                [InlineKeyboardButton("⬅️ Quay lại", callback_data=f"client:edit:{client_id}")]]
        await q.edit_message_text("Chọn giới tính:", reply_markup=InlineKeyboardMarkup(rows))
        return
    prompts = {
        "name": (f"Tên hiện tại: {client_html(c.get('name') or 'chưa có')}. "
                 "Tên mới là gì?"),
        "phone": (f"SĐT hiện tại: {client_html(c.get('phone') or 'chưa có')}. "
                  "SĐT mới là gì? (gõ “xóa” để bỏ)"),
        "requirements": ("Nhu cầu hiện tại: "
                         f"{_client_req_summary(c)}. Nhập nhu cầu mới "
                         f"(vd: 2PN {cities.example_district()} dưới 15tr):"),
        "move_in_date": "Ngày dọn vào mới là ngày nào? (YYYY-MM-DD, hoặc gõ “xóa” để bỏ)",
        "pets": "Khách có yêu cầu gì về thú cưng? (gõ “xóa” để bỏ)",
        "lease_months": "Thời hạn thuê bao nhiêu tháng? (gõ “xóa” để bỏ)",
    }
    from core.utils import clear_pending_steps
    from intake.feat_intake import release_pending_steps
    await release_pending_steps(ctx, uid, uid)
    ctx.user_data["active_text_flow"] = "clients"
    ctx.user_data["editing_client"] = {"client_id": client_id, "field": field}
    await q.edit_message_text(
        prompts.get(field, "Nhập giá trị mới:"),
        reply_markup=InlineKeyboardMarkup([[
            InlineKeyboardButton("❌ Hủy",
                                 callback_data=f"client:{client_id}:0:a:a")]]))


async def client_set_urgency(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    uid = q.from_user.id
    pn = get_pronoun(uid)
    client_id, rest = parse_client_cb(q.data, "client:seturg")
    urg = rest[0] if rest else "normal"
    c = await require_owned_client(q, ctx, uid, client_id)
    if not c:
        return
    db.update_client(client_id, broker_id=uid, urgency=urg)
    c = db.get_client(client_id, broker_id=uid)
    await q.edit_message_text(
        f"Đã đổi mức gấp ✓\n\n{_client_detail_text(c, pn)}",
        parse_mode="HTML",
        reply_markup=_client_detail_kb(c, 0, "a", "a"))


async def client_set_gender(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    uid = q.from_user.id
    client_id, rest = parse_client_cb(q.data, "client:setgender")
    value = rest[0] if rest else "none"
    if value not in ("male", "female", "none"):
        await q.answer("Lựa chọn này không còn dùng được.", show_alert=True)
        return
    c = await require_owned_client(q, ctx, uid, client_id)
    if not c:
        return
    db.update_client(client_id, broker_id=uid, gender=None if value == "none" else value)
    c = db.get_client(client_id, broker_id=uid)
    await q.edit_message_text("Đã đổi giới tính ✓\n\n" + _client_detail_text(c, get_pronoun(uid)), parse_mode="HTML", reply_markup=_client_detail_kb(c, 0, "a", "a"))


async def _handle_edit_client(update, ctx, ced, text):
    uid = update.effective_user.id
    pn = get_pronoun(uid)
    client_id, field = ced["client_id"], ced["field"]
    t = text.strip()
    c = await require_owned_client(update.message, ctx, uid, client_id,
                                   "editing_client")
    if not c:
        return
    if t.lower() in ("hủy", "huy", "cancel"):
        ctx.user_data.pop("editing_client", None)
        await update.message.reply_text(
            _client_detail_text(c, pn), parse_mode="HTML",
            reply_markup=_client_detail_kb(c, 0, "a", "a"))
        return
    if field == "name":
        if not t:
            await update.message.reply_text("Tên khách là gì ạ?")
            return
        errors = client_rules.validate_client_fields({"name": t}, creating=False)
        if errors:
            await update.message.reply_text(_client_field_error_message(errors[0], uid))
            return
        db.update_client(client_id, broker_id=uid, name=t)
    elif field == "phone":
        if t.lower() in ("xóa", "xoa", "delete", ""):
            db.update_client(client_id, broker_id=uid, phone="")
        else:
            phones = normalize_phone(t)
            if not phones:
                await update.message.reply_text(
                    "SĐT này chưa đúng định dạng, kiểm tra lại giúp em nhé?")
                return
            db.update_client(client_id, broker_id=uid, phone=phones[0])
    elif field == "requirements":
        req = client_rules.merge_requirements(uid, client_id, t)
        try:
            db.update_client(client_id, broker_id=uid, requirements_raw=t,
                             requirements=req)
        except db.FieldError as exc:
            await update.message.reply_text(_client_field_error_message(exc, uid))
            return
    elif field in ("move_in_date", "pets", "lease_months"):
        value = None if t.lower() in ("xóa", "xoa", "delete", "") else t
        if field == "lease_months" and value is not None:
            value = client_rules.parse_client_extras(f"hợp đồng {value} tháng")["lease_months"] or value
        try:
            db.update_client(client_id, broker_id=uid, **{field: value})
        except db.FieldError as exc:
            await update.message.reply_text(_client_field_error_message(exc, uid))
            return
    if field in ("requirements", "move_in_date", "pets", "lease_months"):
        db.queue_client_match_notice(uid, client_id)      # PILOTBUG D (T13)
    ctx.user_data.pop("editing_client", None)
    c = db.get_client(client_id, broker_id=uid)
    await update.message.reply_text(
        f"Cập nhật xong ✓\n\n{_client_detail_text(c, pn)}",
        parse_mode="HTML",
        reply_markup=_client_detail_kb(c, 0, "a", "a"))


# ---- match listings ----

def _manual_picker_content(uid, client_id, c, pn, page=0):
    """(text, kb) for the Free-tier manual listing picker."""
    listings = db.search_listings(uid, {"status": "active"}, limit=10)
    # fall back to any non-deleted listings if no 'active'
    if not listings:
        listings = [l for l in db.list_broker_listings(uid, limit=10)
                    if l.get("status") not in ("deleted", "draft")]
    lines = [
        f"Chọn tin để gửi cho <b>{client_html(c.get('name'))}</b> "
        f"({client_html(_client_req_summary(c))}):",
        "",
        "<i>💎 Gói Premium tự động gợi ý tin phù hợp —"
        " /premium để nâng cấp</i>",
    ]
    per_page = 2  # BTNFIT: 2 items + 2 nav + back leaves one slot for the app hint
    page = max(0, int(page or 0))
    visible = listings[page * per_page:(page + 1) * per_page]
    kb = []
    for idx, l in enumerate(visible):
        number = page * per_page + idx + 1
        lines.extend(["", f"{number}. {client_html(listing_line(l))}"])
        kb.append([InlineKeyboardButton(
            f"🏠 {number}. Gửi căn này",
            callback_data=f"client:send:{client_id}:{l['id']}")])
    navigation = []
    if page:
        navigation.append(InlineKeyboardButton(
            "⬅️", callback_data=f"client:manual:{client_id}:{page - 1}"))
    if (page + 1) * per_page < len(listings):
        navigation.append(InlineKeyboardButton(
            "➡️ Xem thêm", callback_data=f"client:manual:{client_id}:{page + 1}"))
    if navigation:
        kb.append(navigation)
    kb.append([InlineKeyboardButton(
        "↩️ Quay lại", callback_data=f"client:{client_id}:0:a:a")])
    kb = with_app_hint(kb, webapp_url(f"/clients/{client_id}/matches"),
                       keep_tail=1, force=True)
    return "\n".join(lines), InlineKeyboardMarkup(kb)


async def client_manual_page(update, ctx):
    """Continue the free manual listing picker without exceeding BTN6."""
    q = update.callback_query
    await q.answer()
    rest = q.data[len("client:manual:"):]
    client_id, page_s = rest.rsplit(":", 1)
    c = await require_owned_client(q, ctx, q.from_user.id, client_id)
    if not c:
        return
    text, markup = _manual_picker_content(
        q.from_user.id, client_id, c, get_pronoun(q.from_user.id), int(page_s))
    await q.edit_message_text(text, parse_mode="HTML", reply_markup=markup)


def _new_client_source(uid, msg):
    """VIEWINGTIME 1b: where a client typed into the bot comes from: a group chat, a Zalo/WA bridge session, else the broker's own chat."""
    chat = (getattr(msg, "effective_chat", None) or getattr(msg, "chat", None)
            or getattr(getattr(msg, "message", None), "chat", None))
    if getattr(chat, "type", None) in ("group", "supergroup"):
        return "group"
    try:
        from db import bridge as bridge_db
        if bridge_db.active_channel(uid):
            return "bridge"
    except Exception:
        pass
    return "manual"


def _nomatch_content(uid, client_id, c, pn):
    """(text, kb) when no inventory matches."""
    # XBROKER2: two ways out, no Telegram group needed. "Đăng tìm liên môi
    # giới" calls db.post_xbroker_request, the function the mini app uses.
    kb = [[InlineKeyboardButton("➕ Thêm căn", callback_data="menu:new")]]
    if matching.client_is_matchable(c):    # VIEWINGTIME 1b: no needs yet -> no empty cross-broker post (same rule as the app)
        kb[0].append(InlineKeyboardButton(
            "📣 Đăng tìm liên môi giới",
            callback_data=f"client:xpost:{client_id}"))
    else:                                   # Khanh 03/12: same slot, opens the edit-client screen in the app
        kb[0].append(InlineKeyboardButton(
            "Thêm nhu cầu", web_app=WebAppInfo(url=webapp_url(f"/clients/{client_id}/edit"))))
    kb.append([InlineKeyboardButton(
        "⬅️ Quay lại",
        callback_data=f"client:{client_id}:0:a:a")])
    text = (
        f"Em chưa tìm thấy tin nào của {pn} phù hợp với "
        f"<b>{client_html(c.get('name'))}</b> "
        f"({client_html(_client_req_summary(c))})."
        f"\n\n{pn.capitalize()} thêm căn mới, hoặc đăng tìm liên môi giới"
        " để anh em có căn khớp gửi đề xuất (chỉ hiện nhu cầu, không lộ SĐT khách)."
    )
    kb.insert(-1, [InlineKeyboardButton(
        "N\u1edbi ti\u00eau ch\u00ed",
        callback_data=f"client:edit:{client_id}:need")])
    kb.insert(-1, [InlineKeyboardButton(
        "Xem t\u1ea5t c\u1ea3 c\u0103n c\u00f2n tr\u1ed1ng",
        callback_data=f"send2client:start:{client_id}")])
    if sum(len(row) for row in kb) > 6:
        kb = cap_rows(kb, more_url=webapp_url("/clients"), keep_tail=1)
    return text, InlineKeyboardMarkup(kb)


def _match_reason_content(client_id, c, reason):
    rows = []
    if reason == matching.NO_CRITERIA_CLIENT_REASON:
        rows.append([InlineKeyboardButton(
            "✏️ Sửa nhu cầu", callback_data=f"client:edit:{client_id}")])
    rows.append([InlineKeyboardButton("⬅️ Quay lại",
                                     callback_data=f"client:{client_id}:0:a:a")])
    return (f"<b>{client_html(c.get('name'))}</b>: {client_html(reason)}",
            InlineKeyboardMarkup(rows))


def _strip_acc(s):
    return listing_parser._strip_accents(str(s or "").lower())


def is_high_completeness(l):
    """True if listing is complete enough for the ⭐ indicator."""
    try:
        comp, _ = completeness_score(l)
    except Exception:
        return False
    return comp >= 80


def _enrichment_warnings(uid, c, extra_keywords):
    """Find search criteria that can't match well because the broker's
    own listings lack that data.

    Returns [(display_label, missing_count, total)] — max 3, only where
    >30% of active listings are missing the data.
    """
    listings = db.list_broker_listings(
        uid, limit=2000,
        statuses=("draft", "pending_info", "submitted", "uncertain"))
    total = len(listings)
    if not total:
        return []
    warns = []
    crits = []
    if c.get("bedrooms") is not None:
        crits.append(("số phòng ngủ",
                      lambda p: p.get("bedrooms") is None))
    if c.get("budget_min") or c.get("budget_max"):
        crits.append(("giá thuê",
                      lambda p: p.get("price_vnd") is None))
    if c.get("district"):
        crits.append(("khu vực",
                      lambda p: not p.get("district")))
    if c.get("property_type"):
        crits.append(("loại hình",
                      lambda p: not p.get("property_type")))
    for label, is_missing in crits:
        missing = sum(1 for l in listings
                      if is_missing(l.get("parsed") or {}))
        if missing / total > 0.3:
            warns.append((label, missing, total))
    seen = {w[0] for w in warns}
    for kw in (extra_keywords or []):
        kw_n = _strip_acc(kw)
        if not kw_n or kw in seen:
            continue
        has = 0
        for l in listings:
            parsed_l = l.get("parsed") or {}
            hls = parsed_l.get("highlights") or []
            if (any(kw_n in _strip_acc(h) for h in hls)
                    or listing_rules.amenity_keyword_hit(kw, parsed_l.get("amenities"))):   # PARSEB
                has += 1
        missing = total - has
        if missing / total > 0.3:
            warns.append((kw, missing, total))
            seen.add(kw)
    return warns[:3]


def _match_hidden_lines_kb(uid, client_id, result, pn=None):
    """Lines + button rows telling the broker what the shared rule hid."""
    pn = pn if pn is not None else get_pronoun(uid)
    lines, rows = [], []
    drafts = result.get("hidden_draft_count") or 0
    stale = result.get("hidden_stale_count") or 0
    if drafts:
        lines.append(
            f"🛠 Có <b>{drafts}</b> căn nháp/chờ bổ sung phù hợp với khách nhưng "
            "chưa gửi được. Hoàn thiện để gửi khách nhé.")
        from intake import feat_intake
        if feat_intake._unsaved_drafts(uid):
            rows.append([InlineKeyboardButton(
                "📝 Hoàn thiện tin nháp", callback_data="drafts:resume")])
        else:
            rows.append([InlineKeyboardButton(
                f"📋 Mở danh sách tin của {pn}", callback_data="menu:list:0:s:t")])
    if stale:
        lines.append(
            f"🕰 Đang ẩn <b>{stale}</b> căn quá {matching.STALE_AFTER_DAYS}"
            " ngày chưa xác nhận còn trống.")
        rows.append([InlineKeyboardButton(
            f"🕰 Hiện cả căn cũ ({stale})", callback_data=f"client:match:{client_id}:old")])
    return lines, rows


def _match_hits_content(uid, client_id, c, pn, limit, extra_keywords,
                        result=None, include_stale=False, page_size=None, page=0):
    """(text, kb, matches, warnings) for the Pro auto-match results.

    Ranking is db.matching.client_matches (the one rule shared with the
    mini app): hard filters, score everything, sort, then cut to ``limit``.
    """
    if result is None:
        result = matching.client_matches(uid, c, include_stale=include_stale,
                                         limit=limit,
                                         keywords=extra_keywords or ())
    items = result["items"]
    matches = [item["listing"] for item in items]
    offer_xpost = db.gate.real_tier(uid) != "free" and matching.client_is_matchable(c)
    hidden_lines, hidden_rows = _match_hidden_lines_kb(uid, client_id, result, pn)
    if page_size:
        text, paged_kb, visible, warnings = _paged_match_hits_content(
            uid, client_id, c, pn, extra_keywords, items, matches,
            hidden_lines, hidden_rows, include_stale, page_size, page)
        rows = list(paged_kb.inline_keyboard)
        insert_at = max(0, len(rows) - 2)
        if offer_xpost:
            rows.insert(insert_at, [InlineKeyboardButton(
                "📣 Đăng tìm liên môi giới",
                callback_data=f"client:xpost:{client_id}")])
        elif not matching.client_is_matchable(c):
            rows.insert(insert_at, [InlineKeyboardButton(
                "Thêm nhu cầu", web_app=WebAppInfo(url=webapp_url(f"/clients/{client_id}/edit")))])
        if sum(len(row) for row in rows) > 6:
            rows = [row for row in rows if not (
                len(row) == 1 and row[0].callback_data == "menu:back")]
        return text, InlineKeyboardMarkup(rows), visible, warnings
    kb = []
    for i, l in enumerate(matches, start=1):
        kb.append([InlineKeyboardButton(
            f"{i}. Gửi cho khách",
            callback_data=f"client:send:{client_id}:{l['id']}")])
    kb.extend(hidden_rows)
    if offer_xpost:
        kb.append([InlineKeyboardButton(
            "📣 Đăng tìm liên môi giới",
            callback_data=f"client:xpost:{client_id}")])
    elif not matching.client_is_matchable(c):
        kb.append([InlineKeyboardButton(
            "Thêm nhu cầu", web_app=WebAppInfo(url=webapp_url(f"/clients/{client_id}/edit")))])
    kb.append([InlineKeyboardButton(
        "👀 Xem khách",
        callback_data=f"client:{client_id}:0:a:a")])
    kb.append([InlineKeyboardButton(
        "☰ Trang chính", callback_data="menu:back")])
    lines = [f"Em tìm được <b>{len(matches)}</b> tin phù hợp "
             f"với <b>{client_html(c.get('name'))}</b>:"]
    if extra_keywords:
        lines.append(f"🎯 Ưu tiên: {client_html(', '.join(extra_keywords))}")
    for i, item in enumerate(items, start=1):
        l = item["listing"]
        lines.append("")
        star = " ⭐" if is_high_completeness(l) else ""
        old = (f" ⛔ {item['freshness']['age_days']} ngày chưa xác nhận"
               if item["freshness"]["stale"] else "")
        lines.append(f"{i}. {client_html(listing_line(l))}{star}{old}")
        if item.get("fit_note_text"):
            lines.append(f"   ✅ {client_html(item['fit_note_text'])}")
        if item.get("pet_note_text"):
            lines.append(f"   ⚠️ {client_html(item['pet_note_text'])}")
        if item.get("over_budget_note"):
            lines.append(f"   ⚠️ {client_html(item['over_budget_note'])}")
        if item.get("floor_note_text"):
            lines.append(f"   ⚠️ {client_html(item['floor_note_text'])}")
    if hidden_lines:
        lines.append("")
        lines.extend(hidden_lines)
    lines.append("")
    lines.append("Chọn tin để gửi cho khách nhé 👇")
    warnings = _enrichment_warnings(uid, c, extra_keywords)
    if warnings:
        lines.append("")
        lines.append(
            f"Nhưng có <b>{len(warnings)} điểm</b> chưa match được:")
        for label, missing, total in warnings:
            lines.append("")
            lines.append(
                f'⚠️ "{client_html(label)}" — {missing}/{total} tin của {pn} '
                f"chưa có thông tin này.")
        lines.append(f"Lần sau khi nhập tin, {pn} nhớ điền thêm nhé!")
        lines.append("")
        lines.append("💡 Càng điền đầy đủ, lần sau em match càng chuẩn!")
    if sum(len(row) for row in kb) > 6:
        # Spec "Thứ tự nhường chỗ": the menu button yields first, so keep the
        # 3 send buttons + Xem thêm + xpost (if offered) + Xem khách.
        kb = [row for row in kb if not (
            len(row) == 1 and row[0].callback_data == "menu:back")]
        kb = cap_rows(kb, more_url=webapp_url(
            f"/clients/{client_id}/matches"),
            keep_tail=2 if offer_xpost else 1)
    return "\n".join(lines), InlineKeyboardMarkup(kb), matches, warnings


def _paged_match_hits_content(uid, client_id, c, pn, extra_keywords, items,
                              matches, hidden_lines, hidden_rows,
                              include_stale, page_size, page):
    """Render one callback-paged slice while preserving the ranked result."""
    total = len(items)
    max_page = max(0, (total - 1) // page_size)
    page = min(max(0, page), max_page)
    start = page * page_size
    stop = min(start + page_size, total)
    visible = items[start:stop]
    send_row = [InlineKeyboardButton(
        f"Gửi {index}",
        callback_data=f"client:send:{client_id}:{item['listing']['id']}")
        for index, item in enumerate(visible, start=start + 1)]
    required_rows = [send_row]
    mode = ":old" if include_stale else ""
    if stop < total:
        required_rows.append([InlineKeyboardButton(
            f"➡️ Thêm {total - stop} tin",
            callback_data=f"client:match:{client_id}{mode}:p:{page + 1}")])
    if page > 0:
        previous_start = (page - 1) * page_size + 1
        previous_stop = min(previous_start + page_size - 1, total)
        required_rows.append([InlineKeyboardButton(
            f"⬅️ Tin {previous_start}-{previous_stop}",
            callback_data=f"client:match:{client_id}{mode}:p:{page - 1}")])

    optional_hidden = list(hidden_rows)
    view_row = [InlineKeyboardButton(
        "👀 Xem khách", callback_data=f"client:{client_id}:0:a:a")]
    menu_row = [InlineKeyboardButton("☰ Trang chính", callback_data="menu:back")]
    rows = required_rows + optional_hidden + [view_row, menu_row]
    if sum(len(row) for row in rows) > 6:
        rows.pop()
    while optional_hidden and sum(len(row) for row in rows) > 6:
        row = optional_hidden.pop()
        rows.remove(row)

    lines = [f"Em tìm được <b>{total}</b> tin phù hợp "
             f"với <b>{client_html(c.get('name'))}</b> ({start + 1}-{stop}):"]
    if extra_keywords:
        lines.append(f"🎯 Ưu tiên: {client_html(', '.join(extra_keywords))}")
    for index, item in enumerate(visible, start=start + 1):
        listing = item["listing"]
        lines.append("")
        star = " ⭐" if is_high_completeness(listing) else ""
        old = (f" ⛔ {item['freshness']['age_days']} ngày chưa xác nhận"
               if item["freshness"]["stale"] else "")
        lines.append(f"{index}. {client_html(listing_line(listing))}{star}{old}")
        if item.get("fit_note_text"):
            lines.append(f"   ✅ {client_html(item['fit_note_text'])}")
        if item.get("pet_note_text"):
            lines.append(f"   ⚠️ {client_html(item['pet_note_text'])}")
        if item.get("over_budget_note"):
            lines.append(f"   ⚠️ {client_html(item['over_budget_note'])}")
        if item.get("floor_note_text"):
            lines.append(f"   ⚠️ {client_html(item['floor_note_text'])}")
    if hidden_lines:
        lines.append("")
        lines.extend(hidden_lines)
    lines.extend(["", f"{pn.capitalize()} bấm số để gửi cho khách nhé 👇"])
    warnings = _enrichment_warnings(uid, c, extra_keywords)
    if warnings:
        lines.extend(["", f"Nhưng có <b>{len(warnings)} điểm</b> chưa match được:"])
        for label, missing, warning_total in warnings:
            lines.extend([
                "", f'⚠️ "{client_html(label)}" — {missing}/{warning_total} tin của {pn} '
                "chưa có thông tin này."])
        lines.extend([f"Lần sau khi nhập tin, {pn} nhớ điền thêm nhé!", "",
                      "💡 Càng điền đầy đủ, lần sau em match càng chuẩn!"])
    return ("\n".join(lines), InlineKeyboardMarkup(rows),
            [item["listing"] for item in visible], warnings)


async def _run_match_and_show(ctx, uid, client_id, c, pn, limit=8,
                              extra_keywords=None, deliver=None,
                              show_enrich_prompt=True, include_stale=False,
                              match_page_size=3, match_page=0):
    """Shared match core. deliver: async (text, kb) -> None.

    Automatic matching is a Pro feature (owner decision 18/10/2026, C7):
    free brokers get the manual picker, as before.
    """
    if not db.gate.requires_tier(uid, "auto_match"):
        text, kb = _manual_picker_content(uid, client_id, c, pn)
        await deliver(text, kb)
        return
    result = matching.client_matches(uid, c, include_stale=include_stale,
                                     limit=limit,
                                     keywords=extra_keywords or ())
    ctx.user_data["match_page_ctx"] = {
        "client_id": client_id,
        "limit": limit,
        "extra_keywords": list(extra_keywords or ()),
        "include_stale": bool(include_stale),
    }
    if not result["items"]:
        if result.get("reason"):
            text, kb = _match_reason_content(client_id, c, result["reason"])
            await deliver(text, kb)
            return
        text, kb = _nomatch_content(uid, client_id, c, pn)
        hidden_lines, hidden_rows = _match_hidden_lines_kb(uid, client_id,
                                                           result, pn)
        if hidden_lines:
            text += "\n\n" + "\n".join(hidden_lines)
            kb = InlineKeyboardMarkup(hidden_rows + list(kb.inline_keyboard))
        await deliver(text, kb)
        return
    text, kb, matches, warnings = _match_hits_content(
        uid, client_id, c, pn, limit, extra_keywords, result=result,
        include_stale=include_stale, page_size=match_page_size,
        page=match_page)
    if warnings and show_enrich_prompt and match_page == 0:
        text += (f"\n\n{pn.capitalize()} có muốn cập nhật hàng của mình luôn không?\n"
                 "Để lần sau em match chuẩn hơn ạ! 💪")
        rows = list(kb.inline_keyboard)
        if match_page_size:
            rows = _trim_match_rows_for_enrich(rows)
        rows += [
            [InlineKeyboardButton("✅ Cập nhật ngay",
                                  callback_data="enrich:start")],
            [InlineKeyboardButton("⏭️ Để sau",
                                  callback_data="enrich:later")],
        ]
        if not match_page_size and len(rows) > 6:
            rows = cap_rows(rows, more_url=webapp_url("/clients"), keep_tail=2)
        kb = InlineKeyboardMarkup(rows)
        ctx.user_data["enrich_ctx"] = {
            "client_id": client_id, "limit": limit,
            "extra_keywords": extra_keywords or [],
        }
    await deliver(text, kb)


def _trim_match_rows_for_enrich(rows):
    """Reserve two buttons without removing send or callback-page actions."""
    rows = [list(row) for row in rows]
    removable = (
        lambda data: data == "menu:back",
        lambda data: (data == "drafts:resume" or data.startswith("menu:list:")
                      or (data.startswith("client:match:") and ":p:" not in data)),
        lambda data: data.startswith("client:") and not data.startswith("client:send:"),
    )
    for can_remove in removable:
        while sum(len(row) for row in rows) > 4:
            found = False
            for row_index in range(len(rows) - 1, -1, -1):
                for button_index in range(len(rows[row_index]) - 1, -1, -1):
                    data = rows[row_index][button_index].callback_data or ""
                    if can_remove(data):
                        rows[row_index].pop(button_index)
                        if not rows[row_index]:
                            rows.pop(row_index)
                        found = True
                        break
                if found:
                    break
            if not found:
                break
    return rows


async def _show_match_results(q, ctx, uid, client_id, c, pn, limit=8,
                              extra_keywords=None, show_enrich_prompt=True,
                              include_stale=False, match_page_size=3,
                              match_page=0):
    """Render inventory match results for a client.

    Pro: auto-match up to `limit` listings. Free: manual picker.
    Called from client_match and the paste intake flow.
    """

    async def _deliver(text, kb):
        await q.edit_message_text(text, parse_mode="HTML",
                                  reply_markup=kb)

    await _run_match_and_show(ctx, uid, client_id, c, pn, limit,
                              extra_keywords, _deliver, show_enrich_prompt,
                              include_stale=include_stale,
                              match_page_size=match_page_size,
                              match_page=match_page)


def _enrich_missing(l):
    """Highlight options from ENRICH_ALL not yet on this listing."""
    parsed_l = l.get("parsed") or {}
    hls = set(parsed_l.get("highlights") or [])
    have = listing_rules._amenity_code_set(parsed_l.get("amenities"))     # PARSEB: no label for a held amenity
    return [o for o in ENRICH_ALL if o not in hls and listing_rules.highlight_amenity_code(o) not in have]


async def _enrich_finish(q, ctx, uid):
    en = ctx.user_data.pop("enrich", None) or {}
    total = len(en.get("ids") or [])
    updated = en.get("updated", 0)
    pn = get_pronoun(uid)
    await q.edit_message_text(
        f"Xong! Đã cập nhật <b>{updated}/{total}</b> tin. 🎉\n"
        f"Lần sau em match chuẩn hơn cho {pn} nhé 😊",
        parse_mode="HTML", reply_markup=menu_button_keyboard())




async def _render_enrich_current(q, ctx, uid):
    """Render one enrichment page; every toggle remains reachable."""
    en = ctx.user_data.get("enrich")
    if not en:
        return
    ids = en["ids"]
    while en["pos"] < len(ids):
        listing = db.get_listing(ids[en["pos"]])
        if not listing or listing.get("status") == "deleted" or not _enrich_missing(listing):
            en["pos"] += 1
            continue
        break
    if en["pos"] >= len(ids):
        await _enrich_finish(q, ctx, uid)
        return
    listing = db.get_listing(ids[en["pos"]])
    missing = _enrich_missing(listing)
    page = max(0, int(en.get("page", 0)))
    per_page = 3
    visible = missing[page * per_page:(page + 1) * per_page]
    if not visible and page:
        page -= 1
        en["page"] = page
        visible = missing[page * per_page:(page + 1) * per_page]
    pending = set(en.get("pending") or [])
    lines = [f"📝 Cập nhật tin <b>{en['pos'] + 1}/{len(ids)}</b>:", "",
             f"🏠 {client_html(listing_line(listing))}", "", "Còn thiếu — chọn thêm nhé:"]
    rows = []
    for option in visible:
        idx = missing.index(option)
        mark = "✓" if option in pending else "☐"
        rows.append([InlineKeyboardButton(f"{mark} {option}", callback_data=f"enrich:t:{idx}")])
    nav = []
    if page:
        nav.append(InlineKeyboardButton("⬅️", callback_data="enrich:page:%d" % (page - 1)))
    if (page + 1) * per_page < len(missing):
        nav.append(InlineKeyboardButton("➡️ Xem thêm", callback_data="enrich:page:%d" % (page + 1)))
    if nav:
        rows.append(nav)
    rows.append([InlineKeyboardButton("➕ Thêm thao tác", callback_data="enrich:more")])
    await q.edit_message_text("\n".join(lines), parse_mode="HTML",
                              reply_markup=InlineKeyboardMarkup(rows))


async def enrich_page_cb(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    en = ctx.user_data.get("enrich")
    if not isinstance(en, dict) or not en.get("ids"):
        # ER-02c: the queue lived in memory and is gone (bot restarted / session cleared).
        await q.edit_message_text("Nút này đã hết hạn. Bấm lại từ menu giúp em nhé.",
                                  reply_markup=menu_button_keyboard())
        return
    try:
        en["page"] = int(q.data.rsplit(":", 1)[-1])
    except ValueError:
        en["page"] = 0
    await _render_enrich_current(q, ctx, q.from_user.id)


async def enrich_more_cb(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    await q.edit_message_text("Chọn thao tác với tin đăng này:", reply_markup=InlineKeyboardMarkup([
        [InlineKeyboardButton("✅ Hoàn tất tin này →", callback_data="enrich:next")],
        [InlineKeyboardButton("⏭️ Bỏ qua tin này", callback_data="enrich:skip")],
        [InlineKeyboardButton("🏁 Kết thúc cập nhật", callback_data="enrich:done")],
        [InlineKeyboardButton("⬅️ Về lựa chọn", callback_data="enrich:back")],
    ]))


async def enrich_back_cb(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    await _render_enrich_current(q, ctx, q.from_user.id)


async def enrich_start_cb(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """callback: enrich:start — build the queue, show first listing."""
    q = update.callback_query
    await q.answer()
    uid = q.from_user.id
    ctx.user_data.pop("enrich_ctx", None)
    listings = db.list_broker_listings(
        uid, limit=2000,
        statuses=("draft", "pending_info", "submitted", "uncertain"))
    scored = []
    for l in listings:
        m = len(_enrich_missing(l))
        if m:
            scored.append((m, l["id"]))
    scored.sort(key=lambda x: x[0], reverse=True)
    ids = [lid for _, lid in scored[:ENRICH_QUEUE_CAP]]
    if not ids:
        await q.edit_message_text(
            f"Tin của {get_pronoun(uid)} đã đầy đủ thông tin rồi! 🎉",
            reply_markup=menu_button_keyboard())
        return
    ctx.user_data["enrich"] = {"ids": ids, "pos": 0, "updated": 0,
                               "pending": []}
    await _render_enrich_current(q, ctx, uid)


async def enrich_later_cb(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """callback: enrich:later — dismiss the prompt, re-show plain results."""
    q = update.callback_query
    await q.answer()
    uid = q.from_user.id
    pn = get_pronoun(uid)
    ectx = ctx.user_data.pop("enrich_ctx", None) or {}
    cid = ectx.get("client_id")
    c = await require_owned_client(q, ctx, uid, cid) if cid else None
    if not c:
        if not cid:
            await q.edit_message_text(CLIENT_MISSING_TEXT,
                                      reply_markup=menu_button_keyboard())
        return
    await _show_match_results(q, ctx, uid, cid, c, pn,
                              limit=ectx.get("limit", 8),
                              extra_keywords=ectx.get("extra_keywords"),
                              show_enrich_prompt=False)


async def enrich_toggle_cb(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """callback: enrich:t:<idx> — toggle a highlight option."""
    q = update.callback_query
    await q.answer()
    uid = q.from_user.id
    en = ctx.user_data.get("enrich")
    if not en or en["pos"] >= len(en["ids"]):
        return
    try:
        idx = int(q.data.split(":")[-1])
    except (ValueError, IndexError):
        return
    l = db.get_listing(en["ids"][en["pos"]])
    if not l or l.get("broker_id") != uid:
        return
    missing = _enrich_missing(l)
    if not 0 <= idx < len(missing):
        return
    opt = missing[idx]
    pending = set(en.get("pending") or [])
    if opt in pending:
        pending.discard(opt)
    else:
        pending.add(opt)
    en["pending"] = sorted(pending)
    await _render_enrich_current(q, ctx, uid)


async def _enrich_advance(q, ctx, uid, save):
    en = ctx.user_data.get("enrich")
    if not en or en["pos"] >= len(en["ids"]):
        return
    lid = en["ids"][en["pos"]]
    if save:
        l = db.get_listing(lid)
        if l and l.get("broker_id") == uid:
            p = l.get("parsed") or {}
            hls = list(p.get("highlights") or [])
            added = listing_rules.drop_amenity_highlights(
                [o for o in (en.get("pending") or []) if o not in hls], p.get("amenities"))
            if added:
                p["highlights"] = hls + added
                try:
                    listing_history.update_as_broker(lid, parsed=p)
                except db.FieldError as exc:
                    from intake.feat_intake import bot_field_error_message
                    await q.edit_message_text(
                        bot_field_error_message(exc, p.get(exc.field)))
                    return
                en["updated"] = en.get("updated", 0) + 1
    en["pos"] += 1
    en["pending"] = []
    await _render_enrich_current(q, ctx, uid)


async def enrich_next_cb(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """callback: enrich:next — save toggles, go to next listing."""
    q = update.callback_query
    await q.answer()
    await _enrich_advance(q, ctx, q.from_user.id, save=True)


async def enrich_skip_cb(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """callback: enrich:skip — skip without saving, go to next."""
    q = update.callback_query
    await q.answer()
    await _enrich_advance(q, ctx, q.from_user.id, save=False)


async def enrich_done_cb(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """callback: enrich:done — finish early with summary."""
    q = update.callback_query
    await q.answer()
    await _enrich_finish(q, ctx, q.from_user.id)


def _listing_clients_content(uid, listing_id, page=0):
    """(text, kb) for "khách hợp với căn này" (C9), from the shared rule."""
    pn = get_pronoun(uid)
    back = [InlineKeyboardButton("☰ Trang chính", callback_data="menu:back")]
    if not db.gate.usable_listing(uid, listing_id):
        return "Tin này không còn nữa.", InlineKeyboardMarkup([back])
    result = matching.listing_clients(uid, {"id": listing_id},
                                      limit=listing_rules.LISTING_CLIENTS_LIMIT)
    hidden = result.get("listing_hidden")
    if hidden == "draft":
        return ("Căn này còn là tin nháp/chờ bổ sung nên chưa gửi khách được."
                " Hoàn thiện tin trước rồi em tìm khách hợp nhé."), \
            InlineKeyboardMarkup([back])
    if hidden == "stale":
        return (f"Căn này đã quá {matching.STALE_AFTER_DAYS} ngày chưa xác nhận"
                " còn trống. Xác nhận còn trống trước rồi em tìm khách hợp nhé."), \
            InlineKeyboardMarkup([back])
    if hidden == "status":
        return "Căn này không còn trống nên em không tìm khách cho căn này.", \
            InlineKeyboardMarkup([back])
    if not result["items"]:
        return f"Chưa có khách nào của {pn} phù hợp với căn này.", \
            InlineKeyboardMarkup([back])
    lines = [f"👥 <b>{result['total']}</b> khách phù hợp với căn này:"]
    kb = []
    per_page = 3
    page = max(0, int(page or 0))
    visible = result["items"][page * per_page:(page + 1) * per_page]
    for i, item in enumerate(visible, start=page * per_page + 1):
        c = item["client"]
        lines.append("")
        lines.append(f"{i}. <b>{client_html(c.get('name'))}</b> — "
                     f"{client_html(_client_req_summary(c))} "
                     f"(Match {int(item['score'])}%)")
        if item.get("fit_note_text"):
            lines.append(f"   ✅ {client_html(item['fit_note_text'])}")
        if item.get("pet_note_text"):
            lines.append(f"   ⚠️ {client_html(item['pet_note_text'])}")
        if item.get("over_budget_note"):
            lines.append(f"   ⚠️ {client_html(item['over_budget_note'])}")
        if item.get("floor_note_text"):
            lines.append(f"   ⚠️ {client_html(item['floor_note_text'])}")
        kb.append([InlineKeyboardButton(
            f"{i}. Gửi cho {c.get('name') or 'khách'}"[:60],
            callback_data=f"client:send:{c['id']}:{listing_id}")])
    navigation = []
    if page:
        navigation.append(InlineKeyboardButton(
            "⬅️", callback_data=f"lclients:{listing_id}:{page - 1}"))
    if (page + 1) * per_page < len(result["items"]):
        navigation.append(InlineKeyboardButton(
            "➡️ Xem thêm", callback_data=f"lclients:{listing_id}:{page + 1}"))
    if navigation:
        kb.append(navigation)
    kb.append(back)
    return "\n".join(lines), InlineKeyboardMarkup(kb)


async def listing_clients_cb(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """callback: lclients:<listing_id> — clients matching one listing (C9).

    Needs a route in bot.py and a button on the listing detail screen
    (feat_listings.py); both are owned by another round (see RM report).
    """
    q = update.callback_query
    await q.answer()
    uid = q.from_user.id
    listing_id = q.data[len("lclients:"):]
    page = 0
    # Legacy lclients:<all-digit-id> has no page suffix; only the new
    # lclients:<listing-id>:<page> form may be interpreted as pagination.
    parts = listing_id.split(":")
    # New paged callbacks are lclients:tg:<id>:<page>.  The legacy
    # lclients:tg:<all-digit-id> is a complete listing id, not a page.
    if len(parts) >= 3 and parts[-1].isdigit():
        listing_id, page_s = ":".join(parts[:-1]), parts[-1]
        page = int(page_s)
    text, kb = _listing_clients_content(uid, listing_id, page)
    await q.edit_message_text(text, parse_mode="HTML", reply_markup=kb)


async def client_match(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    uid = q.from_user.id
    pn = get_pronoun(uid)
    client_id, rest = parse_client_cb(q.data, "client:match")
    c = await require_owned_client(q, ctx, uid, client_id)
    if not c:
        return
    await maybe_send_hint(q.message)
    # "client:match:<cid>:old" = the [🕰 Hiện cả căn cũ] button.
    include_stale = bool(rest and rest[0] == "old")
    page = 0
    if "p" in rest:
        pos = rest.index("p")
        if pos + 1 < len(rest) and rest[pos + 1].isdigit():
            page = int(rest[pos + 1])
    page_ctx = ctx.user_data.get("match_page_ctx") or {}
    if (page and page_ctx.get("client_id") == client_id
            and bool(page_ctx.get("include_stale")) == include_stale):
        limit = page_ctx.get("limit", 5)
        extra_keywords = page_ctx.get("extra_keywords") or None
    else:
        limit, extra_keywords = 5, None
    await _show_match_results(q, ctx, uid, client_id, c, pn, limit=limit,
                              extra_keywords=extra_keywords,
                              include_stale=include_stale,
                              show_enrich_prompt=(page == 0),
                              match_page_size=3, match_page=page)


async def client_send_listing(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """Format a copy-friendly message for the broker to forward to the client."""
    q = update.callback_query
    await q.answer()
    uid = q.from_user.id
    pn = get_pronoun(uid)
    client_id, rest = parse_client_cb(q.data, "client:send")
    listing_id = ":".join(rest)  # tg:<hex> may itself contain colons
    from broker_clients import feat_sendclient
    q = feat_sendclient.fresh_if_notice(q)      # KEEPMATCH: the match notice stays, the composed message is new
    c = await require_owned_client(q, ctx, uid, client_id)
    l = db.get_listing(listing_id)
    if not c:
        return
    if not l:
        return
    import db.send_rules as send_rules
    # BWFIX2 G (broker-walk 28/11): "Gửi N" already names the one home - compose the message at
    # once instead of reopening the picker with it ticked ("⬅️ Chọn lại" there still opens it).
    s2c = {"client_id": client_id, "selected": [listing_id], "cands": [listing_id],
           "page": 0, "auto": False, "template": "greet"}
    ctx.user_data["send2client"] = s2c
    await feat_sendclient._compose(q, ctx, uid, s2c, c, send_rules.default_send_language(c))
# ---- cross-broker match broadcast ----

async def client_delete_prompt(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    uid = q.from_user.id
    pn = get_pronoun(uid)
    client_id, _ = parse_client_cb(q.data, "client:delete")
    c = await require_owned_client(q, ctx, uid, client_id)
    if not c:
        return
    await q.edit_message_text(
        f"Xóa khách <b>{client_html(c.get('name'))}</b>? "
        f"Khách chuyển sang Đã hủy, em vẫn giữ hồ sơ để {pn} xem lại và có thể mở lại.",
        parse_mode="HTML",
        reply_markup=InlineKeyboardMarkup([
            [InlineKeyboardButton(
                "✅ Xóa luôn",
                callback_data=f"client:delconfirm:{client_id}")],
            [InlineKeyboardButton(
                "❌ Giữ lại",
                callback_data=f"client:{client_id}:0:a:a")],
        ]))


async def client_delete_confirm(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    uid = q.from_user.id
    client_id, rest = parse_client_cb(q.data, "client:delconfirm")
    c = await require_owned_client(q, ctx, uid, client_id)
    if not c:
        return False
    if rest and rest[0] == "reopen":
        result = client_rules.reopen_client(uid, client_id, source="bot")
        if not result["ok"]:
            if result.get("kind") == "not_cancelled":
                c = db.get_client(client_id, broker_id=uid)
                await q.edit_message_text(
                    "Kh\u00e1ch \u0111\u00e3 \u0111\u01b0\u1ee3c m\u1edf l\u1ea1i r\u1ed3i \u1ea1.",
                    reply_markup=_client_detail_kb(c, 0, "a", "a"))
                return False
            await q.edit_message_text(CLIENT_MISSING_TEXT, reply_markup=menu_button_keyboard())
            return False
        c = db.get_client(client_id, broker_id=uid)
        await q.edit_message_text("Em đã mở lại khách rồi ạ.",
                                  reply_markup=_client_detail_kb(c, 0, "a", "a"))
        return False
    result = client_rules.cancel_client(uid, client_id)
    if not result["ok"]:
        await q.edit_message_text(CLIENT_MISSING_TEXT, reply_markup=menu_button_keyboard())
        return False
    await q.edit_message_text("Em đã chuyển khách sang Đã hủy rồi ạ.",
                              reply_markup=InlineKeyboardMarkup([[
                                  InlineKeyboardButton(
                                      "⬅️ Danh sách",
                                      callback_data="clients:list:0:a:a")]]))
    return True


# ================================================================ viewings


async def _paste_choice_page(q, field, page):
    if field == "bedrooms":
        choices = [("Studio", "0"), ("1PN", "1"), ("2PN", "2"), ("3PN", "3"), ("4PN", "4"), ("5PN+", "5"), ("Bỏ chọn", "none")]
        title = "Chọn số phòng ngủ:"
    else:
        choices = [("Dưới 5tr", "5"), ("Dưới 10tr", "10"), ("Dưới 15tr", "15"), ("Dưới 20tr", "20"), ("Dưới 30tr", "30"), ("Trên 30tr", "min30"), ("Tự gõ", "custom"), ("Bỏ chọn", "none")]
        title = "Chọn ngân sách:"
    visible = choices[page * 4:(page + 1) * 4]
    rows = [[InlineKeyboardButton(label, callback_data=f"clients:fixval:{field}:{value}")] for label, value in visible]
    nav = []
    if page: nav.append(InlineKeyboardButton("⬅️", callback_data=f"clients:fixchoice:{field}:{page - 1}"))
    if (page + 1) * 4 < len(choices): nav.append(InlineKeyboardButton("➡️ Xem thêm", callback_data=f"clients:fixchoice:{field}:{page + 1}"))
    if nav: rows.append(nav)
    rows.append([InlineKeyboardButton("Quay lại", callback_data="clients:pastefix")])
    await q.edit_message_text(title, reply_markup=InlineKeyboardMarkup(rows))


async def client_paste_choice_page(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    _, _, field, page = q.data.split(":")
    await _paste_choice_page(q, field, int(page))


async def client_paste_fix_page(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    page = int(q.data.rsplit(":", 1)[-1])
    await q.edit_message_text("Chọn thông tin cần chỉnh sửa:", reply_markup=_paste_fix_picker_kb(page))


async def _send_client_list(msg_or_q, uid, page, s, u_, edit):
    status = None if s == "a" else s
    urgency = None if u_ == "a" else u_
    # "all" = the ones still being followed, same rule as the app's hub/list count (closed ones are not "khách hàng")
    following = status is None
    total = db.count_clients(uid, status=status, urgency=urgency, following_only=following)
    items = db.list_clients(uid, status=status, urgency=urgency,
                            limit=4, offset=page * 4, following_only=following)[:4]
    rows = []
    lines = [f"<b>Khách hàng ({total}):</b>"]
    for i, c in enumerate(items, page * 4 + 1):
        lines.append(f"{i}. {_client_line(c)}")
        rows.append([InlineKeyboardButton(
            _client_btn_label(i, c), callback_data=f"client:{c['id']}:{page}:{s}:{u_}")])
    if total > len(items):
        lines.append(f"\nCòn {total - len(items)} khách khác — xem toàn bộ trong app web.")
    if not items:
        lines = ["Chưa có khách nào."]
    rows.append([InlineKeyboardButton("Xem tất cả trong app", web_app=WebAppInfo(url=webapp_url("/clients")))])
    rows.append([InlineKeyboardButton("Thêm thao tác", callback_data=f"clients:more:{s}:{u_}")])
    markup = InlineKeyboardMarkup(rows)
    if edit:
        await msg_or_q.edit_message_text("\n".join(lines), parse_mode="HTML", reply_markup=markup)
    else:
        await msg_or_q.reply_text("\n".join(lines), parse_mode="HTML", reply_markup=markup)


async def client_list_more(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    _, _, s, u_ = q.data.split(":", 3)
    await q.edit_message_text("Thao tác quản lý khách hàng:", reply_markup=InlineKeyboardMarkup([
        [InlineKeyboardButton("Lọc", callback_data=f"clients:filter:menu:{s}:{u_}")],
        [InlineKeyboardButton("Thêm khách", callback_data="clients:new")],
        [InlineKeyboardButton("Hoa hồng", callback_data="cms:cur")],
        [InlineKeyboardButton("☰ Trang chính", callback_data="menu:back")],
    ]))
