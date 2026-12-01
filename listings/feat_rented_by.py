"""DEAL30 D7 (bot side): after a home is marked rented, ask "is it {renter}?" when a TrueNest renter had that home.

The candidates and the effect of the answer live in db.deal_outcome (shared with webapp/api.py set_status and the
rented-by route); this module only lays out the message and reads the tap (R24)."""
import html

from telegram import InlineKeyboardButton, InlineKeyboardMarkup

import db
from db import deal_outcome
from core.utils import get_pronoun


def _label(candidate):
    return (candidate.get("renter_name") or "khách").strip() or "khách"


async def ask_after_rented(bot, uid, listing_id, result_kind="changed"):
    """Send the D7 question when the status really changed to rented and a TrueNest renter is a candidate."""
    if bot is None or result_kind != "changed" or not listing_id:
        return False
    # BWFIX2 B (broker-walk 28/11): every bot path that marks a home rented passes here, so the open
    # viewings of that home are reported here too - a question, nothing is cancelled, no renter messaged.
    from broker_clients import feat_viewings
    notice = feat_viewings.rented_listing_viewings_notice(uid, listing_id)
    if notice:
        await bot.send_message(chat_id=uid, text=notice[0], reply_markup=notice[1], parse_mode="HTML")
    candidates = deal_outcome.rented_by_candidates(uid, listing_id)
    if not candidates:
        return False
    rows = [[InlineKeyboardButton(f"✅ Đúng, khách {_label(c)}"[:60],
                                  callback_data=f"dlr:y:{c['request_id']}:{listing_id}")] for c in candidates]
    rows.append([InlineKeyboardButton("Không, khách khác", callback_data=f"dlr:n:{listing_id}")])
    names = ", ".join(html.escape(_label(c)) for c in candidates)
    await bot.send_message(chat_id=uid, text=deal_outcome.RENTED_BY_ASK_VI.format(names=names),
                           reply_markup=InlineKeyboardMarkup(rows), parse_mode="HTML")
    return True


async def rented_by_cb(update, ctx):
    """dlr:y:<request_id>:<listing_id> (yes) and dlr:n:<listing_id> (another client)."""
    q = update.callback_query
    await q.answer()
    uid = q.from_user.id
    parts = q.data.split(":", 2)
    pronoun = get_pronoun(uid)
    try:
        if len(parts) == 3 and parts[1] == "y":
            head = parts[2].split(":", 2)          # rr:<hex>:<listing id>
            if len(head) != 3:
                raise LookupError("bad_callback")
            request_id, listing_id = head[0] + ":" + head[1], head[2]
            deal_outcome.answer_rented_by(uid, listing_id, request_id, "bot")
            text = "Đã ghi: khách này thuê căn ✓ " + f"{pronoun.capitalize()} ghi giao dịch luôn nhé?"
            markup = InlineKeyboardMarkup([[InlineKeyboardButton("📝 Ghi giao dịch", callback_data="deal:new")]])
        elif len(parts) == 3 and parts[1] == "n":
            deal_outcome.answer_rented_by(uid, parts[2], None, "bot")
            text, markup = "Em đã ghi nhận ạ.", None
        else:
            raise LookupError("bad_callback")
    except (LookupError, ValueError):
        text, markup = "Câu hỏi này không còn hiệu lực ạ.", None
    await q.edit_message_text(text, reply_markup=markup)
