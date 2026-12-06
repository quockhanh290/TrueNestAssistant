"""XRENTCONFIRM (bot side): the owner's "MG A báo căn X đã cho thuê - đúng không?" question and its two buttons.

The rule and the ownership check live in db.xbroker_rent; this module only lays out the message and reads the tap.
callback_data: xrk:y:<hex> (Đúng, đã thuê) / xrk:n:<hex> (Chưa thuê); the confirm id is "xrc:<hex>"."""
import logging

from telegram import InlineKeyboardButton, InlineKeyboardMarkup

from core.utils import get_pronoun
from db import xbroker_rent

log = logging.getLogger(__name__)

# (text on the message, toast shown once, toast is an alert) per answer kind
_LOCKED = {"rented": "✓ Đã ghi: đã thuê", "kept": "✓ Đã ghi: chưa thuê", "already": "✓ Đã trả lời rồi",
           "closed": "✓ Câu hỏi đã đóng", "gone": "✓ Căn đã được gỡ"}
_ALERTS = {"write_failed": "Chưa ghi được, thử lại sau ạ.",
           "not_owner": "Câu hỏi này không gửi cho tài khoản này ạ.",
           "not_found": "Câu hỏi này không còn hiệu lực ạ."}
_GONE_TEXT = "Căn này đã được gỡ khỏi danh mục ạ."


def question_markup(confirm_id):
    hexid = confirm_id.split(":", 1)[-1]
    return InlineKeyboardMarkup([[
        InlineKeyboardButton("✅ Đúng, đã thuê", callback_data=f"xrk:y:{hexid}"),
        InlineKeyboardButton("Chưa thuê", callback_data=f"xrk:n:{hexid}")]])


async def send_question(bot, payload):
    """Outbox row ``xrent_confirm``: one private message to the listing's owner, if it is still worth asking."""
    owner, cid = payload.get("broker_id"), payload.get("confirm_id")
    if not owner or not cid:
        return False
    if not xbroker_rent.question_due(cid):      # B already rented / deleted it, or the question went stale
        return False
    try:
        await bot.send_message(chat_id=owner, text=xbroker_rent.confirm_text(payload, get_pronoun(owner)),
                               reply_markup=question_markup(cid))
    except Exception:
        log.warning("xrent question to %s failed; closing it", owner, exc_info=True)
        xbroker_rent.send_failed(cid)
        return False
    return True


def _locked(label):
    """BTNLOCK temporary form: one done-button, tapping it does nothing (bot.on_callback answers noop:done)."""
    return InlineKeyboardMarkup([[InlineKeyboardButton(label, callback_data="noop:done")]])


async def xrent_cb(update, ctx):
    q = update.callback_query
    parts = (q.data or "").split(":", 2)
    if len(parts) != 3 or parts[1] not in ("y", "n") or not parts[2]:
        result = {"kind": "not_found"}
    else:
        result = xbroker_rent.answer("xrc:" + parts[2], q.from_user.id, parts[1] == "y")
    kind = result["kind"]
    if kind in _ALERTS:
        await q.answer(_ALERTS[kind], show_alert=True)        # the one and only answer of this tap
        return
    await q.answer()
    text = _GONE_TEXT if kind == "gone" else (q.message.text or "")
    await q.edit_message_text(text, reply_markup=_locked(_LOCKED.get(kind, "✓ Đã xử lý")))
