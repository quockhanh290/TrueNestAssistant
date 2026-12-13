"""Telegram transport for renter leads and the public board."""
import asyncio
import datetime as dt
import logging

from telegram import InlineKeyboardButton, InlineKeyboardMarkup, WebAppInfo

from core import config
from renter import renter_post
from db import brokers, renter, renter_scan, send_queue
from db.core import _now
from renter import renter_text
from core.utils import webapp_url, viewing_detail_url, viewing_outcome_url, client_app_url


log = logging.getLogger(__name__)
_board_skip_logged = set()


def _off_button():
    return InlineKeyboardButton("🔕 Tắt thông báo loại này",
                                callback_data="notify:off:notify_match")


def _board_markup(request_id):
    username = (getattr(config, "BOT_USERNAME", "") or "").lstrip("@")
    if not request_id or not username:
        return None
    tail = request_id[3:] if request_id.startswith("mr:") else request_id
    return InlineKeyboardMarkup([[InlineKeyboardButton(
        "Xem yêu cầu", url=f"https://t.me/{username}?startapp=x_{tail}")]])


def _nofit_button(payload):
    """ADMINBROKERS lượt 3: «Không có căn hợp» under a TrueNest renter lead (send_queue kind renter_lead only)."""
    from db import lead_decline
    request_id = payload.get("request_id") or ""
    # OFFERBAL 07/12: the one reminder of a lead (db.lead_more.REMIND_KIND) keeps the same button.
    if payload.get("_kind") not in (renter_scan.LEAD_KIND, "renter_lead_remind") or not request_id:
        return None
    data = lead_decline.CALLBACK_PREFIX + request_id
    if len(data.encode("utf-8")) > 64:
        return None
    return InlineKeyboardButton(lead_decline.BUTTON_TEXT_VI, callback_data=data)


async def nofit_cb(update, ctx):
    """nofit:<request_id> - record «không có căn» (db.lead_decline). The renter is told nothing. A second tap only
    repeats the sentence as a toast; another broker's button answers silently."""
    from db import lead_decline
    query = update.callback_query
    request_id = (query.data or "")[len(lead_decline.CALLBACK_PREFIX):]
    result = lead_decline.decline(request_id, query.from_user.id)
    if not result.get("ok"):
        await query.answer()
        return
    if result.get("already"):
        await query.answer(lead_decline.done_text(query.from_user.id))
        return
    await query.answer()
    await ctx.bot.send_message(chat_id=query.from_user.id, text=lead_decline.done_text(query.from_user.id))


# FLOWFIX-B F4/F5: broker-bot texts that used to be words only now carry one button to the right Mini App screen.
# Labels are the ones already on screen: feat_viewings ("Xem lịch trong app"), feat_remind_viewings
# (VIEWING_APP_TEXT, OUTCOME_APP_TEXT) and feat_clients ("Xem khách"). No new words.
LIST_APP_TEXT = "Xem lịch trong app"
CLIENT_APP_TEXT = "\U0001F440 Xem khách"


def _one_button(label, url):
    return InlineKeyboardMarkup([[InlineKeyboardButton(label, web_app=WebAppInfo(url=url))]])


def _viewing_markup(viewing_id=None):
    """The viewing's own screen (v3), else the viewings list (v2 has no /viewings/:id)."""
    from reminders.feat_remind_viewings import VIEWING_APP_TEXT
    url = viewing_detail_url(viewing_id)
    return _one_button(VIEWING_APP_TEXT, url) if url else _one_button(LIST_APP_TEXT, webapp_url("/viewings"))


def _list_markup():
    return _one_button(LIST_APP_TEXT, webapp_url("/viewings"))


def _debrief_markup(payload):
    """F4: open the client + record the result / close (the result screen exists in v3 only)."""
    from reminders.feat_remind_viewings import OUTCOME_APP_TEXT
    rows = []
    client_url = client_app_url(payload.get("client_id"))
    if client_url:
        rows.append([InlineKeyboardButton(CLIENT_APP_TEXT, web_app=WebAppInfo(url=client_url))])
    outcome = viewing_outcome_url(payload.get("viewing_id"))
    if outcome:
        rows.append([InlineKeyboardButton(OUTCOME_APP_TEXT, web_app=WebAppInfo(url=outcome))])
    return InlineKeyboardMarkup(rows) if rows else None


# VIEWFIX 12/12: a /s/ request closed long after its deadline (Khanh approved the words 12/12); queued only while
# db.share.LATE_EXPIRE_NOTICE_APPROVED is True. Language by broker_lang.
LATE_EXPIRED_TEXT = {
    "vi": "⌛ Lịch xem ngày {day} của khách {label} đã tự hủy vì quá hạn đã lâu mà {pn} chưa phản hồi."
          " Khách được báo đặt lại hoặc gọi trực tiếp.",
    "en": "⌛ The viewing request from {label} for {day} was cancelled: it expired a while ago with no reply"
          " from you. The client was told to book again or call directly.",
}


def late_expired_text(chat_id, label, day):
    from core.broker_lang import broker_lang
    lang = "en" if broker_lang(chat_id) == "en" else "vi"
    pn = brokers.broker_pronoun(chat_id) if lang == "vi" else "you"
    return LATE_EXPIRED_TEXT[lang].format(day=day, label=label, pn=pn)


def _booking_viewing_id(payload):
    import db.share
    booking = db.share.get_share_booking(payload.get("booking_id")) if payload.get("booking_id") else None
    return (booking or {}).get("viewing_id")


_first_block_next_scan = 0.0
# REMINDGATE2: the marker the broker bot's send door reads (same value as core's PASS; renter/ never imports the gate)
FEE_PASS = {"groupgate": "pass"}


def _fee_pass(bot):
    """REMINDGATE2-FIX: the marker only for a bot whose send_message takes rate_limit_args (PTB 22.8 ExtBot); a plain
    telegram.Bot raises TypeError on it and has no send door anyway."""
    import inspect
    try:
        params = inspect.signature(bot.send_message).parameters
    except (TypeError, ValueError, AttributeError):
        return {}
    ok = "rate_limit_args" in params or any(p.kind is p.VAR_KEYWORD for p in params.values())
    return {"rate_limit_args": FEE_PASS} if ok else {}


def reset_first_block_timer():
    global _first_block_next_scan
    _first_block_next_scan = 0.0


async def send_first_block_notices(ctx):
    """FEEBLOCK Q7 sentence 2, sent when a broker becomes blocked (no lead needed), once per debt period. Runs at the
    start of send_tick so it always goes before a limited lead (sentence 1). The scan runs at most once a minute; a
    failed send is recorded: Forbidden = handled for this debt period, any other error = retried after an hour."""
    global _first_block_next_scan
    from account import debt_text
    from db import broker_terms
    now = _now()
    if _first_block_next_scan - broker_terms.FIRST_BLOCK_SCAN_SECONDS <= now < _first_block_next_scan:
        return
    _first_block_next_scan = now + broker_terms.FIRST_BLOCK_SCAN_SECONDS
    try:
        due = broker_terms.first_block_due()
    except Exception as exc:
        log.warning("first-block scan failed: %s", exc)
        return
    for broker_id in due:
        try:
            await ctx.bot.send_message(
                chat_id=broker_id, text=broker_terms.first_block_text(broker_id),
                # FEEPAUSE (Khanh 06/12): «Đã thanh toán» opens the DEBTGATE bill upload (/v3/pay), same as DEBTGATE
                reply_markup=InlineKeyboardMarkup(
                    [[InlineKeyboardButton("Đã thanh toán", web_app=WebAppInfo(url=debt_text.pay_url()))]]),
                **_fee_pass(ctx.bot))        # fee message: passes the broker bot's test-group send door
            broker_terms.mark_first_block_sent(broker_id)
        except Exception as exc:
            forbidden = type(exc).__name__ == "Forbidden"
            log.warning("first-block notice to %s failed (%s): %s", broker_id,
                        "handled" if forbidden else "retry in 1h", exc)
            try:
                broker_terms.mark_first_block_failed(broker_id, forbidden, error=exc)
            except Exception as exc2:
                log.warning("first-block attempt not recorded for %s: %s", broker_id, exc2)


async def send_tick(ctx):
    await send_first_block_notices(ctx)

    async def sender(chat_id, payload):
        if payload.get("_kind") == "askq_question":
            from renter import renter_askq
            qid = payload.get("qid") or ""
            text = renter_askq.broker_message(qid)
            if not text:
                return
            rows = [[
                InlineKeyboardButton("✍️ Trả lời", callback_data="askq:reply:" + qid),
                InlineKeyboardButton("📅 Mời khách chọn giờ xem", callback_data="askq:invite:" + qid),
            ]]
            sent = await ctx.bot.send_message(chat_id=chat_id, text=text,
                                              reply_markup=InlineKeyboardMarkup(rows))
            renter_askq.mark_delivered(qid, int(getattr(sent, "message_id", 0) or 0), _now())
            return
        if payload.get("_kind") == "avail_ask":                                     # AVAIL L3: A13 / A1c
            from broker_clients import feat_availability
            await feat_availability.send_ask(ctx, chat_id, payload)
            return
        if payload.get("_kind") in ("share_question", "share_question_nudge"):     # SASKQ 08/12
            from broker_clients import feat_share_questions
            await feat_share_questions.send(ctx, chat_id, payload)
            return
        if payload.get("_kind") == "askq_nudge":
            pronoun = brokers.broker_pronoun(chat_id)
            await ctx.bot.send_message(
                chat_id=chat_id,
                text=("⏰ Khách vẫn đang chờ %s trả lời câu hỏi về căn %s: «%s»" %
                      (pronoun, payload.get("title") or "—", str(payload.get("question") or "")[:120])))
            return
        if payload.get("_kind") in ("share_booking_created", "share_booking_nudge"):
            # Q4/Q5: the text is built now (the number and the keyboard are read from the database at send time)
            from reminders import feat_notify
            if payload["_kind"] == "share_booking_nudge":
                import db.share
                if not db.share.booking_still_pending(payload.get("booking_id")):
                    return           # confirmed, declined or cancelled meanwhile: nothing to remind
            built = feat_notify.build_booking_message(
                chat_id, payload, nudge=payload["_kind"] == "share_booking_nudge")
            if built is None:
                return
            text, rows = built
            await ctx.bot.send_message(chat_id=chat_id, text=text, parse_mode="HTML",
                                       reply_markup=InlineKeyboardMarkup(rows))
            return
        if payload.get("_kind") == "share_booking_cancelled":
            at = dt.datetime.fromtimestamp(float(payload.get("slot_at") or 0),
                                           dt.timezone(dt.timedelta(hours=7))).strftime("%H:%M %d/%m")
            text = renter_text.broker_viewing_text("cancelled", chat_id, at=at)
            if payload.get("revoked"):
                text += "\n" + renter_text.BROKER_CANCEL_REVOKED_TEXT["vi"]
            await ctx.bot.send_message(chat_id=chat_id, text=text,
                                       reply_markup=_viewing_markup(_booking_viewing_id(payload)))
            return
        if payload.get("_kind") == "share_booking_expired":
            import db.share
            booking = db.share.get_share_booking(payload.get("booking_id"))
            if not booking:
                return
            label = booking.get("name") or "—"
            pn = brokers.broker_pronoun(chat_id)
            text = f"⌛ Lịch xem của khách {label} đã hết hạn vì {pn} chưa phản hồi. Khách được báo đặt lại hoặc gọi trực tiếp."
            if payload.get("late"):        # VIEWFIX 12/12: queued only once the words are approved
                text = late_expired_text(chat_id, label, payload.get("day") or "")
            await ctx.bot.send_message(chat_id=chat_id, text=text,
                                       reply_markup=_viewing_markup(booking.get("viewing_id")))
            return
        if payload.get("_kind") == "renter_debrief_summary":
            await ctx.bot.send_message(chat_id=chat_id, text=payload.get("text", ""),
                                       reply_markup=_debrief_markup(payload))
            return
        if payload.get("_kind") == "renter_invite_ended":
            # FLOWFIX-A: the old invitation message loses its button (error ignored), then one short message
            for message_id in send_queue.invite_message_ids(payload.get("request_id") or "", chat_id):
                try:
                    await ctx.bot.edit_message_reply_markup(chat_id=chat_id, message_id=message_id,
                                                            reply_markup=None)
                except Exception as exc:
                    log.debug("invite buttons not removed: %s", exc)
            await ctx.bot.send_message(chat_id=chat_id, text=renter_text.broker_invite_ended_text(
                payload.get("why") or "closed", chat_id, name=payload.get("name") or "—"))
            return
        if payload.get("_kind") == "renter_request_ended":
            kind = "expired" if payload.get("status") == "expired" else "closed"
            await ctx.bot.send_message(chat_id=chat_id, text=renter_text.broker_viewing_text(
                kind, chat_id, name=payload.get("name") or "—"), reply_markup=_list_markup())
            return
        if payload.get("_kind") == "renter_proposal_closed":
            invite = bool(payload.get("invite"))
            if invite:   # FINAL345: the pending invitation ended with the close; its old message loses its buttons
                for message_id in send_queue.invite_message_ids(payload.get("request_id") or "", chat_id):
                    try:
                        await ctx.bot.edit_message_reply_markup(chat_id=chat_id, message_id=message_id,
                                                                reply_markup=None)
                    except Exception as exc:
                        log.debug("invite buttons not removed: %s", exc)
            await ctx.bot.send_message(chat_id=chat_id, text=renter_text.broker_viewing_text(
                "closed_proposed_invite" if invite else "closed_proposed", chat_id,
                name=payload.get("name") or "—", n=int(payload.get("n") or 1)))
            return
        if payload.get("_kind") == "renter_viewing_cancelled" and payload.get("closed"):
            # PRODFIX 19/11 viec 8 (K7): one message per broker when the renter closed the request
            vn = dt.timezone(dt.timedelta(hours=7))
            at = ", ".join(dt.datetime.fromtimestamp(float(s), vn).strftime("%H:%M %d/%m")
                           for s in (payload.get("slots") or [payload.get("slot_at") or 0]))
            await ctx.bot.send_message(chat_id=chat_id, text=renter_text.broker_viewing_text(
                "closed_cancelled", chat_id, name=payload.get("name") or "—", at=at),
                reply_markup=_list_markup())
            return
        if payload.get("_kind") == "renter_home_reply":
            # RENTNOTIFY4 4: the renter's answer after the broker changed the price / bedrooms of a home
            key = "home_%s_%s" % ("keep" if payload.get("choice") == "keep" else "skip",
                                  "bedrooms" if payload.get("change") == "bedrooms" else "price")
            await ctx.bot.send_message(chat_id=chat_id, text=renter_text.broker_viewing_text(
                key, chat_id, name=payload.get("name") or "—", home=payload.get("home") or "—"))
            return
        if payload.get("_kind") == "renter_viewing_cancelled":
            at = dt.datetime.fromtimestamp(float(payload.get("slot_at") or 0),
                                           dt.timezone(dt.timedelta(hours=7))).strftime("%H:%M %d/%m")
            if payload.get("home_rented"):          # RENTNOTIFY4 3: cancelled because the home was rented
                await ctx.bot.send_message(chat_id=chat_id, text=renter_text.broker_viewing_text(
                    "home_rented_cancelled", chat_id, at=at, name=payload.get("name") or "—",
                    home=payload.get("home") or "—"))
                return
            text = renter_text.broker_viewing_text("cancelled", chat_id, at=at)
            if payload.get("revoked"):
                text += "\n" + renter_text.BROKER_CANCEL_REVOKED_TEXT["vi"]
            await ctx.bot.send_message(chat_id=chat_id, text=text, reply_markup=_list_markup())
            return
        if payload.get("_kind") == "renter_viewing_closed":
            sentence = renter_text.broker_viewing_text("closed_other", chat_id)
            text = "\n".join(f"{title}: {sentence}." for title in payload.get("titles") or [])
            await ctx.bot.send_message(chat_id=chat_id, text=text, reply_markup=_list_markup())
            return
        if payload.get("_kind") == "renter_viewing_reopened":
            # KHO-REOPEN: same words as the close, plus the same button as "Xin xem" (Khanh 24/11)
            sentence = renter_text.broker_viewing_text("reopened", chat_id)
            text = "\n".join(f"{title}: {sentence}." for title in payload.get("titles") or [])
            rows = [[InlineKeyboardButton(
                renter_text.broker_viewing_text("button", chat_id),
                web_app=WebAppInfo(url=webapp_url("/viewings", tab="pending")))]]
            await ctx.bot.send_message(chat_id=chat_id, text=text, reply_markup=InlineKeyboardMarkup(rows))
            return
        if payload.get("request_id", "").startswith("rr:") and "listing_count" in payload:
            request_id = payload["request_id"]
            from contextlib import closing
            from db.core import connect
            from renter import renter_schedule
            with closing(connect()) as conn:       # the words and the price are built now, not when it was queued
                lines = renter_schedule.broker_lines(conn, request_id, chat_id)
            text, several = renter_text.broker_ask_message(
                chat_id, lines, payload.get("listing_count", 0), nudge=bool(payload.get("nudge")))
            rows = [[InlineKeyboardButton(
                renter_text.broker_viewing_text("button", chat_id),
                web_app=WebAppInfo(url=webapp_url("/viewings", tab="pending")))]]
            if several:
                rows.insert(0, [InlineKeyboardButton(
                    renter_text.broker_viewing_text("button_homes", chat_id, n=len(lines) or payload.get("listing_count")),
                    web_app=WebAppInfo(url=webapp_url("/pick/" + request_id + "?step=homes", ui="v3")))])
            sent = await ctx.bot.send_message(chat_id=chat_id, text=text,
                                              reply_markup=InlineKeyboardMarkup(rows))
            try:        # FLOWFIX-A F2: keep the id so a withdrawn invitation can lose its buttons
                send_queue.remember_message_id(payload.get("_kind"), request_id, chat_id,
                                               int(getattr(sent, "message_id", 0) or 0) or None)
            except Exception as exc:
                log.debug("invite message id not kept: %s", exc)
            return
        rows = []
        if not payload.get("limited"):
            rows.append([InlineKeyboardButton(
                "📱 Gửi đề xuất",
                web_app=WebAppInfo(url=webapp_url("/xbroker/" + payload["request_id"], ui="v3")))])
        if payload.get("limited") == "debt":
            from account import debt_text
            rows.append([InlineKeyboardButton("Đã thanh toán", web_app=WebAppInfo(url=debt_text.pay_url()))])  # FEEPAUSE 2
        nofit = _nofit_button(payload)
        if nofit:
            rows.append([nofit])
        if payload.get("limited") == "full":
            try:       # SPONSOR2 H1: built when sent, so it follows the switch, the renter's tick box and the 3-home cap
                from db import sponsor_offers
                promo = sponsor_offers.full_notice_button(payload["request_id"], chat_id)
            except Exception as exc:       # the "full" notice itself must always go out
                log.debug("sponsor button skipped: %s", exc)
                promo = None
            if promo:
                rows.append([InlineKeyboardButton(promo["text"], web_app=WebAppInfo(url=webapp_url(promo["path"], ui="v3")))])
        rows.append([_off_button()])
        await ctx.bot.send_message(chat_id=chat_id, text=payload.get("text", ""),
                                   reply_markup=InlineKeyboardMarkup(rows))

    return await send_queue.send_due(sender)


async def _post_board(ctx, row, channel_id):
    request_id = row.get("match_request_id")
    markup = _board_markup(request_id)
    if markup is None:
        return
    sent = await ctx.bot.send_message(chat_id=channel_id,
                                      text=renter_post.mask_contacts(row["board_text"]),
                                      reply_markup=markup)
    renter_scan.mark_board_posted(row["id"], sent.message_id, row["board_text"])


async def dispatch_tick(ctx):
    from renter import renter_askq
    askq_result = renter_askq.dispatch(_now())
    if askq_result.get("ops"):
        from tgkit import admin_notify
        token = getattr(ctx.bot, "token", None)
        if not isinstance(token, str) or not token:
            from webapp import server as web_server
            token = web_server.BOT_TOKEN
        for text in askq_result["ops"]:
            if not admin_notify.send_sync(text, bot_token=token):
                await admin_notify.send(text, bot=ctx.bot)
    try:        # SASKQ 08/12: questions asked on /s/ links (own table, same 2h/6h/48h clock)
        from broker_clients import feat_share_questions
        await feat_share_questions.tick(ctx)
    except Exception as exc:
        log.warning("share questions tick failed: %s", exc)
    renter.queue_viewing_nudges(_now())
    try:        # FLOWFIX-A F3: a viewing invitation unanswered for 48 hours ends
        from renter import renter_schedule
        renter_schedule.expire_stale_invites(_now())
    except Exception as exc:
        log.warning("expire stale invites failed: %s", exc)
    try:
        import db.share
        db.share.expire_share_bookings(_now())
        db.share.queue_share_booking_nudges(_now())
    except Exception as exc:
        log.warning("share booking nudges failed: %s", exc)
    result = await asyncio.to_thread(renter_scan.dispatch_once)
    channel_id = getattr(config, "BOARD_CHANNEL_ID", "")
    for row in result.get("board_posts", []):
        if not channel_id:
            if row["id"] not in _board_skip_logged:
                log.info("BOARD_CHANNEL_ID chưa cấu hình; bỏ qua yêu cầu %s", row["id"])
                _board_skip_logged.add(row["id"])
            continue
        try:
            await _post_board(ctx, row, channel_id)
        except Exception as exc:
            log.warning("board post failed for %s: %s", row["id"], exc)
    if channel_id:
        for row in result.get("board_edits", []):
            try:
                await ctx.bot.edit_message_text(
                    chat_id=channel_id, message_id=row["board_message_id"], text=row["board_text"],
                    reply_markup=_board_markup(row.get("match_request_id")))
                renter_scan.mark_board_synced(row["id"], row["board_text"])
            except Exception as exc:
                log.warning("board request edit failed for %s: %s", row["id"], exc)
        for row in result.get("board_closures", []):
            try:
                await ctx.bot.edit_message_text(
                    chat_id=channel_id, message_id=row["board_message_id"],
                    text=row["board_text"] + "\n\n🔒 Yêu cầu đã đóng")
                renter_scan.mark_board_closed(row["id"])
            except Exception as exc:
                log.warning("board closing edit failed for %s: %s", row["id"], exc)
    return result
