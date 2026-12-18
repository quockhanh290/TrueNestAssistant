"""Viewing schedule + reminders."""
import asyncio
import datetime
import json
import logging
import random
import time

from telegram import (CopyTextButton, InlineKeyboardButton, InlineKeyboardMarkup,
                      InputMediaPhoto, LinkPreviewOptions, Update, WebAppInfo)
from tgkit.keyboard_policy import cap_rows, numbered_label
from telegram.ext import ContextTypes

from core import config
import db
import db.gate as gate
import db.viewings as viewing_rules
import db.listing_rules as listing_rules
from listings import write_core
from db import vntime
from db.vntime import now as shared_now
from intake import parser as listing_parser
from intake.normalize import normalize_phone
from broker_clients.feat_clients import client_html, require_owned_client
from core.utils import webapp_url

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

log = logging.getLogger("linh")

VIEWING_TIMES = ["08:00", "09:00", "10:00", "11:00",
                 "14:00", "15:00", "16:00", "17:00"]

VN_WD_SHORT = ["T2", "T3", "T4", "T5", "T6", "T7", "CN"]

VN_WD_FULL = ["Thứ 2", "Thứ 3", "Thứ 4", "Thứ 5",
              "Thứ 6", "Thứ 7", "Chủ nhật"]


def _next_days(n=7):
    """[(yyyymmdd, label)] for the date picker."""
    days = []
    today = vntime.today()
    for i in range(n):
        d = today + datetime.timedelta(days=i)
        ymd = d.strftime("%Y%m%d")
        if i == 0:
            label = f"Hôm nay {d.day}/{d.month}"
        elif i == 1:
            label = f"Ngày mai {d.day}/{d.month}"
        else:
            label = f"{VN_WD_SHORT[d.weekday()]} {d.day}/{d.month}"
        days.append((ymd, label))
    return days


def _fmt_sched(ts):
    d = vntime.from_ts(ts)
    return (f"{VN_WD_FULL[d.weekday()]}, {d.day}/{d.month} "
            f"lúc {d.strftime('%H:%M')}")


def _parse_vw_cb(data):
    """'vw:c:cli:xxx' -> ('c', 'cli:xxx'). Ids contain colons."""
    rest = data[len("vw:"):]
    act, _, payload = rest.partition(":")
    return act, payload


async def _require_scheduling_client(q, ctx, uid, sched):
    """Re-authorize the client at every later scheduling callback."""
    client_id = (sched or {}).get("client_id")
    if not client_id:
        return True
    return bool(await require_owned_client(
        q, ctx, uid, client_id, "scheduling"))


async def vw_from_client(update, ctx):
    """Start scheduling from a client: pick listing, date, then time."""
    q = update.callback_query
    await q.answer()
    uid = q.from_user.id
    pn = get_pronoun(uid)
    _, client_id = _parse_vw_cb(q.data)
    c = await require_owned_client(q, ctx, uid, client_id, "scheduling")
    if not c:
        return
    ctx.user_data["scheduling"] = {"client_id": client_id,
                                   "client_name": c.get("name") or "",
                                   "listing_ids": [], "single_listing": True}
    await _send_listing_picker(q, ctx, uid, ctx.user_data["scheduling"])


async def vw_new_from_more(update, ctx):
    """Luồng mới từ danh sách: chọn client trong bot, không dùng state card cũ."""
    q = update.callback_query
    await q.answer()
    cs = db.list_clients(q.from_user.id, limit=4)[:4]
    rows = [[InlineKeyboardButton(c.get("name") or "(chưa có tên)", callback_data=f"vw:c:{c['id']}")] for c in cs]
    rows.append([InlineKeyboardButton("Mở form trong app", web_app=WebAppInfo(url=webapp_url("/viewings/new")))])
    rows.append([InlineKeyboardButton("☰ Trang chính", callback_data="menu:back")])
    await q.edit_message_text("Chọn khách để đặt lịch xem:", reply_markup=InlineKeyboardMarkup(rows))


async def vw_from_listing(update, ctx):
    """Start scheduling from a listing: listing pre-selected, pick a client."""
    q = update.callback_query
    await q.answer()
    uid = q.from_user.id
    pn = get_pronoun(uid)
    _, listing_id = _parse_vw_cb(q.data)
    l = db.get_listing(listing_id)
    if not l or l["broker_id"] != uid:
        await q.edit_message_text("Tin này không còn nữa.",
                                  reply_markup=menu_button_keyboard())
        return
    ctx.user_data["scheduling"] = {"listing_ids": [listing_id], "single_listing": True}
    clients = db.list_clients(uid, limit=4)[:4]
    if not clients:
        await q.edit_message_text(
            f"{pn.capitalize()} chưa có khách nào. Thêm khách trước nhé!",
            reply_markup=menu_button_keyboard())
        return
    kb = [[InlineKeyboardButton(
        f"👤 {c.get('name') or '(chưa có tên)'}",
        callback_data=f"vw:cc:{c['id']}")] for c in clients]
    kb.append([InlineKeyboardButton("Xem thêm / đặt lịch trong ứng dụng", web_app=WebAppInfo(url=webapp_url("/viewings/new", listing_id=listing_id)))])
    kb.append([InlineKeyboardButton("❌ Hủy", callback_data="vw:no")])
    if sum(len(row) for row in kb) > 6:
        kb = cap_rows(kb, more_url=webapp_url("/viewings"), keep_tail=1)
    await q.edit_message_text(
        f"Dẫn khách xem tin "
        f"<b>{client_html(listing_line(l).splitlines()[0])}</b> — chọn khách:",
        parse_mode="HTML", reply_markup=InlineKeyboardMarkup(kb))


async def vw_pick(update, ctx):
    """Client chosen — show the date picker."""
    q = update.callback_query
    await q.answer()
    uid = q.from_user.id
    act, payload = _parse_vw_cb(q.data)
    sched = ctx.user_data.get("scheduling") or {}
    if act == "cc":
        c = await require_owned_client(q, ctx, uid, payload, "scheduling")
        if not c:
            return
        sched["client_id"] = payload
        sched["client_name"] = c.get("name") or ""
        sched.setdefault("listing_ids", [])
    ctx.user_data["scheduling"] = sched
    await _send_date_picker(q, ctx)


async def vw_pick_date(update, ctx):
    q = update.callback_query
    await q.answer()
    _, ymd = _parse_vw_cb(q.data)
    sched = ctx.user_data.get("scheduling")
    if not sched:
        await q.edit_message_text(f"Phiên đặt lịch hết hạn, {get_pronoun(q.from_user.id)} làm lại giúp em nhé.",
                                  reply_markup=menu_button_keyboard())
        return
    if not await _require_scheduling_client(q, ctx, q.from_user.id, sched):
        return
    sched["date"] = ymd
    ctx.user_data["scheduling"] = sched
    await _send_time_picker(q, ctx, 0)


def _date_label(ymd):
    d = datetime.datetime.strptime(ymd, "%Y%m%d").date()
    today = vntime.today()
    delta = (d - today).days
    if delta == 0:
        return f"Hôm nay {d.day}/{d.month}"
    if delta == 1:
        return f"Ngày mai {d.day}/{d.month}"
    return f"{VN_WD_SHORT[d.weekday()]} {d.day}/{d.month}"


async def vw_pick_time(update, ctx):
    q = update.callback_query
    await q.answer()
    uid = q.from_user.id
    _, hhmm = _parse_vw_cb(q.data)
    sched = ctx.user_data.get("scheduling")
    if not sched or not sched.get("date"):
        message = getattr(q, "message", None)
        if "Đã đặt lịch xem" in (getattr(message, "text", "") or ""):
            # VIEWFIX 12/12: never silent; same words as bot.STALE_BUTTON_TEXT (no new text)
            await message.reply_text(f"Nút này đã cũ, {get_pronoun(uid)} bấm Menu để làm tiếp giúp em nhé.",
                                     reply_markup=menu_button_keyboard())
            return
        await q.edit_message_text(f"Phiên đặt lịch hết hạn, {get_pronoun(uid)} làm lại giúp em nhé.",
                                  reply_markup=menu_button_keyboard())
        return
    if not await _require_scheduling_client(q, ctx, uid, sched):
        return
    sched["time"] = hhmm
    if sched.get("reschedule_id"):
        # "🕙 Đổi giờ" on a viewing card: the new time goes through the
        # shared rule (same window as scheduling), nothing else is asked.
        ctx.user_data.pop("scheduling", None)
        dt = datetime.datetime.strptime(sched["date"] + hhmm, "%Y%m%d%H%M")
        result = write_core.reschedule_viewing(
            uid, sched["reschedule_id"], vntime.to_ts(dt), source="bot")
        contact = _released_contact(result, sched["reschedule_id"])
        text, markup, preview = _viewing_card_result(
            uid, sched["reschedule_id"], result, "rescheduled", contact)
        await q.edit_message_text(
            text, reply_markup=markup, **({"link_preview_options": preview} if preview else {}))
        return
    if sched.get("single_listing"):
        await _save_scheduling(q, ctx, saved_keyboard=True)
        return
    sched.setdefault("listing_ids", [])
    ctx.user_data["scheduling"] = sched
    await _send_listing_picker(q, ctx, uid, sched)


def _picker_candidates(uid, sched):
    """Canonical picker order filtered to active, usable listings."""
    cands = []
    client_id = sched.get("client_id")
    ids = viewing_rules.viewing_listing_candidates(uid, client_id)
    cands = [gate.usable_listing(uid, lid) for lid in ids]
    cands = [l for l in cands if l and l.get("status") in
             __import__("db.listing_rules", fromlist=["AVAILABLE_LISTING_STATUSES"]).AVAILABLE_LISTING_STATUSES]
    # keep pre-selected ones even if not in candidates
    seen = {l["id"] for l in cands}
    for lid in sched.get("listing_ids", []):
        if lid not in seen:
            l = gate.usable_listing(uid, lid)
            if l:
                cands.insert(0, l)
                seen.add(lid)
    return cands


async def _send_listing_picker(q, ctx, uid, sched):
    cands = _picker_candidates(uid, sched)
    sched["candidates"] = [l["id"] for l in cands]
    ctx.user_data["scheduling"] = sched
    sel = set(sched.get("listing_ids", []))
    labels = __import__("db.listing_rules", fromlist=["picker_labels"]).picker_labels(cands)
    display_name = __import__("db.listing_rules", fromlist=["listing_display_name"]).listing_display_name
    def picker_text(listing):
        label = labels[listing["id"]]
        return (label if label != display_name(listing.get("parsed") or {})
                else listing_line(listing).splitlines()[0])
    if sched.get("single_listing"):
        kb = []
        for i, l in enumerate(cands[:3], 1):
            kb.append([InlineKeyboardButton(
                f"Căn {i} · {picker_text(l)}",
                callback_data=f"vw:lpick:toggle:{l['id']}")])
        kb.append([InlineKeyboardButton("Không gắn căn", callback_data="vw:lpick:toggle:_none")])
        kb.append([InlineKeyboardButton("Chọn nhiều căn trong app",
                                       web_app=WebAppInfo(url=webapp_url(
                                           "/viewings/new", client_id=sched.get("client_id", ""))))])
        kb.append([InlineKeyboardButton("❌ Hủy", callback_data="vw:no")])
        cname = sched.get("client_name") or "khách"
        await q.edit_message_text(
            f"Đặt lịch cho <b>{client_html(cname)}</b> — chọn căn:",
            parse_mode="HTML", reply_markup=InlineKeyboardMarkup(kb))
        return
    if not cands:
        # A listing is optional (RV V4): continue without one.
        pn = get_pronoun(uid)
        await q.edit_message_text(
            f"{pn.capitalize()} chưa có tin đang trống nào để gắn vào lịch. "
            f"{pn.capitalize()} vẫn đặt lịch được, không gắn căn.",
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("➡️ Tiếp tục, không gắn căn",
                                      callback_data="vw:lpick:done")],
                [InlineKeyboardButton("❌ Hủy", callback_data="vw:no")]]))
        return
    lines = [f"Chọn căn sẽ dẫn xem (tích tối đa 3 căn, có thể bỏ trống; "
             f"đã chọn {len(sel)}/3):"]
    kb = []
    if len(cands) > 3:
        kb.append([InlineKeyboardButton("Xem thêm / đặt lịch trong ứng dụng", web_app=WebAppInfo(url=webapp_url("/viewings/new", client_id=sched.get("client_id", ""))))])
    for i, l in enumerate(cands[:3], 1):
        mark = "✅" if l["id"] in sel else "⬜"
        lines.append(
            f"{mark} {i}. {client_html(picker_text(l))}")
        kb.append([InlineKeyboardButton(
            f"{mark} Căn {i}",
            callback_data=f"vw:lpick:toggle:{l['id']}")])
    kb.append([InlineKeyboardButton("✅ Xong, tiếp tục",
                                    callback_data="vw:lpick:done")])
    kb.append([InlineKeyboardButton("❌ Hủy", callback_data="vw:no")])
    cname = sched.get("client_name") or "khách"
    if sum(len(row) for row in kb) > 6:
        kb = cap_rows(kb, more_url=webapp_url("/viewings"), keep_tail=2)
    await q.edit_message_text(
        f"Đặt lịch cho <b>{client_html(cname)}</b> — {lines[0]}\n"
        + "\n".join(lines[1:]),
        parse_mode="HTML", reply_markup=InlineKeyboardMarkup(kb))


async def vw_lpick_toggle(update, ctx, listing_id):
    q = update.callback_query
    await q.answer()
    uid = q.from_user.id
    sched = ctx.user_data.get("scheduling")
    if not sched:
        await q.edit_message_text(f"Phiên đặt lịch hết hạn, {get_pronoun(uid)} làm lại giúp em nhé.",
                                  reply_markup=menu_button_keyboard())
        return
    if not await _require_scheduling_client(q, ctx, uid, sched):
        return
    if sched.get("single_listing") and listing_id == "_none":
        sched["listing_ids"] = []
        ctx.user_data["scheduling"] = sched
        await _send_date_picker(q, ctx)
        return
    if sched.get("single_listing"):
        if listing_id not in sched.get("candidates", []):
            await q.edit_message_text("Căn này không còn trong danh sách chọn.",
                                      reply_markup=menu_button_keyboard())
            return
        sched["listing_ids"] = [listing_id]
        ctx.user_data["scheduling"] = sched
        await _send_date_picker(q, ctx)
        return
    sel = sched.get("listing_ids", [])
    if listing_id in sel:
        sel.remove(listing_id)
    elif len(sel) < 3:
        sel.append(listing_id)
    else:
        await q.answer("Tối đa 3 căn thôi ạ!", show_alert=True)
        return
    sched["listing_ids"] = sel
    ctx.user_data["scheduling"] = sched
    await _send_listing_picker(q, ctx, uid, sched)




async def vw_lpick_done(update, ctx):
    q = update.callback_query
    await q.answer()
    uid = q.from_user.id
    sched = ctx.user_data.get("scheduling")
    if not sched or not sched.get("date") or not sched.get("time"):
        await q.edit_message_text(f"Phiên đặt lịch hết hạn, {get_pronoun(uid)} làm lại giúp em nhé.",
                                  reply_markup=menu_button_keyboard())
        return
    sched.setdefault("listing_ids", [])
    c = None
    if sched.get("client_id"):
        c = await require_owned_client(q, ctx, uid, sched["client_id"],
                                       "scheduling")
        if not c:
            return
    cname = sched.get("client_name")
    if not cname and sched.get("client_id"):
        cname = (c or {}).get("name") or "?"
    dt = datetime.datetime.strptime(sched["date"] + sched["time"],
                                    "%Y%m%d%H%M")
    when = (f"{VN_WD_FULL[dt.weekday()]}, {dt.day}/{dt.month} "
            f"lúc {dt.strftime('%H:%M')}")
    lines = [f"📅 <b>Xác nhận lịch xem:</b>",
             f"👤 Khách hàng: {client_html(cname)}",
             f"🕙 Thời gian: {when}"]
    if not sched["listing_ids"]:
        lines.append("🏠 Không gắn căn")
    else:
        lines.append("🏠 Các căn:")
    for i, lid in enumerate(sched["listing_ids"], 1):
        l = gate.usable_listing(uid, lid)
        brief = client_html(listing_line(l).splitlines()[0]) if l else "?"
        lines.append(f"  {i}. {brief}")
    await q.edit_message_text(
        "\n".join(lines),
        parse_mode="HTML",
        reply_markup=InlineKeyboardMarkup([
            [InlineKeyboardButton("✅ Xác nhận", callback_data="vw:ok")],
            [InlineKeyboardButton("⬅️ Chọn lại căn",
                                  callback_data="vw:lpick:back")],
            [InlineKeyboardButton("❌ Hủy", callback_data="vw:no")],
        ]))


async def vw_lpick_back(update, ctx):
    q = update.callback_query
    await q.answer()
    uid = q.from_user.id
    sched = ctx.user_data.get("scheduling")
    if not sched:
        await q.edit_message_text(f"Phiên đặt lịch hết hạn, {get_pronoun(uid)} làm lại giúp em nhé.",
                                  reply_markup=menu_button_keyboard())
        return
    if not await _require_scheduling_client(q, ctx, uid, sched):
        return
    await _send_listing_picker(q, ctx, uid, sched)


def _released_contact(result, vid):
    """After Xác nhận / Đổi giờ: the /s/ renter's name, number and channel (UX-FIX Q1-B), else None."""
    if not result.get("ok"):
        return None
    return db.share.released_contact_for_viewing(vid)


def _contact_text(contact):
    from db.share import CONTACT_CHANNEL_LABEL
    label = CONTACT_CHANNEL_LABEL.get(contact["contact_channel"], "Gọi")
    return f"\n👤 {contact['name']} · 📱 {contact['phone']} · Khách chọn {label}"


def _contact_keyboard(contact, notice_text=None, *, lang="vi"):
    """Menu button plus the URL button of the channel the renter chose (none for call: tel: is not allowed)."""
    rows = []
    if notice_text:
        from db.share import CONTACT_CHANNEL_LABEL
        channel = (contact or {}).get("contact_channel") or "call"
        label = CONTACT_CHANNEL_LABEL.get(channel, "Gọi")
        copy_label = (("📋 Sao chép tin gửi SMS" if channel == "call" else f"📋 Chép tin gửi {label}")
                      if lang == "vi" else
                      ("📋 Copy message for SMS" if channel == "call" else f"📋 Copy message for {label}"))
        rows.append([InlineKeyboardButton(copy_label, copy_text=CopyTextButton(notice_text))])
    if contact and contact.get("link"):
        from db.share import CONTACT_CHANNEL_LABEL
        label = CONTACT_CHANNEL_LABEL[contact["contact_channel"]]
        rows.append([InlineKeyboardButton(f"Nhắn {label}", url=contact["link"])])
    base = menu_button_keyboard()
    return InlineKeyboardMarkup(rows + list(base.inline_keyboard)) if rows else base


def _viewing_card_result(uid, vid, result, success_kind, contact):
    """Text, keyboard and optional small preview for a confirmed/rescheduled viewing."""
    viewing = db.get_viewing(vid) or {}
    homes = viewing_rules.viewing_homes(uid, viewing.get("listing_ids") or [])
    text = _viewing_result_text(result, success_kind)
    if homes:
        home = homes[0]
        text += "\n🏠 " + home["title"] + (" · " + home["price"] if home.get("price") else "")
        if home.get("address_short"):
            text += "\n📍 " + home["address_short"]
    notice = viewing_rules.time_notice_text(viewing, homes)
    booking = db.share.booking_for_viewing(vid)
    page = db.share.get_share_page_any(booking.get("token")) if booking else None
    lang = db.share.booking_language(booking, page)      # NOTICELANG 13/12: same order as the notice text itself
    markup = _contact_keyboard(contact, notice, lang=lang)
    preview = None
    if homes and homes[0].get("thumb"):
        from webapp.api import _public_photo_url
        url = _public_photo_url(homes[0]["thumb"])
        if url:
            preview = LinkPreviewOptions(url=url, prefer_small_media=True, show_above_text=False)
    return text + (_contact_text(contact) if contact else ""), markup, preview


def _viewing_result_text(result, success_kind):
    """Bot text for a write_core viewing result (same refusal texts as web)."""
    if not result.get("ok"):
        return result.get("text_vi") or write_core.VIEWING_NOT_FOUND_TEXT
    when = _fmt_sched(result["scheduled_at"]) if result.get("scheduled_at") else ""
    head = {"confirmed": "Đã xác nhận lịch xem ✓", "rescheduled": "Đã đổi giờ xem ✓"}
    text = head.get(success_kind, "Xong ✓")
    if result.get("kind") == "unchanged":
        text = {"confirmed": "Lịch này đã được xác nhận rồi ạ.",
                "rescheduled": "Lịch đã ở đúng giờ này rồi ạ."}.get(success_kind, text)
    if when:
        text += f"\n🕙 {when}"
    if result.get("overlap_warning"):
        text += "\n" + write_core.VIEWING_OVERLAP_TEXT.format(
            n=len(result["overlap_warning"]))
    return text


def _saved_text(ts, client_name, listing_ids):
    """Result line of a saved viewing: weekday + time, client, first listing name (item 12)."""
    d = vntime.from_ts(ts)
    text = f"Đã đặt lịch xem ✓ {VN_WD_FULL[d.weekday()]} {d.strftime('%H:%M')}"
    if client_name:
        text += f", {client_name}"
    if listing_ids:
        if len(listing_ids) > 1:
            text += f", {len(listing_ids)} căn"
        else:
            l = db.get_listing(listing_ids[0])
            name = listing_rules.listing_display_name((l or {}).get("parsed") or {}) if l else ""
            text += f", căn {name}" if name else ", 1 căn"
    return text


def _viewing_app_rows(vid):
    from reminders.feat_remind_viewings import _viewing_app_rows as rows   # APPLINK2: one label, one rule
    return rows(vid)


def _saved_keyboard(vid):
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("🕙 Đổi giờ", callback_data=f"vw:del:rs:{vid}"),
         InlineKeyboardButton("❌ Hủy lịch", callback_data=f"vw:del:{vid}")],
        *_viewing_app_rows(vid),
        [InlineKeyboardButton("☰ Trang chính", callback_data="menu:back")]])


async def _save_scheduling(q, ctx, saved_keyboard=False):
    """Save a validated Vietnam wall-clock slot once."""
    uid = q.from_user.id
    sched = ctx.user_data.pop("scheduling", None)
    if not sched or not sched.get("date") or not sched.get("time"):
        await q.edit_message_text(f"Phiên đặt lịch hết hạn, {get_pronoun(uid)} làm lại giúp em nhé.",
                                  reply_markup=menu_button_keyboard())
        return
    if sched.get("client_id") and not await require_owned_client(
            q, ctx, uid, sched["client_id"]):
        return
    dt = datetime.datetime.strptime(sched["date"] + sched["time"], "%Y%m%d%H%M")
    listing_ids = list(sched.get("listing_ids") or [])
    result = write_core.schedule_viewing(
        uid, client_id=sched.get("client_id"),
        client_name=sched.get("client_name") or "", listing_ids=listing_ids,
        scheduled_at=vntime.to_ts(dt), fill_client_name=False)
    if not result.get("ok"):
        await q.edit_message_text(result.get("text_vi") or write_core.VIEWING_NOT_FOUND_TEXT,
                                  reply_markup=menu_button_keyboard())
        return
    cname = sched.get("client_name") or ""
    if not cname and sched.get("client_id"):
        cname = (db.get_client(sched["client_id"]) or {}).get("name") or ""
    text = _saved_text(vntime.to_ts(dt), cname, listing_ids)
    if result.get("overlap_warning"):
        text += "\n" + write_core.VIEWING_OVERLAP_TEXT.format(n=len(result["overlap_warning"]))
    await q.edit_message_text(text, reply_markup=_saved_keyboard(result["viewing_id"]))


async def vw_confirm(update, ctx):
    q = update.callback_query
    await q.answer()
    uid = q.from_user.id
    sched = ctx.user_data.pop("scheduling", None)
    if not sched or not sched.get("date") or not sched.get("time"):
        await q.edit_message_text(f"Phiên đặt lịch hết hạn, {get_pronoun(uid)} làm lại giúp em nhé.",
                                  reply_markup=menu_button_keyboard())
        return
    if sched.get("client_id"):
        c = await require_owned_client(q, ctx, uid, sched["client_id"])
        if not c:
            return
    # the picked date/time is a Vietnam wall clock, not the host's
    dt = datetime.datetime.strptime(sched["date"] + sched["time"],
                                    "%Y%m%d%H%M")
    listing_ids = list(sched.get("listing_ids") or [])
    result = write_core.schedule_viewing(
        uid, client_id=sched.get("client_id"),
        client_name=sched.get("client_name") or "", listing_ids=listing_ids,
        scheduled_at=vntime.to_ts(dt), fill_client_name=False)
    kind = result.get("kind")
    if kind in ("client_match", "client_profile_required"):
        # Owner Q9: a typed name is never written freely nor hard blocked.
        # Keep the session (date, time, listings) so the viewing continues
        # once a profile is picked (vw:cc:<id>) or created.
        sched.pop("client_name", None)
        ctx.user_data["scheduling"] = sched
        kb = [[InlineKeyboardButton(f"👤 {c.get('name') or '(chưa có tên)'}",
                                    callback_data=f"vw:cc:{c['id']}")]
              for c in result.get("candidates", [])[:5]]
        if kind == "client_profile_required":
            kb.append([InlineKeyboardButton("➕ Tạo hồ sơ khách",
                                            callback_data="clients:new")])
        kb.append([InlineKeyboardButton("❌ Hủy", callback_data="vw:no")])
        if sum(len(row) for row in kb) > 6:
            kb = cap_rows(kb, more_url=webapp_url("/viewings"), keep_tail=2)
        await q.edit_message_text(result["text_vi"],
                                  reply_markup=InlineKeyboardMarkup(kb))
        return
    if not result.get("ok"):
        await q.edit_message_text(
            result.get("text_vi") or "Thông tin lịch xem không còn hợp lệ.",
            reply_markup=menu_button_keyboard())
        return
    cname = sched.get("client_name") or ""
    if not cname and sched.get("client_id"):
        cname = (db.get_client(sched["client_id"]) or {}).get("name") or ""
    text = _saved_text(vntime.to_ts(dt), cname, listing_ids)
    if result.get("overlap_warning"):
        text += "\n" + write_core.VIEWING_OVERLAP_TEXT.format(
            n=len(result["overlap_warning"]))
    await q.edit_message_text(text, reply_markup=_saved_keyboard(result["viewing_id"]))


async def vw_cancel(update, ctx):
    q = update.callback_query
    await q.answer()
    ctx.user_data.pop("scheduling", None)
    await q.edit_message_text("Đã hủy đặt lịch ạ.", reply_markup=menu_button_keyboard())


async def _viewings_gate(update_or_q, uid, edit):
    """Q10: one shared gate for the viewing list, bot and web."""
    if gate.feature_refusal(uid, "viewings", readonly=True) is None:
        return True
    from account import feat_premium
    await feat_premium.send_gate(update_or_q, "viewings", uid, edit=edit)
    return False


async def cmd_viewings(update, ctx):
    uid = update.effective_user.id
    if not await _viewings_gate(update, uid, edit=False):
        return
    text, kb = _viewings_list(uid)
    await update.message.reply_text(text, parse_mode="HTML", reply_markup=kb)


async def send_viewings_answer(update, ctx, uid, **reply_kw):
    """ASKVIEWINGS (06/12): a typed "hôm nay có lịch xem nào không" gets exactly the /viewings answer (same gate,
    same list, same empty sentence, same "Xem tất cả trong app" button) as a new message."""
    if not await _viewings_gate(update, uid, edit=False):
        return
    text, kb = _viewings_list(uid)
    await ctx.bot.send_message(update.message.chat.id, text, parse_mode="HTML", reply_markup=kb, **reply_kw)


async def cmd_viewings_cb(update, ctx):
    q = update.callback_query
    await q.answer()
    if not await _viewings_gate(q, q.from_user.id, edit=True):
        return
    text, kb = _viewings_list(q.from_user.id)
    await q.edit_message_text(text, parse_mode="HTML", reply_markup=kb)


def _viewing_listing_lines(uid, v):
    """Own live listings only: another broker's or a deleted listing never
    shows its title here (RV V5)."""
    out = []
    for lid in v.get("listing_ids") or []:
        l = gate.usable_listing(uid, lid)
        if l:
            out.append(f"  • {client_html(listing_line(l).splitlines()[0])}")
    return out or ["  • Không gắn căn"]


def rented_listing_viewings_notice(uid, listing_id, limit=4):
    """BWFIX2 B (broker-walk 28/11, kịch bản 21): a home just marked rented that still has open
    viewings (booked or waiting).  (text, markup) asking the broker whether to cancel them, else None.
    Nothing is cancelled and no renter is messaged here: each button goes to the usual "Hủy lịch?"
    confirmation (vw:del:<id>)."""
    from db import deal_outcome
    open_vws = deal_outcome.open_viewings_of_listing(uid, listing_id)   # FLOWFIX-D F16: one list for bot and web
    if not open_vws:
        return None
    pn = get_pronoun(uid)
    lines = [deal_outcome.RENTED_VIEWINGS_HEAD_VI.format(n=len(open_vws))]
    rows = []
    for i, v in enumerate(open_vws[:limit], 1):
        name = v.get("client_name") or "khách"
        lines.append(f"{i}. {_fmt_sched(v['scheduled_at'])} — {client_html(name)}"
                     f" ({v['status_label']})")
        rows.append([InlineKeyboardButton(numbered_label(i, "Hủy lịch " + name), callback_data=f"vw:del:{v['id']}")])
    if len(open_vws) > limit:
        lines.append(f"Còn {len(open_vws) - limit} lịch khác trong ứng dụng.")
    lines.append("\n" + deal_outcome.RENTED_VIEWINGS_ASK_VI.format(Pn=pn.capitalize()))
    rows.append([InlineKeyboardButton("Xem lịch trong app", web_app=WebAppInfo(url=webapp_url("/viewings")))])
    return "\n".join(lines), InlineKeyboardMarkup(rows)


def _viewing_homes_short(uid, v, limit=2):
    """BWFIX2 D (28/11): the homes of a viewing in one short phrase for the /viewings list
    ("2PN · Sơn Trà"), own live listings only (RV V5); a home already rented says so."""
    names = []
    for lid in v.get("listing_ids") or []:
        l = gate.usable_listing(uid, lid)
        if not l:
            continue
        name = listing_rules.listing_display_name(l.get("parsed") or {})
        if l.get("status") == "rented":
            name += " (đã thuê)"
        names.append(name)
    if not names:
        return ""
    more = f" +{len(names) - limit}" if len(names) > limit else ""
    return ", ".join(names[:limit]) + more




# Viewing-card actions ride on the existing "vw:del:" route of bot.py (owned
# by another round right now): "vw:del:<vid>" cancels, "vw:del:cf:<vid>"
# confirms, "vw:del:rs:<vid>" reschedules, "vw:del:dc:<vid>" declines.
# Viewing ids start with "vw:", so the two forms never collide.
_CARD_ACTIONS = ("cf", "cfh", "rs", "dc")


def band_hour_rows(vid, hours):
    """Keyboard rows for a pending booking with a part of the day: one button per hour the broker
    may confirm (callback vw:cfh:<HH>:<vid>), then Giờ khác (reschedule) and Từ chối."""
    rows = []
    row = []
    for text in hours:
        row.append(InlineKeyboardButton(f"✅ {text}", callback_data=f"vw:cfh:{text[:2]}:{vid}"))
        if len(row) == 3:
            rows.append(row)
            row = []
    if row:
        rows.append(row)
    rows.append([InlineKeyboardButton("🕙 Giờ khác", callback_data=f"vw:rs:{vid}"),
                 InlineKeyboardButton("🚫 Từ chối", callback_data=f"vw:dc:{vid}")])
    return rows


def _locked_keyboard(label):
    """Single done-button left after an irreversible step; tapping it does nothing (BTNLOCK, temporary form)."""
    return InlineKeyboardMarkup([[InlineKeyboardButton(label, callback_data="noop:done")]])


async def vw_delete(update, ctx):
    q = update.callback_query
    await q.answer()
    uid = q.from_user.id
    _, payload = _parse_vw_cb(q.data)
    op, _, rest = payload.partition(":")
    if op in _CARD_ACTIONS and rest:
        await _vw_card_action(q, ctx, uid, op, rest, answered=True)
        return
    confirmed = op == "ok" and bool(rest)
    vid = rest if confirmed else payload
    v = db.get_viewing(vid)
    if not v or v.get("broker_id") != uid:
        await q.edit_message_text(write_core.VIEWING_NOT_FOUND_TEXT, reply_markup=menu_button_keyboard())
        return
    if v.get("status") not in viewing_rules.OPEN_VIEWING_STATUSES:
        if not confirmed:
            await q.edit_message_text(write_core.VIEWING_CLOSED_TEXT, reply_markup=menu_button_keyboard())
        return                                   # a second "yes" does nothing (the lock button stays)
    if not confirmed:
        d = vntime.from_ts(v["scheduled_at"])
        wd = VN_WD_FULL[d.weekday()]
        wd = wd if wd == "Chủ nhật" else wd.lower()
        who = v.get("client_name") or "khách"
        await q.edit_message_text(
            f"Hủy lịch xem {who} {d.strftime('%H:%M')} {wd.replace('Chủ nhật', 'chủ nhật')}?",
            reply_markup=InlineKeyboardMarkup([[
                InlineKeyboardButton("Hủy lịch", callback_data=f"vw:del:ok:{vid}"),
                InlineKeyboardButton("Giữ lại", callback_data=f"vw:card:{vid}")]]))
        return
    result = write_core.close_viewing(uid, vid, "cancelled")
    if result.get("ok"):
        await q.edit_message_text("Đã hủy lịch xem ạ.", reply_markup=_locked_keyboard("✓ Đã hủy"))
    else:
        await q.edit_message_text(result.get("text_vi") or write_core.VIEWING_NOT_FOUND_TEXT,
                                  reply_markup=menu_button_keyboard())


async def vw_listing_action(q, ctx, uid, op, payload):
    """BOOKALL 08/12 (mẫu B02): the broker answers ONE home added to a fixed visit.
    callback vw:lok:<viewing id>:<listing id> (xem được cùng buổi) / vw:lno:... (không xem được)."""
    await q.answer()
    head = payload.split(":", 2)
    vid, lid = ":".join(head[:2]), (head[2] if len(head) > 2 else "")
    result = write_core.answer_viewing_listing(uid, vid, lid, op == "lok", source="bot")
    if not result.get("ok"):
        await q.edit_message_text(result.get("text_vi") or write_core.VIEWING_NOT_FOUND_TEXT,
                                  reply_markup=menu_button_keyboard())
        return
    homes = viewing_rules.viewing_homes(uid, [lid])
    title = homes[0]["title"] if homes else "Căn này"
    if op == "lok":
        text = f"✅ {title}: có thể xem trong cùng buổi."
    else:
        text = f"🚫 {title}: không xem được, em đã báo trong buổi." + (
            "\nBuổi xem không còn căn nào nên đã đóng." if result.get("viewing_closed") else "")
    await q.edit_message_text(text, reply_markup=menu_button_keyboard())


async def _vw_card_action(q, ctx, uid, op, vid, *, answered=False):
    if not answered:     # NUTBOT 08/12: vw:cf/cfh/dc/rs from bot.py never answered -> spinner until timeout
        await q.answer()
    if op in ("cf", "cfh"):
        hour = None
        if op == "cfh":
            hh, _, vid = vid.partition(":")
            hour = f"{hh}:00"
        result = write_core.confirm_viewing(uid, vid, source="bot", hour=hour)
        if not result.get("ok") and result.get("kind") in (
                "hour_required", "hour_outside_band", "hour_too_soon"):
            # Lịch vẫn chờ: gợi ý các giờ còn chọn được trong buổi.
            await q.edit_message_text(
                _viewing_result_text(result, "confirmed"),
                reply_markup=InlineKeyboardMarkup(band_hour_rows(vid, result.get("band_hours") or [])))
            return
        contact = _released_contact(result, vid)
        text, markup, preview = _viewing_card_result(uid, vid, result, "confirmed", contact)
        await q.edit_message_text(
            text, reply_markup=markup, **({"link_preview_options": preview} if preview else {}))
    elif op == "dc":
        result = write_core.decline_viewing(uid, vid, source="bot")
        text = ("Đã từ chối lịch xem ạ." if result.get("ok")
                else result.get("text_vi") or write_core.VIEWING_NOT_FOUND_TEXT)
        await q.edit_message_text(text, reply_markup=menu_button_keyboard())
    elif op == "rs":
        v = db.get_viewing(vid)
        if not v or v.get("broker_id") != uid:
            await q.edit_message_text(write_core.VIEWING_NOT_FOUND_TEXT,
                                      reply_markup=menu_button_keyboard())
            return
        if v.get("status") not in viewing_rules.OPEN_VIEWING_STATUSES:
            await q.edit_message_text(write_core.VIEWING_CLOSED_TEXT,
                                      reply_markup=menu_button_keyboard())
            return
        ctx.user_data["scheduling"] = {"reschedule_id": vid}
        await _send_date_picker(q, ctx)


# ------------------------------------------------- post-viewing feedback

def _feedback_brief(vid_listing_id):
    if vid_listing_id == "_all":
        return "buổi xem (không gắn căn)"
    l = db.get_listing(vid_listing_id)
    return listing_line(l).splitlines()[0] if l else "?"


def deal_button_rows(v):
    """DEALBTN: the "Ghi deal" row under a finished viewing that has a client; nothing otherwise."""
    if v and v.get("status") == "done" and v.get("client_id"):
        return [[InlineKeyboardButton("Ghi deal", callback_data=f"deal:vw:{v['id']}")]]
    return []

def _with_deal_button(v, result):
    kb = menu_button_keyboard()
    rows = deal_button_rows(v) if result.get("ok") else []
    return InlineKeyboardMarkup(rows + [list(r) for r in kb.inline_keyboard]) if rows else kb

async def vw_feedback_start(update, ctx):
    """Start per-listing feedback for a past viewing. callback vw:fb:{vid}."""
    q = update.callback_query
    await q.answer()
    uid = q.from_user.id
    _, vid = _parse_vw_cb(q.data)
    await _begin_feedback(q, ctx, uid, vid)


async def vw_seen(update, ctx):
    """Open the existing feedback flow without closing the viewing first."""
    q = update.callback_query
    await q.answer()
    uid = q.from_user.id
    _, vid = _parse_vw_cb(q.data)
    await _begin_feedback(q, ctx, uid, vid)


async def vw_liked(update, ctx):
    q = update.callback_query
    await q.answer()
    uid = q.from_user.id
    _, vid = _parse_vw_cb(q.data)
    result = write_core.close_viewing_liked(uid, vid)
    await q.edit_message_text(
        "Đã ghi: Khách thích ✓" if result.get("ok") else
        (result.get("text_vi") or write_core.VIEWING_CLOSED_TEXT),
        reply_markup=_with_deal_button(db.get_viewing(vid), result))


async def vw_noshow(update, ctx):
    q = update.callback_query
    await q.answer()
    uid = q.from_user.id
    parts = q.data.split(":")
    if parts[2:3] == ["later"]:
        vid = ":".join(parts[3:])
        v = db.get_viewing(vid)
        if v and v.get("broker_id") == uid:
            await q.edit_message_text("Đã ghi khách không đến ạ.",
                                      reply_markup=menu_button_keyboard())
        else:
            await q.edit_message_text("Lịch xem này không còn tồn tại.",
                                      reply_markup=menu_button_keyboard())
        return
    if len(parts) >= 4 and parts[2] in ("y", "n"):
        vid = ":".join(parts[3:])
        v = db.get_viewing(vid)
        if not v or v.get("broker_id") != uid or v.get("status") not in viewing_rules.OPEN_VIEWING_STATUSES:
            await q.edit_message_text("Lịch xem này không còn tồn tại.", reply_markup=menu_button_keyboard())
            return
        if parts[2] == "y":
            from db import deal_outcome
            truenest = deal_outcome.is_truenest_viewing(vid, uid)
            if truenest:
                allowed = deal_outcome.can_record_no_show(uid, vid)
                if not allowed.get("ok"):
                    text = ("Buổi xem này đã có căn được ghi nhận kết quả nên không thể ghi nhận khách không đến."
                            if allowed.get("reason") in ("has_outcome", "happened")
                            else viewing_rules.RESULT_TOO_EARLY_TEXT if allowed.get("reason") == "too_early"
                            else "Lịch xem này không còn tồn tại.")
                    await q.edit_message_text(text, reply_markup=menu_button_keyboard())
                    return
            result = write_core.close_viewing(uid, vid, "no_show")
            if result.get("ok"):
                if truenest:
                    deal_outcome.record_happened(uid, vid, False, "bot", first_only=True)
                    for sent in deal_outcome.home_messages(vid):
                        try:
                            await ctx.bot.edit_message_text(
                                chat_id=sent["chat_id"], message_id=sent["message_id"],
                                text="✓ Khách không đến", reply_markup=None)
                        except Exception:
                            pass
                v = db.get_viewing(vid)
                if not v.get("client_id"):
                    await q.edit_message_text("Đã ghi khách không đến ạ.",
                                              reply_markup=menu_button_keyboard())
                    return
                cname = client_html(v.get("client_name") or "khách")
                text = ("Đã ghi khách không đến ạ.\n\n"
                        f"{get_pronoun(uid).capitalize()} có muốn hẹn lại với "
                        f"<b>{cname}</b> không ạ?")
                rows = []
                if v.get("client_id"):
                    rows.append([InlineKeyboardButton("📅 Hẹn lại",
                                                      callback_data=f"vw:c:{v['client_id']}")])
                rows.append([InlineKeyboardButton("Để sau",
                                                  callback_data=f"vw:noshow:later:{vid}")])
                await q.edit_message_text(text, parse_mode="HTML",
                                          reply_markup=InlineKeyboardMarkup(rows))
            else:
                await q.edit_message_text(result.get("text_vi") or write_core.VIEWING_NOT_FOUND_TEXT,
                                          reply_markup=menu_button_keyboard())
            return
        if parts[2] == "n":
            from reminders import feat_remind_viewings
            v = db.get_viewing(vid)
            from db import deal_outcome
            if deal_outcome.is_truenest_viewing(vid, uid):
                unanswered = deal_outcome.unanswered_homes(vid)
                if unanswered:
                    text, markup = feat_remind_viewings.home_question(v, unanswered[0], shared_now())
                    await q.edit_message_text(text, parse_mode="HTML", reply_markup=markup)
                    return
            await q.edit_message_text(feat_remind_viewings._feedback_text(v, shared_now()), parse_mode="HTML", reply_markup=feat_remind_viewings._feedback_markup(vid))
            return
    v = db.get_viewing(":".join(q.data.split(":")[2:]))
    if v and v.get("broker_id") == uid and v.get("status") in viewing_rules.OPEN_VIEWING_STATUSES:
        vid = v["id"]
        if viewing_rules.result_too_early(v.get("scheduled_at")):
            await q.edit_message_text(viewing_rules.RESULT_TOO_EARLY_TEXT, reply_markup=menu_button_keyboard())
            return
        await q.edit_message_text("Ghi khách không đến? Lịch chuyển sang Đã hủy với ghi chú Khách không đến.", reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🚫 Ghi nhận khách không đến", callback_data=f"vw:noshow:y:{vid}"), InlineKeyboardButton("↩️ Quay lại", callback_data=f"vw:noshow:n:{vid}")]]))
        return
    _, vid = _parse_vw_cb(q.data)
    result = write_core.close_viewing(uid, vid, "no_show")
    if result.get("ok"):
        v = db.get_viewing(vid)
        if v.get("client_id"):
            cname = client_html(v.get("client_name") or "khách")
            text = ("Đã ghi khách không đến ạ.\n\n"
                    f"{get_pronoun(uid).capitalize()} có muốn hẹn lại với "
                    f"<b>{cname}</b> không ạ?")
            await q.edit_message_text(
                text, parse_mode="HTML",
                reply_markup=InlineKeyboardMarkup([
                    [InlineKeyboardButton("📅 Hẹn lại", callback_data=f"vw:c:{v['client_id']}")],
                    [InlineKeyboardButton("Để sau", callback_data=f"vw:noshow:later:{vid}")],
                ]))
        else:
            await q.edit_message_text("Đã ghi khách không đến ạ.",
                                      reply_markup=menu_button_keyboard())
    else:
        await q.edit_message_text(result.get("text_vi") or write_core.VIEWING_NOT_FOUND_TEXT,
                                  reply_markup=menu_button_keyboard())


async def vw_cancelrem(update, ctx):
    q = update.callback_query
    await q.answer()
    uid = q.from_user.id
    parts = q.data.split(":")
    if len(parts) >= 4 and parts[2] in ("y", "n"):
        vid = ":".join(parts[3:])
        v = db.get_viewing(vid)
        if not v or v.get("broker_id") != uid or v.get("status") not in viewing_rules.OPEN_VIEWING_STATUSES:
            await q.edit_message_text("Lịch xem này không còn tồn tại.", reply_markup=menu_button_keyboard())
            return
        if parts[2] == "y":
            result = write_core.close_viewing(uid, vid, "cancelled")
            if result.get("ok"):
                await q.edit_message_text("Đã hủy lịch xem ạ.", reply_markup=_locked_keyboard("✓ Đã hủy"))
            else:
                await q.edit_message_text(result.get("text_vi") or write_core.VIEWING_NOT_FOUND_TEXT, reply_markup=menu_button_keyboard())
            return
        if parts[2] == "n":
            from reminders import feat_remind_viewings
            v = db.get_viewing(vid)
            await q.edit_message_text(feat_remind_viewings._feedback_text(v, shared_now()), parse_mode="HTML", reply_markup=feat_remind_viewings._feedback_markup(vid))
            return
    v = db.get_viewing(":".join(q.data.split(":")[2:]))
    if v and v.get("broker_id") == uid and v.get("status") in viewing_rules.OPEN_VIEWING_STATUSES:
        vid = v["id"]
        await q.edit_message_text(f"Hủy lịch xem này? Lịch chuyển sang Đã hủy, em vẫn giữ dòng để {get_pronoun(uid)} xem lại.", reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("❌ Hủy lịch", callback_data=f"vw:cancelrem:y:{vid}"), InlineKeyboardButton("↩️ Quay lại", callback_data=f"vw:cancelrem:n:{vid}")]]))
        return
    _, vid = _parse_vw_cb(q.data)
    result = write_core.close_viewing(uid, vid, "cancelled")
    text = "Đã hủy lịch xem ạ." if result.get("ok") else (
        result.get("text_vi") or write_core.VIEWING_NOT_FOUND_TEXT)
    await q.edit_message_text(text, reply_markup=menu_button_keyboard())


async def _begin_feedback(q, ctx, uid, vid):
    """Core of vw_feedback_start — reusable from the evening checklist."""
    v = db.get_viewing(vid)
    if not v or v["broker_id"] != uid:
        await q.edit_message_text("Lịch xem này không còn nữa.",
                                  reply_markup=menu_button_keyboard())
        return
    if v.get("client_id"):
        c = await require_owned_client(q, ctx, uid, v["client_id"],
                                       "viewing_feedback")
        if not c:
            return
    if v.get("status") in viewing_rules.OPEN_VIEWING_STATUSES and viewing_rules.result_too_early(v.get("scheduled_at")):
        await q.edit_message_text(viewing_rules.RESULT_TOO_EARLY_TEXT, reply_markup=menu_button_keyboard())
        return
    if v.get("status") not in viewing_rules.OPEN_VIEWING_STATUSES:
        await q.edit_message_text(write_core.VIEWING_CLOSED_TEXT,
                                  reply_markup=menu_button_keyboard())
        return
    lids = v.get("listing_ids") or []
    cname = client_html(v.get("client_name") or "khách")
    if not lids:
        # A viewing without a listing gets one general feedback, stored
        # under "_all" (parse_feedback_map already reads that key).
        ctx.user_data["viewing_feedback"] = {
            "viewing_id": vid, "listing_ids": ["_all"], "idx": 0, "fb": {},
        }
        await q.edit_message_text(
            f"{viewing_rules.day_part(v['scheduled_at'])} {get_pronoun(uid)} dẫn <b>{cname}</b> đi xem nhà"
            f" (không gắn căn). Khách nói sao ạ?"
            f" (gõ “bỏ qua” nếu không có ý kiến)",
            parse_mode="HTML",
            reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton(
                "❌ Hủy", callback_data=f"vw:fbcancel:{vid}")]]))
        return
    ctx.user_data["viewing_feedback"] = {
        "viewing_id": vid, "listing_ids": lids, "idx": 0, "fb": {},
    }
    n = len(lids)
    await q.edit_message_text(
        f"{viewing_rules.day_part(v['scheduled_at'])} {get_pronoun(uid)} dẫn <b>{cname}</b> xem {n} căn."
        f" Cho em xin feedback từng căn nhé.\n\n"
        f"Căn 1/{n}: {client_html(_feedback_brief(lids[0]))}\n"
        f"Khách nói sao ạ? (gõ “bỏ qua” nếu không có ý kiến)",
        parse_mode="HTML",
        reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton(
            "❌ Hủy", callback_data=f"vw:fbcancel:{vid}")]]))


async def vw_feedback_cancel(update, ctx):
    """Cancel button on the feedback prompt. bot.on_callback has already
    released the pending step (vw:fbcancel: is a leave-step button)."""
    q = update.callback_query
    await q.answer()
    ctx.user_data.pop("viewing_feedback", None)
    await q.edit_message_text("Ok, để sau nhập cũng được ạ 😊",
                              reply_markup=menu_button_keyboard())


async def _handle_viewing_feedback(update, ctx, vf, text):
    """Multi-step: one free-text feedback per listing in the viewing."""
    uid = update.effective_user.id
    pn = get_pronoun(uid)
    t = text.strip()
    v = db.get_viewing(vf.get("viewing_id"))
    if not v or v.get("broker_id") != uid:
        ctx.user_data.pop("viewing_feedback", None)
        await update.message.reply_text("Lịch xem này không còn nữa.",
                                        reply_markup=menu_button_keyboard())
        return
    if v.get("client_id"):
        c = await require_owned_client(update.message, ctx, uid,
                                       v["client_id"], "viewing_feedback")
        if not c:
            return
    if t.lower() in ("hủy", "huy", "cancel"):
        ctx.user_data.pop("viewing_feedback", None)
        await update.message.reply_text("Ok, để sau nhập cũng được ạ 😊",
                                        reply_markup=menu_button_keyboard())
        return
    if len(t) > write_core.VIEWING_FEEDBACK_MAX_LENGTH:
        await update.message.reply_text(write_core.VIEWING_FEEDBACK_TOO_LONG_TEXT)
        return
    lids = vf["listing_ids"]
    idx = vf["idx"]
    if t.lower() not in ("bỏ qua", "bo qua", "skip", ""):
        vf["fb"][lids[idx]] = t
    idx += 1
    vf["idx"] = idx
    if idx < len(lids):
        n = len(lids)
        await update.message.reply_text(
            f"Đã lưu ✓\n\nCăn {idx + 1}/{n}: {_feedback_brief(lids[idx])}\n"
            f"Khách nói sao ạ? (gõ “bỏ qua” nếu không có ý kiến)")
        return
    # done — persist
    # The shared close rule stores the feedback, sets done, records contact
    # and moves the client to "viewed" (same as POST /api/viewing/<id>/done).
    result = write_core.close_viewing_with_feedback(uid, vf["viewing_id"], vf["fb"])
    if not result.get("ok"):
        vf["idx"] = idx - 1
        await update.message.reply_text(
            result.get("text_vi") or write_core.VIEWING_NOT_FOUND_TEXT)
        return
    ctx.user_data.pop("viewing_feedback", None)
    v = db.get_viewing(vf["viewing_id"])
    cname = (v.get("client_name") if v else None) or "khách"
    await update.message.reply_text(
        f"Cảm ơn {pn}! Em đã lưu feedback buổi xem với {cname} ✓",
        reply_markup=_with_deal_button(v, result))


def parse_feedback_map(v):
    """feedback column -> {listing_id: text}. Handles legacy plain text."""
    raw = (v.get("feedback") or "").strip()
    if not raw:
        return {}
    try:
        d = json.loads(raw)
        return d if isinstance(d, dict) else {}
    except (ValueError, TypeError):
        return {"_all": raw}


# ================================================================ templates


async def _send_date_picker(q, ctx, page=0):
    days = _next_days(7)
    visible = days[page * 4:(page + 1) * 4]
    rows = [[InlineKeyboardButton(label, callback_data=f"vw:date:{ymd}")] for ymd, label in visible]
    nav = []
    if page: nav.append(InlineKeyboardButton("⬅️", callback_data=f"vw:datepage:{page - 1}"))
    if (page + 1) * 4 < len(days): nav.append(InlineKeyboardButton("➡️ Xem thêm", callback_data=f"vw:datepage:{page + 1}"))
    if nav: rows.append(nav)
    rows.append([InlineKeyboardButton("❌ Hủy", callback_data="vw:no")])
    sched = ctx.user_data.get("scheduling", {}) if ctx is not None else {}
    client_name = sched.get("client_name") or "khách"
    await q.edit_message_text(
        f"Đặt lịch cho <b>{client_html(client_name)}</b> — Chọn ngày xem:",
        parse_mode="HTML", reply_markup=InlineKeyboardMarkup(rows))


async def vw_date_page(update, ctx):
    q = update.callback_query
    await q.answer()
    await _send_date_picker(q, ctx, int(q.data.rsplit(":", 1)[-1]))


async def _send_time_picker(q, ctx, page=0):
    visible = VIEWING_TIMES[page * 4:(page + 1) * 4]
    rows = [[InlineKeyboardButton(t, callback_data=f"vw:time:{t.replace(':', '')}")] for t in visible]
    nav = []
    if page: nav.append(InlineKeyboardButton("⬅️", callback_data=f"vw:timepage:{page - 1}"))
    if (page + 1) * 4 < len(VIEWING_TIMES): nav.append(InlineKeyboardButton("➡️ Xem thêm", callback_data=f"vw:timepage:{page + 1}"))
    if nav: rows.append(nav)
    rows.append([InlineKeyboardButton("❌ Hủy", callback_data="vw:no")])
    sched = ctx.user_data.get("scheduling", {}) if ctx is not None else {}
    ymd = sched.get("date")
    client_name = sched.get("client_name") or "khách"
    text = (f"Đặt lịch cho <b>{client_html(client_name)}</b> — "
            f"Ngày {_date_label(ymd)} — chọn giờ:"
            if ymd else f"Đặt lịch cho <b>{client_html(client_name)}</b> — chọn giờ:")
    await q.edit_message_text(text, parse_mode="HTML",
                              reply_markup=InlineKeyboardMarkup(rows))


async def vw_time_page(update, ctx):
    q = update.callback_query
    await q.answer()
    await _send_time_picker(q, ctx, int(q.data.rsplit(":", 1)[-1]))


def _viewing_records(uid):
    overview = viewing_rules.viewings_overview(uid)
    waiting = (list(overview["awaiting_feedback"])
               + list(overview.get("answered_unrecorded") or []))
    waiting_ids = {str(v.get("id")) for v in waiting}
    pending = [v for v in overview["upcoming"] if v.get("status") == "pending"]
    rest = [v for v in overview["upcoming"]
            if v.get("status") != "pending" and str(v.get("id")) not in waiting_ids]
    return ([ ("upcoming", v) for v in pending ] +
            [("feedback", v) for v in waiting] +
            [("upcoming", v) for v in rest])[:20]


def _viewings_list(uid, page=0):
    records = _viewing_records(uid)
    if not records:
        return "Chưa có lịch xem nào sắp tới.", InlineKeyboardMarkup([
            [InlineKeyboardButton("📅 Đặt lịch mới", callback_data="vw:c:new")],
            [InlineKeyboardButton("☰ Trang chính", callback_data="menu:back")],
        ])
    shown = records[page * 4:(page + 1) * 4]
    direct_button_count = sum(
        3 if v.get("status") == "pending" else 1 for _, v in shown)
    use_direct_actions = direct_button_count <= 4
    lines = [f"<b>Lịch xem ({len(records)}):</b>"]
    rows = []
    for i, (kind, v) in enumerate(shown, 1):
        name = client_html(v.get("client_name") or "?")
        state = viewing_rules.viewing_state(v)
        pending = (f" — {viewing_rules.status_label(state)}"
                   if state in ("pending", "past", "done") else "")
        homes = _viewing_homes_short(uid, v)
        homes = f" · {client_html(homes)}" if homes else ""
        lines.append(f"{i}. {_fmt_sched(v['scheduled_at'])} — {name}{homes}{pending}")
        if not use_direct_actions:
            rows.append([InlineKeyboardButton(
                f"{i}. Xem chi tiết lịch xem", callback_data=f"vw:card:{v['id']}")])
        elif v.get("status") == "pending":
            rows.append([
                InlineKeyboardButton("Xác nhận", callback_data=f"vw:del:cf:{v['id']}"),
                InlineKeyboardButton("Đổi giờ", callback_data=f"vw:del:rs:{v['id']}"),
                InlineKeyboardButton("Từ chối", callback_data=f"vw:del:dc:{v['id']}")])
        elif kind == "feedback":
            rows.append([InlineKeyboardButton(
                f"{i}. Nhập phản hồi", callback_data=f"vw:fb:{v['id']}")])
        else:
            rows.append([InlineKeyboardButton(
                f"{i}. Hủy lịch", callback_data=f"vw:del:{v['id']}")])
    if len(records) > 4:
        lines.append(f"\nCòn {len(records) - 4} lịch khác — xem toàn bộ trong app web.")
    rows.append([InlineKeyboardButton("Xem tất cả trong app", web_app=WebAppInfo(url=webapp_url("/viewings")))])
    rows.append([InlineKeyboardButton("Thêm thao tác", callback_data="vw:more")])
    return "\n".join(lines), InlineKeyboardMarkup(rows)


async def vw_card(update, ctx):
    q = update.callback_query
    await q.answer()
    vid = q.data[len("vw:card:"):]
    records = _viewing_records(q.from_user.id)
    v = next((v for _, v in records if str(v.get("id")) == vid), None)
    if not v:
        v = db.get_viewing(vid)
        if not v or v.get("broker_id") != q.from_user.id:
            await q.edit_message_text("Lịch xem không còn nữa.", reply_markup=menu_button_keyboard())
            return
        await _vw_card_readonly(q, v)
        return
    rows = []
    if v.get("status") == "pending":
        rows.append([InlineKeyboardButton("Xác nhận", callback_data=f"vw:del:cf:{vid}"),
                     InlineKeyboardButton("Đổi giờ", callback_data=f"vw:del:rs:{vid}"),
                     InlineKeyboardButton("Từ chối", callback_data=f"vw:del:dc:{vid}")])
    elif (v.get("status") not in ("cancelled", "completed")
            and viewing_rules.viewing_state(v) != "done"):
        rows.append([InlineKeyboardButton("Hủy lịch", callback_data=f"vw:del:{vid}")])
    if v.get("client_id"):
        rows.append([InlineKeyboardButton("Đặt lịch mới", callback_data=f"vw:c:{v['client_id']}")])
    _ov = viewing_rules.viewings_overview(q.from_user.id)
    if v.get("id") in {x.get("id") for x in _ov["awaiting_feedback"] + (_ov.get("answered_unrecorded") or [])}:
        rows.append([InlineKeyboardButton("Nhập feedback", callback_data=f"vw:fb:{vid}")])
    rows.extend(deal_button_rows(v))
    rows.append([InlineKeyboardButton("Danh sách", callback_data="menu:viewings")])
    homes = _viewing_homes_short(q.from_user.id, v, limit=3)
    await q.edit_message_text(f"Lịch xem: {_fmt_sched(v['scheduled_at'])}\nKhách: {client_html(v.get('client_name') or '?')}"
                              + (f"\nCăn: {client_html(homes)}" if homes else ""),
                              parse_mode="HTML", reply_markup=InlineKeyboardMarkup(rows))


async def _vw_card_readonly(q, v):
    """A viewing the list no longer carries (finished, cancelled): read-only card, "Ghi deal" if it has a client."""
    state = viewing_rules.viewing_state(v)
    label = (f" — {viewing_rules.status_label(state)}"
             if state in ("pending", "past", "done") else "")
    rows = deal_button_rows(v)
    rows.append([InlineKeyboardButton("☰ Trang chính", callback_data="menu:back")])
    homes = _viewing_homes_short(q.from_user.id, v, limit=3)
    await q.edit_message_text(f"Lịch xem: {_fmt_sched(v['scheduled_at'])}{label}\nKhách: {client_html(v.get('client_name') or '?')}"
                              + (f"\nCăn: {client_html(homes)}" if homes else ""),
                              parse_mode="HTML", reply_markup=InlineKeyboardMarkup(rows))


async def vw_more(update, ctx):
    q = update.callback_query
    await q.answer()
    await q.edit_message_text("Thao tác khác với lịch xem:", reply_markup=InlineKeyboardMarkup([
        [InlineKeyboardButton("Đặt lịch mới", callback_data="vw:c:new")],
        [InlineKeyboardButton("☰ Trang chính", callback_data="menu:back")],
    ]))


# ---------------------------------------------------------------- DEAL30 D6: TrueNest viewing outcomes
async def vw_outcome_happened(update, ctx):
    """dov:y:<viewing id> - "yes, the viewing took place": ask one question per unanswered home."""
    from reminders import feat_remind_viewings
    from db import deal_outcome
    q = update.callback_query
    await q.answer()
    uid = q.from_user.id
    vid = q.data.split(":", 2)[2] if q.data.count(":") >= 2 else ""
    try:
        result = deal_outcome.record_happened(uid, vid, True, "bot", first_only=True)
    except LookupError:
        await q.edit_message_text("Lịch xem này không còn tồn tại.", reply_markup=menu_button_keyboard())
        return
    except ValueError as exc:
        if str(exc) != deal_outcome.TOO_EARLY:
            raise
        await q.edit_message_text(viewing_rules.RESULT_TOO_EARLY_TEXT, reply_markup=menu_button_keyboard())
        return
    if not result["changed"]:
        await q.edit_message_text(
            f"{get_pronoun(uid).capitalize()} đã xử lý mục này trước đó.")
        return
    await q.edit_message_text("Em đã ghi nhận buổi xem có diễn ra. ✓")
    viewing = db.get_viewing(vid) or {}
    count = len(viewing.get("listing_ids") or [])
    for index in deal_outcome.unanswered_homes(vid):
        if index < count:
            text, markup = feat_remind_viewings.home_question(viewing, index, shared_now())
            await ctx.bot.send_message(chat_id=uid, text=text, reply_markup=markup, parse_mode="HTML")


async def vw_outcome_home(update, ctx):
    """dol:<outcome>:<viewing id>:<home index> - the broker's word on one home."""
    from reminders import feat_remind_viewings
    from db import deal_outcome
    q = update.callback_query
    await q.answer()
    uid = q.from_user.id
    parts = q.data.split(":")
    try:
        outcome, index, vid = parts[1], int(parts[-1]), ":".join(parts[2:-1])
        viewing = db.get_viewing(vid) or {}
        if index < 0 or viewing.get("broker_id") != uid:
            raise LookupError("viewing_not_found")
        listing_id = (viewing.get("listing_ids") or [])[index]
        info = deal_outcome.truenest_viewing_info(uid, vid)
        if info and info.get("happened") is False:
            await q.edit_message_text("Đã ghi nhận khách không đến buổi xem này trước đó.")
            return
        had = ((info or {}).get("outcomes") or {}).get(listing_id)
        if had:
            # OUTCOMEUI: the app (or an earlier tap) already wrote this home; an old message must not overwrite it.
            await q.edit_message_text("Căn này đã ghi %s rồi ạ." % feat_remind_viewings.OUTCOME_DONE.get(had, had))
            return
        recorded = deal_outcome.record_listing_outcome(uid, vid, listing_id, outcome, "bot")
    except (LookupError, ValueError, IndexError) as exc:
        if str(exc) == deal_outcome.TOO_EARLY:
            await q.edit_message_text(viewing_rules.RESULT_TOO_EARLY_TEXT, reply_markup=menu_button_keyboard())
            return
        await q.edit_message_text("Lịch xem này không còn tồn tại.", reply_markup=menu_button_keyboard())
        return
    done = feat_remind_viewings.OUTCOME_DONE.get(outcome, outcome)
    listing = db.get_listing(listing_id) or {}
    if listing and listing.get("broker_id") not in (None, uid):      # XRENTCONFIRM: another broker's home, no house number
        from db.xbroker_confirm import public_title
        name = public_title(listing)
    else:
        name = listing_rules.listing_display_name(listing.get("parsed") or {}) if listing else "?"
    text = f"Căn {name}: đã ghi {done} ✓"
    if (recorded or {}).get("owner_asked_text"):
        text += "\n" + recorded["owner_asked_text"]
    markup = None
    if outcome == "closed":
        # COMMREC 29/11 (Khanh): "để TrueNest tính phí" only when a fee would really be charged (not trial, switch on).
        from db.deal_source import fee_charging_now
        text += f"\n🎉 Chúc mừng {get_pronoun(uid)} chốt được căn này nhé!"       # CLOSECONGRATS 01/12 (Khanh)
        text += ("\n🔑 Ghi giao dịch luôn để TrueNest tính phí nhé?" if fee_charging_now()
                 else "\n🔑 Ghi giao dịch luôn nhé?")
        markup = InlineKeyboardMarkup([[InlineKeyboardButton("📝 Ghi giao dịch", callback_data=f"deal:tn:{vid}:{index}")]])
    await q.edit_message_text(text, reply_markup=markup)
