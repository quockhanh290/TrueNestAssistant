"""SECRETARY 29/11 (Khanh): Telegram Business handlers of the broker bot.

The bot never writes to a customer on its own.  It prepares a card in the broker's chat with the bot; the broker's tap
on "Gửi câu hỏi" / "Gửi căn hợp" is the only thing that reaches feat_tg_business.send_text.  Rules live in
db.secretary (R24); this file reads the update, calls them and lays out the broker's messages.

Group -5, before every other handler: a business update stops here (ApplicationHandlerStop), so the flood gate,
last-seen stamp and the intake never treat a customer as a bot user.
"""
import asyncio
import logging

from telegram import InlineKeyboardButton, InlineKeyboardMarkup
from telegram.error import BadRequest, TelegramError
from telegram.ext import ApplicationHandlerStop, CallbackQueryHandler

from broker_clients import feat_tg_business as tg_business
from core.utils import get_pronoun
from db import secretary, vntime

log = logging.getLogger(__name__)
GROUP = -5
SWEEP_SECONDS = 15

# Text for the BROKER (Vietnamese).  The customer's text is in db.secretary.CLIENT_TEXT.
T_EXPLAIN = ("Thư ký đã bật ✅\n"
             "Bot đọc tin khách trong các chat {pn} đã chọn ở Telegram Business, rồi soạn sẵn câu hỏi hoặc căn hợp cho {pn}.\n"
             "Bot không bao giờ tự gửi cho khách: tin nào đi ra cũng do {pn} bấm nút. "
             "Tin chào hỏi và chuyện riêng thì bot bỏ qua, không lưu.\n"
             "Muốn tắt: bấm nút dưới, hoặc vào Cài đặt Telegram > Telegram Business > Chatbots.")
T_NO_REPLY_RIGHT = "\nLưu ý: bot chưa có quyền trả lời thay {pn}. Bot vẫn soạn sẵn, {pn} tự chép gửi khách."
T_NOT_BROKER = ("Thư ký chỉ dùng được cho môi giới đã đăng ký TrueNest. "
                "Nhấn /start trong bot này để đăng ký, rồi nối lại bot ở Telegram Business nhé.")
T_DISABLED = "Thư ký đã tắt. Em đã xoá dữ liệu kết nối và không đọc tin khách nữa."
T_OFF_DONE = ("Đã tắt thư ký và xoá dữ liệu kết nối. Muốn bật lại: bấm Bật thư ký. Muốn gỡ hẳn bot khỏi tài khoản: "
              "Cài đặt Telegram > Telegram Business > Chatbots > xoá bot.")
T_OFF_ALREADY = "Thư ký đang tắt rồi."
T_OFF_MSG = ("Thư ký đã tắt, bot không đọc tin khách và đã xoá dữ liệu kết nối. "
             "Có nối lại bot ở Telegram Business thì thư ký cũng vẫn tắt, tới khi {pn} bấm Bật thư ký.")
T_OPTED_OUT = "Thư ký đang tắt theo ý {pn}, nên bot chưa đọc tin khách. Bấm nút dưới nếu {pn} muốn bật lại."
T_ON_DONE = "Đã bật thư ký ✅"
T_ON_NO_CONN = ("Đã bỏ cờ tắt, nhưng bot chưa có kết nối nào. {pn} thêm bot ở Telegram Business > Chatbots "
                "để thư ký bắt đầu đọc tin khách.")
T_ON_ALREADY = "Thư ký đang bật rồi."
T_FAILED_COPY = "Tin đã đưa ở trên để chép, chưa gửi được cho khách."
T_CARD_GONE = "Thẻ này không còn nữa."
T_ALREADY_SENT = "Đã gửi rồi."
T_SENT = "Đã gửi cho khách ✓"
T_SKIPPED = "Đã bỏ qua."
T_SAVED = "Đã lưu khách ✓"
T_COPY = "Em chưa gửi được cho khách ({why}). {pn} chép tin dưới đây rồi gửi tay nhé:\n\n{text}"
WHY = {"expired": "đã quá 24 giờ kể từ tin cuối của khách", "no_rights": "bot chưa có quyền trả lời thay {pn}",
       "off": "kết nối thư ký đã tắt", "error": "Telegram không cho gửi"}
B_ASK, B_MATCH, B_SAVE, B_SKIP, B_OFF = "Gửi câu hỏi", "Gửi căn hợp", "Lưu khách", "Bỏ qua", "Tắt thư ký"
B_ON = "Bật thư ký"
B_FAILED = "Chưa gửi được, đã đưa tin để chép"


def _clock(ts):
    return vntime.fmt(ts, "%H:%M %d/%m")


def _cb(card_id, action):
    return f"sec:{card_id}:{action}"


def card_text(card, view, pn, status):
    lines = ["📨 Khách mới hỏi thuê (Telegram Business)",
             "👤 " + (view["name"] or "(chưa có tên)"),
             "Nhu cầu: " + (view["summary"] or "chưa đọc được nhu cầu cụ thể"),
             ("Còn thiếu: " + ", ".join(view["missing_labels"])) if view["missing_labels"]
             else "Khách đã nói đủ thông tin chính"]
    if view["match_count"]:
        lines.append(f"🏠 {view['match_count']} căn của {pn} hợp với khách")
    else:
        lines.append(f"🏠 Chưa có căn nào của {pn} hợp với khách")
    if status == "ok":
        lines.append(f"⏳ Trả lời được tới {_clock(view['deadline_ts'])} (giờ VN)")
    else:
        lines.append("⚠️ " + WHY.get(status, WHY["error"]).format(pn=pn) + ": bấm gửi thì em đưa tin để " + pn + " tự chép")
    lines.append("Bot chưa gửi gì cho khách. Bấm nút nào thì bot mới gửi.")
    return "\n".join(lines)


def _sent_button(card, kind, sent, failed, label, done_label):
    """One send button: the action, "✓ Đã gửi …" once Telegram took it, or the failed label when it did not."""
    if kind in failed:
        return InlineKeyboardButton(B_FAILED, callback_data=_cb(card["card_id"], "failed"))
    if sent[kind]:
        return InlineKeyboardButton(done_label + " " + _clock(sent[kind]), callback_data=_cb(card["card_id"], "done"))
    return InlineKeyboardButton(label, callback_data=_cb(card["card_id"], kind))


def card_keyboard(card, view):
    sent = secretary.sent_state(card)
    failed = secretary.failed_kinds(card)
    rows = []
    if view["missing"] or sent["ask"]:
        rows.append([_sent_button(card, "ask", sent, failed, B_ASK, "✓ Đã gửi câu hỏi")])
    if view["match_count"] or sent["match"]:
        rows.append([_sent_button(card, "match", sent, failed, B_MATCH, "✓ Đã gửi căn")])
    save = (InlineKeyboardButton("✓ Đã lưu khách", callback_data=_cb(card["card_id"], "done")) if sent["save"]
            else InlineKeyboardButton(B_SAVE, callback_data=_cb(card["card_id"], "save")))
    rows.append([save, InlineKeyboardButton(B_SKIP, callback_data=_cb(card["card_id"], "skip"))])
    return InlineKeyboardMarkup(rows)


async def _refresh(q, card_id):
    card = secretary.get_card(card_id)
    if not card:
        return
    view = await asyncio.to_thread(secretary.card_view, card)
    try:
        await q.edit_message_reply_markup(reply_markup=card_keyboard(card, view))
    except BadRequest:
        pass   # "message is not modified" or the message is gone: nothing to redraw


# ------------------------------------------------------------------ business updates
async def _on_connection(update, ctx):
    info = tg_business.connection_info(update.business_connection)
    res = await asyncio.to_thread(secretary.register_connection, info)
    pn = get_pronoun(info["user_id"])
    kind = res["result"]
    if kind == "not_broker":
        await ctx.bot.send_message(res["chat_id"], T_NOT_BROKER)
    elif kind == "enabled":
        text = T_EXPLAIN.format(pn=pn) + (T_NO_REPLY_RIGHT.format(pn=pn) if not res.get("can_reply") else "")
        await ctx.bot.send_message(res["chat_id"], text, reply_markup=InlineKeyboardMarkup(
            [[InlineKeyboardButton(B_OFF, callback_data="sec:off")]]))
    elif kind == "disabled":
        await ctx.bot.send_message(res["chat_id"], T_DISABLED)
    elif kind == "opted_out":
        await ctx.bot.send_message(res["chat_id"], T_OPTED_OUT.format(pn=pn), reply_markup=InlineKeyboardMarkup(
            [[InlineKeyboardButton(B_ON, callback_data="sec:on")]]))


async def on_business_update(update, ctx):
    try:
        if update.business_connection is not None:
            await _on_connection(update, ctx)
        elif update.deleted_business_messages is not None:
            deleted = tg_business.deleted_info(update.deleted_business_messages)
            await asyncio.to_thread(secretary.forget_deleted, deleted["connection_id"], deleted["chat_id"],
                                    deleted["message_ids"])
        else:
            message, edited = tg_business.business_message_of(update)
            if message is not None:
                await asyncio.to_thread(secretary.receive_message, tg_business.message_info(message), edited=edited)
    except Exception:
        log.exception("secretary: business update failed")   # never the message text
    raise ApplicationHandlerStop


async def sweep_job(ctx):
    """Every SWEEP_SECONDS: quiet customers become cards in the broker's chat; old data is purged."""
    try:
        old = await asyncio.to_thread(secretary.purge_old)
        await asyncio.to_thread(secretary.build_due_cards)
        cards = await asyncio.to_thread(secretary.pending_cards)   # new cards + cards the broker's chat refused before
    except Exception:
        log.exception("secretary: building cards failed")
        return
    for broker_id, message_id in old:     # the card of an old request leaves the broker's chat too
        try:
            await ctx.bot.delete_message(chat_id=broker_id, message_id=message_id)
        except TelegramError:
            pass
    for card in cards:
        try:
            pn = get_pronoun(card["broker_id"])
            view = await asyncio.to_thread(secretary.card_view, card)
            status = secretary.reply_status(card)
            sent = await ctx.bot.send_message(card["broker_id"], card_text(card, view, pn, status),
                                              reply_markup=card_keyboard(card, view))
            secretary.set_card_message(card["card_id"], sent.message_id)
            log.info("secretary card %s broker=%s missing=%d matches=%d", card["card_id"], card["broker_id"],
                     len(view["missing"]), view["match_count"])
        except Exception:
            log.exception("secretary: sending card %s failed", card.get("card_id"))
            try:
                await asyncio.to_thread(secretary.card_send_failed, card["card_id"])
            except Exception:
                log.exception("secretary: counting the failed card send failed")


# ------------------------------------------------------------------ the broker's taps
async def _tell_copy(ctx, card, why, text):
    pn = get_pronoun(card["broker_id"])
    await ctx.bot.send_message(card["broker_id"], T_COPY.format(why=WHY[why].format(pn=pn), pn=pn, text=text))


async def _send_kind(q, ctx, card, kind):
    if secretary.sent_state(card)[kind]:
        await q.answer(T_ALREADY_SENT)
        return
    made = await asyncio.to_thread(secretary.compose, card, kind)
    if not made["ok"]:
        await q.answer(made["reason_vi"], show_alert=True)
        return
    status = secretary.reply_status(card)
    if status != "ok":
        await q.answer()
        await _tell_copy(ctx, card, status, made["text"])
        return
    if not secretary.claim(card["card_id"], card["broker_id"], kind):   # one tap, one send (atomic)
        await q.answer(T_ALREADY_SENT)
        return
    try:
        await tg_business.send_text(ctx.bot, card["connection_id"], card["chat_id"], made["text"])
    except TelegramError:
        log.warning("secretary: Telegram refused a business send for card %s", card["card_id"])
        secretary.mark_failed(card["card_id"], kind)    # the lock stays; the button says it was not sent
        await q.answer()
        await _tell_copy(ctx, card, "error", made["text"])
    else:
        await q.answer(T_SENT)
    await _refresh(q, card["card_id"])


async def sec_cb(update, ctx):
    q = update.callback_query
    data = q.data or ""
    parts = data.split(":")
    try:
        if data == "sec:off":
            removed = await asyncio.to_thread(secretary.turn_off, q.from_user.id)
            await q.answer(T_OFF_DONE if removed else T_OFF_ALREADY, show_alert=True)
            try:
                await q.edit_message_text(T_OFF_MSG.format(pn=get_pronoun(q.from_user.id)), reply_markup=InlineKeyboardMarkup(
                    [[InlineKeyboardButton(B_ON, callback_data="sec:on")]]))
            except BadRequest:
                pass
        elif data == "sec:on":
            res = await asyncio.to_thread(secretary.turn_on, q.from_user.id)
            pn = get_pronoun(q.from_user.id)
            if res["result"] == "enabled":
                await q.answer(T_ON_DONE)
                try:
                    await q.edit_message_text(T_EXPLAIN.format(pn=pn) + (T_NO_REPLY_RIGHT.format(pn=pn) if not res["can_reply"] else ""),
                                              reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton(B_OFF, callback_data="sec:off")]]))
                except BadRequest:
                    pass
            elif res["result"] == "no_connection":
                await q.answer(T_ON_NO_CONN.format(pn=pn), show_alert=True)
            else:
                await q.answer(T_ON_ALREADY)
        elif parts[0] == "sec" and len(parts) == 3:
            card = secretary.get_card(parts[1])
            if not card or card["broker_id"] != q.from_user.id:   # old message, or another broker's button
                await q.answer(T_CARD_GONE, show_alert=True)
            elif parts[2] == "done":
                await q.answer(T_ALREADY_SENT)
            elif parts[2] == "failed":
                await q.answer(T_FAILED_COPY)
            elif parts[2] in ("ask", "match"):
                await _send_kind(q, ctx, card, parts[2])
            elif parts[2] == "save":
                await _save(q, card)
            elif parts[2] == "skip":
                secretary.drop_card(card["card_id"], card["broker_id"])
                await q.answer(T_SKIPPED)
                try:
                    await q.edit_message_text(T_SKIPPED)
                except BadRequest:
                    pass
            else:
                await q.answer(T_CARD_GONE)
        else:
            await q.answer(T_CARD_GONE)
    except TelegramError:
        log.exception("secretary: callback failed")
    raise ApplicationHandlerStop


async def _save(q, card):
    if secretary.sent_state(card)["save"]:
        await q.answer(T_ALREADY_SENT)
        return
    if not secretary.claim(card["card_id"], card["broker_id"], "save"):
        await q.answer(T_ALREADY_SENT)
        return
    res = await asyncio.to_thread(secretary.save_client, card)
    if not res["ok"]:
        secretary.release(card["card_id"], "save")
        await q.answer(res["reason_vi"], show_alert=True)
        return
    await q.answer(T_SAVED)
    await _refresh(q, card["card_id"])


def register(app):
    app.add_handler(tg_business.BusinessHandler(on_business_update), group=GROUP)
    app.add_handler(CallbackQueryHandler(sec_cb, pattern=r"^sec:"), group=GROUP)


def register_job(app):
    app.job_queue.run_repeating(sweep_job, interval=SWEEP_SECONDS, first=20, name="secretary_sweep",
                                job_kwargs={"max_instances": 1, "coalesce": True})
