"""Listing management: list, detail, filters, edit, delete, photos, query."""
from core import confirm_channel as _cc  # CHANNELQ: per-channel card/queue keys
import asyncio
import html
import logging
import random
import time

from telegram import InlineKeyboardButton, InlineKeyboardMarkup, InputMediaPhoto, Update, WebAppInfo
from telegram.ext import ContextTypes

from geo import cities
from core import config
import db
from db import listing_history
import db.money as money
import db.listing_rules as listing_rules
import db.deals as deals
from db.gate import usable_listing
from listings import write_core
from media import photo_rules
from media import listing_photos
from intake import parser as listing_parser
from intake.normalize import normalize_phone
from listings.listing_labels import fields as listing_labels

from tgkit.keyboard_policy import with_app_hint
from core.utils import (
    menu_button_keyboard, STATUS_EMOJI, STATUS_LABEL, LIST_FILTERS,
    CLIENT_STATUS_EMOJI, CLIENT_STATUS_LABEL,
    COMPLETENESS_FIELDS, completeness_score, freshness_badge, get_pronoun,
    DISTRICT_CODES, PRICE_RANGES, BR_OPTIONS,
    _parse_filter_str, _build_filter_str, _filters_to_search,
    _describe_ui_filters, rel_time, parse_listing_cb as _parse_listing_cb,
    _buffers, COLLECT_WINDOW, _media_groups, MEDIA_GROUP_WINDOW,
    _addphoto_pending, ADD_PHOTO_WINDOW,
    natural_delay, PROCESSING_HINTS, react_heart,
    maybe_send_hint, maybe_send_hint_to_chat,
    fmt_price, listing_line, _confirm_summary, _FURN_SHORT, webapp_url,
)

log = logging.getLogger("linh")

# Telegram limits callback_data to 64 UTF-8 bytes.  The legacy spelling of a
# listing filter (``s:a,br:4,pr:1220,di:nhs``) is needlessly repeated in every
# listing action, so edit-value callbacks could exceed that limit.  This is a
# reversible, versioned wire spelling; old sent buttons keep using the legacy
# spelling and are decoded below before the next keyboard is rendered.
_FILTER_CALLBACK_PREFIX = "f"
_FILTER_CALLBACK_ALPHABET = {
    "s": ("a", "t", "r", "d"),   # thêm cuối: mã cũ giữ nguyên chỉ số
    "br": ("-", "0", "1", "2", "3", "4"),
    "pr": ("-", "u8", "812", "1220", "o20"),
    "di": ("-", *DISTRICT_CODES),
}


def listing_area_text(p):
    """PARSEVILLA (Khanh 28/11): "Đất X m² · Sàn Y m²" when a villa post wrote both, else area_m2 as before
    (same rule as the mini app card, pages-listings.js areaText)."""
    land, floor_area = p.get("land_area_m2"), p.get("floor_area_m2")
    if land not in (None, "") and floor_area not in (None, ""):
        return f"Đất {float(land):g} m² · Sàn {float(floor_area):g} m²"
    return f"{float(p['area_m2']):g}m²" if p.get("area_m2") else ""


def _unpack_filter_callback(value):
    """Return the legacy filter spelling for compact or already-old data."""
    if not (isinstance(value, str) and value.startswith(_FILTER_CALLBACK_PREFIX)
            and len(value) == 5):
        return value or "s:a"
    out = {}
    for key, code in zip(("s", "br", "pr", "di"), value[1:]):
        choices = _FILTER_CALLBACK_ALPHABET[key]
        if code not in "0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ":
            return value
        index = int(code, 36)
        if index >= len(choices):
            return value
        selected = choices[index]
        if selected != "-":
            out[key] = selected
    return _build_filter_str(out) or "s:a"


def _filter_callback(value):
    """Encode a filter for callback_data, preserving all supported fields."""
    filters = _parse_filter_str(_unpack_filter_callback(value))
    chars = []
    for key in ("s", "br", "pr", "di"):
        choices = _FILTER_CALLBACK_ALPHABET[key]
        selected = filters.get(key, "a" if key == "s" else "-")
        chars.append("0123456789abcdefghijklmnopqrstuvwxyz"[choices.index(selected)]
                     if selected in choices else "0")
    return _FILTER_CALLBACK_PREFIX + "".join(chars)


def parse_listing_cb(data, action):
    """Parse a listing callback and normalize its filter to the compact form."""
    listing_id, page, filt = _parse_listing_cb(data, action)
    return listing_id, page, _filter_callback(filt)

async def confirm_edit_cb(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    lid = q.data.split(":", 2)[2]  # "cfm:edit:<listing_id>"
    # keep ctx.user_data[_cc.CK()] so the edit flow returns here
    await _show_edit_picker(q, lid, "0", "s:a", ctx)


def _describe_filters(f):
    """Human-readable Vietnamese description of active filters."""
    bits = []
    br = f.get("bedrooms")
    if br == 0.0:
        bits.append("studio")
    elif br:
        bits.append(f"{int(br)}PN")
    if "min_price" in f and "max_price" in f:
        bits.append(f"giá {fmt_price(f['min_price'])}–{fmt_price(f['max_price'])}")
    elif "max_price" in f:
        bits.append(f"dưới {fmt_price(f['max_price'])}")
    elif "min_price" in f:
        bits.append(f"trên {fmt_price(f['min_price'])}")
    if f.get("district"):
        bits.append(f"ở {f['district']}")
    if f.get("building_name"):
        bits.append(f"tòa {f['building_name']}")
    if f.get("pet_friendly") is True:
        bits.append("cho pet")
    if f.get("property_type"):
        bits.append(f.get("property_type"))
    if f.get("status") == "rented":
        bits.append("đã cho thuê")
    elif f.get("status") == "active":
        bits.append("còn trống")
    return ", ".join(bits) if bits else "tất cả tin"


QUERY_BTN_MAX = 22  # BTNLABEL 02/12: nút nửa hàng (cạnh «📱 Mở»)


def _query_btn_label(i, l):
    """BTNLABEL (Khanh 02/12): nút kết quả tìm ghi tên căn thay «N. Chi tiết»."""
    name = listing_rules.listing_display_name(l.get("parsed") or {}) or "Căn"
    label = f"{i}. {name}"
    return label if len(label) <= QUERY_BTN_MAX else label[:QUERY_BTN_MAX - 1].rstrip(" ·,") + "…"


async def _handle_query(update, ctx, uid, text):
    """Natural-language listing search, e.g. 'cho xem tin 2PN dưới 15tr'."""
    filters = listing_parser.parse_query(text)
    await maybe_send_hint(update.message)
    await natural_delay(update)
    if not filters:
        await update.message.reply_text(
            f"Em chưa hiểu {get_pronoun(uid)} muốn lọc kiểu gì 😅 {get_pronoun(uid).capitalize()} thử kiểu "
            "'cho xem căn 2PN dưới 15tr' hoặc bấm 🏠 Quản lý căn nhé.",
            reply_markup=menu_button_keyboard(),
        )
        return
    # store for pagination
    ctx.user_data["last_query"] = filters
    items = db.search_listings(uid, filters, limit=5, offset=0)
    desc = _describe_filters(filters)
    if not items:
        await update.message.reply_text(
            f"Em không tìm thấy tin nào ({desc}) {get_pronoun(uid)} ơi. "
            "Thử nới điều kiện ra nhé?",
            reply_markup=menu_button_keyboard(),
        )
        return
    lines = [f"<b>🔍 Kết quả ({html.escape(desc)}):</b>"]
    kb = []
    from telegram import WebAppInfo
    from core.utils import webapp_url
    for i, l in enumerate(items, start=1):
        lines.append(f"{i}. {html.escape(listing_line(l))}")
        kb.append([
            InlineKeyboardButton(
                f"📱 Mở",
                web_app=WebAppInfo(url=webapp_url(
                    "/listings/" + l["id"]))),
            InlineKeyboardButton(
                _query_btn_label(i, l),
                callback_data=f"qdetail:{l['id']}:0"),
        ])
    kb.append([InlineKeyboardButton("☰ Trang chính", callback_data="menu:back")])
    await update.message.reply_text("\n".join(lines), parse_mode="HTML",
                                    reply_markup=InlineKeyboardMarkup(kb))


async def show_query_detail(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """Detail view from a query result — back goes to menu (query not persisted)."""
    q = update.callback_query
    await q.answer()
    listing_id = q.data.split(":", 1)[1].rsplit(":", 1)[0]  # qdetail:tg:<hex>:0
    l = usable_listing(q.from_user.id, listing_id)
    if not l:
        await q.edit_message_text("Tin này không còn nữa.", reply_markup=menu_button_keyboard())
        return
    p = l["parsed"]
    labels = listing_labels(p, l.get("status"))
    lines = [
        f"<b>{html.escape(listing_line(l))}</b>",
        f"📸 {listing_rules.listing_photo_count(l)} ảnh | 👀 {l['view_count']} lượt xem",
        f"📅 Đăng {rel_time(l['created_at'])}",
        f"Trạng thái: {STATUS_EMOJI.get(l['status'], '')} {l['status']}",
    ]
    if listing_area_text(p):
        lines.append(f"Diện tích: {listing_area_text(p)}")
    if p.get("furnishing"):
        lines.append(f"Nội thất: {_FURN_SHORT.get(p['furnishing'], p['furnishing'])}")
    kb = []
    if l["status"] not in ("rented", "negotiating", "deposited", "deleted"):
        kb.append([InlineKeyboardButton("🔑 Đánh dấu đã cho thuê",
                                       callback_data=f"qrented:{listing_id}")])
    kb.append([InlineKeyboardButton("☰ Trang chính", callback_data="menu:back")])
    await q.edit_message_text("\n".join(lines), parse_mode="HTML",
                              reply_markup=InlineKeyboardMarkup(kb))


async def mark_query_rented(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    listing_id = q.data.split(":", 1)[1]  # qrented:tg:<hex>
    await _apply_rented(update, ctx, listing_id,
                        InlineKeyboardButton("☰ Trang chính", callback_data="menu:back"))


async def _apply_rented(update: Update, ctx: ContextTypes.DEFAULT_TYPE, listing_id, back_button):
    """Shared by the list button (rented) and the search-detail button (qrented):
    change status, then the follow-ups. Only the back button differs."""
    q = update.callback_query
    result = (listing_rules.change_listing_status(q.from_user.id, listing_id,
                                                  "rented", source="bot")
              if listing_id else {"ok": False, "kind": "not_found"})
    if not result["ok"]:
        await q.edit_message_text("Tin này không còn nữa.", reply_markup=menu_button_keyboard())
        return
    offer = deals.offer_deal_after_status(q.from_user.id, "rented", result.get("kind"))
    buttons = []
    if offer:
        buttons.append([InlineKeyboardButton("📝 Ghi giao dịch", callback_data="deal:new")])
    buttons.append([back_button])
    await natural_delay(update)
    text = f"Đã đánh dấu cho thuê 🔑 Chúc mừng {get_pronoun(q.from_user.id)}!"
    if offer:
        text += ("\n\n📝 Ghi giao dịch luôn nhé?" if deals.commission_optional()      # NOCOMM 13/12 N16
                 else "\n\n📝 Ghi giao dịch để tính hoa hồng nhé?")
    await q.edit_message_text(text, reply_markup=InlineKeyboardMarkup(buttons))
    from listings import feat_rented_by      # DEAL30 D7
    await feat_rented_by.ask_after_rented(getattr(ctx, "bot", None), q.from_user.id, listing_id, result.get("kind"))


# ---------------------------------------------------------------- my listings

async def show_my_listings(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    uid = q.from_user.id
    # callback: menu:list:{page}:{filter_str}  e.g. menu:list:0:s:a,br:2
    rest = q.data[len("menu:list:"):]
    parts = rest.split(":", 1)
    page = int(parts[0]) if parts[0].isdigit() else 0
    fstr = parts[1] if len(parts) > 1 else "s:a"
    f = _parse_filter_str(_unpack_filter_callback(fstr))
    if "s" not in f:
        f["s"] = "a"
    fstr = _filter_callback(_build_filter_str(f) or "s:a")

    per = 5
    sf = _filters_to_search(f)
    total = db.count_search(uid, sf)
    # V3b (17/11): căn nháp xếp cuối danh sách (xếp ở đây, trên toàn bộ kết quả khớp bộ lọc, rồi mới cắt trang).
    every = db.search_listings(uid, sf, limit=max(total, 1), offset=0)
    every.sort(key=lambda x: x.get("status") == "draft")   # sort ổn định: giữ thứ tự cũ trong mỗi nhóm
    items = every[page * per:(page + 1) * per]

    # header with active filter description
    desc = _describe_ui_filters(f)
    has_extra = any(k in f for k in ("br", "pr", "di"))
    if not items:
        msg = (f"{get_pronoun(uid).capitalize()} chưa có tin nào. Bấm 📝 Gửi tin mới để bắt đầu nhé!"
               if total == 0 and not has_extra else
               f"Không có tin nào khớp bộ lọc ({desc}) {get_pronoun(uid)} ơi. "
               "Thử nới điều kiện ra nhé?")
        kb = [[InlineKeyboardButton("❌ Xóa bộ lọc",
                                    callback_data="menu:list:0:s:a")]] \
            if has_extra else None
        await q.edit_message_text(
            msg,
            reply_markup=InlineKeyboardMarkup(kb) if kb else menu_button_keyboard())
        return

    lines = [f"<b>📋 Tin của {get_pronoun(uid)} ({total}):</b>"]
    if has_extra or f.get("s", "a") != "a":
        lines.append(f"🔍 Bộ lọc hiện tại: {desc}")
    kb = []

    # row 1: status quick filters
    srow = []
    has_drafts = db.count_search(uid, {"status": "draft"}) > 0 or f.get("s") == "d"
    for key, code in (("all", "a"), ("active", "t"), ("inactive", "r"), ("draft", "d")):
        if code == "d" and not has_drafts:
            continue
        label = LIST_FILTERS[key]["label"]
        mark = "● " if f.get("s", "a") == code else ""
        nf = dict(f)
        nf["s"] = code
        srow.append(InlineKeyboardButton(
            f"{mark}{label}",
            callback_data=f"menu:list:0:{_filter_callback(_build_filter_str(nf))}"))
    kb.append(srow)

    # row 2: one button opens the PN / Giá / Khu vực picker (V3b)
    any_attr = any(f.get(k) for k in ("br", "pr", "di"))
    kb.append([InlineKeyboardButton(
        ("● " if any_attr else "") + "🔎 Lọc theo PN · Giá · Khu vực",
        callback_data=f"flt:menu:{page}:{fstr}")])

    # listings (2-line display, ━━━ separator); one number button per row, in one line (V3b)
    numrow = []
    for i, l in enumerate(items, start=page * per + 1):
        if i > page * per + 1:
            lines.append("━━━━━━━━━━━━")
        lines.append(f"{i}. {html.escape(listing_line(l))}")
        numrow.append(InlineKeyboardButton(
            f"{i}", callback_data=f"detail:{l['id']}:{page}:{fstr}"))

    if numrow:
        kb.append(numrow)

    # clear-all row (only when extra filters active)
    if has_extra:
        kb.append([InlineKeyboardButton("❌ Xóa bộ lọc",
                                        callback_data="menu:list:0:s:a")])

    nav = []
    if page > 0:
        nav.append(InlineKeyboardButton(
            "⬅️ Trang trước", callback_data=f"menu:list:{page-1}:{fstr}"))
    if (page + 1) * per < total:
        nav.append(InlineKeyboardButton(
            "➡️ Xem thêm", callback_data=f"menu:list:{page+1}:{fstr}"))
    if nav:
        kb.append(nav)
    kb.append([InlineKeyboardButton("☰ Trang chính", callback_data="menu:back")])
    await natural_delay(update)
    await q.edit_message_text("\n".join(lines), parse_mode="HTML",
                              reply_markup=InlineKeyboardMarkup(kb))


# ---------------------------------------------------------------- filter pickers

async def show_filter_picker(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """Show bedroom / price / district picker. callback: flt:{kind}:{page}:{fstr}"""
    q = update.callback_query
    await q.answer()
    parts = q.data.split(":", 3)  # flt, kind, page, fstr
    kind = parts[1]
    page = parts[2]
    fstr = parts[3] if len(parts) > 3 else "s:a"
    f = _parse_filter_str(_unpack_filter_callback(fstr))
    fstr = _filter_callback(_build_filter_str(f) or "s:a")

    kb = []
    if kind == "menu":
        for k, label in (("br", "🛏️ PN"), ("pr", "💰 Giá"), ("di", "📍 Khu vực")):
            mark = "● " if f.get(k) else ""
            kb.append([InlineKeyboardButton(
                f"{mark}{label}", callback_data=f"flt:{k}:{page}:{fstr}")])
        kb.append([InlineKeyboardButton(
            "⬅️ Quay lại", callback_data=f"menu:list:{page}:{fstr}")])
        await q.edit_message_text("Chọn tiêu chí lọc:", reply_markup=InlineKeyboardMarkup(kb))
        return
    if kind == "br":
        title = "Chọn số phòng ngủ:"
        for code, label in BR_OPTIONS:
            mark = "● " if f.get("br") == code else ""
            nf = dict(f)
            nf["br"] = code
            kb.append([InlineKeyboardButton(
                f"{mark}{label}",
                callback_data=f"menu:list:0:{_filter_callback(_build_filter_str(nf))}")])
    elif kind == "pr":
        title = "Chọn khoảng giá thuê:"
        for code, (label, _, _) in PRICE_RANGES.items():
            mark = "● " if f.get("pr") == code else ""
            nf = dict(f)
            nf["pr"] = code
            kb.append([InlineKeyboardButton(
                f"{mark}{label}",
                callback_data=f"menu:list:0:{_filter_callback(_build_filter_str(nf))}")])
    elif kind == "di":
        title = "Chọn khu vực:"
        for code, label in DISTRICT_CODES.items():
            mark = "● " if f.get("di") == code else ""
            nf = dict(f)
            nf["di"] = code
            kb.append([InlineKeyboardButton(
                f"{mark}{label}",
                callback_data=f"menu:list:0:{_filter_callback(_build_filter_str(nf))}")])
    else:
        return

    # "clear this filter" option
    if f.get(kind):
        nf = dict(f)
        nf.pop(kind, None)
        kb.append([InlineKeyboardButton(
            "❌ Bỏ điều kiện lọc này",
            callback_data=f"menu:list:0:{_filter_callback(_build_filter_str(nf) or 's:a')}")])
    kb.append([InlineKeyboardButton(
        "⬅️ Quay lại", callback_data=f"menu:list:{page}:{fstr}")])
    await q.edit_message_text(title, reply_markup=InlineKeyboardMarkup(kb))


def parse_status_cb(data):
    """Parse 'setstatus:tg:<hex>:<new_status>:<page>:<filter_str>'.
    Returns (listing_id, new_status, page, filter_str)."""
    import re as _re
    rest = data[len("setstatus:"):]
    m = _re.match(r"^(tg:[0-9a-f]+):([a-z_]+):(\d+)(?::(.+))?$", rest)
    if not m:
        return None, None, "0", "s:a"
    return m.group(1), m.group(2), m.group(3), _filter_callback(m.group(4) or "s:a")


def _detail_content(l, page, filt):
    """Build (text, InlineKeyboardMarkup) for a listing detail view."""
    filt = _filter_callback(filt)
    p = l["parsed"]
    labels = listing_labels(p, l.get("status"))
    lines = [
        f"<b>{html.escape(listing_line(l))}</b>",
        f"📸 {listing_rules.listing_photo_count(l)} ảnh | 👀 {l['view_count']} lượt xem",
        f"📅 Đăng {rel_time(l['created_at'])}",
        f"Trạng thái: {STATUS_EMOJI.get(l['status'], '')} "
        f"{STATUS_LABEL.get(l['status'], l['status'])}",
    ]
    if listing_area_text(p):
        lines.append(f"Diện tích: {listing_area_text(p)}")
    if p.get("furnishing"):
        lines.append(f"Nội thất: {_FURN_SHORT.get(p['furnishing'], p['furnishing'])}")

    if labels["availability"]["label"]:
        lines.append("Còn trống: " + labels["availability"]["label"])
    if labels["pet_policy"]:
        lines.append("Thú cưng: " + labels["pet_policy"])
    if labels["view"]:
        lines.append("View: " + ", ".join(labels["view"]))

    # completeness score + suggestions (listing's own data only)
    score = listing_rules.listing_quality(l)
    missing = listing_rules.listing_quality_missing(l)
    lines.append(f"📊 Độ đầy đủ: {score}%")
    if missing:
        lines.append(f"💡 Để tin nổi bật hơn, {get_pronoun(l.get('broker_id'))} bổ sung giúp em:")
        for m in missing:
            lines.append(f"   • {m}")

    # This is a persisted-row detail view; new-listing save validation stays strict.
    missing_required = listing_rules.missing_required_fields(
        l, allow_legacy_pet_friendly=True)
    if missing_required:
        lines.append("Thiếu thông tin: " + ", ".join(m["label"] for m in missing_required))

    kb = []
    if missing_required and missing_required[0]["field"] in listing_rules.EDITABLE_LISTING_FIELDS:
        kb.append([InlineKeyboardButton(
            "✏️ Bổ sung " + missing_required[0]["label"],
            callback_data=f"editfield:{l['id']}:{missing_required[0]['field']}:{page}:{filt}")])

    # refresh prompt for old listings (>30 days)
    age_days = (time.time() - db.confirmed_ts(l)) / 86400
    if age_days > 30:
        lines.append(
            f"\n💡 Tin này đã {int(age_days)} ngày rồi, "
            f"{get_pronoun(l.get('broker_id')).capitalize()} có muốn làm mới không?")
        kb.append([InlineKeyboardButton(
            "🔄 Làm mới tin",
            callback_data=f"refresh:{l['id']}:{page}:{filt}")])

    # status toggle buttons
    if l["status"] in ("draft", "pending_info", "submitted"):
        kb.append([
            InlineKeyboardButton(
                "🔑 Đã cho thuê",
                callback_data=f"setstatus:{l['id']}:rented:{page}:{filt}"),
            InlineKeyboardButton(
                "🤝 Đàm phán",
                callback_data=f"setstatus:{l['id']}:negotiating:{page}:{filt}"),
        ])
        kb.append([
            InlineKeyboardButton(
                "💰 Đã đặt cọc",
                callback_data=f"setstatus:{l['id']}:deposited:{page}:{filt}"),
        ])
    elif l["status"] in ("rented", "negotiating", "deposited"):
        kb.append([InlineKeyboardButton(
            "✅ Đánh dấu còn trống",
            callback_data=f"setstatus:{l['id']}:submitted:{page}:{filt}")])

    kb.append([InlineKeyboardButton(
        "✏️ Sửa tin",
        callback_data=f"edit:{l['id']}:{page}:{filt}")])
    if l["status"] in ("submitted", "uncertain"):
        kb.append([InlineKeyboardButton(
            "👥 Khách phù hợp với căn này",
            callback_data=f"lclients:{l['id']}")])
    kb.append([InlineKeyboardButton(
        "📅 Đặt lịch xem",
        callback_data=f"vw:lc:{l['id']}")])
    kb.append([
        InlineKeyboardButton(
            "📸 Xem ảnh",
            callback_data=f"photos:{l['id']}:{page}:{filt}"),
        InlineKeyboardButton(
            "➕ Thêm ảnh",
            callback_data=f"addphoto:{l['id']}:{page}:{filt}"),
    ])
    kb.append([InlineKeyboardButton(
        "🗑 Xóa tin",
        callback_data=f"delete:{l['id']}:{page}:{filt}")])
    kb.append([InlineKeyboardButton(
        "⬅️ Danh sách",
        callback_data=f"menu:list:{page}:{filt}")])
    return "\n".join(lines), InlineKeyboardMarkup(kb)


async def show_detail(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    listing_id, page, filt = parse_listing_cb(q.data, "detail")
    l = usable_listing(q.from_user.id, listing_id) if listing_id else None
    if not l:
        await q.edit_message_text("Tin này không còn nữa.", reply_markup=menu_button_keyboard())
        return
    text, kb = _detail_content(l, page, filt)
    await q.edit_message_text(text, parse_mode="HTML", reply_markup=kb)


async def _send_debt_refusal(q, text):
    """DEBTGATE: a re-post refused for an overdue fee says why and opens /v3/pay (button 'Đã thanh toán')."""
    from account import debt_text
    await q.message.reply_text(text, reply_markup=debt_text.pay_markup())


async def set_status_cb(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """Handle extended status buttons: rented / negotiating / deposited /
    submitted. Re-renders the detail view."""
    q = update.callback_query
    listing_id, new_status, page, filt = parse_status_cb(q.data)
    result = {"ok": False, "kind": "not_found"}
    if listing_id and new_status in ("submitted", "rented",
                                     "negotiating", "deposited"):
        result = listing_rules.change_listing_status(
            q.from_user.id, listing_id, new_status, source="bot")
    refusal_text = listing_rules.listing_status_refusal_text(result["kind"], q.from_user.id)
    if result.get("kind") == "debt_overdue":
        await q.answer()
        await _send_debt_refusal(q, refusal_text)
    else:
        await q.answer(refusal_text, show_alert=bool(refusal_text))
    l = usable_listing(q.from_user.id, listing_id) if listing_id else None
    if not l:
        await q.edit_message_text("Tin này không còn nữa.", reply_markup=menu_button_keyboard())
        return
    text, kb = _detail_content(l, page, filt)
    if deals.offer_deal_after_status(q.from_user.id, new_status, result.get("kind")):
        kb = InlineKeyboardMarkup([[InlineKeyboardButton("📝 Ghi giao dịch", callback_data="deal:new")]] + list(kb.inline_keyboard))
        if deals.commission_optional():        # NOCOMM 13/12 N17 (Khanh duyệt nguyên văn)
            text = (f"🔑 Đã chuyển sang Đã cho thuê. {get_pronoun(q.from_user.id).capitalize()} ghi giao dịch luôn nhé?\n\n" + text)
        else:
            text = (f"🔑 Đã chuyển sang Đã cho thuê. {get_pronoun(q.from_user.id).capitalize()} ghi giao dịch luôn để tính hoa hồng nhé?\n\n" + text)
    await natural_delay(update)
    await q.edit_message_text(text, parse_mode="HTML", reply_markup=kb)
    if new_status == "rented":
        from listings import feat_rented_by      # DEAL30 D7: "is it {renter}?" when a TrueNest renter had this home
        await feat_rented_by.ask_after_rented(getattr(ctx, "bot", None), q.from_user.id, listing_id, result.get("kind"))


async def refresh_listing_cb(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """Confirm a listing remains available; creation date never changes."""
    q = update.callback_query
    await q.answer()
    listing_id, page, filt = parse_listing_cb(q.data, "refresh")
    result = {"ok": False, "velocity_warning": False}
    if listing_id:
        result = listing_rules.refresh_listing(q.from_user.id, listing_id, "available", source="bot")
    if result.get("kind") == "debt_overdue":
        await _send_debt_refusal(q, listing_rules.listing_status_refusal_text("debt_overdue", q.from_user.id))
        return
    l = usable_listing(q.from_user.id, listing_id) if listing_id else None
    if not l:
        await q.edit_message_text("Tin này không còn nữa.", reply_markup=menu_button_keyboard())
        return
    text, kb = _detail_content(l, page, filt)
    await natural_delay(update)
    await q.edit_message_text(
        "Đã xác nhận tin còn trống ✓" + (
            "\n⚠️ " + result["warning_vi"] if result.get("velocity_warning") else "") + "\n\n" + text,
        parse_mode="HTML", reply_markup=kb)


async def mark_rented(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    listing_id, page, filt = parse_listing_cb(q.data, "rented")
    await _apply_rented(update, ctx, listing_id,
                        InlineKeyboardButton("⬅️ Danh sách", callback_data=f"menu:list:{page}:{filt}"))


async def delete_listing(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """Step 1: ask for confirmation before deleting."""
    q = update.callback_query
    await q.answer()
    listing_id, page, filt = parse_listing_cb(q.data, "delete")
    l = usable_listing(q.from_user.id, listing_id) if listing_id else None
    if not l:
        await q.edit_message_text("Tin này không còn nữa.",
                                  reply_markup=menu_button_keyboard())
        return
    text = (
        f"{get_pronoun(q.from_user.id).capitalize()} có chắc chắn muốn xóa tin đăng này không? "
        "Hành động này không thể hoàn tác.\n\n"
        f"🏠 {listing_line(l)}"
    )
    kb = InlineKeyboardMarkup([[
        InlineKeyboardButton(
            "✅ Xóa luôn",
            callback_data=f"delconfirm:{l['id']}:{page}:{filt}"),
        InlineKeyboardButton(
            "❌ Giữ lại",
            callback_data=f"delcancel:{l['id']}:{page}:{filt}"),
    ]])
    await q.edit_message_text(text, reply_markup=kb)


async def delete_confirm_cb(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """Step 2a: broker confirmed — actually delete."""
    q = update.callback_query
    await q.answer()
    listing_id, page, filt = parse_listing_cb(q.data, "delconfirm")
    result = (listing_rules.change_listing_status(q.from_user.id, listing_id,
                                                  "deleted", source="bot")
              if listing_id else {"ok": False, "kind": "not_found"})
    if not result["ok"]:
        await q.edit_message_text("Tin này không còn nữa.", reply_markup=menu_button_keyboard())
        return
    await q.edit_message_text("Em đã xóa tin đăng. 🗑",
                              reply_markup=InlineKeyboardMarkup([[
                                  InlineKeyboardButton(
                                      "⬅️ Danh sách",
                                      callback_data=f"menu:list:{page}:{filt}")]]))
    return True


async def delete_cancel_cb(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """Step 2b: broker cancelled — back to listing detail."""
    q = update.callback_query
    await q.answer()
    listing_id, page, filt = parse_listing_cb(q.data, "delcancel")
    l = usable_listing(q.from_user.id, listing_id) if listing_id else None
    if not l:
        await q.edit_message_text("Tin này không còn nữa.",
                                  reply_markup=menu_button_keyboard())
        return
    text, kb = _detail_content(l, page, filt)
    await q.edit_message_text(text, parse_mode="HTML", reply_markup=kb)


# ---------------------------------------------------------------- listing photos

def _photo_caption(l):
    """Short plain-text caption for the photo album."""
    p = l["parsed"]
    label = listing_rules.listing_display_name(p)
    price = fmt_price(p.get("price_vnd"))
    bits = label
    return (f"📸 {listing_rules.listing_photo_count(l)} ảnh — "
            f"🏠 {bits}, {price}/tháng")


async def view_photos_cb(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if update.callback_query.data.startswith("photos:del:"):
        return await photo_delete_confirm_cb(update, ctx)
    if update.callback_query.data.startswith("photos:keep:"):
        return await photo_delete_keep_cb(update, ctx)
    """[📸 Xem ảnh] — send all listing photos back as Telegram album(s),
    then offer to delete individual photos by number."""
    q = update.callback_query
    await q.answer()
    listing_id, page, filt = parse_listing_cb(q.data, "photos")
    l = usable_listing(q.from_user.id, listing_id) if listing_id else None
    if not l:
        await q.edit_message_text("Tin này không còn nữa.",
                                  reply_markup=menu_button_keyboard())
        return
    entries = listing_photos.list_entries(l)
    media_entries = [(entry, listing_photos.telegram_media(entry))
                     for entry in entries]
    media_entries = [(entry, media) for entry, media in media_entries if media]
    if not media_entries:
        await q.message.reply_text(
            f"Tin này chưa có ảnh. {get_pronoun(q.from_user.id).capitalize()} gửi ảnh cho em nhé? 😊")
        return
    chat_id = update.effective_chat.id
    caption = _photo_caption(l)
    # Telegram allows max 10 media per group — chunk if more.
    for gi, start in enumerate(range(0, len(media_entries), 10)):
        chunk = media_entries[start:start + 10]
        media = [InputMediaPhoto(
            media=value,
            caption=caption if gi == 0 and i == 0 else None)
            for i, (_entry, value) in enumerate(chunk)]
        try:
            await ctx.bot.send_media_group(chat_id, media)
        except Exception:
            log.warning("send_media_group failed for %s", listing_id)
            await q.message.reply_text(
                f"Em gửi ảnh bị lỗi, {get_pronoun(q.from_user.id)} thử lại giúp em nhé 😅")
            return
    ctx.user_data["photo_delete"] = {
        "listing_id": listing_id, "page": page, "filt": filt,
        "entry_ids": [entry["id"] for entry, _media in media_entries],
    }
    photos = media_entries
    await ctx.bot.send_message(
        chat_id,
        f"{get_pronoun(q.from_user.id).capitalize()} muốn xóa ảnh nào? Gửi số thứ tự ảnh cần xóa "
        f"(ví dụ: 1, 3 — tổng {len(photos)} ảnh), hoặc gõ “bỏ qua” để giữ nguyên.")


async def _handle_photo_delete_answer(update, ctx, pd, text):
    """Broker typed photo numbers to delete (or 'bỏ qua' to skip)."""
    uid = update.effective_user.id
    if text.strip().lower() in ("bỏ qua", "bo qua", "skip"):
        ctx.user_data.pop("photo_delete", None)
        await update.message.reply_text("Em sẽ giữ nguyên danh sách ảnh. ✓",
                                        reply_markup=menu_button_keyboard())
        return
    listing = db.get_listing(pd["listing_id"])
    if not listing:
        ctx.user_data.pop("photo_delete", None)
        await update.message.reply_text("Tin này không còn nữa.",
                                        reply_markup=menu_button_keyboard())
        return
    entries = listing_photos.list_entries(listing)
    displayed_ids = pd.get("entry_ids") or [entry["id"] for entry in entries]
    n = len(displayed_ids)
    nums = set()
    for part in text.replace("，", ",").split(","):
        part = part.strip()
        if part.isdigit():
            i = int(part)
            if 1 <= i <= n:
                nums.add(i)
    if not nums:
        await update.message.reply_text(
            f"{get_pronoun(uid).capitalize()} vui lòng gửi số thứ tự từ 1 đến {n} (ví dụ: 1, 3), "
            "hoặc gõ “bỏ qua” để giữ nguyên ảnh.")
        return
    picked = sorted(nums)
    mask, sig = photo_rules.delete_choice_token(displayed_ids, picked)
    remaining_after = max(0, listing_photos.photo_count(entries) - len(picked))
    ctx.user_data.pop("photo_delete", None)
    await update.message.reply_text(
        photo_rules.delete_question_text(get_pronoun(uid), picked, remaining_after),
        reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton(
            f"🗑 Xóa {len(picked)} ảnh", callback_data=f"photos:del:{pd['listing_id']}:{mask}:{sig}"),
            InlineKeyboardButton("↩️ Giữ lại", callback_data=f"photos:keep:{pd['listing_id']}")]]))


async def photo_delete_keep_cb(update, ctx):
    q = update.callback_query
    await q.answer()
    await q.edit_message_text("Em sẽ giữ nguyên danh sách ảnh. ✓", reply_markup=menu_button_keyboard())


async def photo_delete_confirm_cb(update, ctx):
    q = update.callback_query
    await q.answer()
    parts = q.data.split(":")
    if len(parts) < 6:
        await q.edit_message_text("Tin này không còn nữa.", reply_markup=menu_button_keyboard())
        return
    _prefix, _kind = parts[:2]
    lid, mask, sig = ":".join(parts[2:-2]), parts[-2], parts[-1]
    listing = usable_listing(q.from_user.id, lid)
    if not listing:
        await q.edit_message_text("Tin này không còn nữa.", reply_markup=menu_button_keyboard())
        return
    ids = [e["id"] for e in listing_photos.list_entries(listing) if listing_photos.telegram_media(e)]
    selected = photo_rules.resolve_delete_choice(ids, mask, sig)
    if selected is None:
        await q.edit_message_text(f"Danh sách ảnh đã đổi từ lúc {get_pronoun(q.from_user.id)} chọn nên {get_pronoun(q.from_user.id)} chưa xóa gì.", reply_markup=menu_button_keyboard())
        return
    result = write_core.delete_listing_photos(q.from_user.id, lid, selected, source="bot")
    if not result["ok"]:
        await q.edit_message_text("Tin này không còn nữa.", reply_markup=menu_button_keyboard())
        return
    await q.edit_message_text(photo_rules.delete_result_text(
        get_pronoun(q.from_user.id), result["deleted"], result["remaining"]),
        reply_markup=menu_button_keyboard())


async def cmd_skip_photo_delete(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """/skip — cancel the photo-delete prompt."""
    if ctx.user_data.pop("photo_delete", None) is not None:
        await update.message.reply_text("Em sẽ giữ nguyên danh sách ảnh. ✓",
                                        reply_markup=menu_button_keyboard())


async def add_photos_cb(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """[➕ Thêm ảnh] — enter 'adding photos' mode for this listing."""
    q = update.callback_query
    await q.answer()
    listing_id, page, filt = parse_listing_cb(q.data, "addphoto")
    uid = update.effective_user.id
    # flush any pending buffer for another listing first
    if uid in _addphoto_pending:
        await _commit_addphotos(uid, update.effective_chat.id, ctx)
    l = usable_listing(uid, listing_id) if listing_id else None
    if not l:
        await q.edit_message_text("Tin này không còn nữa.",
                                  reply_markup=menu_button_keyboard())
        return
    ctx.user_data["adding_photos"] = {
        "listing_id": listing_id, "page": page, "filt": filt,
    }
    await q.message.reply_text(
        f"{get_pronoun(uid).capitalize()} gửi ảnh cần thêm vào tin đăng này nhé. "
        "Có thể gửi nhiều ảnh cùng lúc. 📥\n"
        "Gõ /huy để hủy thao tác.")


async def _handle_add_photo(update, ctx, addp, file_id, caption):
    """Buffer one photo for 'adding photos' mode; commit after quiet."""
    uid = update.effective_user.id
    pend = _addphoto_pending.get(uid)
    if pend and pend.get("task"):
        pend["task"].cancel()
    if pend is None or pend.get("listing_id") != addp["listing_id"]:
        pend = {"listing_id": addp["listing_id"], "photos": [],
                "captions": [], "task": None}
        _addphoto_pending[uid] = pend
    listing = db.get_listing(addp["listing_id"])
    current = photo_rules.photo_count(listing)
    accepted, refused = photo_rules.can_add(current + len(pend["photos"]), 1)
    if not accepted:
        await update.message.reply_text(photo_rules.REASON_MESSAGES[refused])
        return
    pend["photos"].append(file_id)
    if caption:
        pend["captions"].append(caption)
    pend["task"] = asyncio.create_task(
        _flush_addphoto(uid, update.effective_chat.id, ctx))


async def _flush_addphoto(uid, chat_id, ctx):
    """Debounced commit for 'adding photos' mode."""
    try:
        await asyncio.sleep(ADD_PHOTO_WINDOW)
    except asyncio.CancelledError:
        return  # superseded by a newer photo
    await _commit_addphotos(uid, chat_id, ctx)


async def _commit_addphotos(uid, chat_id, ctx):
    """Write buffered photos to the listing and confirm to the broker."""
    pend = _addphoto_pending.pop(uid, None)
    if not pend or not pend["photos"]:
        return
    if pend.get("task"):
        pend["task"].cancel()
    listing = db.get_listing(pend["listing_id"])
    if not listing:
        return
    accepted, refused = photo_rules.can_add(photo_rules.photo_count(listing),
                                            len(pend["photos"]))
    added = pend["photos"][:accepted]
    if not added:
        await ctx.bot.send_message(chat_id, photo_rules.REASON_MESSAGES[refused])
        return
    result = write_core.attach_photos(uid, pend["listing_id"], added, source="bot")
    if result["kind"] == "not_found":
        return
    try:
        from intake import feat_intake  # lazy: avoid cycle
        from media import photos as _photos  # lazy: avoid cycle
        token = getattr(config, "BOT_TOKEN", "")
        if token:
            added_entries = listing_photos.list_entries(
                db.get_listing(pend["listing_id"]))[-len(added):]
            asyncio.create_task(feat_intake._upload_photos_and_check_dups(
                _photos, pend["listing_id"], list(added), token,
                chat_id, uid, ctx, get_pronoun(uid),
                entry_ids=[entry["id"] for entry in added_entries]))
    except Exception:
        log.warning("R2 photo upload task failed to start for %s",
                    pend["listing_id"], exc_info=True)
    photos = listing_photos.list_entries(db.get_listing(pend["listing_id"]))
    raw = listing["raw_text"]
    if pend["captions"]:
        raw = (raw + "\n" + "\n".join(pend["captions"])).strip()
    listing_history.update_as_broker(pend["listing_id"], raw_text=raw)
    ctx.user_data.pop("adding_photos", None)
    try:
        await ctx.bot.send_message(
            chat_id,
            f"Em đã thêm {len(added)} ảnh vào tin rồi nhé ✓ "
            f"(tổng {len(photos)} ảnh)",
            reply_markup=menu_button_keyboard())
        if refused:
            await ctx.bot.send_message(chat_id, photo_rules.REASON_MESSAGES[refused])
    except Exception:
        pass


async def cmd_cancel_addphoto(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """/huy — cancel whatever step is waiting for this user's input."""
    from intake import feat_intake  # lazy: avoid cycle
    uid = update.effective_user.id
    cancelled_collection = False
    for key, entry in list(_media_groups.items()):
        if entry.get("uid") != uid:
            continue
        if _cc.of_source(entry.get("forward_source")) != _cc.origin():
            continue   # CHANNELQ: an album still arriving from another channel is not ours to stop
        task = entry.get("task")
        if task:
            task.cancel()
        _media_groups.pop(key, None)
        cancelled_collection = True
    cancelled = await feat_intake.release_pending_steps(
        ctx, uid, update.effective_chat.id)
    note = ("Đã hủy rồi nhé 😊" if cancelled_collection or cancelled
            else "Hiện không có bước nào đang chờ để hủy ạ.")
    if _cc.origin() != "telegram":
        # CHANNELQ (Khanh 27/11 "huy ở bên này thì hiện ở đó chứ"): /huy typed on
        # Zalo / WhatsApp gets the same note back on that channel only, once, without
        # opening a Q&A session; nothing is said on Telegram.
        from db import bridge as bridge_db
        from intake.bridge_relay import build_bridge_text
        text, _styles = build_bridge_text(note, [])
        bridge_db.add_relay(uid, _cc.origin(), text, [], None, require_session=False)
    else:
        await update.message.reply_text(note, reply_markup=menu_button_keyboard())
    # V8: bước dở đã hủy như cũ; tin đang giữ thì hỏi riêng (không tự xoá hàng loạt).
    await feat_intake.offer_cancel_all_held(
        ctx, uid, update.effective_chat.id)


# ---------------------------------------------------------------- edit listing

EDIT_FIELDS = [
    ("min_lease_months", "Thuê tối thiểu"),
    ("price_vnd", "💰 Giá thuê"),
    ("primary_phone", "📱 SĐT"),
    ("description", "📝 Mô tả"),
    ("bedrooms", "🛏️ Số phòng ngủ"),
    ("area_m2", "📐 Diện tích"),
    ("location", "📍 Địa chỉ/Khu vực"),
    ("furnishing", "🛋️ Nội thất"),
    ("property_type", "🏠 Loại nhà"),
    ("bathrooms", "🚿 Số phòng tắm"),
    ("deposit_months", "💰 Số tháng cọc"),
    ("available_from", "📅 Ngày trống"),
    ("pet_policy", "🐾 Nuôi thú cưng"),
    ("lease_type", "📄 Loại hợp đồng"),
    ("electricity_unit", "⚡ Đơn vị điện"),
    ("water_unit", "💧 Đơn vị nước"),
    ("foreigner_ok", "🌍 Khách nước ngoài"),
    ("ev_policy", "🔌 Xe điện"),
]

CODE_EDIT_FIELDS = frozenset({
    "pet_policy", "lease_type", "electricity_unit", "water_unit",
    "foreigner_ok", "ev_policy",
})


def parse_edit_cb(data, action):
    """Parse edit callbacks. Listing ids contain a colon (tg:<hex>).

    - 'edit:<lid>:<page>[:<filt>]'
    - 'editpick:<lid>'
    - 'editfield:<lid>:<field>:<page>[:<filt>]'
    - 'editval:<lid>:<field>:<val>:<page>[:<filt>]'
    - 'editcancel:<lid>:<page>[:<filt>]'
    Returns dict with keys lid/field/val/page/filt (None when absent).
    """
    import re as _re
    rest = data[len(action) + 1:]
    out = {"lid": None, "field": None, "val": None, "page": "0", "filt": "s:a"}
    if action == "editpick":
        m = _re.match(r"^(tg:[0-9a-f]+)$", rest)
        if m:
            out["lid"] = m.group(1)
        return out
    if action == "editval":
        m = _re.match(
            r"^(tg:[0-9a-f]+):([a-z_]+):([a-z0-9_+\-]+):(\d+)(?::(.+))?$", rest)
        if m:
            out.update({"lid": m.group(1), "field": m.group(2),
                        "val": m.group(3), "page": m.group(4),
                        "filt": _filter_callback(m.group(5) or "s:a")})
        return out
    if action == "editfield":
        m = _re.match(
            r"^(tg:[0-9a-f]+):([a-z_]+):(\d+)(?::(.+))?$", rest)
        if m:
            out.update({"lid": m.group(1), "field": m.group(2),
                        "page": m.group(3), "filt": _filter_callback(m.group(4) or "s:a")})
        return out
    # edit / editcancel
    m = _re.match(r"^(tg:[0-9a-f]+):(\d+)(?::(.+))?$", rest)
    if m:
        out.update({"lid": m.group(1), "page": m.group(2),
                    "filt": _filter_callback(m.group(3) or "s:a")})
    return out


async def _show_edit_picker(q, listing_id, page, filt, ctx=None):
    filt = _filter_callback(filt)
    l = usable_listing(q.from_user.id, listing_id)
    if not l:
        await q.edit_message_text("Tin này không còn nữa.",
                                  reply_markup=menu_button_keyboard())
        return
    # EDITREPLY (Khanh 29/11): text typed after "muốn sửa gì?" edits this listing.
    from listings import edit_pick
    edit_pick.arm(ctx, listing_id, page, filt)
    # Compact picker: the old picker rendered every field (18 buttons).  Keep
    # the five high-frequency actions here; old messages still dispatch every
    # legacy editfield/editval/editcancel callback through bot.py.
    status_target = "rented" if l.get("status") not in ("rented", "negotiating", "deposited") else "submitted"
    status_label = "🔑 Đánh dấu đã cho thuê" if status_target == "rented" else "✅ Đánh dấu còn trống"
    kb = [
        [InlineKeyboardButton("💰 Giá thuê",
                             callback_data=f"editfield:{listing_id}:price_vnd:{page}:{filt}")],
        [InlineKeyboardButton(status_label,
                             callback_data=f"setstatus:{listing_id}:{status_target}:{page}:{filt}")],
        [InlineKeyboardButton("📸 Ảnh",
                             callback_data=f"photos:{listing_id}:{page}:{filt}")],
        [InlineKeyboardButton("📅 Ngày trống",
                             callback_data=f"editfield:{listing_id}:available_from:{page}:{filt}")],
        [InlineKeyboardButton("📱 Liên hệ",
                             callback_data=f"editfield:{listing_id}:primary_phone:{page}:{filt}")],
    ]
    kb.append([InlineKeyboardButton(
        "Sửa đầy đủ trong ứng dụng",
        web_app=WebAppInfo(url=webapp_url(f"/listings/{listing_id}/edit")))])
    await q.edit_message_text(f"{get_pronoun(q.from_user.id).capitalize()} muốn sửa gì?",
                              reply_markup=InlineKeyboardMarkup(kb))


def _edit_current_text(l, field):
    """'Giá hiện tại là …' line for the edit prompt."""
    p = l["parsed"]
    if field == "price_vnd":
        v = p.get("price_vnd")
        return f"Giá hiện tại là {fmt_price(v)}/tháng." if v else "Chưa có thông tin giá thuê."
    if field == "primary_phone":
        v = p.get("primary_phone")
        return f"Số điện thoại hiện tại: {v}." if v else "Chưa có số điện thoại."
    if field == "bedrooms":
        br = p.get("bedrooms")
        if br == 0.0:
            return "Hiện tại là studio."
        return f"Hiện tại là {int(br)}PN." if br else "Chưa có thông tin số phòng ngủ."
    if field == "area_m2":
        v = p.get("area_m2")
        return f"Diện tích hiện tại là {v:g}m²." if v else "Hiện chưa có diện tích."
    if field == "location":
        addr = ", ".join(x for x in (p.get("building_name"), p.get("street"),
                                     p.get("district")) if x)
        return f"Địa chỉ hiện tại: {addr}." if addr else "Hiện chưa có địa chỉ."
    if field == "furnishing":
        v = p.get("furnishing")
        label = {"full": "Full", "basic": "Cơ bản", "empty": "Trống"}.get(v, v)
        return f"Nội thất hiện tại: {label}." if v else "Chưa có thông tin nội thất."
    if field in CODE_EDIT_FIELDS:
        from listings.listing_codes import label
        value = p.get(field)
        return (f"Hiện tại: {label(field, value)}."
                if value else "Chưa có thông tin này.")
    if field == "pet_friendly":
        v = p.get("pet_friendly")
        if v is True:
            return "Hiện tại: cho phép nuôi thú cưng."
        if v is False:
            return "Hiện tại: không cho phép nuôi thú cưng."
        return "Chưa có thông tin về chính sách nuôi thú cưng."
    if field == "description":
        raw = ((l.get("parsed") or {}).get("description") or "").strip()
        short = raw[:120] + ("…" if len(raw) > 120 else "")
        if raw and l.get("description_source") != "broker":
            return f"Mô tả hiện tại: {short}\nKhách chưa thấy mô tả này."
        return f"Mô tả hiện tại: {short}" if raw else "Hiện chưa có mô tả."
    return ""


_EDIT_QUESTION = {
    "min_lease_months": "{pn} muốn đổi thời hạn thuê tối thiểu thành bao nhiêu tháng?",
    "price_vnd": "{pn} muốn đổi thành bao nhiêu?",
    "primary_phone": "{pn} muốn đổi thành số nào?",
    "description": "{pn} gửi mô tả mới cho em nhé?",
    "bedrooms": "{pn} muốn đổi thành mấy PN? (ghi 0 nếu là studio)",
    "area_m2": "{pn} muốn đổi thành bao nhiêu m²?",
    "location": "{pn} muốn đổi địa chỉ thành gì? (VD: " + cities.example_address() + ")",
    "furnishing": "{pn} muốn đổi nội thất? (Full / Cơ bản / Trống)",
    "pet_friendly": "{pn} muốn đổi chính sách pet?",
    "property_type": "{pn} muốn đổi loại nhà thành gì?",
    "bathrooms": "{pn} muốn đổi thành mấy phòng tắm?",
    "deposit_months": "{pn} muốn đổi số tháng cọc thành bao nhiêu?",
    "available_from": "{pn} muốn đổi ngày trống thành ngày nào?",
    "pet_policy": "{pn} chọn chính sách nuôi thú cưng giúp em nhé?",
    "lease_type": "{pn} chọn loại hợp đồng giúp em nhé?",
    "electricity_unit": "{pn} chọn cách tính tiền điện giúp em nhé?",
    "water_unit": "{pn} chọn cách tính tiền nước giúp em nhé?",
    "foreigner_ok": "{pn} chọn chính sách khách nước ngoài giúp em nhé?",
    "ev_policy": "{pn} chọn chính sách xe điện giúp em nhé?",
}


async def _prompt_edit_field(q, listing_id, field, page, filt, ctx):
    filt = _filter_callback(filt)
    if field == "pet_friendly":
        field = "pet_policy"
    l = usable_listing(q.from_user.id, listing_id)
    if not l:
        await q.edit_message_text("Tin này không còn nữa.",
                                  reply_markup=menu_button_keyboard())
        return
    ctx.user_data.pop("edit_pick", None)   # EDITREPLY: a tapped field answers, not the picker
    ctx.user_data["editing"] = {"listing_id": listing_id, "field": field,
                                "page": page, "filt": filt}
    _remember_edit_prompt(ctx.user_data["editing"], getattr(q, "message", None))
    kb = []
    if field == "pet_friendly":
        kb.append([
            InlineKeyboardButton(
                "🐾 Cho pet",
                callback_data=f"editval:{listing_id}:pet_friendly:yes:{page}:{filt}"),
            InlineKeyboardButton(
                "🚫 Không pet",
                callback_data=f"editval:{listing_id}:pet_friendly:no:{page}:{filt}"),
        ])
    elif field == "furnishing":
        kb.append([
            InlineKeyboardButton(
                "Full",
                callback_data=f"editval:{listing_id}:furnishing:full:{page}:{filt}"),
            InlineKeyboardButton(
                "Cơ bản",
                callback_data=f"editval:{listing_id}:furnishing:basic:{page}:{filt}"),
            InlineKeyboardButton(
                "Trống",
                callback_data=f"editval:{listing_id}:furnishing:empty:{page}:{filt}"),
        ])
    elif field in CODE_EDIT_FIELDS:
        from listings.listing_codes import options
        chips = [InlineKeyboardButton(
            item["label"],
            callback_data=(f"editval:{listing_id}:{field}:{item['code']}:{page}:{filt}"),
        ) for item in options(field)]
        for index in range(0, len(chips), 2):
            kb.append(chips[index:index + 2])
    if field == "description":
        from db import descsrc, rawdesc
        if ((l.get("parsed") or {}).get("description") or "").strip() and not descsrc.is_confirmed(l):
            kb.append([InlineKeyboardButton(
                "Cho khách thấy",
                callback_data=f"descok:{listing_id}:{descsrc.text_hash((l.get('parsed') or {}).get('description'))}")])
        if rawdesc.can_rewrite(q.from_user.id, listing_id):
            kb.append([InlineKeyboardButton(
                "Viết lại từ tin gốc", callback_data=f"postdesc:{listing_id}")])
    kb.extend(_edit_cancel_keyboard(listing_id, page, filt))
    text = (_edit_current_text(l, field) + "\n" +
            _EDIT_QUESTION[field].format(
                pn=get_pronoun(q.from_user.id).capitalize()))
    await q.edit_message_text(text, reply_markup=InlineKeyboardMarkup(kb))


async def on_description_confirm(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """Confirm the exact saved description represented by a bot callback."""
    q = update.callback_query
    await q.answer()
    try:
        listing_id, expected_hash = q.data.split(":", 1)[1].rsplit(":", 1)
    except ValueError:
        await q.edit_message_text("Mô tả vừa thay đổi, mở lại phần chỉnh sửa giúp em nhé.")
        return
    from db import descsrc
    result = await asyncio.to_thread(
        descsrc.confirm_description, q.from_user.id, listing_id,
        expected_hash, source="bot")
    if result.get("ok"):
        # M2 (review 15/11): the same warning the mini app shows after this button.
        warning = descsrc.confirm_warning_text(result, "vi", get_pronoun(q.from_user.id))
        await q.edit_message_text("Đã cho khách thấy mô tả này."
                                  + ("\n\n" + warning if warning else ""))
    elif result.get("kind") == "conflict":
        await q.edit_message_text("Mô tả vừa thay đổi, mở lại phần chỉnh sửa giúp em nhé.")
    else:
        await q.edit_message_text("Tin này không còn nữa.", reply_markup=menu_button_keyboard())


def _edit_cancel_keyboard(listing_id, page, filt):
    """The exit action shared by the first prompt and every retry prompt."""
    return [[InlineKeyboardButton(
        "❌ Giữ nguyên",
        callback_data=f"editcancel:{listing_id}:{page}:{filt}")]]


_EDIT_QUESTION["available_from"] = "{pn} muốn đổi ngày trống thành ngày nào? VD: 15/11"


def _validate_edit(field, text, broker_id=None):
    """Returns (value, error_msg). error_msg None when valid."""
    import re as _re
    t = (text or "").strip()
    pn = get_pronoun(broker_id)
    Pn = pn.capitalize()
    if field == "price_vnd":
        v = money.parse_price_answer(t)
        if not v or v <= 0:
            return None, f"Giá này em chưa hiểu, {pn} ghi lại giúp em VD: 13tr ạ?"
        return v, None
    if field == "primary_phone":
        v, _ = listing_parser.parse_phone(t)
        if not v:
            return None, f"Số này em chưa nhận ra, {pn} ghi lại 10 số giúp em nhé?"
        return v, None
    if field == "bedrooms":
        v, _ = listing_parser.parse_bedrooms(t)
        if v is None and _re.fullmatch(r"\d{1,2}", t):
            v = float(t)
        if v is None or not (0 <= v <= 10):
            return None, f"{Pn} ghi số phòng ngủ giúp em VD: 2 (ghi 0 nếu là studio) ạ?"
        return v, None
    if field == "area_m2":
        v, _ = listing_parser.parse_area(t)
        if v is None:
            try:
                v = float(t.replace(",", "."))
            except ValueError:
                v = None
        if v is None or v <= 0:
            return None, f"Diện tích này em chưa hiểu, {pn} ghi lại VD: 52m2 ạ?"
        return v, None
    if field == "location":
        loc = {}
        d, _ = listing_parser.parse_district(t)
        s, _ = listing_parser.parse_street(t)
        b, _ = listing_parser.parse_building(t)
        if d:
            loc["district"] = d
        if s:
            loc["street"] = s
        if b:
            loc["building_name"] = b
        if not loc:
            return None, (f"Em chưa nhận ra địa chỉ này, {pn} ghi rõ hơn giúp em "
                          "VD: " + cities.example_address() + " ạ?")
        return loc, None
    if field == "furnishing":
        v, _ = listing_parser.parse_furnishing(t)
        if not v:
            return None, f"{Pn} chọn giúp em: Full / Cơ bản / Trống ạ?"
        return v, None
    if field == "pet_friendly":
        v, _ = listing_parser.parse_pet(t)
        if v is None:
            return None, f"{Pn} ghi “cho pet” hoặc “không pet” giúp em ạ?"
        return v, None
    if field == "description":
        if not t:
            return None, f"{Pn} gửi mô tả mới cho em nhé?"
        return t, None
    if field in ("min_lease_months", "deposit_months"):
        terms = listing_parser.parse_deposit_lease(t)
        value = (terms.get(field) or (None,))[0]
        if value is None:
            try:
                value = float(t.replace(",", "."))
            except ValueError:
                value = None
        if value is None or (field == "deposit_months" and not 0 <= value <= 12) or (field == "min_lease_months" and not 1 <= value <= 60):
            return None, f"{Pn} nhập số tháng hợp lệ giúp em nhé?"
        return value, None
    if field == "bathrooms":
        try:
            value = float(t)
        except ValueError:
            value = None
        if value is None or value < 0:
            return None, f"{Pn} nhập một số hợp lệ giúp em nhé?"
        return value, None
    if field == "property_type":
        if not t:
            return None, f"{Pn} chọn loại nhà giúp em nhé?"
        return t, None
    if field == "pet_policy":
        from listings.listing_codes import codes
        import unicodedata
        folded = "".join(c for c in unicodedata.normalize("NFD", t)
                         if unicodedata.category(c) != "Mn")
        aliases = {"cho": "allowed", "co": "allowed", "khong": "not_allowed",
                   "thuong luong": "ask", "chua ro": "ask",
                   "hoi chu nha": "ask"}
        value = aliases.get(folded, t)
        if value not in codes("pet_policy"):
            return None, f"{Pn} chọn chính sách thú cưng giúp em nhé?"
        return value, None
    if field == "available_from":
        from db.listing_rules import normalize_available_from
        value = normalize_available_from(t)
        try:
            from db.listings import _check_parsed_value
            return _check_parsed_value(field, value), None
        except db.FieldError:
            return None, f"Ngày chưa đúng, {pn.lower()} nhập dạng 01/11 hoặc 2026-11-01 nhé?"
    if field in ("electricity_unit", "water_unit"):
        if not t:
            return None, f"{Pn} nhập đơn vị tính giúp em nhé?"
        return t, None
    if field == "management_fee" and money.looks_like_amount(t):
        return t, None
    if field in ("electricity_price", "water_price", "management_fee"):
        try:
            value = float(t.replace(",", "."))
        except ValueError:
            value = None
        if value is None or value < 0:
            return None, f"{Pn} nhập mức phí hợp lệ giúp em nhé?"
        return value, None
    if field == "available_from_legacy":
        if not t:
            return None, f"{Pn} gửi ngày trống giúp em nhé?"
        return t, None
    return None, "Em chưa hỗ trợ sửa mục này ạ."


def _edit_confirm_text(field, value, old_value=None):
    if field == "price_vnd":
        if old_value is not None:
            return (f"Em cập nhật giá {fmt_price(old_value)} → "
                    f"{fmt_price(value)}/tháng rồi nhé ✓")
        return f"Em cập nhật giá thành {fmt_price(value)}/tháng rồi nhé ✓"
    if field == "primary_phone":
        return f"Em cập nhật SĐT thành {value} rồi nhé ✓"
    if field == "description":
        return "Em cập nhật mô tả rồi nhé ✓"
    if field == "bedrooms":
        return ("Em cập nhật thành studio rồi nhé ✓"
                if value == 0.0 else f"Em cập nhật thành {int(value)}PN rồi nhé ✓")
    if field == "area_m2":
        return f"Em cập nhật diện tích thành {value:g}m² rồi nhé ✓"
    if field == "location":
        return "Em đã cập nhật địa chỉ. ✓"
    if field == "furnishing":
        label = {"full": "Full", "basic": "Cơ bản", "empty": "Trống"}.get(value, value)
        return f"Em cập nhật nội thất: {label} rồi nhé ✓"
    if field == "pet_friendly":
        return ("Em đã cập nhật: cho phép nuôi thú cưng. ✓"
                if value else "Em đã cập nhật: không cho phép nuôi thú cưng. ✓")
    if field in CODE_EDIT_FIELDS:
        from listings.listing_codes import label
        return f"Em cập nhật: {label(field, value)} rồi nhé ✓"
    return "Em cập nhật rồi nhé ✓"


async def _finish_edit(update_or_q, ctx, listing_id, field, value, page, filt,
                       via_callback):
    """Persist edit, clear state, re-render detail with confirmation.

    When the listing is being pre-save confirmed (ctx.user_data[_cc.CK()]),
    re-render the full confirmation summary instead of the detail view.
    """
    before = db.get_listing(listing_id)
    old_value = ((before or {}).get("parsed") or {}).get(field)
    try:
        uid = update_or_q.from_user.id if via_callback else update_or_q.effective_user.id
        result = listing_rules.edit_listing_field(uid, listing_id, field, value, source="bot")
        if not result["ok"] and result.get("kind") == "not_found":
            ctx.user_data.pop("editing", None)
            message = "Tin này không còn nữa."
            if via_callback:
                await update_or_q.edit_message_text(message, reply_markup=menu_button_keyboard())
            else:
                await update_or_q.message.reply_text(message, reply_markup=menu_button_keyboard())
            return
        if not result["ok"]:
            raise db.FieldError(field, "required" if result["kind"] == "missing_info" else "unknown_field")
    except db.FieldError as exc:
        from intake.feat_intake import bot_field_error_message
        message = bot_field_error_message(exc, value)
        if via_callback:
            await update_or_q.edit_message_text(message,
                                                reply_markup=InlineKeyboardMarkup(
                                                    _edit_cancel_keyboard(listing_id, page, filt)))
        else:
            await update_or_q.message.reply_text(
                message, reply_markup=InlineKeyboardMarkup(
                    _edit_cancel_keyboard(listing_id, page, filt)))
        return
    ctx.user_data.pop("editing", None)
    l = usable_listing(uid, listing_id)
    if not l:
        return
    uid = update_or_q.from_user.id if via_callback else update_or_q.effective_user.id
    confirming = (ctx.user_data.get(_cc.CK()) or {}).get("listing_id") == listing_id
    post_notice = (result.get("post_sync") or {}).get("notice_vi") or ""
    if confirming:
        pn = get_pronoun(uid)
        card = ctx.user_data.get(_cc.CK()) or {}
        phone_note = card.get("phone_note", "")
        text, kb = _confirm_summary(l, pn, phone_note, card.get("forward_source", ""))
        confirm = _edit_confirm_text(field, value, old_value)
        confirm += ("\n" + post_notice) if post_notice else ""
        if via_callback:
            q = update_or_q
            await natural_delay(q)
            await q.edit_message_text(confirm + "\n\n" + text,
                                      reply_markup=kb)
        else:
            update = update_or_q
            await natural_delay(update)
            await update.message.reply_text(confirm + "\n\n" + text,
                                            reply_markup=kb)
        return
    _, detail_kb = _detail_content(l, page, filt)
    confirm = _edit_confirm_text(field, value, old_value)
    confirm += ("\n" + post_notice) if post_notice else ""
    if via_callback:
        q = update_or_q
        await natural_delay(q)
        await q.edit_message_text(confirm,
                                  parse_mode="HTML", reply_markup=detail_kb)
    else:
        update = update_or_q
        await natural_delay(update)
        await update.message.reply_text(confirm, parse_mode="HTML",
                                        reply_markup=detail_kb)


def _remember_edit_prompt(editing, message):
    """The bubble that carries the edit question's buttons ("❌ Giữ nguyên")."""
    chat_id = getattr(message, "chat_id", None)
    message_id = getattr(message, "message_id", None)
    if chat_id is not None and message_id is not None:
        editing["prompt"] = [chat_id, message_id]


async def _strip_edit_prompt(ctx, editing):
    """tgweb 19/11: once the broker answered by text, the question bubble
    loses its buttons (Telegram errors such as "not modified" are ignored)."""
    prompt = editing.pop("prompt", None)
    bot = getattr(ctx, "bot", None)
    if not prompt or bot is None:
        return
    try:
        await bot.edit_message_reply_markup(
            chat_id=prompt[0], message_id=prompt[1], reply_markup=None)
    except Exception:
        log.debug("edit prompt keyboard not removed", exc_info=True)


async def _handle_edit_answer(update, ctx, editing, text):
    listing_id = editing["listing_id"]
    field = editing["field"]
    if field == "price_vnd" and listing_rules.price_step_new_post(text):
        ctx.user_data.pop("editing", None)
        await _strip_edit_prompt(ctx, editing)
        await update.message.reply_text(
            f"Em tạm gác bước sửa giá nhé, {get_pronoun(update.effective_user.id)} vừa dán bài mới nên em nhận như tin mới ạ.")
        return False
    value, err = _validate_edit(field, text, update.effective_user.id)
    if err:
        await _strip_edit_prompt(ctx, editing)
        sent = await update.message.reply_text(
            err, reply_markup=InlineKeyboardMarkup(_edit_cancel_keyboard(
                listing_id, editing["page"], editing["filt"])))
        _remember_edit_prompt(editing, sent)
        return  # stay in editing state
    await _strip_edit_prompt(ctx, editing)
    await _finish_edit(update, ctx, listing_id, field, value,
                       editing["page"], editing["filt"], via_callback=False)


# callbacks from the detail view

async def edit_from_detail(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    c = parse_edit_cb(q.data, "edit")
    if not c["lid"]:
        return
    await _show_edit_picker(q, c["lid"], c["page"], c["filt"], ctx)


async def edit_field_cb(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    if q.data.startswith("editphone:"):
        c = parse_edit_cb(q.data, "editphone")
        c["field"] = "primary_phone"
    else:
        c = parse_edit_cb(q.data, "editfield")
    if not c["lid"] or not c["field"]:
        return
    if c["field"] == "landlord_phone":
        ctx.user_data.pop("editing", None)
        if not usable_listing(q.from_user.id, c["lid"]):
            await q.edit_message_text("Tin này không còn nữa.",
                                      reply_markup=menu_button_keyboard())
            return
        kb = [[InlineKeyboardButton(
            "Sửa trong ứng dụng",
            web_app=WebAppInfo(url=webapp_url(f"/listings/{c['lid']}/edit")))]]
        await q.edit_message_text(
            "Có thể chỉnh sửa số điện thoại chủ nhà trong ứng dụng.",
            reply_markup=InlineKeyboardMarkup(kb))
        return
    await _prompt_edit_field(q, c["lid"], c["field"], c["page"], c["filt"], ctx)


def _intake_button_refusal(listing, active_listing_id):
    """Return the persistent refusal for an intake button that is no longer live."""
    status = (listing or {}).get("status")
    if status == "draft" and active_listing_id != (listing or {}).get("id"):
        return f"Phiên nhập tin này đã hết, {get_pronoun((listing or {}).get('broker_id'))} nhập lại giúp em nhé."
    if status in {"submitted", "active", "uncertain", "deposited", "rented"}:
        pronoun = get_pronoun((listing or {}).get("broker_id"))
        return f"Tin này đã lưu rồi ạ; {pronoun} sửa từ thẻ tin nhé."
    return None


async def edit_value_cb(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """Quick-set buttons: pet yes/no, furnishing full/basic/empty."""
    q = update.callback_query
    c = parse_edit_cb(q.data, "editval")
    if not c["lid"] or not c["field"]:
        await q.answer()
        return
    # Intake keyboards carry a persistent marker.  After the listing is
    # submitted, an old tap must be consumed as a stale intake answer even
    # after a restart, rather than opening the normal edit card.
    if q.data.endswith(":i"):
        saved = db.get_listing(c["lid"]) or {}
        awaiting_for_listing = ctx.user_data.get("awaiting") or {}
        refusal = _intake_button_refusal(
            saved, awaiting_for_listing.get("listing_id"))
        if refusal and c["field"] == "district" and saved.get("status") == "draft":
            refusal = None     # GEOSEG: a district suggestion on a still-open draft is a plain edit
        if (refusal and saved.get("status") == "draft"
                and str(getattr(q, "id", "") or "").startswith("bridge:")):
            # BRIDGEFIX3 B1: two channels each hold an open question; the bot awaits only one
            # listing at a time. A bridge answer to the other channel's draft is applied as a plain
            # edit instead of being refused silently (the bridge swallows the refusal text).
            refusal = None
        if refusal:
            await q.answer(refusal)
            return
    awaiting = ctx.user_data.get("awaiting")
    answered_for_listing = (ctx.user_data.get("intake_answered_fields") or {}).get(c["lid"], set())
    planned = {
        field
        for group in (awaiting or {}).get("plan_groups", [])
        for field in group
    }
    prompt_fields = (awaiting or {}).get("prompt_fields") or [
        (awaiting or {}).get("field")]
    if (awaiting and awaiting.get("listing_id") == c["lid"] and
            c["field"] in (set(prompt_fields) | planned | set(answered_for_listing))):
        from intake import feat_intake
        # A stale tap from an already completed question is harmless.  It must
        # still be consumed as an intake callback, never fall through to the
        # listing-management card.
        current = db.get_listing(c["lid"]) or {}
        from listings.write_core import _critical_missing
        if c["field"] not in _critical_missing(current):
            await q.answer("Trường này đã được trả lời rồi ạ.")
            return
        await q.answer()
        selected = dict(awaiting, field=c["field"])
        await feat_intake._handle_answer(update, ctx, selected, c["val"])
        from intake import feat_bridge
        await feat_bridge.settle_question(q, ctx, field=c["field"])
        return
    await q.answer()
    value = {"yes": True, "no": False}.get(c["val"], c["val"])
    if c["field"] == "district":
        value = listing_rules.district_from_code(c["val"]) or value
    if c["field"] == "pet_friendly":
        c["field"] = "pet_policy"
        value = "allowed" if value is True else "not_allowed"
    await _finish_edit(q, ctx, c["lid"], c["field"], value,
                       c["page"], c["filt"], via_callback=True)
    if str(getattr(q, "id", "") or "").startswith("bridge:"):
        # BRIDGEFIX3 B1: a bridge answer to a question of a post that is not the one the bot is
        # currently awaiting (the other channel's post): still close that question message.
        from intake import feat_bridge
        await feat_bridge.settle_question(q, ctx, field=c["field"])


async def edit_cancel_cb(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    c = parse_edit_cb(q.data, "editcancel")
    optional = ctx.user_data.get("optional_followup") or {}
    if optional.get("listing_id") == c.get("lid"):
        ctx.user_data.pop("optional_followup", None)
        ctx.user_data.pop("awaiting", None)
        return
    ctx.user_data.pop("editing", None)
    if not c["lid"]:
        return
    l = usable_listing(q.from_user.id, c["lid"])
    if not l:
        await q.edit_message_text("Tin này không còn nữa.",
                                  reply_markup=menu_button_keyboard())
        return
    # in pre-save confirm mode, go back to the full summary
    if (ctx.user_data.get(_cc.CK()) or {}).get("listing_id") == c["lid"]:
        pn = get_pronoun(q.from_user.id)
        card = ctx.user_data.get(_cc.CK()) or {}
        phone_note = card.get("phone_note", "")
        text, kb = _confirm_summary(l, pn, phone_note, card.get("forward_source", ""))
        await q.edit_message_text(text, reply_markup=kb)
        return
    text, kb = _detail_content(l, c["page"], c["filt"])
    await q.edit_message_text(text, parse_mode="HTML", reply_markup=kb)


# ---------------------------------------------------------------- /edit command

async def cmd_edit(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    u = update.effective_user
    from core.utils import start_if_new
    if await start_if_new(update, ctx):  # MENUGATE
        return
    db.get_or_create_broker(u.id, u.username, u.full_name)
    await natural_delay(update)
    usable_items = [l for l in db.list_broker_listings(u.id, limit=50, offset=0)
                    if usable_listing(u.id, l["id"])]
    items = usable_items[:5]
    if not items:
        await update.message.reply_text(
            f"{get_pronoun(u.id).capitalize()} chưa có tin nào để sửa. Bấm 📝 Gửi tin mới nhé!",
            reply_markup=menu_button_keyboard())
        return
    kb = []
    item_lines = []
    for i, l in enumerate(items, start=1):
        item_lines.append(f"{i}. {listing_line(l)}")
        kb.append([InlineKeyboardButton(
            f"{i}. Sửa căn này",
            callback_data=f"editpick:{l['id']}")])
    # BTNFIT: one app row both for "more than 5" and for the full list view.
    kb = with_app_hint(kb, webapp_url("/listings"), force=True)
    await update.message.reply_text(
        f"{get_pronoun(u.id).capitalize()} muốn sửa tin nào?" + "\n\n" + "\n".join(item_lines),
        reply_markup=InlineKeyboardMarkup(kb))


async def edit_pick_cb(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    c = parse_edit_cb(q.data, "editpick")
    if not c["lid"]:
        return
    await _show_edit_picker(q, c["lid"], "0", "s:a", ctx)


# ---------------------------------------------------------------- write FB post

# user_ids currently in "write post" mode: after intake completes,
# go to language selection instead of the normal "done" message.
