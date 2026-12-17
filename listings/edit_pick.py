"""EDITREPLY (Khanh 29/11): text typed right after "Anh muốn sửa gì?" edits THAT listing.

Ca thật staging 29/11: the broker forwarded an album of a home he already has, got the edit picker
("Anh muốn sửa gì?" + Giá thuê / Đánh dấu đã cho thuê / Ảnh / ...), typed "2PN giá 13 rt" instead of
tapping, and the bot read it as a renter request (client card "Em bóc được như này"). The picker
armed no state, so on_text never knew a listing was being edited.

Now the picker arms ``edit_pick`` (a per-channel typed-step key, core/confirm_channel.SCOPED_KEYS)
for EDIT_PICK_WINDOW_S. Text typed inside that window is read with the listing reply rules
(db.listing_supplements._rule_candidates, the parser every card reply uses) into fields of that
listing; a preview "old -> new" (review_queue.preview_lines wording, the DUPUPDATE2 change list)
asks Lưu / Sửa lại. Nothing read -> one question: Sửa căn này (mini app) / Đây là khách mới / Hủy,
never a client created on its own. Past the window the text routes as before.
"""
import re
import time
import unicodedata

from telegram import InlineKeyboardButton, InlineKeyboardMarkup, WebAppInfo

import db.listing_rules as listing_rules
from db.gate import usable_listing

KEY = "edit_pick"
EDIT_PICK_WINDOW_S = 600   # no window existed for the picker; 10 minutes as REFWD / LATEPHOTO
PREFIX = "edpk:"

# Fields a short "what to change" reply may carry. Location words the parser guesses from a bare
# reply (property type from "2PN", ward) are left out: the picker asked what to change, not a post.
EDIT_FIELDS = ("price_vnd", "bedrooms", "bathrooms", "area_m2", "available_from",
               "primary_phone", "deposit_months", "min_lease_months", "furnishing",
               "pet_policy", "pet_friendly", "management_fee", "electricity_price",
               "water_price", "district")

# "13 rt" = "13 tr" typed backwards (ca thật 29/11). Only right after a number, never a bare word.
_RT_AFTER_NUMBER = re.compile(r"(?<=\d)(\s*)rt\b", re.IGNORECASE)
_RENTED = re.compile(r"\b(?:da\s+(?:cho\s+)?thue|het\s+phong|da\s+co\s+(?:nguoi|khach)\s+thue)\b")


def _fold(text):
    s = unicodedata.normalize("NFD", str(text or "").lower())
    return "".join(c for c in s if unicodedata.category(c) != "Mn").replace("đ", "d")


def is_post_sized(text):
    """A pasted post (long or many lines) is not an answer to "muốn sửa gì?"."""
    t = str(text or "").strip()
    return len(t) > 200 or t.count("\n") >= 3


def normalize_reply(text):
    """'2PN giá 13 rt' -> '2PN giá 13 tr' (unit typo after a number only)."""
    return _RT_AFTER_NUMBER.sub(r"\1tr", str(text or ""))


def arm(ctx, listing_id, page="0", filt="s:a", *, now=None):
    if ctx is None:
        return
    ctx.user_data[KEY] = {"listing_id": listing_id, "page": page, "filt": filt,
                          "at": time.time() if now is None else now}


def disarm(ctx):
    if ctx is not None:
        ctx.user_data.pop(KEY, None)


def live(ctx, *, now=None):
    """The armed picker of this channel, or None (an expired one is dropped)."""
    pick = ctx.user_data.get(KEY)
    if not pick:
        return None
    stamp = time.time() if now is None else now
    if stamp - float(pick.get("at") or 0) > EDIT_PICK_WINDOW_S:
        ctx.user_data.pop(KEY, None)
        return None
    return pick


def read_changes(listing, text):
    """[{field, label, old, new}] the text would change on this listing (empty = nothing read)."""
    from db.listing_supplements import _rule_candidates, _same_value, _is_missing
    parsed = (listing or {}).get("parsed") or {}
    candidates = _rule_candidates(normalize_reply(text))
    changes = []
    for field in EDIT_FIELDS:
        if field not in candidates or _is_missing(candidates[field]):
            continue
        if field not in listing_rules.EDITABLE_LISTING_FIELDS:
            continue
        old, new = parsed.get(field), candidates[field]
        if not _is_missing(old) and _same_value(old, new):
            continue
        changes.append({"field": field, "label": listing_rules.listing_field_label(field),
                        "old": old, "new": new})
    if (_RENTED.search(_fold(text)) and listing.get("status") not in ("rented",)):
        changes.append({"field": "status", "label": "Trạng thái",
                        "old": "Còn trống", "new": "Đã cho thuê"})
    return changes


def change_lines(changes):
    from intake.review_queue import _preview_value
    out = []
    for c in changes:
        if c["field"] == "status":
            out.append(f"{c['label']}: {c['old']} → {c['new']}")
        elif c["old"] in (None, "", [], {}):
            out.append(f"{c['label']}: {_preview_value(c['field'], c['new'])} (thêm mới)")
        else:
            out.append(f"{c['label']}: {_preview_value(c['field'], c['old'])} → "
                       f"{_preview_value(c['field'], c['new'])}")
    return out


def _listing_name(listing):
    return listing_rules.listing_display_name((listing or {}).get("parsed") or {})


def preview_text(pn, listing, changes):
    return (f"Em đọc được thay đổi cho căn {_listing_name(listing)}:\n"
            + "\n".join("• " + line for line in change_lines(changes))
            + f"\n\nLưu thay đổi này nhé {pn}?")


def preview_keyboard(listing_id):
    return InlineKeyboardMarkup([[
        InlineKeyboardButton("✅ Lưu", callback_data=f"{PREFIX}save:{listing_id}"),
        InlineKeyboardButton("✏️ Sửa lại", callback_data=f"{PREFIX}redo:{listing_id}")]])


def unclear_text(pn):
    return (f"Em chưa đọc ra {pn} muốn sửa gì cho căn này. "
            f"{pn.capitalize()} muốn làm gì với nội dung vừa gõ ạ?")


def unclear_keyboard(listing_id):
    from core.utils import webapp_url  # lazy: avoid cycle
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("✏️ Sửa căn này", web_app=WebAppInfo(
            url=webapp_url(f"/listings/{listing_id}/edit", ui="v3")))],
        [InlineKeyboardButton("👤 Đây là khách mới", callback_data=f"{PREFIX}client:{listing_id}")],
        [InlineKeyboardButton("❌ Hủy", callback_data=f"{PREFIX}cancel:{listing_id}")],
    ])


async def handle_text(update, ctx, pick, text):
    """Read typed text as this listing's edit. Returns True when handled."""
    from core.utils import get_pronoun
    uid = update.effective_user.id
    listing = usable_listing(uid, pick["listing_id"])
    if not listing:
        disarm(ctx)
        return False
    pn = get_pronoun(uid)
    changes = read_changes(listing, text)
    pick["text"] = text
    if not changes:
        pick.pop("pending", None)
        await update.message.reply_text(unclear_text(pn),
                                        reply_markup=unclear_keyboard(listing["id"]))
        return True
    pick["pending"] = [{"field": c["field"], "new": c["new"]} for c in changes]
    await update.message.reply_text(preview_text(pn, listing, changes),
                                    reply_markup=preview_keyboard(listing["id"]))
    return True


async def callback(update, ctx):
    """edpk:<save|redo|client|cancel>:<listing id>."""
    from core.utils import get_pronoun, webapp_url, menu_button_keyboard
    q = update.callback_query
    uid = q.from_user.id
    action, _, listing_id = (q.data or "")[len(PREFIX):].partition(":")
    pick = ctx.user_data.get(KEY) or {}
    pn = get_pronoun(uid)
    if pick.get("listing_id") != listing_id:
        await q.answer("Câu hỏi này đã hết hạn ạ.", show_alert=True)
        await q.edit_message_reply_markup(reply_markup=None)
        return
    if action == "cancel":
        await q.answer()
        disarm(ctx)
        await q.edit_message_text("Đã hủy thao tác. Em chưa thay đổi thông tin.", reply_markup=menu_button_keyboard())
        return
    if action == "redo":
        await q.answer()
        pick.pop("pending", None)
        pick["at"] = time.time()
        await q.edit_message_text(
            f"{pn.capitalize()} gõ lại nội dung cần sửa giúp em nhé (VD: 2PN, giá 13tr).")
        return
    if action == "client":
        await q.answer()
        text = pick.get("text")
        disarm(ctx)
        if not text:
            await q.edit_message_text("Nội dung này không còn nữa, gửi lại bài tìm nhà giúp em nhé.",
                                      reply_markup=menu_button_keyboard())
            return
        from broker_clients import feat_clients
        await feat_clients._open_paste_confirm(q, ctx, uid, text, t0=time.time())
        return
    if action != "save" or not pick.get("pending"):
        await q.answer()
        return
    await q.answer()
    pending = list(pick.get("pending") or [])
    disarm(ctx)
    errors = []
    status_change = False
    for item in pending:
        if item["field"] == "status":
            status_change = True
            continue
        try:
            res = listing_rules.edit_listing_field(uid, listing_id, item["field"], item["new"],
                                                   source="bot")
        except Exception as exc:   # db.FieldError: the value was refused by the shared rules
            errors.append(getattr(exc, "reason", None) or str(exc))
            continue
        if not res.get("ok"):
            errors.append(res.get("kind") or "lỗi")
    if status_change:
        from listings import feat_listings
        await feat_listings._apply_rented(update, ctx, listing_id, InlineKeyboardButton(
            "☰ Trang chính", callback_data="menu:back"))
        return
    view = InlineKeyboardMarkup([[InlineKeyboardButton(
        "Xem căn", web_app=WebAppInfo(url=webapp_url(f"/listings/{listing_id}", ui="v3")))]])
    if errors and len(errors) == len(pending):
        await q.edit_message_text(
            f"Em chưa lưu được thay đổi này, {pn} sửa trong ứng dụng giúp em nhé.", reply_markup=view)
        return
    await q.edit_message_text("Đã lưu thay đổi. ✓", reply_markup=view)
