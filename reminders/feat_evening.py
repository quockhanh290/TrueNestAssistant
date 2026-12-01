"""Evening interactive checklist (eve:* callbacks).

The 21h summary offers [Lam luon] / [De mai]. "Lam luon" lists each
pending item as a button; tapping one marks it done and jumps straight
into the relevant flow (feedback / price edit / client detail).
"""
import logging
import html

from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.ext import ContextTypes

import db
from broker_clients import feat_clients
from listings import feat_listings
from broker_clients import feat_viewings
from core.utils import menu_button_keyboard, get_pronoun, webapp_url

log = logging.getLogger("linh")

EVE_KIND_LABEL = {
    "feedback": "💬 Feedback",
    "refresh": "💰 Cập nhật giá",
    "call": "📞 Gọi lại",
}


def _parse_eve_cb(data):
    """'eve:go:feedback:vw:<hex>' -> ('go', 'feedback', 'vw:<hex>')."""
    parts = data.split(":", 3)
    act = parts[1] if len(parts) > 1 else ""
    kind = parts[2] if len(parts) > 2 else ""
    ref = parts[3] if len(parts) > 3 else ""
    return act, kind, ref


async def eve_now(update, ctx):
    """Broker chose [Lam luon] — show each pending item as an action."""
    q = update.callback_query
    await q.answer()
    uid = q.from_user.id
    items = db.list_checklist(uid)
    raw_page = (q.data or "").split(":", 2)
    page = int(raw_page[2]) if len(raw_page) == 3 and raw_page[1] == "page" else 0
    # Three tasks + two navigation buttons + Xong always fits BTN6,
    # including middle pages.
    per_page = 3
    if not items:
        await q.edit_message_text(
            "Hết việc rồi, đi ngủ thôi 😴", reply_markup=menu_button_keyboard())
        return
    lines = ["Việc nào trước ạ? (bấm theo thứ tự)"]
    kb = []
    visible = items[page * per_page:(page + 1) * per_page]
    for i, it in enumerate(visible, page * per_page + 1):
        kind_l = EVE_KIND_LABEL.get(it["kind"], it["kind"])
        # Keep checklist data raw; escape only at this HTML render boundary.
        raw_label = str(it.get("label") or it["ref_id"])
        label = html.escape(raw_label, quote=False)
        lines.append(f"{i}. {kind_l}: {label}")
        kb.append([InlineKeyboardButton(
            f"{i}. {kind_l}: {raw_label[:30]}",
            callback_data=f"eve:go:{it['kind']}:{it['ref_id']}")])
    navigation = []
    if page:
        navigation.append(InlineKeyboardButton("⬅️", callback_data=f"eve:page:{page - 1}"))
    if (page + 1) * per_page < len(items):
        navigation.append(InlineKeyboardButton("➡️ Xem thêm", callback_data=f"eve:page:{page + 1}"))
    if navigation:
        kb.append(navigation)
    kb.append([InlineKeyboardButton("✅ Xong, đi ngủ", callback_data="eve:done")])
    await q.edit_message_text("\n".join(lines), parse_mode="HTML",
                              reply_markup=InlineKeyboardMarkup(kb))


async def eve_later(update, ctx):
    """Broker chose [De mai] — items stay for the morning brief."""
    q = update.callback_query
    await q.answer()
    n = len(db.list_checklist(q.from_user.id))
    await q.edit_message_text(
        f"Ok, {n} việc này mai 8h em nhắc lại nhé 😴",
        reply_markup=menu_button_keyboard())


async def eve_done(update, ctx):
    """[Xong, di ngu] — clear remaining items, goodnight."""
    q = update.callback_query
    await q.answer()
    uid = q.from_user.id
    pn = get_pronoun(uid)
    db.clear_checklist(uid)
    await q.edit_message_text(
        f"Ngủ ngon {pn}! Mai 8h em nhắc tiếp 😴",
        reply_markup=menu_button_keyboard())


async def eve_go(update, ctx):
    """Tap one item -> mark done, jump into the flow. eve:go:{kind}:{ref}."""
    q = update.callback_query
    await q.answer()
    uid = q.from_user.id
    act, kind, ref = _parse_eve_cb(q.data)
    if not kind or not ref:
        # SILENCE audit 01/12: a button that no longer parses used to do nothing visible.
        await q.edit_message_text("Nút này đã cũ rồi ạ, mở lại tin nhắc việc giúp em nhé.",
                                  reply_markup=menu_button_keyboard())
        return
    db.clear_checklist_item(uid, kind, ref)
    if kind == "feedback":
        await feat_viewings._begin_feedback(q, ctx, uid, ref)
    elif kind == "refresh":
        l = db.get_listing(ref)
        if not l or l.get("broker_id") != uid:
            await q.edit_message_text("Tin này không còn nữa.",
                                      reply_markup=menu_button_keyboard())
            return
        await feat_listings._prompt_edit_field(q, ref, "price_vnd",
                                               "0", "s:a", ctx)
    elif kind == "call":
        c = db.get_client(ref)
        if not c or c.get("broker_id") != uid:
            await q.edit_message_text("Khách này không còn nữa.",
                                      reply_markup=menu_button_keyboard())
            return
        await feat_clients.show_client_detail(update, ctx,
                                              client_id=ref)
    else:
        await eve_now(update, ctx)
