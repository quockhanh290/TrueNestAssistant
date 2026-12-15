"""SECRETARY 29/11 (Khanh): Telegram Business handlers of the broker bot.

The bot never writes to a customer on its own.  It prepares a card in the broker's chat with the bot; the broker's tap
on "Gửi câu hỏi" / "Gửi căn phù hợp" is the only thing that reaches feat_tg_business.send_text.  Rules live in
db.secretary (R24); this file reads the update, calls them and lays out the broker's messages.
SECEMBER 14/12 (Khanh): the one exception is the broker's own "tự hỏi khách" setting (Premium): questions only,
sent by broker_clients.feat_secretary_auto; sending listings still needs the broker's tap.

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
from db import secretary, secretary_auto, vntime

log = logging.getLogger(__name__)
GROUP = -5
SWEEP_SECONDS = 15

# Text for the BROKER (Vietnamese).  The customer's text is in db.secretary.CLIENT_TEXT.
T_EXPLAIN = ("Đã bật chế độ thư ký ✅\n\n"
             "Em sẽ đọc tin nhắn của khách trong các cuộc trò chuyện mà {pn} đã chọn ở mục Chat Automation, "
             "soạn sẵn câu hỏi và gợi ý những căn phù hợp cho {pn}.\n\n"
             "Em chỉ gửi tin nhắn cho khách khi {pn} xác nhận. "
             "Những tin nhắn chào hỏi và chuyện riêng sẽ được bỏ qua, không lưu lại.\n\n"
             "Để tắt chế độ thư ký, bấm nút bên dưới hoặc vào Cài đặt > Chat Automation.")
T_NO_REPLY_RIGHT = ("\nLưu ý: Em chưa được cấp quyền gửi tin nhắn thay {pn}. "
                    "Em vẫn sẽ soạn sẵn nội dung để {pn} gửi cho khách.")
T_NOT_BROKER = ("Chế độ thư ký chỉ dành cho môi giới đã đăng ký TrueNest. Bấm /start để đăng ký, "
                "sau đó kết nối lại bot ở Cài đặt > Chat Automation.")
T_DISABLED = "Đã tắt chế độ thư ký. Em đã xóa dữ liệu kết nối và không còn đọc tin nhắn của khách."
T_OFF_DONE = ("Em đã tắt chế độ thư ký và xóa dữ liệu kết nối. Bấm Bật chế độ thư ký để dùng lại. "
              "Muốn gỡ hẳn bot: Cài đặt > Chat Automation.")
T_OFF_ALREADY = "Chế độ thư ký đang tắt."
T_OFF_MSG = ("Chế độ thư ký đang tắt. Em không đọc tin nhắn của khách và đã xóa dữ liệu kết nối. "
             "Việc kết nối lại bot ở Chat Automation sẽ không tự bật chế độ thư ký. "
             "Để sử dụng lại, {pn} cần bấm Bật chế độ thư ký.")
T_OPTED_OUT = ("Chế độ thư ký của {pn} đang tắt nên em không đọc tin nhắn của khách. "
               "{pn} có thể bấm nút bên dưới để bật lại.")
T_ON_DONE = "Đã bật chế độ thư ký ✅"
T_ON_NO_CONN = "Để bật xong chế độ thư ký, {pn} vào Cài đặt > Chat Automation và thêm bot này."
T_EMPTY = "Chưa có yêu cầu thuê nào đang chờ từ khách này. Khi khách nhắn nhu cầu, em sẽ gửi thẻ cho {pn}."
T_NOT_CONNECTED = "Bot chưa được kết nối. {pn} vào Cài đặt > Chat Automation để thêm bot."
T_NOT_ALLOWED = "Chế độ thư ký đang thử nội bộ, em sẽ báo {pn} khi mở rộng."
T_ON_ALREADY = "Chế độ thư ký đang bật."
T_FAILED_COPY = "Chưa gửi được cho khách. Nội dung đã được soạn sẵn ở trên."
T_CARD_GONE = "Thẻ này không còn khả dụng."
T_ALREADY_SENT = "Đã gửi rồi."
T_SENT = "Đã gửi cho khách ✓"
T_SKIPPED = "Đã bỏ qua."
T_TAP_FAILED = "Em chưa xử lý được nút vừa bấm, {pn} bấm lại giúp em nhé."
T_SAVED = "Đã lưu khách ✓"
T_COPY = ("Em chưa gửi được tin nhắn cho khách ({why}). "
          "{pn} có thể sao chép nội dung bên dưới để gửi trực tiếp nhé:\n\n{text}")
WHY = {"expired": "đã quá 24 giờ kể từ tin nhắn cuối của khách",
       "no_rights": "em chưa được cấp quyền gửi tin nhắn thay {pn}",
       "off": "kết nối trong Chat Automation đã bị tắt hoặc gỡ", "error": "Telegram không cho phép gửi tin nhắn"}
B_ASK, B_MATCH, B_SAVE, B_SKIP, B_OFF = ("Gửi câu hỏi", "Gửi căn phù hợp", "Lưu khách", "Bỏ qua",
                                         "Tắt chế độ thư ký")
B_ON = "Bật chế độ thư ký"
B_FAILED = "Chưa gửi được"
# SECEMBER 14/12: lines of a card that the auto-ask flow built.  KHANH DUYET 14/12
T_AUTO_CONFIRMED = "✅ Khách đã xác nhận nhu cầu (em đã tự hỏi khách theo cài đặt Tự hỏi khách)"
T_AUTO_UNCONFIRMED = "⚠️ Khách chưa xác nhận (em đã tự hỏi, khách chưa trả lời hết)"
T_AUTO_FREE = "Yêu cầu khác của khách: {text}"
# SECEMBER 15/12: auto-send of matches.  CHO KHANH DUYET 15/12
T_AUTO_SENT = "✅ Đã tự gửi {n} căn cho khách"
T_AUTO_NONE = "⚠️ Khách đã xác nhận nhưng chưa có căn nào để gửi: {reason}. Em chưa gửi căn nào cho khách."
T_AUTO_LAST = "Em đã tự hỏi khách theo cài đặt của {pn}. Tin gửi căn chỉ đi khi {pn} bấm nút bên dưới."


def _clock(ts):
    return vntime.fmt(ts, "%H:%M %d/%m")


def _cb(card_id, action):
    return f"sec:{card_id}:{action}"


def card_text(card, view, pn, status):
    lines = ["📨 Khách mới hỏi thuê (chế độ thư ký)",
             "Khách: " + (view["name"] or "(chưa có tên)"),
             "Nhu cầu: " + (view["summary"] or "chưa đọc được nhu cầu cụ thể")]
    if card.get("free_text"):
        lines.append(T_AUTO_FREE.format(text=card["free_text"]))
    if card.get("auto_state"):
        lines.append(T_AUTO_CONFIRMED if card["auto_state"] == "confirmed" else T_AUTO_UNCONFIRMED)
    lines += [
             ("Cần hỏi thêm: " + ", ".join(view["missing_labels"])) if view["missing_labels"]
             else "Khách đã cung cấp đủ thông tin chính"]
    if view["match_count"]:
        lines.append(f"Căn phù hợp: {view['match_count']} căn của {pn}")
    else:
        lines.append(f"Chưa có căn nào của {pn} phù hợp với khách")
    if status == "ok":
        lines.append(f"Có thể gửi tin nhắn đến {_clock(view['deadline_ts'])} (giờ VN)")
    else:
        lines.append("⚠️ " + WHY.get(status, WHY["error"]).format(pn=pn) + ": bấm gửi để em đưa nội dung cho " + pn
                     + " sao chép")
    if card.get("auto_sent_n"):
        lines.append(T_AUTO_SENT.format(n=card["auto_sent_n"]))
    elif card.get("auto_sent_n") == 0:
        lines.append(T_AUTO_NONE.format(reason=card.get("auto_note") or "không có căn phù hợp"))
    if card.get("auto_sent_n"):
        pass                                   # the «Đã tự gửi» line above says what went out
    elif card.get("auto_state"):
        lines.append(T_AUTO_LAST.format(pn=pn))
    else:
        lines.append(f"Em chưa gửi tin nhắn nào cho khách. Em chỉ gửi khi {pn} bấm nút gửi bên dưới.")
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
    elif kind == "not_allowed":
        await ctx.bot.send_message(res["chat_id"], T_NOT_ALLOWED.format(pn=pn))
    elif kind == "enabled" and not res.get("premium"):
        # SECEMBER 14/12 (Khanh): no secretary on Free -- the shared Premium prompt instead of the explanation
        from broker_clients import feat_secretary_auto
        await asyncio.to_thread(secretary_auto.claim_tier_notice, info["user_id"], None, True)
        await feat_secretary_auto.send_tier_notice(ctx.bot, info["user_id"])
    elif kind == "enabled":
        text, markup = explain_message(pn, res.get("can_reply"))
        await ctx.bot.send_message(res["chat_id"], text, reply_markup=markup)
        await send_activation_follow_ups(ctx.bot, info["user_id"], res["chat_id"])
    elif kind == "disabled":
        await ctx.bot.send_message(res["chat_id"], T_DISABLED)
    elif kind == "opted_out":
        await ctx.bot.send_message(res["chat_id"], T_OPTED_OUT.format(pn=pn), reply_markup=InlineKeyboardMarkup(
            [[InlineKeyboardButton(B_ON, callback_data="sec:on")]]))


async def send_activation_follow_ups(bot, broker_id, broker_chat_id):
    """Khanh 15/12 (lượt 6): after «Đã bật chế độ thư ký ✅» (+ Off button) up to three SEPARATE messages, one idea each:
    scope, catalogue (+ «Mở Quản lý căn»), availability (+ «Xác nhận căn còn trống», only in ask mode with auto-send on)."""
    try:
        messages = await asyncio.to_thread(secretary_auto.activation_messages, broker_id)
    except Exception:
        log.exception("secretary: activation messages failed")
        return
    from telegram import WebAppInfo
    from core.utils import webapp_url
    for item in messages:
        markup = None
        if item["button"]:
            markup = InlineKeyboardMarkup([[InlineKeyboardButton(item["button"],
                                                                 web_app=WebAppInfo(url=webapp_url(item["path"])))]])
        try:
            await bot.send_message(broker_chat_id, item["text"], reply_markup=markup)
        except TelegramError:
            log.warning("secretary: activation message refused (broker %s)", broker_id)
            return


def explain_message(pn, can_reply):
    """«Đã bật chế độ thư ký ✅» + the Off button (the first activation message)."""
    text = T_EXPLAIN.format(pn=pn) + (T_NO_REPLY_RIGHT.format(pn=pn) if not can_reply else "")
    return text, InlineKeyboardMarkup([[InlineKeyboardButton(B_OFF, callback_data="sec:off")]])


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
                info = tg_business.message_info(message)
                connection = await asyncio.to_thread(secretary.get_connection, info.get("connection_id"))
                from db import consent
                if connection is None or consent.state(connection["broker_id"]) != "required":
                    result = await asyncio.to_thread(secretary.receive_message, info, edited=edited)
                    from broker_clients import feat_secretary_auto
                    if result.get("action") == "auto":           # SECEMBER: the customer typed an answer
                        await feat_secretary_auto.on_typed(ctx, result)
                    elif result.get("why") == "tier" and result.get("notify"):
                        await feat_secretary_auto.send_tier_notice(ctx.bot, result["broker_id"])
    except Exception:
        log.exception("secretary: business update failed")   # never the message text
    await flush_notices(ctx.bot)
    raise ApplicationHandlerStop


async def flush_notices(bot, digests=False):
    """SECNOTIFY 15/12: the queued "secretary did not answer" lines, each WITHOUT sound (disable_notification).
    The digest of mode "digest" goes from the sweep.  A broker chat that refuses is skipped (nothing to tell him by)."""
    from db import secretary_notice
    try:
        items = await asyncio.to_thread(secretary_notice.take)
        if digests:
            items += await asyncio.to_thread(secretary_notice.take_digests)
    except Exception:
        log.exception("secretary: reading the notices failed")
        return
    for item in items:
        try:
            await bot.send_message(item["broker_id"], item["text"], disable_notification=True)
        except TelegramError:
            log.warning("secretary: broker %s refused a notice", item["broker_id"])


async def sweep_job(ctx):
    """Every SWEEP_SECONDS: quiet customers become cards in the broker's chat; old data is purged."""
    try:
        old = await asyncio.to_thread(secretary.purge_old)
        from broker_clients import feat_secretary_auto
        await feat_secretary_auto.sweep(ctx)      # SECEMBER: auto-ask questions; ended flows become cards below
        built = await asyncio.to_thread(secretary.build_due_cards)
        cards = await asyncio.to_thread(secretary.pending_cards)   # new cards + cards the broker's chat refused before
        replaced = {c["card_id"]: c["old_message_id"] for c in built if c.get("old_message_id")}   # SECFIX: updated cards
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
            silent = await asyncio.to_thread(secretary.card_is_silent, card)
            sent = await ctx.bot.send_message(card["broker_id"], card_text(card, view, pn, status),
                                              reply_markup=card_keyboard(card, view), disable_notification=silent)
            secretary.set_card_message(card["card_id"], sent.message_id)
            if replaced.get(card["card_id"]):     # the updated card replaces the old one in the broker's chat
                try:
                    await ctx.bot.delete_message(chat_id=card["broker_id"], message_id=replaced[card["card_id"]])
                except TelegramError:
                    pass
            log.info("secretary card %s broker=%s missing=%d matches=%d", card["card_id"], card["broker_id"],
                     len(view["missing"]), view["match_count"])
        except Exception:
            log.exception("secretary: sending card %s failed", card.get("card_id"))
            try:
                await asyncio.to_thread(secretary.card_send_failed, card["card_id"])
            except Exception:
                log.exception("secretary: counting the failed card send failed")
    await flush_notices(ctx.bot, digests=True)


# ------------------------------------------------------------------ the broker's taps
async def _tell_copy(ctx, card, why, text):
    pn = get_pronoun(card["broker_id"])
    await ctx.bot.send_message(card["broker_id"], T_COPY.format(why=WHY[why].format(pn=pn), pn=pn, text=text))


async def _avail_question(q, ctx, card, ids, rows_from_message=False):
    """AVAIL L3 (ask mode): A7 + A9 per listing + A8 + S4 to the broker; nothing goes to the customer yet."""
    from core.broker_lang import broker_lang
    from db import availability
    lang = broker_lang(card["broker_id"])
    question = await asyncio.to_thread(availability.share_question, card["broker_id"], ids, lang)
    rows = [[InlineKeyboardButton(question["all_button"], callback_data=_cb(card["card_id"], "avok"))]]
    for item in question["rented_buttons"]:
        rows.append([InlineKeyboardButton(item["text"], callback_data=_cb(card["card_id"], "avr:" + _short(item["listing_id"])))])
    rows.append([InlineKeyboardButton(question["never_button"], callback_data=_cb(card["card_id"], "avnever"))])
    markup = InlineKeyboardMarkup(rows)
    if rows_from_message:
        await q.edit_message_text(question["text"], reply_markup=markup)
    else:
        await ctx.bot.send_message(card["broker_id"], question["text"], reply_markup=markup)


def _short(listing_id):
    import hashlib
    return hashlib.sha1(str(listing_id).encode("utf-8")).hexdigest()[:8]


async def _send_kind(q, ctx, card, kind, confirmed=None):
    """``confirmed`` = ids the broker confirmed on the availability question (ask mode); None = first tap."""
    if secretary.sent_state(card)[kind]:
        await q.answer(T_ALREADY_SENT)
        return
    made = await asyncio.to_thread(secretary.compose, card, kind, None, confirmed)
    if not made["ok"]:
        await q.answer(made["reason_vi"], show_alert=True)
        return
    if kind == "match" and confirmed is None:
        from db import availability
        if await asyncio.to_thread(availability.share_mode, card["broker_id"]) == "ask":
            await q.answer()
            await _avail_question(q, ctx, card, made["listing_ids"])
            return
    status = secretary.reply_status(card)
    if status != "ok":
        await q.answer()
        await _tell_copy(ctx, card, status, made["text"])
        return
    if not secretary.claim(card["card_id"], card["broker_id"], kind):   # one tap, one send (atomic)
        await q.answer(T_ALREADY_SENT)
        return
    # NUTBOT 08/12: stop the spinner before the network send; the refreshed button
    # ("✓ Đã gửi … HH:MM" or "Chưa gửi được") is the visible result.
    await q.answer()
    try:
        await tg_business.send_text(ctx.bot, card["connection_id"], card["chat_id"], made["text"])
    except TelegramError:
        log.warning("secretary: Telegram refused a business send for card %s", card["card_id"])
        secretary.mark_failed(card["card_id"], kind)    # the lock stays; the button says it was not sent
        await _tell_copy(ctx, card, "error", made["text"])
    if confirmed is None:
        await _refresh(q, card["card_id"])


async def _avail_tap(q, ctx, card, action):
    """avok / avr:<hash> / avnever on the question message of a card."""
    from core.broker_lang import broker_lang
    from db import availability
    from db.availability_text import text as availability_text
    uid = card["broker_id"]
    lang = broker_lang(uid)
    made = await asyncio.to_thread(secretary.compose, card, "match")
    ids = made.get("listing_ids") or []
    if action.startswith("avr:"):
        lid = next((x for x in ids if _short(x) == action[4:]), None)
        if lid is None:
            await q.answer()
            return
        res = await asyncio.to_thread(availability.confirm_before_share, uid, [lid], [lid], source="bot", lang=lang)
        await q.answer()
        rest = [x for x in ids if x != lid]
        if lid in res["rented"] and rest:
            await _avail_question(q, ctx, card, rest, rows_from_message=True)
        elif lid in res["rented"]:
            await q.edit_message_text(res["text"])
        return
    if not made["ok"]:
        await q.answer(made["reason_vi"], show_alert=True)
        return
    if action == "avnever":
        said = await asyncio.to_thread(availability.stop_asking, uid, lang)
        await ctx.bot.send_message(uid, said)
        sendable = ids                       # mode is auto now: matches_text confirms them when it composes
    else:
        res = await asyncio.to_thread(availability.confirm_before_share, uid, ids, (), source="bot", lang=lang)
        sendable = res["sendable"]
        if not sendable:
            await q.answer()
            await q.edit_message_text(res["text"] or availability_text("A11", lang).replace("{n}", "0"))
            return
    try:
        await q.edit_message_text(availability_text("A12", lang))
    except BadRequest:
        pass
    await _send_kind(q, ctx, card, "match", confirmed=sendable)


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
            if res["result"] == "not_allowed":
                await q.answer(T_NOT_ALLOWED.format(pn=pn), show_alert=True)
            elif res["result"] == "enabled":
                await q.answer(T_ON_DONE)
                premium = await asyncio.to_thread(secretary_auto.is_premium, q.from_user.id)
                text, markup = explain_message(pn, res["can_reply"])
                try:
                    await q.edit_message_text(text, reply_markup=markup)
                except BadRequest:
                    pass
                if premium:
                    await send_activation_follow_ups(ctx.bot, q.from_user.id, res["chat_id"])
                else:        # a Free broker hears the Premium line instead (SECEMBER 14/12)
                    from broker_clients import feat_secretary_auto
                    await feat_secretary_auto.send_tier_notice(ctx.bot, q.from_user.id)
            elif res["result"] == "no_connection":
                await q.answer(T_ON_NO_CONN.format(pn=pn), show_alert=True)
            else:
                await q.answer(T_ON_ALREADY)
        elif parts[0] == "sec" and len(parts) in (3, 4) and parts[2] in ("avok", "avnever", "avr"):
            card = secretary.get_card(parts[1])
            if not card or card["broker_id"] != q.from_user.id:
                await q.answer(T_CARD_GONE, show_alert=True)
            else:
                await _avail_tap(q, ctx, card, ":".join(parts[2:]))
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
        try:    # NUTBOT 08/12: never silent -- tell the broker the tap did not go through
            await ctx.bot.send_message(q.from_user.id, T_TAP_FAILED.format(pn=get_pronoun(q.from_user.id)))
        except TelegramError:
            log.warning("secretary: could not tell the broker about the failed tap")
    raise ApplicationHandlerStop


async def _save(q, card):
    if secretary.sent_state(card)["save"]:
        await q.answer(T_ALREADY_SENT)
        return
    if not secretary.claim(card["card_id"], card["broker_id"], "save"):
        await q.answer(T_ALREADY_SENT)
        return
    try:
        res = await asyncio.to_thread(secretary.save_client, card)
    except Exception:       # SECFIX 14/12: never a silent tap; free the lock so the broker can tap again
        log.exception("secretary: saving the client failed (card %s)", card["card_id"])
        res = {"ok": False, "reason_vi": T_TAP_FAILED.format(pn=get_pronoun(card["broker_id"]))}
    if not res["ok"]:
        secretary.release(card["card_id"], "save")
        await q.answer(res["reason_vi"], show_alert=True)
        return
    await q.answer(T_SAVED)
    await _refresh(q, card["card_id"])


def register(app):
    app.add_handler(tg_business.BusinessHandler(on_business_update), group=GROUP)
    app.add_handler(CallbackQueryHandler(sec_cb, pattern=r"^sec:"), group=GROUP)
    from telegram.ext import CommandHandler
    from broker_clients import feat_secretary_auto
    app.add_handler(CallbackQueryHandler(feat_secretary_auto.callback, pattern=r"^" + secretary_auto.CB + ":"),
                    group=GROUP)                                                     # SECEMBER: the customer's taps
    app.add_handler(CommandHandler("thukyauto", feat_secretary_auto.cmd_auto), group=GROUP)


def register_job(app):
    app.job_queue.run_repeating(sweep_job, interval=SWEEP_SECONDS, first=20, name="secretary_sweep",
                                job_kwargs={"max_instances": 1, "coalesce": True})
