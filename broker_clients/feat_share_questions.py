"""SASKQ (08/12/2026): Telegram side of «Hoi them ve can» asked on a /s/ link. Same shape as renter/feat_askq.py:
the card (✍️ Tra loi / 📅 Moi khach dat lich xem), the typed reply (a Telegram reply to the card or to the prompt),
the 2 h nudge and the 6 h ops alert. Texts: ui/mock-saskq-2026-12-08/bot.html; the rest are ASKQ's lines."""
import asyncio
import logging

from telegram import ForceReply, InlineKeyboardButton, InlineKeyboardMarkup

from db import share_questions
from db.brokers import broker_pronoun

log = logging.getLogger(__name__)

ALREADY_TEXT = "Câu hỏi này đã được trả lời rồi."
DONE_TEXT = "✅ Đã chuyển câu trả lời cho khách."
CLOSED_TEXT = "Câu hỏi này đã đóng hoặc không còn nữa nên em chưa gửi cho khách."
REPLY_BUTTON = "✍️ Trả lời"
INVITE_BUTTON = "📅 Mời khách đặt lịch xem"


def _qid(data, action):
    prefix = "shq:%s:" % action
    return data[len(prefix):] if str(data or "").startswith(prefix) else ""


def card_markup(qid):
    return InlineKeyboardMarkup([[InlineKeyboardButton(REPLY_BUTTON, callback_data="shq:reply:" + qid),
                                  InlineKeyboardButton(INVITE_BUTTON, callback_data="shq:invite:" + qid)]])


async def send(ctx, chat_id, payload):
    """Sender of the send_queue kinds share_question / share_question_nudge (called by feat_renter_dispatch)."""
    kind = payload.get("_kind")
    qid = payload.get("qid")
    if kind == "share_question":
        built = await asyncio.to_thread(share_questions.broker_message, qid)
        row = await asyncio.to_thread(share_questions.get_for_broker, qid, chat_id)
        if not built or not row or row["status"] != "queued":
            return                      # gone, or answered/expired meanwhile: nothing to deliver
        sent = await ctx.bot.send_message(chat_id=chat_id, text=built[0], reply_markup=card_markup(qid))
        share_questions.mark_delivered(qid, int(getattr(sent, "message_id", 0) or 0))
        return
    if kind == "share_question_nudge":
        row = await asyncio.to_thread(share_questions.get_for_broker, qid, chat_id)
        if not row or row["status"] != "sent_to_broker":
            return                      # answered meanwhile
        pronoun = broker_pronoun(chat_id)
        await ctx.bot.send_message(
            chat_id=chat_id,
            text="⏰ Khách vẫn đang chờ %s trả lời câu hỏi: «%s»" % (pronoun, str(payload.get("question") or "")[:120]))


async def tick(ctx):
    """Called from dispatch_tick: queue new questions, run the 2h/6h/48h clock, tell ops."""
    from db.core import _now
    result = await asyncio.to_thread(share_questions.dispatch, _now())
    if result.get("ops"):
        from tgkit import admin_notify
        token = getattr(ctx.bot, "token", None)
        if not isinstance(token, str) or not token:
            from webapp import server as web_server
            token = web_server.BOT_TOKEN
        for text in result["ops"]:
            if not admin_notify.send_sync(text, bot_token=token):
                await admin_notify.send(text, bot=ctx.bot)
    return result


async def callback(update, ctx):
    query = update.callback_query
    data = query.data or ""
    broker_id = int(query.from_user.id)
    if data.startswith("shq:reply:"):
        qid = _qid(data, "reply")
        await query.answer()
        row = await asyncio.to_thread(share_questions.get_for_broker, qid, broker_id)
        if not row:                     # VIEWFIX 12/12: closed / not found: never silent (existing words)
            await ctx.bot.send_message(chat_id=broker_id, text=CLOSED_TEXT)
            return
        if row["status"] == "answered":
            await ctx.bot.send_message(chat_id=broker_id, text=ALREADY_TEXT)
            return
        short = str(row["question_vi"] or row["question_src"] or "")[:60]
        pronoun = broker_pronoun(broker_id).capitalize()
        sent = await ctx.bot.send_message(
            chat_id=broker_id, text="%s gõ câu trả lời cho câu hỏi «%s» rồi gửi." % (pronoun, short),
            reply_markup=ForceReply(selective=True))
        share_questions.mark_prompt(qid, broker_id, int(getattr(sent, "message_id", 0) or 0))
        return
    if data.startswith("shq:invite:"):
        qid = _qid(data, "invite")
        await query.answer()
        result = await asyncio.to_thread(share_questions.invite, qid, broker_id)
        if result.get("error") == "answered":
            await ctx.bot.send_message(chat_id=broker_id, text=ALREADY_TEXT)
        elif result.get("ok"):
            await ctx.bot.send_message(chat_id=broker_id, text=DONE_TEXT)
        else:                           # closed / not found: never silent
            await ctx.bot.send_message(chat_id=broker_id, text=CLOSED_TEXT)


async def on_text(update, ctx, text):
    """Consume only a Telegram reply to a SASKQ card/prompt; anything else continues to intake."""
    reply = getattr(update.message, "reply_to_message", None)
    broker_id = int(update.effective_user.id)
    row = await asyncio.to_thread(share_questions.question_for_reply, broker_id, getattr(reply, "message_id", None))
    if not row:
        return False
    result = await asyncio.to_thread(share_questions.save_answer, row["id"], broker_id, text)
    if result.get("error") == "answered":
        await update.message.reply_text(ALREADY_TEXT)
        return True
    if result.get("error") in ("contact_blocked", "bad_field"):
        pronoun = broker_pronoun(broker_id).capitalize()
        sent = await update.message.reply_text(
            "Câu trả lời có số điện thoại, tài khoản hoặc đường link nên chưa gửi cho khách. "
            "%s bỏ phần đó rồi gửi lại nhé." % pronoun, reply_markup=ForceReply(selective=True))
        share_questions.mark_prompt(row["id"], broker_id, int(getattr(sent, "message_id", 0) or 0))
        return True
    if not result.get("ok"):
        return False
    await update.message.reply_text(DONE_TEXT)
    return True
