"""XRENTCONFIRM (bot side): the owner's "MG A báo căn X đã cho thuê - đúng không?" question and its two buttons.

The rule and the ownership check live in db.xbroker_rent; this module only lays out the message and reads the tap.
callback_data: xrk:y:<hex> (Đúng, đã thuê) / xrk:n:<hex> (Chưa thuê); the confirm id is "xrc:<hex>"."""
from telegram import InlineKeyboardButton, InlineKeyboardMarkup

from core.utils import get_pronoun
from db import xbroker_rent


def question_markup(confirm_id):
    hexid = confirm_id.split(":", 1)[-1]
    return InlineKeyboardMarkup([[
        InlineKeyboardButton("✅ Đúng, đã thuê", callback_data=f"xrk:y:{hexid}"),
        InlineKeyboardButton("Chưa thuê", callback_data=f"xrk:n:{hexid}")]])


async def send_question(bot, payload):
    """Outbox row ``xrent_confirm``: one private message to the listing's owner."""
    owner = payload.get("broker_id")
    if not owner or not payload.get("confirm_id"):
        return False
    text = xbroker_rent.confirm_text(payload, get_pronoun(owner))
    await bot.send_message(chat_id=owner, text=text, reply_markup=question_markup(payload["confirm_id"]))
    return True


def _locked(label):
    """BTNLOCK temporary form: one done-button, tapping it does nothing (bot.on_callback answers noop:done)."""
    return InlineKeyboardMarkup([[InlineKeyboardButton(label, callback_data="noop:done")]])


async def xrent_cb(update, ctx):
    q = update.callback_query
    await q.answer()
    parts = (q.data or "").split(":", 2)
    if len(parts) != 3 or parts[1] not in ("y", "n") or not parts[2]:
        await q.edit_message_text("Câu hỏi này không còn hiệu lực ạ.")
        return
    result = xbroker_rent.answer("xrc:" + parts[2], q.from_user.id, parts[1] == "y")
    kind = result["kind"]
    if kind == "rented":
        await q.edit_message_text(q.message.text or "", reply_markup=_locked("✓ Đã ghi: đã thuê"))
    elif kind == "kept":
        await q.edit_message_text(q.message.text or "", reply_markup=_locked("✓ Đã ghi: chưa thuê"))
    elif kind == "already":
        await q.edit_message_text(q.message.text or "", reply_markup=_locked("✓ Đã trả lời rồi"))
    elif kind == "write_failed":
        await q.answer("Chưa ghi được, thử lại sau ạ.", show_alert=True)
    else:       # not_owner / not_found: nothing was written
        await q.answer("Câu hỏi này không gửi cho tài khoản này ạ.", show_alert=True)
