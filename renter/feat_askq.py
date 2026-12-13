"""Telegram presentation layer for ASKQ broker replies."""
import asyncio

from telegram import ForceReply

from db.brokers import broker_pronoun
from renter import renter_askq


INVITE_FAILED_TEXT = "Câu hỏi này đã đóng hoặc không còn nữa nên em chưa gửi cho khách."


def _qid(data, action):
    prefix = "askq:%s:" % action
    return data[len(prefix):] if str(data or "").startswith(prefix) else ""


async def callback(update, ctx):
    query = update.callback_query
    data = query.data or ""
    broker_id = int(query.from_user.id)
    if data.startswith("askq:reply:"):
        qid = _qid(data, "reply")
        await query.answer()
        from db.core import connect
        from contextlib import closing
        with closing(connect()) as conn:
            row = conn.execute("SELECT question_src,status FROM renter_questions WHERE id=? AND broker_id=?",
                               (qid, broker_id)).fetchone()
        if not row:            # VIEWFIX 12/12: closed / not found: never silent (existing words)
            await ctx.bot.send_message(chat_id=broker_id, text=INVITE_FAILED_TEXT)
            return
        if row["status"] == "answered":
            await ctx.bot.send_message(chat_id=broker_id, text="Câu hỏi này đã được trả lời rồi.")
            return
        short = str(row["question_src"] or "")[:60]
        pronoun = broker_pronoun(broker_id).capitalize()
        sent = await ctx.bot.send_message(
            chat_id=broker_id,
            text=f"{pronoun} gõ câu trả lời cho câu hỏi «{short}» rồi gửi.",
            reply_markup=ForceReply(selective=True))
        renter_askq.mark_prompt(qid, broker_id, int(getattr(sent, "message_id", 0) or 0))
        return
    if data.startswith("askq:invite:"):
        qid = _qid(data, "invite")
        await query.answer()
        # NUTBOT 08/12: save_answer may call the AI translator synchronously -- keep it off the event loop
        result = await asyncio.to_thread(renter_askq.invite, qid, broker_id)
        if result.get("error") == "answered":
            await ctx.bot.send_message(chat_id=broker_id, text="Câu hỏi này đã được trả lời rồi.")
        elif result.get("ok"):
            await ctx.bot.send_message(chat_id=broker_id, text="✅ Đã chuyển câu trả lời cho khách.")
        else:            # never silent: closed / not found / anything else
            await ctx.bot.send_message(chat_id=broker_id, text=INVITE_FAILED_TEXT)


async def on_text(update, ctx, text):
    """Consume only a Telegram reply to an ASKQ card/prompt; plain posts continue to intake."""
    reply = getattr(update.message, "reply_to_message", None)
    row = renter_askq.question_for_reply(
        int(update.effective_user.id), getattr(reply, "message_id", None))
    if not row:
        return False
    result = await asyncio.to_thread(renter_askq.save_answer, row["id"], int(update.effective_user.id), text)
    if result.get("error") == "answered":
        await update.message.reply_text("Câu hỏi này đã được trả lời rồi.")
        return True
    if result.get("error") in ("contact_blocked", "bad_field"):
        pronoun = broker_pronoun(int(update.effective_user.id)).capitalize()
        sent = await update.message.reply_text(
            "Câu trả lời có số điện thoại, tài khoản hoặc đường link nên chưa gửi cho khách. "
            f"{pronoun} bỏ phần đó rồi gửi lại nhé.",
            reply_markup=ForceReply(selective=True))
        renter_askq.mark_prompt(row["id"], int(update.effective_user.id),
                                int(getattr(sent, "message_id", 0) or 0))
        return True
    if not result.get("ok"):
        return False
    await update.message.reply_text("✅ Đã chuyển câu trả lời cho khách.")
    if result.get("booked"):
        pronoun = broker_pronoun(int(update.effective_user.id))
        await update.message.reply_text(
            f"Khách vừa chốt giờ xem với {pronoun}; câu trả lời vẫn được chuyển.")
    return True
