"""TrueNest Assistant — Telegram bot "Daisy" for broker listing management.

Thin orchestrator: menu/start/help, onboarding, contacts, central routers
(on_text, on_callback), and main(). Feature logic lives in feat_* modules.

Run:  TELEGRAM_BOT_TOKEN=... python bot.py
"""
if __name__ == "__main__":
    # First, before the heavier imports: under pythonw (start-all.ps1) stdout
    # and stderr are None, so a failing import or a traceback was invisible.
    from db import logsetup as _logsetup
    _logsetup.setup("bot")

from core.support_exempt import is_support_exempt
from core import confirm_channel as _cc  # CHANNELQ: per-channel card/queue keys
import asyncio
import json
import logging
import random
import re
import time
import datetime

from telegram import InlineKeyboardButton, InlineKeyboardMarkup, InputMediaPhoto, Update
from telegram.error import BadRequest, NetworkError, TimedOut
from telegram.ext import (
    Application,
    ApplicationHandlerStop,
    ChatMemberHandler,
    CallbackQueryHandler,
    CommandHandler,
    ContextTypes,
    MessageHandler,
    TypeHandler,
    filters,
)

from ai import ai_budget
from core import config
from core import choice_lock
from broker_clients import feat_tg_business as tg_business
from tgkit import choice_lock_ui
import db
import db.paste_drafts as paste_drafts
import db.rented_notice as rented_notice
import db.listing_rules as listing_rules
from intake import parser as listing_parser
from intake.normalize import normalize_phone
from tgkit.msg_shape import describe

# Feature modules
from intake import feat_intake
from intake import feat_bridge
from intake import feat_whatsapp
from intake import feat_zalo
from media import photo_store
from intake import review_queue
from intake import pending_ask
from intake import fb_link
from listings import feat_listings
from listings import feat_write
from listings import edit_pick  # EDITREPLY 29/11
from broker_clients import feat_clients
from broker_clients import feat_guest
from broker_clients import feat_guest_wire as tg_guest
from broker_clients import feat_match
from renter import feat_renter_dispatch
from renter import feat_askq
from broker_clients import feat_share_questions  # SASKQ 08/12
from broker_clients import feat_availability  # AVAIL L3
from account import feat_metrics
from account import feat_pilotbug  # PILOTBUG 06/12
from account import feat_hotro  # HOTRO 07/12: phiếu hỗ trợ
from broker_clients import feat_viewings
from listings import feat_templates
from listings import feat_refresh
from listings import feat_stale
from broker_clients import feat_deals
from reminders import feat_evening
from account import feat_payment
from reminders import feat_notify
from account import feat_premium
from account import feat_referral
from broker_clients import feat_sendclient
from broker_clients import feat_shares
from reminders import feat_reminders
from account import feat_backup
from account import feat_menu
from db import vntime
from db import demand_counts
from db import settings as db_settings
from core import hints
PRONOUN_QUESTION = "Em gọi anh hay chị ạ?"   # Khanh 05/12, nguyên văn; hai nút Anh / Chị giữ nguyên
from core.utils import start_if_new, set_new_user_start
from core.utils import (
    menu_button_keyboard, STATUS_EMOJI, STATUS_LABEL, LIST_FILTERS,
    CLIENT_STATUS_EMOJI, CLIENT_STATUS_LABEL,
    completeness_score, freshness_badge, get_pronoun,
    profile_score_text,
    rel_time, parse_listing_cb,
    _buffers, COLLECT_WINDOW,
    natural_delay, react_heart, maybe_send_hint,
    fmt_price, listing_line, _confirm_summary,
    get_forward_source, forward_origin_ts, strip_forward_noise, album_collecting,
    _intake_refused_at,
)
from db.brokers import broker_pronoun_choice

logging.basicConfig(level=logging.INFO)
# httpx INFO includes full Bot API URLs (and therefore the bot token).
logging.getLogger("httpx").setLevel(logging.WARNING)
logging.getLogger("apscheduler.executors.default").setLevel(logging.WARNING)
log = logging.getLogger("linh")
_last_seen_writes = db.brokers._touch_memory    # same dict as db.brokers.touch_last_seen: tests clear it from here


BESIDE_POST_DRAFT_MINUTES = 30      # a kept text draft younger than this still counts as "a post just sent"
BESIDE_POST_AI_MIN_CHARS = 8        # shorter lines ("ok", "cảm ơn") never cost an AI call


async def _offtopic_beside_post(update, ctx, uid, text, *, buf, confirming, photo_first, answering,
                                waiting_form=False):
    """SEC-R20 (Khanh 20/11): ONE gate for a hand-typed off-topic line next to a valid post (basket, waiting photos,
    summary card, kept draft).  The rules decide first (broker_offtopic.classify_beside_post); only a line they cannot
    place may ask one AI pass (inside the broker's AI cap; no answer = the line joins as before).  Off topic: not
    joined, no strike (Q5), the Q1 sentence.  One message that holds a post AND a question (H7-3-22) is not refused:
    the post goes on, the Q1 sentence follows its card (feat_intake.send_offtopic_note)."""
    from moderation import broker_offtopic
    ctx.user_data.pop("offtopic_note", None)
    if get_forward_source(update.message):
        return False
    if broker_offtopic.is_post_with_question(text):
        ctx.user_data["offtopic_note"] = feat_intake._line_language(update, text)
        return False
    if answering:
        return False
    recent = [d for d in db.list_paste_drafts(uid)
              if time.time() - (d.get("created_at") or 0) <= BESIDE_POST_DRAFT_MINUTES * 60]
    beside = bool((buf and not buf.get("guided")) or (confirming and confirming.get("listing_id"))
                  or waiting_form  # a draft waits on the mini app form: it is a post just sent (tgweb 20/11)
                  or photo_first.get("kind") != "none" or recent)
    if not beside:
        return False
    photos_only = bool(buf and buf.get("photos") and not buf.get("texts")) or (
        not buf and photo_first.get("kind") in ("attach", "ask"))
    if photos_only and broker_offtopic.is_sure_offtopic_beside_photos(text):
        return False      # SECFIX15b M5 keeps its own redirect (and its strike) while only photos wait
    kind = broker_offtopic.classify_beside_post(text)
    if kind == "unsure" and len(text.strip()) >= BESIDE_POST_AI_MIN_CHARS:
        from ai import offtopic_ai
        # SILENCE2 A10: the model pass takes seconds; "typing" goes out first (one soft-signal path, never raises).
        from core.utils import ChatRef, send_soft_signal
        await send_soft_signal("typing", ChatRef(ctx.bot, update.effective_chat.id))
        kind = "offtopic" if await asyncio.to_thread(offtopic_ai.classify, text) is True else "post"
    if kind != "offtopic":
        return False
    return await feat_intake.redirect_beside_post(update, ctx, uid, text)


async def _offtopic_beside_photos(update, ctx, uid, text):
    """SECFIX15b M5 (Khanh 15/11): a hand-typed text the rules (no AI) call off topic, typed while only photos
    wait, is NOT joined to those photos: the fixed off-topic reply (strike only on repeats), photos keep waiting."""
    from moderation import broker_offtopic
    if not broker_offtopic.is_sure_offtopic_beside_photos(text):
        return False
    return await feat_intake.maybe_offtopic_redirect(update, ctx, uid, text)


async def record_last_seen(update, context):
    """Persist a message activity marker at most once per ten minutes."""
    try:
        if tg_business.is_business_update(update):
            return   # SECRETARY: the effective user of a business update is a customer, never stamp or count one
        user = update.effective_user
        # SEC3a: ALWAYS set the caller for this update (None when there is no real user) so a
        # reused context can never carry the previous update's caller (same identity as ai_budget.acting_as).
        if user and not user.is_bot:
            ai_budget.set_actor(user.id, "broker")
        else:
            ai_budget.set_actor(None)
        if not user:
            return
        if (not user.is_bot
                and getattr(update.effective_chat, "type", None) == "private"):
            db.gate.note_bot_use(user.id)
            # OUTBOXDROP: a message or button press (/start included) proves he can read the bot again; a
            # my_chat_member update (the block itself) is not one.
            if getattr(update, "message", None) is not None or getattr(update, "callback_query", None) is not None:
                from db import outbox_block
                if ((outbox_block.is_blocked(user.id) or outbox_block.is_not_started(user.id))
                        and outbox_block.clear(user.id)):    # SELECT first: no write lock per update; P4: never-started parks too
                    log.info("broker %s wrote again: blocked-bot flag cleared", user.id)
        now = vntime.now()
        now_ts = vntime.to_ts(now)
        # ADMINBROKERS: one 5-minute rule for bot, mini app and bridge (db.brokers.touch_last_seen).
        db.brokers.touch_last_seen(user.id, now=now_ts)
    except Exception:
        log.debug("last seen marker failed", exc_info=True)


async def apologize_for_late_update(update, context):
    """Tell one broker an update waited at Telegram; continue to the normal handler."""
    try:
        message = getattr(update, "message", None)  # a button tap carries the OLD message date, so only fresh-text updates count
        chat = getattr(update, "effective_chat", None)
        sent_at = getattr(message, "date", None)
        if (message is not None and chat is not None and sent_at is not None
                and getattr(chat, "type", None) == "private"):  # GROUPGUARD: never apologise into a group
            sent_ts = sent_at.timestamp() if hasattr(sent_at, "timestamp") else sent_at
            from db import late_reply
            if late_reply.claim_now("broker", chat.id, sent_ts):
                await context.bot.send_message(
                    chat.id, f"Xin lỗi {get_pronoun(chat.id)}, em trả lời muộn ạ.")
    finally:
        await record_last_seen(update, context)


EDITED_PRIVATE_FILTER = filters.UpdateType.EDITED_MESSAGE & filters.ChatType.PRIVATE
EDITED_NOTICE_GAP = 60
_edited_notice_at = {}
EDITED_MESSAGE_REPLY = "Em chưa đọc được tin đã sửa, {pn} gửi tin mới giúp em nhé."


async def reject_edited_private_message(update, context):
    """SILENCE A1 (01/12): an edited message has update.message None, so every message handler
    below would crash and the broker would get the generic error. Say so in one line and stop."""
    chat = getattr(update, "effective_chat", None)
    edited = getattr(update, "edited_message", None)
    if edited is not None and (getattr(edited, "location", None) is not None
                               or getattr(edited, "live_period", None)):
        raise ApplicationHandlerStop          # live location pings arrive as edits: never answer those
    if chat is not None and getattr(chat, "type", None) == "private":
        now = time.time()
        if now - _edited_notice_at.get(chat.id, 0) < EDITED_NOTICE_GAP:
            raise ApplicationHandlerStop      # at most one line a minute per broker
        _edited_notice_at[chat.id] = now
        try:
            await context.bot.send_message(
                chat.id, EDITED_MESSAGE_REPLY.format(pn=get_pronoun(chat.id)))
        except Exception:
            log.warning("edited-message notice failed chat=%s", chat.id, exc_info=True)
        raise ApplicationHandlerStop


async def _outbox_poller(ctx):
    """Heavy outbox housekeeping, every 30 s (no message sending)."""
    try:
        await feat_match.outbox_housekeeping(ctx)
        from db import bridge as bridge_db
        bridge_db.purge()
    except Exception as e:
        log.warning("outbox poller failed: %s", e)


async def _outbox_send_job(ctx):
    """OUTBOXFAST: send queued web->bot rows every 2 s."""
    try:
        from db import consent
        from db import notify as db_notify
        from account.consent_text import TEXTS
        for row in consent.pending_notifications():
            if not db_notify.claim_notification(row["id"]):
                continue
            try:
                broker_id = row["payload"].get("broker_id")
                # BOTLANG (Khanh 09/12 bỏ TERMSLANG): the broker's mini app language (brokers.ui_lang, default vi);
                # payload language_code is still ignored. A code without approved English stays Vietnamese.
                from account.consent_gate import code_lang
                lang = code_lang(broker_id, {"consent_ok": "T-THANKS", "consent_fee": "T-RECONSENT-FEE"}
                                 .get(row["ntype"], "T-GRACE-DM"))
                if broker_id and row["ntype"] == "consent_ok":
                    from core.broker_lang import bt
                    await ctx.bot.send_message(chat_id=broker_id, text=bt(broker_id, TEXTS["T-THANKS"]["vi"]))
                    await _onboard2_after_consent(ctx.bot, broker_id, _user_data_of(ctx, broker_id))   # CONSENTFIX 08/12: pronoun still empty → ask now
                elif broker_id and row["ntype"] == "consent_fee":
                    # RECONSENT 06/12: the fee terms changed (FEEVERSION); skipped once agreed or superseded.
                    if not consent.fee_notice_due(row["payload"]):
                        continue
                    from account.consent_gate import terms_markup
                    from db import broker_terms
                    await ctx.bot.send_message(chat_id=broker_id, reply_markup=terms_markup(lang),
                                               text=consent.fee_notice_text(
                                                   row["payload"].get("fee_version"), lang, broker_id=broker_id))   # TERMSYNC 08/12
                elif broker_id:
                    if consent.state(broker_id) in ("ok", "off"):      # RECONSENT: gate switched off since
                        continue
                    from db import vntime
                    deadline = vntime.fmt(row["payload"].get("deadline") or 0, "%d/%m")
                    from account.consent_gate import terms_markup
                    text = TEXTS["T-GRACE-DM"][lang].replace("{dd/mm}", deadline)
                    await ctx.bot.send_message(chat_id=broker_id, text=text, reply_markup=terms_markup(lang))
            except Exception as exc:
                if db_notify.classify_send_error(exc) == "transient" and db_notify.retry_outbox_row(row, exc):
                    log.warning("consent outbox send will retry id=%s: %s", row["id"], exc)
                else:
                    db_notify.mark_notification_dropped(row["id"], type(exc).__name__)
                    log.warning("consent outbox row dropped id=%s: %s", row["id"], exc)
        await feat_match.send_outbox_notifications(ctx)
    except Exception as e:
        log.warning("outbox send failed: %s", e)


async def _bridge_outbox_job(ctx):
    """BRIDGEQA: bridge rows need sub-0.5-second pickup. BRIDGELANE: the job only opens
    per-broker lanes and returns, so one slow broker never holds up the others."""
    try:
        feat_match.dispatch_bridge_outbox(ctx)
    except Exception as e:
        log.warning("bridge outbox send failed: %s", e)


async def _expire_duplicate_holds_job(ctx):
    try:
        # CANXEM 08/11: loose-photo holds close after 5 days, duplicate questions after 3; each broker is
        # told once, in one message (the rows are deleted/closed here, so no second message).
        told = await asyncio.to_thread(review_queue.expire_due)
        # DUPEXP 21/11: a duplicate question nobody answered never loses the post: it is in Nháp
        # (or stays published) with the label; only loose photos are still dropped.
        per_broker = {}
        for item in told:
            slot = per_broker.setdefault(
                item["broker_id"], {"dropped": [], "parked": [], "published": []})
            slot[{"draft": "parked", "published": "published"}.get(item.get("parked"), "dropped")].append(
                item.get("label"))
            if item.get("entry_ids") and item.get("listing_id"):
                # the photos of the post that just became a draft are stored like any new draft's
                feat_intake._start_photo_store(item["listing_id"], item["entry_ids"])
        for broker_id, slot in per_broker.items():
            try:
                pn = get_pronoun(broker_id)
                expiry_text = (f"{pn.capitalize()} ơi, "
                               + review_queue.expiry_notice(
                                   len(slot["dropped"]), slot["dropped"],
                                   parked=slot["parked"], published=slot["published"], pn=pn))
                if not db.notify.hold_text_if_quiet(broker_id, expiry_text):   # QUIETPRON
                    await ctx.bot.send_message(broker_id, expiry_text)
            except Exception:
                log.debug("expiry notice failed", exc_info=True)
        for item in told:
            if item.get("messages"):
                # FIXPACK (c2): the old question messages lose their buttons (quiet on failure).
                await feat_intake.close_duplicate_messages(
                    ctx.bot, item["messages"],
                    feat_intake.DUP_PARKED_NOTE if item.get("parked") == "draft"
                    else feat_intake.DUP_EXPIRED_NOTE)
        if told:
            log.info("expired %s waiting items", len(told))
        # CANXEM2: drafts untouched for 7 days - one merged reminder per broker, each draft once ever.
        for nudge in await asyncio.to_thread(review_queue.draft_nudges_due):
            try:
                nudge_text = (f"{get_pronoun(nudge['broker_id']).capitalize()} ơi, "
                              + review_queue.draft_nudge_text(nudge["count"]))
                if not db.notify.hold_text_if_quiet(nudge["broker_id"], nudge_text):   # QUIETPRON
                    await ctx.bot.send_message(nudge["broker_id"], nudge_text)
            except Exception:
                log.debug("draft nudge failed", exc_info=True)
    except Exception as e:
        log.warning("expire duplicate holds failed: %s", e)


async def _retry_photos_job(ctx):
    # PHOTOFIX2: finish photos that did not reach R2 / could not be downloaded (db.photo_retry).
    try:
        await photo_store.retry_pending(config.BOT_TOKEN)
    except Exception as e:
        log.warning("photo retry job failed: %s", e)


async def _purge_intake_events_job(ctx):
    db.purge_intake_events()
    from db import pilot_log
    pilot_log.purge()   # PILOTLOG: pilot_errors + bot_reply_log keep 30 days (never raises)
    from db import ops_events
    ops_events.purge()  # OPSLOG: info 30 days, warn/error/crit 90 days (never raises)


async def _wal_checkpoint_job(ctx):
    # SQLITEBLOCK: pooled connections have auto-checkpoint off; do it off the loop.
    try:
        r = await asyncio.to_thread(db.core.checkpoint_wal)
        if r["ms"] > 1000 or r["truncated"]:
            log.warning("wal_checkpoint slow/truncate: %s", r)
    except Exception as e:
        log.warning("wal_checkpoint job failed (WAL will grow): %s", e)


async def _heartbeat_job(ctx):
    # SILENCE3: the Zalo/WhatsApp bridges read this row to tell brokers the bot is busy/down.
    try:
        from db import bridge as bridge_db
        await asyncio.to_thread(bridge_db.beat, "bot")
    except Exception as e:
        log.warning("heartbeat job failed: %s", e)


def install_outbound_group_gate(app):
    """REMINDGATE2 door 1: the broker bot's rate limiter checks every new private message against the test group
    (tgkit.tg_rate_limit.IntakeRateLimiter._group_gate_drop). Only this bot; the renter and ops bots have their own."""
    limiter = getattr(getattr(app, "bot", None), "rate_limiter", None)
    if limiter is not None and hasattr(limiter, "gate_bot"):
        limiter.gate_bot = app.bot


async def _groupgate_refresh_job(ctx):
    """REMINDGATE2 door 2: keep broker_group_status fresh for selection time (<= REFRESH_CAP getChatMember a run)."""
    try:
        from core import group_gate
        await group_gate.refresh_statuses(ctx.bot)
    except Exception as e:
        log.warning("groupgate refresh failed: %s", e)


def register_jobs(app):
    from tgkit import bot_health_monitor
    app.job_queue.run_repeating(_groupgate_refresh_job, interval=30, first=5, name="groupgate_refresh",
                                job_kwargs={"max_instances": 1, "coalesce": True})
    app.job_queue.run_repeating(_heartbeat_job, interval=30, first=1, name="bot_heartbeat")
    app.job_queue.run_repeating(bot_health_monitor.monitor_job, interval=30, first=30,
                                name="telegram_bot_health", data={"bot_kind": "broker"})
    app.job_queue.run_repeating(_wal_checkpoint_job, interval=60, first=30,
                                name="wal_checkpoint")
    from broker_clients import feat_secretary  # SECRETARY 29/11: cards for quiet customers, every 15 s
    feat_secretary.register_job(app)
    app.job_queue.run_repeating(feat_hotro.auto_close_job, interval=3600, first=120,
                                name="hotro_auto_close")              # HOTRO 2.5: «Đã trả lời» 7 ngày -> đóng
    app.job_queue.run_repeating(_outbox_poller, interval=30, first=10,
                                name="outbox_housekeeping",
                                job_kwargs={"max_instances": 1, "coalesce": True})
    app.job_queue.run_repeating(_outbox_send_job, interval=2, first=2,
                                name="outbox_send",
                                job_kwargs={"max_instances": 1, "coalesce": True})
    from intake.feat_bridge import install_skip_log_filter, text_wait_review_job
    install_skip_log_filter()
    app.job_queue.run_repeating(_bridge_outbox_job, interval=0.25, first=0.1,
                                name="bridge_outbox_send",
                                job_kwargs={"max_instances": 1, "coalesce": True})
    app.job_queue.run_repeating(text_wait_review_job, interval=60, first=60,
                                name="bridge_text_wait_review",
                                job_kwargs={"max_instances": 1, "coalesce": True})
    from intake.feat_bridge import paste_expiry_job
    app.job_queue.run_repeating(paste_expiry_job, interval=1800, first=90, name="paste_expiry_notice",
                                job_kwargs={"max_instances": 1, "coalesce": True})
    app.job_queue.run_repeating(feat_renter_dispatch.dispatch_tick, interval=30, first=12,
                                name="renter_dispatch_tick")
    app.job_queue.run_repeating(feat_renter_dispatch.send_tick, interval=1, first=1,
                                name="renter_send_tick")
    app.job_queue.run_daily(feat_shares.purge_expired_share_bookings_job,
                            time=feat_shares.retention_job_time(), name="purge_share_bookings")
    # LINKQR: ma lien ket cap 15 phut ma chua dung -> nhac mot lan (intake.feat_bridge_link).
    from intake.feat_bridge_link import remind_job as _bridge_link_remind
    app.job_queue.run_repeating(_bridge_link_remind, interval=60, first=45, name="bridge_link_remind",
                                job_kwargs={"max_instances": 1, "coalesce": True})
    app.job_queue.run_repeating(feat_reminders.reminder_tick, interval=300, first=20,
                                name="reminder_tick", job_kwargs={"misfire_grace_time": 120})
    app.job_queue.run_daily(feat_backup.daily_backup_job,
                            time=datetime.time(3, 0, tzinfo=vntime.VN_TZ),
                            name="daily_backup")
    app.job_queue.run_daily(feat_reminders.purge_reminder_log_job,
                            time=datetime.time(3, 20, tzinfo=vntime.VN_TZ),
                            name="purge_reminder_log")
    app.job_queue.run_repeating(_expire_duplicate_holds_job, interval=3600, first=60,
                                name="expire_duplicate_holds")
    app.job_queue.run_repeating(_retry_photos_job, interval=600, first=120, name="retry_photos")
    # PENDSKIP K1: 30 phút hỏi lại một lần, 30 phút nữa tự để sau (đọc sổ pending_asks trong DB)
    app.job_queue.run_repeating(pending_ask.timer_tick, interval=60, first=75, name="pending_ask_timer",
                                job_kwargs={"max_instances": 1, "coalesce": True})
    app.job_queue.run_daily(_purge_intake_events_job,
                            time=datetime.time(3, 40, tzinfo=vntime.VN_TZ),
                            name="purge_intake_events")

HELP_TEXT = (
    "📖 <b>HƯỚNG DẪN</b>\n\n"
    "1. Thêm căn mới: chuyển tiếp tin đăng (kèm ảnh) từ Telegram, Zalo, WhatsApp, hoặc chép chữ bài đăng Facebook dán vào đây\n"
    "2. Xem, sửa, cập nhật trạng thái căn\n"
    "3. Lưu khách và theo dõi nhu cầu\n"
    "4. Viết bài gửi khách từ căn có sẵn\n"
    "5. Đặt lịch xem và nhận nhắc việc\n"
    "6. Xem gói Premium và nâng cấp\n\n"
    "Gói Miễn phí soạn tin tiếng Việt và tiếng Anh; Premium thêm tiếng Trung, Hàn và Nga.\n"
    "Nguồn nhà của {pn} là mọi căn đã lưu, xem ở Quản lý căn.\n\n"
    "{cmds}\n\n"
    "Chọn chủ đề bên dưới để xem hướng dẫn chi tiết."
)

HELP_TOPICS = {
    "listings": "🏠 <b>Căn</b>\n\n/menu → Quản lý căn\n/edit → sửa tin đã đăng\nGửi chữ + ảnh để thêm căn mới.\nTrong chi tiết căn có thể đổi trạng thái, ảnh và ngày trống.",
    "clients": "👥 <b>Khách</b>\n\n/clients → danh sách khách\nLưu nhu cầu, trạng thái và lịch sử liên hệ.\nEm sẽ nhắc khi khách cần liên hệ lại.",
    "send": "✍️ <b>Gửi khách</b>\n\nChọn căn → Viết bài để tạo bài đăng.\nChọn khách → Gửi tin để gửi căn phù hợp.\nPremium hỗ trợ thêm ngôn ngữ và gợi ý tự động.",
    "premium": "💎 <b>Gói</b>\n\n/premium → xem Premium\nPremium mở tìm kiếm tự nhiên, đa ngôn ngữ và đăng yêu cầu liên môi giới.",
}


def _help_keyboard():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("🏠 Căn", callback_data="help:topic:listings"),
         InlineKeyboardButton("👥 Khách", callback_data="help:topic:clients")],
        [InlineKeyboardButton("✍️ Gửi khách", callback_data="help:topic:send"),
         InlineKeyboardButton("💎 Gói", callback_data="help:topic:premium")],
        # HELPPAGE 28/11: every command, grouped, in the mini app (same table as the menu).
        [feat_menu._app_button("📖 Tất cả lệnh", "/help")],
        [InlineKeyboardButton("☰ Trang chính", callback_data="menu:back")],
    ])


async def cmd_start(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    u = update.effective_user
    start_arg = (ctx.args[0] if getattr(ctx, "args", None) else "")
    if start_arg.startswith("bizChat") and start_arg[len("bizChat"):].isdigit():
        from broker_clients import feat_secretary
        from db import secretary

        chat_id = int(start_arg[len("bizChat"):])
        choice = await asyncio.to_thread(secretary.manage_chat, u.id, chat_id)
        pn = get_pronoun(u.id)
        kind = choice["result"]
        if kind == "not_broker":
            await ctx.bot.send_message(u.id, feat_secretary.T_NOT_BROKER)
        elif kind == "not_allowed":
            await ctx.bot.send_message(u.id, feat_secretary.T_NOT_ALLOWED.format(pn=pn))
        elif kind == "off":
            await ctx.bot.send_message(
                u.id, feat_secretary.T_OFF_MSG.format(pn=pn),
                reply_markup=InlineKeyboardMarkup([[
                    InlineKeyboardButton(feat_secretary.B_ON, callback_data="sec:on")]]))
        elif kind == "not_connected":
            await ctx.bot.send_message(u.id, feat_secretary.T_NOT_CONNECTED.format(pn=pn))
        elif kind == "empty":
            await ctx.bot.send_message(u.id, feat_secretary.T_EMPTY.format(pn=pn))
        else:
            card = choice["card"]
            view = await asyncio.to_thread(secretary.card_view, card)
            status = secretary.reply_status(card)
            sent = await ctx.bot.send_message(
                u.id, feat_secretary.card_text(card, view, pn, status),
                reply_markup=feat_secretary.card_keyboard(card, view))
            secretary.set_card_message(card["card_id"], sent.message_id)
        return
    await feat_intake.release_pending_steps(ctx, u.id, update.effective_chat.id)
    existing = db.get_broker(u.id)
    broker = db.get_or_create_broker(u.id, u.username, u.full_name)
    # Mini-app pending listings hand photos back to the bot through this
    # deliberately narrow start parameter.  The listing id itself is checked
    # again in feat_intake, so an observed link cannot cross broker accounts.
    if start_arg.startswith("photos_"):
        listing_id = start_arg[len("photos_"):]
        # Telegram start parameters cannot carry ':', while listing ids do.
        if listing_id.startswith("tg_"):
            listing_id = "tg:" + listing_id[3:]
        await feat_intake.start_photos_for_listing(
            update, ctx, u.id, listing_id)
        return
    # Referral: /start ref_<inviter_id> from an invite link
    inviter_id = feat_referral.parse_start_referral(update, ctx)
    if inviter_id and not existing:
        await feat_referral.announce_inviter(
            ctx, inviter_id, u.full_name or u.username or "Bạn mới")
    # DEMANDHOOK A-1: area code k_<district> in the link; it only picks the greeting, never rights.
    if not existing:
        area = demand_counts.parse_area_code(start_arg)
        if area:
            demand_counts.set_area_code(u.id, area)
    # New broker → simplified 3-step onboarding (under 30 seconds)
    if not existing:
        await _onboard2_start(update, ctx)
        return
    # BWFIX D (kịch bản 1, 28/11): /start lần 2 khi luồng đăng ký mới chưa xong (chưa chọn Anh/Chị, hoặc
    # đang ở bước SĐT của luồng mới) tiếp tục ĐÚNG luồng mới, không mở luồng cũ chạy chồng lên.
    ob2 = ctx.user_data.get("onboarding2")
    if ob2 and ob2.get("step") == "phone":
        ctx.user_data.pop("onboarding", None)
        pn = get_pronoun(u.id, broker)
        await update.message.reply_text(
            f"Số điện thoại của {pn} là gì ạ?\n(để khách liên hệ khi cần — {pn} có thể bỏ qua)",
            reply_markup=InlineKeyboardMarkup([[
                InlineKeyboardButton("⏭️ Bỏ qua", callback_data="onboard2:skip_phone")]]))
        return
    if not broker.get("phone") and not _pronoun_done(u.id, broker):
        ctx.user_data.pop("onboarding", None)
        await _onboard2_start(update, ctx)
        return
    pn = get_pronoun(u.id, broker)
    await natural_delay(update)
    await update.message.reply_text(
        f"Chào {pn}!\n\n{feat_menu.menu_text(u.id)}\n\n"
        "Thêm căn mới: chuyển tiếp tin đăng (kèm ảnh) từ Telegram, Zalo, WhatsApp, hoặc chép chữ bài đăng Facebook dán vào đây.",
        reply_markup=feat_menu.main_menu_keyboard(u.id),
    )
    # onboarding: collect phone, then pronoun + display name (once each)
    if not broker.get("phone"):
        ctx.user_data["onboarding"] = {"step": "phone"}
        await asyncio.sleep(0.8)
        question, kb = feat_intake.onboarding_phone_question(pn)
        ctx.user_data["pending_question"] = question
        await update.message.reply_text(question, reply_markup=kb)
    elif not _pronoun_done(u.id, broker):
        await _onboard_ask_pronoun_msg(update, ctx)


# ---------------------------------------------------------------- simplified onboarding (new brokers, 3 steps)

set_new_user_start(cmd_start)  # MENUGATE: /menu /clients /contacts /phone của người chưa /start chạy đường này


def _user_data_of(ctx, uid):
    """The broker's user_data from a job context (None when the context has none: a test double)."""
    try:
        return ctx.application.user_data[int(uid)]
    except Exception:  # noqa: BLE001
        return None


def _pronoun_done(uid, broker=None):
    """BOTLANG dot 1 (Khanh 09/12): the pronoun step is finished when he chose one, or when his app is in English
    (English has no anh/chi, the step does not exist). Vietnamese brokers keep the old rule."""
    if broker_pronoun_choice(uid, broker=broker):
        return True
    from core.broker_lang import broker_lang
    return broker_lang(uid) == "en"


async def _onboard2_start(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """Step 1: welcome + pronoun choice. Only for brand-new brokers."""
    await natural_delay(update)
    uid = update.effective_user.id
    text, markup = _onboard2_greeting(uid)
    await update.message.reply_text(text, reply_markup=markup)
    from core.broker_lang import broker_lang
    if broker_lang(uid) == "en":      # no pronoun question: the next answer is the phone number
        ctx.user_data.pop("onboarding", None)
        ctx.user_data["onboarding2"] = {"step": "phone"}


def _onboard2_greeting(uid):
    """The welcome + pronoun question and its two buttons: one place for /start and for the consent follow-up."""
    from core.broker_lang import broker_lang
    if broker_lang(uid) == "en":
        # Khanh 09/12: English app = no «anh hay chi» question; welcome, then straight to the phone number
        from core.bot_text_en import en_of
        text = (en_of("👋 Chào").rstrip() + "\n\n" + en_of("Số điện thoại của {pn}"))
        return text, InlineKeyboardMarkup([[
            InlineKeyboardButton("⏭️ Bỏ qua", callback_data="onboard2:skip_phone")]])
    text = (
        f"👋 Chào {get_pronoun(uid)}! Em là Daisy, trợ lý AI cho môi giới cho thuê tại Đà Nẵng.\n\n"
        f"Em giúp {get_pronoun(uid)}:\n"
        "📝 Chuẩn hóa nguồn nhà (chuyển tiếp tin và ảnh cho em)\n"
        "👥 Đối chiếu khách thuê với căn, nhắc liên hệ lại\n"
        "🤝 Điều phối lịch xem và theo dõi giao dịch\n\n"
        + PRONOUN_QUESTION   # Khanh 05/12: nguyên văn «Em gọi anh hay chị ạ?»
    )
    markup = InlineKeyboardMarkup([[
        InlineKeyboardButton("Anh", callback_data="onboard2:pronoun:anh"),
        InlineKeyboardButton("Chị", callback_data="onboard2:pronoun:chi"),
    ]])
    return text, markup


async def _onboard2_after_consent(bot, uid, user_data=None):
    """CONSENTFIX 08/12 (Khanh: «Hỏi Anh/Chị luôn»): right after a broker agrees to the terms and has not chosen a
    pronoun yet, the existing welcome + pronoun question follows the thank-you. A broker who chose already: nothing."""
    from db.brokers import broker_pronoun_choice
    from core.broker_lang import broker_lang
    en = broker_lang(uid) == "en"
    if en:
        if (db.get_broker(uid) or {}).get("phone"):
            return False                   # English broker who already gave a phone: nothing to ask
    elif broker_pronoun_choice(uid):
        return False
    text, markup = _onboard2_greeting(uid)
    await bot.send_message(chat_id=uid, text=text, reply_markup=markup)
    if en and user_data is not None:       # the typed phone that follows needs the step state
        user_data.pop("onboarding", None)
        user_data["onboarding2"] = {"step": "phone"}
    return True


async def onboard2_pronoun_cb(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """Step 1 done → Step 2: ask for phone (skippable)."""
    q = update.callback_query
    await q.answer()
    uid = q.from_user.id
    pronoun = "chị" if q.data.rsplit(":", 1)[-1] == "chi" else "anh"
    db.update_broker(uid, pronoun=pronoun)
    ctx.user_data.pop("onboarding", None)  # BWFIX D: một luồng đăng ký, không chạy chồng luồng cũ
    ctx.user_data["onboarding2"] = {"step": "phone"}
    await q.edit_message_text(
        f"Rõ ạ! Số điện thoại của {pronoun} là gì?\n"
        f"(để khách liên hệ khi cần — {pronoun} có thể bỏ qua)",
        reply_markup=InlineKeyboardMarkup([[
            InlineKeyboardButton("⏭️ Bỏ qua", callback_data="onboard2:skip_phone"),
        ]]),
    )


async def onboard2_skip_phone(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """Step 2 skipped → Step 3: prompt first listing."""
    q = update.callback_query
    await q.answer()
    await _onboard2_finish(q, ctx, update.callback_query.from_user.id,
                           via_callback=True)


async def _onboard2_finish(update_or_q, ctx, uid, via_callback=False):
    """Step 3: score explainer + done → CTA to send first listing + show menu."""
    ctx.user_data.pop("onboarding2", None)
    broker = db.get_broker(uid) or {}
    pn = get_pronoun(uid, broker)
    text = (
        f"💎 {pn.capitalize()} biết không? Hồ sơ của {pn} có <b>điểm uy tín</b>.\n"
        f"Điểm càng cao → càng được ưu tiên giới thiệu "
        f"<b>khách hàng thật</b> sau này.\n\n"
        f"Cách tăng điểm:\n"
        f"✅ Điền đầy đủ thông tin tin đăng\n"
        f"✅ Cập nhật tình trạng tin thường xuyên\n\n"
        f"Xong! {pn.capitalize()} gửi tin đầu tiên cho em nhé —\n"
        "cứ gửi text + ảnh như đăng group là được 📸"
    )
    kb = InlineKeyboardMarkup([
        [InlineKeyboardButton("📝 Gửi tin đầu tiên",
                              callback_data="menu:new")],
        [InlineKeyboardButton("☰ Trang chính", callback_data="menu:back")],
    ])
    # DEMANDHOOK A-1: with a fresh counts file the score text gives way to the count sentence.
    counted = demand_counts.onboarding_text(demand_counts.load_counts(), uid, pn)
    if counted:
        text = counted
        kb = InlineKeyboardMarkup([
            [InlineKeyboardButton("📝 Chuyển tiếp bài ở đây", callback_data="menu:new")],
            [InlineKeyboardButton("☰ Trang chính", callback_data="menu:back")],
        ])
    if via_callback:
        await update_or_q.edit_message_text(text, reply_markup=kb,
                                            parse_mode="HTML")
    else:
        await update_or_q.message.reply_text(text, reply_markup=kb,
                                             parse_mode="HTML")


async def _handle_onboarding2(update: Update, ctx: ContextTypes.DEFAULT_TYPE,
                              ob2: dict, text: str):
    """Step 2: collect phone number (typed)."""
    uid = update.effective_user.id
    broker = db.get_broker(uid) or {}
    pn = get_pronoun(uid, broker)
    t = text.strip().lower()
    if t in ("bỏ qua", "bo qua", "skip"):
        await _onboard2_finish(update, ctx, uid)
        return
    phones = normalize_phone(text)
    if not phones:
        await update.message.reply_text(
            f"SĐT này chưa đúng định dạng, {get_pronoun(uid)} kiểm tra lại giúp em nhé? 📱\n"
            "(10 số, VD: 0905123456)")
        return
    db.set_broker_phone(uid, phones[0])
    if not broker.get("zalo"):
        db.update_broker(uid, zalo=phones[0])
    await natural_delay(update)
    await update.message.reply_text("Em lưu SĐT rồi nhé ✓")
    await _onboard2_finish(update, ctx, uid)


async def cmd_menu(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    u = update.effective_user
    if await start_if_new(update, ctx):  # MENUGATE: chua /start thi di duong nguoi moi, khong tao dong rong
        return
    feat_pilotbug.drop_wait(ctx)                     # PILOTBUG: another command ends the wait for a bug description
    feat_hotro.drop_wait(ctx)                        # HOTRO: and the wait for a support ticket
    await feat_intake.release_pending_steps(ctx, u.id, update.effective_chat.id,
                                            keep_guided=True)
    db.get_or_create_broker(u.id, u.username, u.full_name)
    await natural_delay(update)
    await update.message.reply_text(feat_menu.menu_text(u.id),
                                    reply_markup=feat_menu.main_menu_keyboard(u.id))


async def cmd_help(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    await natural_delay(update)
    await update.message.reply_text(
        HELP_TEXT.format(pn=get_pronoun(update.effective_user.id), cmds=feat_menu.help_command_line()),
        parse_mode="HTML",
        reply_markup=_help_keyboard(),
    )


async def show_menu(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    await q.edit_message_text(feat_menu.menu_text(q.from_user.id),
                              reply_markup=feat_menu.main_menu_keyboard(q.from_user.id))


async def show_menu_button(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """Open the same main menu as /menu from the compact menu button."""
    await show_menu(update, ctx)


async def show_help(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    await natural_delay(update)
    await q.edit_message_text(
        HELP_TEXT.format(pn=get_pronoun(q.from_user.id), cmds=feat_menu.help_command_line()),
        parse_mode="HTML",
        reply_markup=_help_keyboard(),
    )


async def show_help_topic(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    topic = (q.data or "").rsplit(":", 1)[-1]
    await q.edit_message_text(
        HELP_TOPICS.get(topic, HELP_TEXT.format(pn=get_pronoun(q.from_user.id), cmds=feat_menu.help_command_line())), parse_mode="HTML",
        reply_markup=InlineKeyboardMarkup([
            [InlineKeyboardButton("⬅️ Quay lại hướng dẫn", callback_data="menu:help")],
            [InlineKeyboardButton("☰ Trang chính", callback_data="menu:back")],
        ] if topic in HELP_TOPICS else _help_keyboard().inline_keyboard))


async def on_unsupported_message(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """Acknowledge media the intake flow cannot parse; never answer groups."""
    msg = update.effective_message
    shape = describe(msg)
    kind = shape.partition(" ")[0].removeprefix("kind=")
    log.info("intake %s uid=%s %s", kind, update.effective_user.id, shape)
    chat = getattr(update, "effective_chat", None)
    if not chat or getattr(chat, "type", None) != "private":
        return
    if await feat_intake.on_album_video(update, ctx):
        return
    if getattr(msg, "video", None) and update.message is msg:
        # A lone video, like an album video (owner popup 07/11): its caption
        # is a post on its own; the video itself is not stored.
        caption = (msg.caption or "").strip()
        if caption:
            await msg.reply_text(feat_intake.ALBUM_VIDEO_NOTE)
            await on_text(update, ctx, text_override=caption)
        else:
            await msg.reply_text(LONE_VIDEO_NOTE,
                                 reply_markup=menu_button_keyboard())
        return
    await update.effective_message.reply_text(
        "Em hiểu chữ và ảnh ạ. Gửi chữ hoặc ảnh để em xử lý nhé.",
        reply_markup=menu_button_keyboard(),
    )


LONE_VIDEO_NOTE = "🎬 Video em chưa lưu được ạ. Gửi ảnh giúp em nhé, em cần ảnh để lưu tin."


async def show_profile(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    await natural_delay(update)
    uid = q.from_user.id
    pn = get_pronoun(uid)
    await q.edit_message_text(
        profile_score_text(uid, pn),
        parse_mode="HTML",
        reply_markup=InlineKeyboardMarkup([[
            InlineKeyboardButton("☰ Trang chính", callback_data="menu:back")]]),
    )


# ---------------------------------------------------------------- onboarding & contacts

def _pronoun_kb():
    return InlineKeyboardMarkup([[
        InlineKeyboardButton("Anh", callback_data="onboard:pronoun:anh"),
        InlineKeyboardButton("Chị", callback_data="onboard:pronoun:chi"),
    ]])


def _dname_kb():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("Dùng tên Telegram",
                              callback_data="onboard:dname:tg")],
        [InlineKeyboardButton("Tên khác",
                              callback_data="onboard:dname:custom")],
    ])


def _dname_question(pn, broker):
    broker = broker or {}
    username = broker.get("username")
    uname = f"@{username}" if username else (
        broker.get("display_name") or broker.get("name") or "").strip()
    if not uname:
        return f"Em gọi {pn} bằng tên Telegram nhé, hay {pn} muốn tên khác?"
    return (f"Em gọi {pn} bằng tên Telegram ({uname}) nhé, "
            f"hay {pn} muốn tên khác?")


async def _onboard_ask_pronoun_msg(update: Update,
                                   ctx: ContextTypes.DEFAULT_TYPE):
    """Pronoun question via a normal message (from /start or typed flow)."""
    from core.broker_lang import broker_lang
    if broker_lang(update.effective_user.id) == "en":      # no pronoun step in English: ask the name
        uid = update.effective_user.id
        ctx.user_data["onboarding"] = {"step": "dname"}
        await asyncio.sleep(0.8)
        ctx.user_data["pending_question"] = _dname_question(get_pronoun(uid), db.get_broker(uid))
        await update.message.reply_text(ctx.user_data["pending_question"], reply_markup=_dname_kb())
        return
    ctx.user_data["onboarding"] = {"step": "pronoun"}
    await asyncio.sleep(0.8)
    question = PRONOUN_QUESTION
    ctx.user_data["pending_question"] = question
    await update.message.reply_text(
        question,
        reply_markup=_pronoun_kb())


def _looks_like_post_not_phone(text: str) -> bool:
    """True khi tin dài/nhiều chữ: bài đăng, không phải câu trả lời SĐT."""
    letters = re.sub(r"[\d\s.+\-()]", "", text or "")
    return len(letters) > 15


async def _handle_onboarding(update: Update, ctx: ContextTypes.DEFAULT_TYPE,
                             ob: dict, text: str):
    """Collect broker phone, then pronoun + display name (once each)."""
    uid = update.effective_user.id
    step = ob.get("step")

    if step == "phone":
        if text.strip().lower() in ("bỏ qua", "bo qua", "skip"):
            await _onboard_ask_pronoun_msg(update, ctx)
            return
        phones = normalize_phone(text)
        if not phones:
            await update.message.reply_text(
                f"SĐT này chưa đúng định dạng, {get_pronoun(uid)} kiểm tra lại giúp em nhé? 📱\n"
                "(10 số, VD: 0905123456)")
            return
        db.set_broker_phone(uid, phones[0])
        # Zalo defaults to phone when unset
        if not (db.get_broker(uid) or {}).get("zalo"):
            db.update_broker(uid, zalo=phones[0])
        await natural_delay(update)
        await update.message.reply_text(
            f"Em lưu SĐT rồi nhé ✓ Từ giờ tin nào em cũng tự điền SĐT này cho {get_pronoun(uid)}.")
        await _onboard_ask_pronoun_msg(update, ctx)

    elif step == "pronoun":
        t = text.strip().lower()
        if t in ("anh", "a"):
            pronoun = "anh"
        elif t in ("chị", "chi", "c"):
            pronoun = "chị"
        else:
            await update.message.reply_text(
                f"{get_pronoun(uid).capitalize()} chọn giúp em một trong hai nút bên dưới nhé 👆",
                reply_markup=_pronoun_kb())
            return
        db.update_broker(uid, pronoun=pronoun)
        ctx.user_data["onboarding"] = {"step": "dname"}
        broker = db.get_broker(uid)
        ctx.user_data["pending_question"] = _dname_question(pronoun, broker)
        await update.message.reply_text(
            ctx.user_data["pending_question"], reply_markup=_dname_kb())

    elif step == "dname":
        # typed directly (without tapping the buttons) = custom name
        name = text.strip()[:50]
        await _onboard_finish_name(update, ctx, uid, name, via_callback=False)


async def _onboard_finish_name(update_or_q, ctx, uid, name, via_callback):
    broker = db.get_broker(uid) or {}
    pn = get_pronoun(uid, broker)
    if name:
        db.update_broker(uid, display_name=name)
        greet = f"Dạ, từ giờ em gọi {pn} là {name} nhé 😊"
    else:
        greet = f"Dạ ok {pn} 😊"
    ctx.user_data.pop("onboarding", None)
    ctx.user_data.pop("pending_question", None)
    ctx.user_data.pop("pending_reask", None)
    ctx.user_data.pop("pending_reask_uid", None)
    text = f"{greet} {pn.capitalize()} cần hỗ trợ gì cứ nhắn em nhé."
    if via_callback:
        await update_or_q.edit_message_text(text, reply_markup=menu_button_keyboard())
    else:
        await natural_delay(update_or_q)
        await update_or_q.message.reply_text(text, reply_markup=menu_button_keyboard())
    # K5: a draft kept while a never-/start-ed sender onboarded comes back now.
    await feat_intake.resume_after_onboarding(ctx, uid)


async def onboard_skip_phone(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    uid = q.from_user.id
    from core.broker_lang import broker_lang
    if broker_lang(uid) == "en":
        ctx.user_data["onboarding"] = {"step": "dname"}
        ctx.user_data["pending_question"] = _dname_question(get_pronoun(uid), db.get_broker(uid))
        await q.edit_message_text(f"Dạ ok {get_pronoun(uid)}, để sau cũng được ạ 😊\n\n" + ctx.user_data["pending_question"],
                                  reply_markup=_dname_kb())
        return
    ctx.user_data["onboarding"] = {"step": "pronoun"}
    question = PRONOUN_QUESTION
    ctx.user_data["pending_question"] = question
    await q.edit_message_text(
            f"Dạ ok {get_pronoun(uid)}, để sau cũng được ạ 😊\n\n{question}",
        reply_markup=_pronoun_kb())


async def onboard_pronoun_cb(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    uid = q.from_user.id
    pronoun = "chị" if q.data.rsplit(":", 1)[-1] == "chi" else "anh"
    db.update_broker(uid, pronoun=pronoun)
    ctx.user_data["onboarding"] = {"step": "dname"}
    broker = db.get_broker(uid)
    ctx.user_data["pending_question"] = _dname_question(pronoun, broker)
    await q.edit_message_text(
        ctx.user_data["pending_question"], reply_markup=_dname_kb())


async def onboard_dname_cb(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    uid = q.from_user.id
    choice = q.data.rsplit(":", 1)[-1]  # tg | custom
    broker = db.get_broker(uid) or {}
    pn = get_pronoun(uid, broker)
    if choice == "tg":
        username = broker.get("username")
        dname = f"@{username}" if username else (broker.get("display_name") or "")
        await _onboard_finish_name(q, ctx, uid, dname, via_callback=True)
    else:
        ctx.user_data["onboarding"] = {"step": "dname"}
        ctx.user_data["pending_question"] = f"Vậy {pn} muốn em gọi là gì ạ?"
        await q.edit_message_text(ctx.user_data["pending_question"])


def _contacts_text(broker: dict) -> str:
    import html as _html
    name = _html.escape(broker.get("name") or "—")
    phone = _html.escape(broker.get("phone") or "—")
    zalo_raw = broker.get("zalo")
    if zalo_raw:
        zalo = _html.escape(zalo_raw)
        zalo_note = ""
    elif broker.get("phone"):
        zalo = _html.escape(broker.get("phone"))
        zalo_note = " (giống SĐT)"
    else:
        zalo = "—"
        zalo_note = ""
    fb = _html.escape(broker.get("facebook") or "—")
    pn = get_pronoun(broker.get("user_id"), broker).upper()
    return (
        f"📇 <b>THÔNG TIN CỦA {pn}</b>\n\n"
        f"👤 Tên: {name}\n"
        f"📱 SĐT: {phone}\n"
        f"💬 Zalo: {zalo}{zalo_note}\n"
        f"📘 Facebook: {fb}\n"
        f"{_contacts_public_line(broker)}\n\n"
        "Bấm vào từng mục để sửa nhé 👇"
    )


def _contacts_public_line(broker: dict) -> str:
    """CONTACTSET 29/11: one line saying which buttons a client sees on the share page; the full screen is the mini app's
    Cài đặt › Thông tin liên hệ (bot = mini app: same db.broker_contacts, no second copy of the rule)."""
    from db import broker_contacts
    names = ["Gọi"] if broker.get("phone") else []
    names += [c["label"] for c in broker_contacts.public_channels(broker)]
    return "Kênh liên hệ hiển thị: " + (" · ".join(names) if names else "Chưa có kênh liên hệ")


def _contacts_kb() -> InlineKeyboardMarkup:
    from telegram import WebAppInfo
    from core.utils import webapp_url
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("Cài đặt kênh liên hệ",
                              web_app=WebAppInfo(url=webapp_url("/settings/contacts")))],
        [InlineKeyboardButton("👤 Sửa tên", callback_data="contact:edit:name")],
        [InlineKeyboardButton("📱 Sửa SĐT", callback_data="contact:edit:phone")],
        [InlineKeyboardButton("💬 Sửa Zalo", callback_data="contact:edit:zalo")],
        [InlineKeyboardButton("📘 Sửa Facebook", callback_data="contact:edit:facebook")],
        [InlineKeyboardButton("☰ Trang chính", callback_data="menu:back")],
    ])


async def cmd_contacts(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    u = update.effective_user
    if await start_if_new(update, ctx):  # MENUGATE
        return
    broker = db.get_or_create_broker(u.id, u.username, u.full_name)
    await natural_delay(update)
    await update.message.reply_text(
        _contacts_text(broker),
        parse_mode="HTML",
        reply_markup=_contacts_kb(),
    )


async def cmd_phone(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """Quick phone change (shortcut; full profile lives in /contacts)."""
    u = update.effective_user
    if await start_if_new(update, ctx):  # MENUGATE
        return
    broker = db.get_or_create_broker(u.id, u.username, u.full_name)
    ctx.user_data["editing_contact"] = "phone"
    await natural_delay(update)
    if broker.get("phone"):
        question = f"SĐT hiện tại của {get_pronoun(u.id)} là {broker['phone']}. {get_pronoun(u.id).capitalize()} muốn đổi thành số nào ạ? 📱"
    else:
        question = f"{get_pronoun(u.id).capitalize()} chưa có SĐT nào. {get_pronoun(u.id).capitalize()} cho em xin SĐT nhé? 📱"
    ctx.user_data["pending_question"] = question
    await update.message.reply_text(question)


async def contact_edit_prompt(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    field = q.data.rsplit(":", 1)[-1]
    prompts = {
        "name": f"{get_pronoun(q.from_user.id).capitalize()} muốn đổi tên thành gì ạ?",
        "phone": f"SĐT mới của {get_pronoun(q.from_user.id)} là số nào ạ? 📱",
        "zalo": f"Số Zalo mới của {get_pronoun(q.from_user.id)} là gì ạ?\n(Gõ “xóa” để Zalo dùng lại SĐT)",
        "facebook": f"{get_pronoun(q.from_user.id).capitalize()} gửi link Facebook hoặc tên FB giúp em nhé? 📘",
    }
    ctx.user_data["editing_contact"] = field
    question = prompts.get(field, f"{get_pronoun(q.from_user.id).capitalize()} nhập giá trị mới nhé?")
    ctx.user_data["pending_question"] = question
    await q.edit_message_text(question)


async def _handle_contact_edit(update: Update, ctx: ContextTypes.DEFAULT_TYPE,
                               field: str, text: str):
    uid = update.effective_user.id
    text = (text or "").strip()
    if field not in {"phone", "zalo", "name", "facebook", "pronoun"}:
        ctx.user_data.pop("editing_contact", None)
        ctx.user_data.pop("pending_question", None)
        ctx.user_data.pop("pending_reask", None)
        ctx.user_data.pop("pending_reask_uid", None)
        return
    try:
        db.brokers.update_broker_contact(uid, field, text)
    except db.FieldError as exc:
        await update.message.reply_text(db.brokers.contact_refusal_text(field, exc.reason, uid))
        return
    broker = db.get_broker(uid) or {}
    if field == "phone":
        done = f"Đã cập nhật số điện thoại thành {broker.get('phone')}. ✓"
    elif field == "zalo":
        done = "Đã cập nhật Zalo theo số điện thoại. ✓" if broker.get("zalo") is None else f"Đã cập nhật Zalo thành {broker.get('zalo')}. ✓"
    elif field == "name":
        done = f"Đã cập nhật tên thành {broker.get('name')}. ✓"
    else:
        done = "Đã cập nhật Facebook ✓"

    ctx.user_data.pop("editing_contact", None)
    ctx.user_data.pop("pending_question", None)
    ctx.user_data.pop("pending_reask", None)
    ctx.user_data.pop("pending_reask_uid", None)
    broker = db.get_broker(uid)
    await natural_delay(update)
    await update.message.reply_text(done)
    await update.message.reply_text(
        _contacts_text(broker),
        parse_mode="HTML",
        reply_markup=_contacts_kb(),
    )


# ---------------------------------------------------------------- intake

def _intake_timestamp(value):
    if value is None:
        return None
    try:
        return float(value.timestamp())
    except AttributeError:
        try:
            return float(value)
        except (TypeError, ValueError):
            return None


def _text_intake_door(ctx, uid, msg, forward_source):
    if forward_source:
        return "forward_text"
    replied = getattr(msg, "reply_to_message", None)
    chat_id = getattr(getattr(msg, "chat", None), "id", None)
    if replied and db.get_summary_card_link(uid, chat_id, getattr(replied, "message_id", None)):
        return "supplement"
    if ctx.user_data.get(_cc.CK()):
        return "card_correction"
    if ctx.user_data.get("awaiting"):
        return "awaiting"
    if ctx.user_data.get("guided"):
        return "guided"
    if any(ctx.user_data.get(key) for key in (
            "editing_post", "editing", "adding_client", "adding_note",
            "editing_client", "editing_deal", "adding_deal", "refresh_discount",
            "adding_template", "relaying", "client_extra_req", "viewing_feedback",
            "send2client", "adding_photos", "photo_delete")):
        return "other_flow"
    return "basket"


def _record_text_intake(update, ctx, uid, text, forward_source):
    msg = update.message
    replied = getattr(msg, "reply_to_message", None)
    replied_user = getattr(replied, "from_user", None)
    return db.record_intake_event(
        broker_id=uid,
        chat_id=getattr(getattr(msg, "chat", None), "id", None),
        update_id=getattr(update, "update_id", None),
        message_id=getattr(msg, "message_id", None),
        kind="text",
        tg_date=_intake_timestamp(getattr(msg, "date", None)),
        text=text,
        forward_source=forward_source,
        forward_origin_ts=forward_origin_ts(msg),
        reply_to_message_id=getattr(replied, "message_id", None),
        reply_to_is_bot=bool(replied_user and (
            getattr(replied_user, "is_bot", False)
            or getattr(replied_user, "id", None) == 0)),
        door=_text_intake_door(ctx, uid, msg, forward_source),
    )


_INTAKE_CALLBACK_PREFIXES = (
    "paste:", "bridgejoin:", "dup:", "imgdup:", "cfm:save:", "cfm:edit:", "cfm:drop:", "cfm:dropyes:", "cfm:dropno:",
    "cfm:area:", "cfm:area_keep:", "cfm:area0:", "cfm:area1:",
    "cfm:area2:", "cfm:area3:", "cfm:area4:", "cfm:add_hl:",
    "cfm:hl_done:", "savedskip:", "b70:",
)
_INTAKE_CALLBACK_EXACT = {
    "buf:done", "buf:more", "stray:yes", "stray:new",
    "batch:done", "batch:more", "drafts:resume",
}


def _is_intake_callback(data):
    return (data in _INTAKE_CALLBACK_EXACT
            or data.startswith(_INTAKE_CALLBACK_PREFIXES)
            or data.startswith("stray:yes:")
            or data.startswith("stray:new:"))

DUPLICATE_TEXT_NOTICE = "Tin này em nhận rồi ạ."
_duplicate_notice_at = {}     # uid -> ts: at most one line a minute


async def _tell_duplicate_text(update, uid):
    """SILENCE B3: a repeated update (Telegram resend, double tap) used to return without a word."""
    now = time.time()
    if now - _duplicate_notice_at.get(uid, 0) < 60:
        return
    _duplicate_notice_at[uid] = now
    try:
        await update.message.reply_text(DUPLICATE_TEXT_NOTICE)
    except Exception:
        log.info("duplicate notice failed uid=%s", uid, exc_info=True)


# WAFIX3: awaited fields whose answer is free text (a rented-looking sentence may be the answer)
_FREE_TEXT_AWAIT = frozenset({"description", "notes", "note", "highlights", "requirements"})


@_cc.in_update_channel   # CHANNELQ: typed steps + basket of the channel typed in
async def on_text(update: Update, ctx: ContextTypes.DEFAULT_TYPE,
                  text_override=None):
    await react_heart(update.message)
    uid = update.effective_user.id
    # text_override: the caption of a lone video (owner popup 07/11).
    text = (text_override if text_override is not None
            else update.message.text or "")
    log.info("intake text uid=%s %s", uid, describe(update.message))
    # Text leaves the explicit mini-app photo handoff before normal routing.
    if ctx.user_data.get("web_photo_target"):
        await feat_intake._disarm_web_photo_target(ctx, uid)

    # ASKQ replies are matched from persisted Telegram message ids, never memory.
    if text_override is None and await feat_askq.on_text(update, ctx, text):
        return
    if text_override is None and await feat_share_questions.on_text(update, ctx, text):    # SASKQ: question from a /s/ link
        return

    # 0-. anti-spam: muted or banned users are blocked entirely
    # HOTRO: waiting for a support ticket's text (also for a banned account: its one open door).
    if text_override is None and await feat_hotro.on_text_wait(update, ctx, text):
        return
    refusal = listing_rules.listing_create_gate(uid, source="bot")
    if refusal and refusal["kind"] == "banned" and not is_support_exempt(update, ctx):
        await update.message.reply_text(refusal["text_vi"], reply_markup=feat_hotro.ban_markup())   # S14 + «Hỗ trợ»
        return

    # PILOTBUG: waiting for a bug description (/baoloi) or a typed feedback answer: this text is that, not a post.
    if text_override is None and await feat_pilotbug.on_text_wait(update, ctx, text):
        return

    # PENDSKIP (spec 3.4): «để sau» typed while a question waits = the «⏭ Để sau» button
    if pending_ask.is_skip_word(text) and await pending_ask.skip_typed(update, ctx):
        return

    # 0. onboarding (phone/name collection) takes priority
    ob = ctx.user_data.get("onboarding")
    if ob and _looks_like_post_not_phone(text):
        # Đi thử 16/11: bài dán đầu tiên bị lấy làm "SĐT" rồi bỏ. Đây là bài
        # đăng, không phải câu trả lời đang chờ: giữ bước và hỏi lại sau khi xử lý bài.
        feat_intake.mark_pending_reask(ctx, uid)
        ob = None
    if ob:
        await _handle_onboarding(update, ctx, ob, text)
        return

    # 0a. simplified onboarding for new brokers (3 steps)
    ob2 = ctx.user_data.get("onboarding2")
    if ob2 and ob2.get("step") == "phone" and _looks_like_post_not_phone(text):
        # PENDSKIP Q1b: như đường onboarding ở trên, giữ bước SĐT và hỏi lại sau thẻ (trước đây xoá im lặng)
        feat_intake.mark_pending_reask(ctx, uid)
        ob2 = None
    if ob2:
        await _handle_onboarding2(update, ctx, ob2, text)
        return

    # 0b. editing a contact field via /contacts or /phone
    ec = ctx.user_data.get("editing_contact")
    if ec and _looks_like_post_not_phone(text):
        feat_intake.mark_pending_reask(ctx, uid)
        ec = None
    if ec:
        await _handle_contact_edit(update, ctx, ec, text)
        return

    fwd_here = get_forward_source(update.message)
    if config.INTAKE_EVENTS:
        event_id = _record_text_intake(update, ctx, uid, text, fwd_here)
        if event_id is None:
            await _tell_duplicate_text(update, uid)   # SILENCE B3
            return

    # A summary card whose draft was deleted must not swallow this text.
    await feat_intake.drop_stale_confirming(
        ctx, update.effective_chat.id, uid)

    # PENDSKIP lượt 3 (Khanh 04/12): typed right after the C1 reask of a missing-field question, or quoting it,
    # the value goes to the OLD home (Telegram and Zalo/WA alike: before the bridge's forward route).
    if text_override is None and await pending_ask.answer_typed(update, ctx, uid, text):
        return

    # 0b2. Forwarded text has its own durable pairing route and bypasses
    # unrelated typed-answer states (confirming/awaiting/guided).
    # WAFIX4 (6): feedback typed over the Zalo/WA bridge while "Nhập feedback" waits is that feedback,
    # as typed on Telegram (1b9 below), not a forwarded post.  A full post still goes to intake.
    if (fwd_here in ("Zalo", "WhatsApp") and ctx.user_data.get("viewing_feedback")
            and not listing_rules.post_is_full_post(text)):
        await feat_viewings._handle_viewing_feedback(
            update, ctx, ctx.user_data["viewing_feedback"], text)
        return
    if fwd_here:
        log.info("intake route uid=%s action=forward_text", uid)
        await feat_intake.handle_forward_text(
            update, ctx, uid, text, fwd_here)
        return
    log.info("intake route uid=%s action=route", uid)

    sibling = ctx.user_data.get("same_post_sibling")
    if sibling and listing_rules.post_is_full_post(text):
        # PENDSKIP Q5b: a pasted post is not the unit/floor answer; the question is asked again after its card
        sibling = None
    if sibling:
        await feat_intake.handle_same_post_sibling_answer(
            update, ctx, sibling, text)
        return

    # 0b3. editing a saved FB post? typed text = the edited version.
    ep = ctx.user_data.get("editing_post")
    if ep:
        await feat_write.handle_edit_post(update, ctx, ep, text)
        return

    # EDITREPLY (Khanh 29/11): right after "Anh muốn sửa gì?" (edit picker, 10 minutes) typed text
    # is the change for THAT listing, never a renter request / new post. A field prompt tapped
    # after the picker ("editing") answers first; a long pasted post is not an edit reply.
    # L3FIX2 (GROUPINTAKE x EDITREPLY): a post relayed from a group is never the answer to
    # "muốn sửa gì?" — only text typed in the private chat is; the group post goes to intake.
    from core import group_intake
    pick = (None if ctx.user_data.get("editing") or group_intake.is_relayed()
            else edit_pick.live(ctx))
    if pick and edit_pick.is_post_sized(text):
        edit_pick.disarm(ctx)
        pick = None
    if pick and await edit_pick.handle_text(update, ctx, pick, text):
        return

    # A newly started client flow wins over any stale listing prompt.  Client
    # entry points clear stale steps as well; this is the router backstop.
    if ctx.user_data.get("active_text_flow") == "clients":
        addc = ctx.user_data.get("adding_client")
        if addc:
            await feat_clients._handle_add_client(update, ctx, addc, text)
            return
        addn = ctx.user_data.get("adding_note")
        if addn:
            await feat_clients._handle_add_note(update, ctx, addn, text)
            return
        ced = ctx.user_data.get("editing_client")
        if ced:
            await feat_clients._handle_edit_client(update, ctx, ced, text)
            return
        er = ctx.user_data.get("client_extra_req")
        if er:
            # FIX3 (28/11, theo RENTGATE 16/11): "căn … đã thuê" gõ lúc đang chờ yêu cầu thêm của
            # khách là câu báo đã thuê, không nối vào yêu cầu khách; ô chờ giữ nguyên.
            if text_override is None:
                from listings import feat_rented_msg
                if await feat_rented_msg.handle_notice(update, uid, text):
                    return
            await feat_clients._handle_extra_req(update, ctx, er, text)
            return

    # A swipe-reply to this broker's intake summary supplements exactly the
    # listing represented by that card, even after in-memory state is lost.
    replied = getattr(update.message, "reply_to_message", None)
    replied_user = getattr(replied, "from_user", None)
    reply_is_bot = bool(replied_user and (
        getattr(replied_user, "is_bot", False)
        or getattr(replied_user, "id", None) == 0))
    reply_chat = (getattr(update, "effective_chat", None)
                  or getattr(update.message, "chat", None))
    reply_chat_id = (getattr(reply_chat, "id", None)
                     or getattr(update.message, "chat_id", None))
    card_link = (db.get_summary_card_link(
        uid, reply_chat_id, getattr(replied, "message_id", None))
        if replied is not None and reply_chat_id is not None else None)
    if card_link and await feat_intake.handle_summary_card_supplement(
            update, ctx, card_link["listing_id"], text):
        return
    # Text typed as a reply to "ghép ảnh này vào bài nào" is not a new post:
    # the photos stay held until the broker taps one of the choices.
    if reply_is_bot and feat_intake.is_photo_choice_question(
            getattr(replied, "text", None)):
        await update.message.reply_text(feat_intake.photo_choice_nudge(uid))
        return

    # H7-3-11 (Khanh 20/11): photos waiting one window for a kept post.  A NEW post typed inside it is handled below
    # (ask which post owns the photos); any other text (a short "giá 8tr", a correction) closes the window first:
    # the photos attach to the kept post as before and the text then acts on its card.
    _held = _buffers.get(uid)
    if (text_override is None and _held and _held.get("late_target") and not _held.get("texts")
            and paste_drafts.intake_route(text, photo_context=True)[0] != "new_post"):
        _buffers.pop(uid, None)
        await feat_intake._flush_late_photos(uid, _held, ctx)

    # Listing intake routing is shared with every photo/caption door. Keep
    # unrelated text workflows ahead of it: their words are not intake units.
    unrelated_flow = any(ctx.user_data.get(key) for key in (
        "editing_post", "editing", "adding_client", "adding_note",
        "editing_client", "editing_deal", "adding_deal", "refresh_discount",
        "adding_template", "relaying", "client_extra_req", "viewing_feedback",
        "send2client", "adding_photos", "photo_delete",
    ))
    photo_first = None
    if not unrelated_flow:
        confirming = ctx.user_data.get(_cc.CK())
        awaiting = ctx.user_data.get("awaiting")
        guided = ctx.user_data.get("guided")
        buf = _buffers.get(uid)
        basket_texts = list((buf or {}).get("texts") or [])
        basket_photos = list((buf or {}).get("photos") or [])
        existing_units = ([{
            "text": "\n".join(basket_texts),
            "photos": basket_photos,
        }] if basket_texts else [])
        if confirming and confirming.get("listing_id"):
            pending_row = db.get_listing(confirming["listing_id"])
            if pending_row:
                existing_units.append({
                    "id": pending_row["id"],
                    "text": pending_row.get("raw_text") or "",
                    "photos": pending_row.get("photo_file_ids") or [],
                    "created_at": pending_row.get("created_at"),
                    "same_unit": True,
                })
        photo_first = db.photo_first_text_route(uid)
        basket_mode = ("full" if basket_texts and basket_photos else
                       "text" if basket_texts else
                       "photo" if basket_photos else None)
        field_answer = bool(awaiting or (confirming and (
            confirming.get("awaiting_area")
            or confirming.get("awaiting_highlights"))))
        route_context = {
            "pending_listing": bool(confirming),
            "field_answer": field_answer,
            "highlights_stage": bool(
                confirming and confirming.get("awaiting_highlights")),
            "field_name": ((awaiting or {}).get("field")
                           if awaiting else None),
            "guided": bool(guided),
            "guided_photo_step": bool(guided and
                feat_intake.GUIDED_STEPS[guided["step"]] == "photos"),
            "basket_open": bool(buf and not buf.get("guided")),
            "basket_mode": basket_mode,
            "basket_texts": basket_texts,
            "basket_photos": basket_photos,
            "persisted_photo_waiting": photo_first.get("kind") != "none",
            # Only the plain text+photo basket (S04) owns a short query as
            # more caption text.  A basket parked behind a pending listing
            # must not hide the pending flow's search escape.
            "allow_search": (not guided and (
                basket_mode != "full" or bool(confirming or awaiting))),
            "accept_context": bool(confirming or awaiting or guided
                                   or basket_mode in ("full", "photo")),
            "photo_file_ids": [],
            "existing_units": existing_units,
            "album_receipt_reply": bool(
                reply_is_bot and buf and buf.get("album")),
        }
        # RENTEDMSG: a typed "my home is rented" notice is not a post; keep the old path
        # only while the bot asked a direct question (field answer, guided step).
        # RENTGATE (Khanh 16/11): a waiting photo (kept up to 5 days) or an open basket no
        # longer swallows the notice as its description; read_notice already refuses any
        # text with price / area / phone, and the basket or photo stays as it was.
        # BWFIX3 (28/11): the web-form wait is not a direct question; a notice typed while a draft
        # waits for the form goes to the rented path, not to "Em chưa đọc ra mục nào".
        form_wait = bool(awaiting and awaiting.get("field") == "web_required_fields")
        asked_now = bool((awaiting and not form_wait) or (confirming and (
            confirming.get("awaiting_area") or confirming.get("awaiting_highlights"))))
        # WAFIX3 (02/12): a typed "căn X đã cho thuê" is never the answer to a choice / number question
        # (months, bedrooms...): read_notice already refuses price/area/phone, so it goes to the rented path.
        if (asked_now and text_override is None and not guided and awaiting and not form_wait
                and (awaiting.get("field") or "") not in _FREE_TEXT_AWAIT
                and rented_notice.read_notice(text, broker_id=uid)):
            asked_now = False
        if text_override is None and not (asked_now or guided):
            from listings import feat_rented_msg
            if await feat_rented_msg.handle_notice(update, uid, text):
                return
        if text_override is None and await _offtopic_beside_post(
                update, ctx, uid, text, buf=buf, confirming=confirming, photo_first=photo_first,
                answering=bool((awaiting and awaiting.get("field") != "web_required_fields") or guided
                               or (confirming and (confirming.get("awaiting_area")
                                                   or confirming.get("awaiting_highlights")))),
                waiting_form=bool(awaiting and awaiting.get("field") == "web_required_fields")):
            return
        if (text_override is None and buf and buf.get("late_target") and not buf.get("texts")
                and not (awaiting or guided or field_answer)
                and paste_drafts.intake_route(text, photo_context=True)[0] == "new_post"
                and await feat_intake.ask_late_photo_choice(update, ctx, uid, text, buf)):
            return
        # FIX5 (Khanh 29/11): photos sent first without text are held quietly; the post text of the same broker
        # within 5 minutes takes them, as one photo + caption post.
        if (text_override is None and not (awaiting or guided or field_answer)
                and not (buf and buf.get("texts"))
                and feat_intake.quiet_text_takes_photos(ctx, uid, text)
                and await feat_intake.join_quiet_photos(update, ctx, uid, text)):
            return
        # Khanh 01/12: photos that went into the latest post <= 2 minutes ago move to the post of ANOTHER home.
        if (text_override is None and not (awaiting or guided or field_answer)
                and not (buf and buf.get("texts"))
                and feat_intake.moved_text_takes_photos(ctx, uid, text)
                and await feat_intake.move_recent_photos(update, ctx, uid, text)):
            return
        # PHOTOFIX7 A(2): photos waiting in an open "Ảnh này cho tin X phải không?" question go with the next post
        # of another home (price + other street/building, or a full post); a price fix keeps the question.
        if (text_override is None and not (awaiting or guided or field_answer)
                and not (buf and buf.get("texts"))
                and feat_intake.stray_text_takes_photos(uid, text)
                and await feat_intake.join_stray_photos(update, ctx, uid, text)):
            return
        # FBLINK 12/12: a message that is only a Facebook link (no listing words) is never opened or sent to the AI;
        # the broker is asked to paste the post text (intake/fb_link.py).
        if (not (awaiting or guided or field_answer)
                and await fb_link.handle(update, uid, text)):
            return
        route_action, route_reason = paste_drafts.route_intake(
            text, uid, route_context, forwarded=False, has_photos=False)
        if route_action in ("join", "new_post"):
            _intake_refused_at.pop(uid, None)

        if (buf and not buf.get("guided")
                and route_action in ("refuse", "renter_request", "new_post")):
            if (route_action in ("refuse", "renter_request")
                    and basket_mode == "photo"):
                if _buffers.get(uid) is buf:
                    _buffers.pop(uid, None)
            else:
                await feat_intake._detach_and_flush_buffer(uid, buf, ctx)
            buf = None

        if route_action == "search":
            if not feat_premium.requires_tier(uid, "natural_query"):
                await natural_delay(update)
                await feat_premium.send_gate(update, "natural_query", uid)
            else:
                await feat_listings._handle_query(update, ctx, uid, text)
            return
        if route_action == "repeat":
            await feat_intake.send_repeat_received(update, ctx, uid)
            return
        if route_action in ("duplicate_ask", "same_post"):
            await feat_intake.hold_duplicate_intake(
                update, ctx, uid, text, [], route_reason)
            return
        if route_action == "same_post_waiting":
            await feat_intake.send_same_post_waiting(
                update, ctx, uid, route_reason)
            return
        if route_action == "fixask":
            await feat_intake.send_intake_fix_question(
                update, ctx, uid, text, confirming=confirming, buffer=buf)
            return
        if route_action == "pending_correction":
            await feat_intake._handle_confirm_correction(
                update, ctx, confirming, text)
            return
        if route_action == "renter_request":
            # SEC7 fix1: a hand-typed question that reads as a renter request but is off topic (tax, law) is redirected
            if (not get_forward_source(update.message)
                    and __import__("moderation.broker_offtopic", fromlist=["x"]).is_offtopic(text)):
                if await feat_intake.maybe_offtopic_redirect(update, ctx, uid, text):
                    return
            if guided:
                await feat_intake.stop_guided_for_new_intake(
                    uid, ctx, update.effective_chat.id)
            await feat_intake.send_renter_suggestion(
                update, ctx, uid, text, confirming=confirming)
            return
        if route_action == "refuse":
            if guided:
                await feat_intake.stop_guided_for_new_intake(
                    uid, ctx, update.effective_chat.id)
            if await feat_intake.maybe_offtopic_redirect(update, ctx, uid, text):
                return
            await feat_intake.send_intake_refusal(
                update, ctx, uid, text, route_reason, strike=True)
            return
        if route_action == "new_post":
            _intake_refused_at.pop(uid, None)
            if guided:
                await feat_intake.stop_guided_for_new_intake(
                    uid, ctx, update.effective_chat.id,
                    photos_follow_text=True)
                # The flow's photos are now a photo-only draft: route again.
                photo_first = None
            # A new post may queue behind a summary which is still waiting.
            # Missing-field questions, unlike summaries, are closed by it: the question stays in the
            # PENDSKIP book (db.pending_asks) and is asked again once after the new card (Khanh 04/12:
            # no "tạm gác bước nhập giá" line any more).
            ctx.user_data.pop("awaiting", None)
            ctx.user_data.pop("optional_followup", None)

    # 0b2. answering an edit-field prompt? The broker pressed Sửa -> field
    # AFTER any summary/missing-field question was shown, so the typed value
    # answers the edit prompt first. Checked before confirming/awaiting but
    # those states are left untouched (form/draft progress is not lost); a
    # new pasted post makes _handle_edit_answer return False and falls through.
    editing = ctx.user_data.get("editing")
    if editing:
        handled = await feat_listings._handle_edit_answer(update, ctx, editing, text)
        if handled is not False:
            return

    # 0c. confirming a draft summary? typed text = correction (or "đúng rồi")
    confirming = ctx.user_data.get(_cc.CK())
    awaiting = ctx.user_data.get("awaiting")
    if confirming and not awaiting:
        await feat_intake._handle_confirm_correction(update, ctx, confirming, text)
        return

    # 1. answering a missing-field question?
    if awaiting:
        handled = await feat_intake._handle_answer(update, ctx, awaiting, text)
        if handled is not False:
            return
    if confirming:
        await feat_intake._handle_confirm_correction(update, ctx, confirming, text)
        return

    # 1b2. adding a new client step-by-step?
    addc = ctx.user_data.get("adding_client")
    if addc:
        await feat_clients._handle_add_client(update, ctx, addc, text)
        return

    # 1b3. adding a note to a client?
    addn = ctx.user_data.get("adding_note")
    if addn:
        await feat_clients._handle_add_note(update, ctx, addn, text)
        return

    # 1b4. editing a client field?
    ced = ctx.user_data.get("editing_client")
    if ced:
        await feat_clients._handle_edit_client(update, ctx, ced, text)
        return

    # 1b5. entering a deal commission?
    editing_deal = ctx.user_data.get("editing_deal")
    if editing_deal:
        if await feat_deals._handle_edit_deal(update, ctx, editing_deal, text):
            return

    ad = ctx.user_data.get("adding_deal")
    if ad:
        # False = not a commission answer; the step was released and the
        # message continues through normal routing below.
        if await feat_deals._handle_add_deal(update, ctx, ad, text):
            return

    # 1b6. entering a new price for an old-listing refresh?
    rd = ctx.user_data.get("refresh_discount")
    if rd:
        await feat_refresh._handle_refresh_discount(update, ctx, rd, text)
        return

    # 1b7. adding a custom message template?
    at = ctx.user_data.get("adding_template")
    if at:
        await feat_templates._handle_add_template(update, ctx, at, text)
        return

    # 1b8. relaying a message to another broker (cross-broker match)?
    rl = ctx.user_data.get("relaying")
    if rl:
        await feat_match._handle_relay_message(update, ctx, rl, text)
        return

    # 1b8b. typing extra requirements for a client (after paste confirm)?
    er = ctx.user_data.get("client_extra_req")
    if er:
        await feat_clients._handle_extra_req(update, ctx, er, text)
        return

    # 1b9. entering post-viewing feedback?
    vf = ctx.user_data.get("viewing_feedback")
    if vf:
        await feat_viewings._handle_viewing_feedback(update, ctx, vf, text)
        return

    # 1b9b. entering viewing datetime after client chose a listing?
    s2c = ctx.user_data.get("send2client")
    if s2c and s2c.get("awaiting_dt"):
        if await feat_sendclient.handle_s2c_datetime(update, ctx, s2c, text):
            return

    # 1b10. guided listing intake? (False during photo step -> buffer routing)
    gd = ctx.user_data.get("guided")
    if gd:
        if await feat_intake.handle_guided_text(update, ctx, gd, text):
            return

    # 1c. adding photos to a listing? text is not expected here
    if ctx.user_data.get("adding_photos"):
        await update.message.reply_text(
            f"{get_pronoun(uid).capitalize()} gửi ảnh giúp em nhé 📥 (hoặc gõ /huy để hủy)")
        return

    # 1d. choosing photos to delete by number?
    pd = ctx.user_data.get("photo_delete")
    if pd:
        await feat_listings._handle_photo_delete_answer(update, ctx, pd, text)
        return

    # 2. part of an active collection buffer? (manual input only; forwarded
    # text is handled by its durable pairing route at 0b2)
    buf = _buffers.get(uid)
    if buf and buf.get("guided"):
        # Guided photo step: its buffer only collects photos ("Đủ rồi"
        # keeps buf["photos"] and nothing else), so text put there would
        # silently vanish. The user has one buffer slot, so the text cannot
        # start a second listing either -- say so instead of eating it.
        await update.message.reply_text(
            f"Bước này em chỉ nhận ảnh 📸 {get_pronoun(uid).capitalize()} gửi ảnh, hoặc bấm "
            "“Không có ảnh, tiếp tục”. Nếu muốn nhập một tin khác thì gõ "
            "/huy rồi gửi lại tin đó giúp em nhé.")
        return
    if buf and db.should_keep_text_buffer_before_next_text(
            buf.get("texts"), buf.get("photos"),
            guided=buf.get("guided", False)):
        if _buffers.get(uid) is buf:
            _buffers.pop(uid, None)
        await feat_intake._keep_and_tell(uid, buf, ctx)
        buf = None
    if (buf and buf.get("photos") and not buf.get("texts")
            and await _offtopic_beside_photos(update, ctx, uid, text)):
        return
    if buf:
        action, reason = paste_drafts.next_post_action(
            buf.get("texts"), buf.get("photos"), text,
            guided=buf.get("guided", False),
            album_receipt_reply=bool(
                reply_is_bot and buf.get("album")))
        if action != "join":
            if _buffers.get(uid) is buf:
                _buffers.pop(uid, None)
            await feat_intake._process_buffer(
                uid, buf, ctx,
                check_rental_relevance=buf.get(
                    "check_rental_relevance", False))
            buf = None
            if action == "renter_request":
                await feat_intake.send_renter_suggestion(
                    update, ctx, uid, text)
                return
            if action == "not_rental":
                await feat_intake.send_intake_refusal(
                    update, ctx, uid, text, reason, strike=True)
                return
    if buf:
        buf["texts"].append(text)
        buf["check_rental_relevance"] = True
        buf["deadline"] = time.time() + COLLECT_WINDOW
        buf["text_at"] = time.time()
        feat_intake._wake_flush(uid, ctx, buf)
        await feat_intake.tell_text_joined(ctx, update.effective_chat.id, buf)  # SILENCE A3
        return

    if photo_first is None:
        photo_first = db.photo_first_text_route(uid)
    if (photo_first.get("kind") in ("attach", "ask")
            and await _offtopic_beside_photos(update, ctx, uid, text)):
        return
    if photo_first.get("kind") == "attach":
        await feat_intake.complete_photo_first_text(
            uid, photo_first["row"], text, ctx)
        return
    if photo_first.get("kind") == "ask":
        await feat_intake.ask_old_photo_first_merge(
            uid, photo_first["row"], text, ctx,
            chat_id=update.effective_chat.id,
            reply_to_message_id=update.message.message_id)
        return

    # Verdict precedes the length/query gate: renter requests never become a
    # premium search when they are posts, and rental offers are intake even
    # if query words appear.
    intake_kind, reason = listing_parser.intake_verdict(text)

    # 4. natural-language listing query? (not a new listing) — Pro feature
    if listing_rules.search_step_applies(text, intake_kind):
        if not feat_premium.requires_tier(uid, "natural_query"):
            await natural_delay(update)
            await feat_premium.send_gate(update, "natural_query", uid)
            return
        await feat_listings._handle_query(update, ctx, uid, text)
        return

    # SEC7 2.1: a hand-typed text the intake calls "listing" or "renter request" on weak words (a question about buying, building
    # costs, legal procedure...) still goes through the off-topic check before it opens a post
    if (intake_kind in ("listing", "renter_request") and not get_forward_source(update.message)
            and __import__("moderation.broker_offtopic", fromlist=["x"]).is_offtopic(text)):
        if await feat_intake.maybe_offtopic_redirect(update, ctx, uid, text):
            return

    if intake_kind == "renter_request":
        await feat_intake.send_renter_suggestion(update, ctx, uid, text)
        return

    # 5. otherwise treat as a fresh listing
    # spam/relevance check first
    if intake_kind == "not_rental":
        if await feat_intake.maybe_offtopic_redirect(update, ctx, uid, text):
            return
        if db.refusal_opens_photo_window(text, reason):
            _intake_refused_at[uid] = time.time()
        else:
            _intake_refused_at.pop(uid, None)
        # 3rd spam submission in 1h → automatic strike
        action = (None if reason == listing_parser.JOB_REASON else
                  db.maybe_strike_for_repeated_event(uid, "spam_content"))
        await natural_delay(update)
        if action:
            await update.message.reply_text(
                db.spam_violation_message(action, "spam_content", text, uid),
                reply_markup=menu_button_keyboard(),
            )
        else:
            await update.message.reply_text(
                feat_intake.refusal_text(uid, reason),
                reply_markup=menu_button_keyboard(),
            )
        return
    # Tier-based rate limit
    refusal = listing_rules.listing_rate_limit_attempt(uid, source="bot", subject="Tin này")
    if refusal:
        await natural_delay(update)
        await update.message.reply_text(
            refusal["text_vi"],
            reply_markup=menu_button_keyboard(),
        )
        return
    _intake_refused_at.pop(uid, None)
    _buffers[uid] = {"texts": [text], "photos": [],
                     "deadline": time.time() + COLLECT_WINDOW,
                     "chat_id": update.effective_chat.id,
                     "forward_source": get_forward_source(update.message),
                     "reply_to_message_id": update.message.message_id}
    fwd = _buffers[uid]["forward_source"]
    if fwd:
        # clean channel promo footers from forwarded text
        _buffers[uid]["texts"] = [strip_forward_noise(text)]
    _buffers[uid]["text_at"] = time.time()
    if album_collecting(uid):
        # Album first, text while it is still collecting (RID50 run 2, owner
        # 6/11): acknowledge the photos now and let the album close the basket
        # 2 s after this text instead of 5 s after the album.
        _buffers[uid]["text_during_album"] = True
        await feat_intake.ack_text_during_album(
            uid, _buffers[uid], ctx, update.effective_chat.id)
    else:
        receipt = await update.message.reply_text(
            feat_intake.reading_receipt_text(uid, fwd))
        _buffers[uid]["receipt_message_id"] = receipt.message_id
    asyncio.create_task(feat_intake._flush_after(uid, ctx))


async def _maybe_show_hint(update: Update, ctx: ContextTypes.DEFAULT_TYPE,
                         menu_data: str, handler_coro):
    """Show first-time hint for a menu feature, or run handler directly.

    Returns True if hint was shown (handler NOT run yet).
    The hint has [Bắt đầu →] which marks seen and re-dispatches
    to the original menu_data, and [Để sau] which goes back to menu.
    """
    q = update.callback_query
    uid = q.from_user.id
    hint_key = hints.MENU_HINT_MAP.get(menu_data)
    if hint_key and hints.should_show_hint(uid, hint_key):
        text = hints.get_hint_text(hint_key, pronoun=get_pronoun(uid))
        kb = InlineKeyboardMarkup([
            [InlineKeyboardButton("Bắt đầu →",
                                  callback_data=f"hint:go:{menu_data}")],
            [InlineKeyboardButton("Để sau", callback_data="hint:skip")],
        ])
        # remember which hint is pending so hint:skip can mark it seen
        ctx.user_data["pending_hint_key"] = hint_key
        await q.answer()     # NUTBOT 08/12: the hint branch only edited; stop the spinner
        await q.edit_message_text(text, reply_markup=kb, parse_mode="HTML")
        return True
    await handler_coro()
    return False


class _Override:
    """Read-only view of a (frozen) PTB object with some attributes
    replaced; everything else, including bound methods such as answer()
    and edit_message_text(), is delegated to the wrapped object."""

    def __init__(self, inner, **overrides):
        object.__setattr__(self, "_inner", inner)
        object.__setattr__(self, "_overrides", overrides)

    def __getattr__(self, name):
        ov = object.__getattribute__(self, "_overrides")
        if name in ov:
            return ov[name]
        return getattr(object.__getattribute__(self, "_inner"), name)


def _with_callback_data(update, data):
    """The same update, but its callback_query.data reads `data`."""
    q = _Override(update.callback_query, data=data)
    return _Override(update, callback_query=q)


# Buttons that leave or cancel whatever step the user was in. Tapping one
# releases every pending step (utils.clear_pending_steps, via
# feat_intake.release_pending_steps which also offers unsaved drafts back),
# so a later typed
# message is never swallowed by a step the user already walked away from.
# Opening a client card (the catch-all "client:<id>:..." route, the target
# of most "Hủy"/"Quay lại" buttons in client flows) does the same, below.
_LEAVE_STEP_BUTTONS = frozenset({
    "clients:cancel", "deal:skip_auto", "mresp:cancel", "rf:skip:", "vw:no",
})
_LEAVE_STEP_PREFIXES = (
    "menu:", "cms:", "editcancel:", "tpl:list:",
    "clients:list:", "vw:fbcancel:", "writeview:",
    "postregen:", "postregenok:",
    "postdesc:", "postdescok:", "postdescadd:", "descok:",
)


def _leaves_pending_steps(data, ctx=None):
    # EDITCANCEL 13/12: «❌ Giữ nguyên» of a field edit on a pre-save confirm card goes BACK to
    # that card (feat_listings.edit_cancel_cb), so it must not release the card's step first.
    if ctx is not None and data.startswith("editcancel:"):
        try:
            lid = feat_listings.parse_edit_cb(data, "editcancel").get("lid")
            card = ctx.user_data.get(_cc.card_key()) or {}
            if lid and card.get("listing_id") == lid:
                return False
        except Exception:
            pass
    return data in _LEAVE_STEP_BUTTONS or data.startswith(_LEAVE_STEP_PREFIXES)


async def _release_steps(update, ctx, keep_guided):
    q = update.callback_query
    chat = getattr(update, "effective_chat", None)
    await feat_intake.release_pending_steps(
        ctx, q.from_user.id, chat.id if chat else q.from_user.id,
        keep_guided=keep_guided)


STALE_BUTTON_TEXT = "Nút này đã cũ, {pn} bấm Menu để làm tiếp giúp em nhé."


async def _stale_callback(update, ctx):
    q = update.callback_query
    chat = getattr(update, "effective_chat", None)
    pn = get_pronoun(q.from_user.id)
    text = STALE_BUTTON_TEXT.format(pn=pn)
    if chat is not None and getattr(chat, "type", None) != "private":
        await q.answer(text)
        return
    await q.answer()
    await q.message.reply_text(text, reply_markup=menu_button_keyboard())


async def _dispatch_callback(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    data = update.callback_query.data
    if data.startswith("hotro:"):                    # HOTRO 07/12: phiếu hỗ trợ
        await feat_hotro.on_callback(update, ctx)
        return
    if data.startswith("pb:"):                       # PILOTBUG: /baoloi + nudge feedback buttons
        await feat_pilotbug.on_callback(update, ctx)
        return
    if config.INTAKE_EVENTS and _is_intake_callback(data):
        q = update.callback_query
        msg = q.message
        event_id = db.record_intake_event(
            broker_id=q.from_user.id,
            chat_id=getattr(getattr(msg, "chat", None), "id", None),
            update_id=getattr(update, "update_id", None),
            message_id=getattr(msg, "message_id", None),
            kind="callback",
            tg_date=_intake_timestamp(getattr(msg, "date", None)),
            callback_data=data,
            door="other_flow",
            status="immediate",
        )
        if event_id is None:
            return
    if data.startswith("paste:"):
        await feat_intake.kept_paste_callback(update, ctx)
        return
    if data.startswith(("bridgejoin:", "editval:bridgejoin:")):
        await feat_intake.bridge_join_callback(update, ctx)
        return
    if _leaves_pending_steps(data, ctx):
        # plain navigation keeps a guided intake; "new listing" restarts it
        await _release_steps(update, ctx, keep_guided=(data != "menu:new"))
    # hint proceed/skip — handle before normal dispatch
    if data.startswith("hint:go:"):
        original = data[len("hint:go:"):]
        hint_key = hints.MENU_HINT_MAP.get(original)
        if hint_key:
            hints.mark_seen(update.callback_query.from_user.id, hint_key)
        ctx.user_data.pop("pending_hint_key", None)
        # re-dispatch to the original menu action (hint now marked seen,
        # so it goes straight to the handler). PTB objects are frozen, so
        # the query cannot be rewritten in place — wrap it instead.
        await on_callback(_with_callback_data(update, original), ctx)
        return
    if data == "hint:skip":
        # user dismissed the hint — mark seen so we don't nag again
        pending = ctx.user_data.pop("pending_hint_key", None)
        if pending:
            hints.mark_seen(update.callback_query.from_user.id, pending)
        await show_menu(update, ctx)
        return
    if data == "menu:home":
        await show_menu_button(update, ctx)
    elif data == "menu:listings":
        await feat_menu.show_listings_menu(update, ctx)
    elif data == "menu:clients:menu":
        await feat_menu.show_clients_menu(update, ctx)
    elif data == "menu:new":
        await feat_intake.on_new_listing_prompt(update, ctx)
    elif data.startswith("menu:list:"):
        await feat_listings.show_my_listings(update, ctx)
    elif data.startswith("flt:"):
        await feat_listings.show_filter_picker(update, ctx)
    elif data == "menu:write":
        await _maybe_show_hint(
            update, ctx, data,
            lambda: feat_write.on_write_post_prompt(update, ctx))
    elif data == "write:new":
        await feat_write.on_write_new(update, ctx)
    elif data.startswith("writeview:"):
        await feat_write.on_write_view(update, ctx)
    elif data.startswith("postregenok:"):
        await feat_write.on_post_regenerate_confirm(update, ctx)
    elif data.startswith("postregen:"):
        await feat_write.on_post_regenerate(update, ctx)
    elif data.startswith("postdescok:"):
        await feat_write.on_post_use_as_description_confirm(update, ctx)
    elif data.startswith("postdesc:") or data.startswith("postdescadd:"):
        await feat_write.on_post_use_as_description(update, ctx)
    elif data.startswith("descok:"):
        await feat_listings.on_description_confirm(update, ctx)
    elif data == "postset:open":
        await feat_write.on_post_settings(update, ctx, "main")
    elif data.startswith("postset:sw:") or data.startswith("postset:lvl:") or data in ("postset:levels", "postset:main"):
        await feat_write.on_post_settings(update, ctx)
    elif data.startswith("writecopy:"):
        await feat_write.on_write_copy(update, ctx)
    elif data.startswith("writeedit:"):
        await feat_write.on_write_edit_prompt(update, ctx)
    elif data.startswith("writeaddlang:"):
        await feat_write.on_write_add_lang(update, ctx)
    elif data.startswith("writegenlang:"):
        await feat_write.on_write_gen_lang(update, ctx)
    elif data.startswith("write:"):
        await feat_write.on_write_view(update, ctx)
    elif data.startswith("writelang:"):
        await feat_write.on_write_generate(update, ctx)
    elif data.startswith("writelpage:"):
        await feat_write.on_write_language_page(update, ctx)
    elif data == "menu:help":
        await show_help(update, ctx)
    elif data.startswith("help:topic:"):
        await show_help_topic(update, ctx)
    elif data == "menu:profile":
        await _maybe_show_hint(
            update, ctx, data,
            lambda: show_profile(update, ctx))
    elif data == "menu:back":
        await show_menu(update, ctx)
    elif data == "premium:plans":
        await feat_premium.premium_plans_cb(update, ctx)
    elif data == "premium:trial":
        await feat_premium.premium_trial_cb(update, ctx)
    elif data.startswith("premium:want:"):
        await feat_premium.premium_want_cb(update, ctx)
    elif data == "premium:paid" or data.startswith("premium:paid:"):
        await feat_premium.premium_paid_cb(update, ctx)
    elif data == "menu:clients":
        await _maybe_show_hint(
            update, ctx, data,
            lambda: feat_clients.show_clients(update, ctx))
    elif data == "menu:premium":
        await _maybe_show_hint(
            update, ctx, data,
            lambda: feat_premium.cmd_premium(update, ctx))
    elif data == "menu:match":
        await _maybe_show_hint(
            update, ctx, data,
            lambda: feat_match.match_requests_list(update, ctx))
    elif data == "menu:deals":
        await _maybe_show_hint(
            update, ctx, data,
            lambda: feat_deals.cmd_commission(update, ctx))
    elif data == "menu:templates":
        await _maybe_show_hint(
            update, ctx, data,
            lambda: feat_templates.tpl_list_cb(update, ctx))
    elif data == "stray:yes" or data.startswith("stray:yes:"):
        listing_id = data.split(":", 2)[2] if data.startswith("stray:yes:") else None
        await feat_intake.stray_confirm_yes(update, ctx, listing_id)
    elif data == "stray:new" or data.startswith("stray:new:"):
        listing_id = data.split(":", 2)[2] if data.startswith("stray:new:") else None
        await feat_intake.stray_confirm_new(update, ctx, listing_id)
    elif data == "buf:done":
        await feat_intake.buf_confirm_done(update, ctx)
    elif data == "buf:more":
        await feat_intake.buf_confirm_more(update, ctx)
    elif data == "guided:mode:free":
        await feat_intake.guided_mode_free(update, ctx)
    elif data == "guided:mode:guided":
        await feat_intake.guided_mode_guided(update, ctx)
    elif data.startswith("guided:amen:"):
        await feat_intake.guided_amen(update, ctx)
    elif data.startswith("guided:bset:"):
        await feat_intake.guided_bset(update, ctx)
    elif data == "guided:badd":
        await feat_intake.guided_badd(update, ctx)
    elif data == "guided:bback":
        await feat_intake.guided_bback(update, ctx)
    elif data.startswith("guided:sset:"):
        if data == "guided:sset:custom":
            await feat_intake.guided_sset_custom(update, ctx)
        else:
            await feat_intake.guided_sset(update, ctx)
    elif data == "guided:sback":
        await feat_intake.guided_sback(update, ctx)
    elif data.startswith("guided:wset:"):
        await feat_intake.guided_wset(update, ctx)
    elif data == "guided:wback":
        await feat_intake.guided_wback(update, ctx)
    elif data.startswith("guided:set:"):
        await feat_intake.guided_set(update, ctx)
    elif data == "guided:back":
        await feat_intake.guided_back(update, ctx)
    elif data == "guided:skip":
        await feat_intake.guided_skip(update, ctx)
    elif data == "guided:nophoto":
        await feat_intake.guided_no_photos(update, ctx)
    elif data == "menu:viewings":
        async def _viewings_flow():
            if not feat_premium.requires_tier_readonly(
                    update.callback_query.from_user.id, "viewings"):
                await update.callback_query.answer()
                await feat_premium.send_gate(update.callback_query, "viewings",
                                             update.callback_query.from_user.id,
                                             edit=True)
            else:
                await feat_viewings.cmd_viewings_cb(update, ctx)
        await _maybe_show_hint(update, ctx, data, _viewings_flow)
    elif data.startswith("dov:"):
        await feat_viewings.vw_outcome_happened(update, ctx)
    elif data.startswith("dol:"):
        await feat_viewings.vw_outcome_home(update, ctx)
    elif data.startswith("dlr:"):
        from listings import feat_rented_by
        await feat_rented_by.rented_by_cb(update, ctx)
    elif data.startswith("xrk:"):
        from listings import feat_xrent
        await feat_xrent.xrent_cb(update, ctx)
    elif data.startswith("rnw:"):                      # FEERENEW 13/12: renewal months / «Khách không gia hạn»
        from broker_clients import feat_renewal
        await feat_renewal.renewal_cb(update, ctx)
    elif data.startswith("vw:"):
        act, payload = feat_viewings._parse_vw_cb(data)
        if act in ("lok", "lno"):      # BOOKALL 08/12: answer one home of a visit
            await feat_viewings.vw_listing_action(update.callback_query, ctx,
                                                  update.callback_query.from_user.id, act, payload)
        elif act in ("cf", "cfh", "rs", "dc"):
            await feat_viewings._vw_card_action(update.callback_query, ctx,
                                                update.callback_query.from_user.id, act, payload)
        elif act == "ok":
            await feat_viewings.vw_confirm(update, ctx)
        elif act == "no":
            await feat_viewings.vw_cancel(update, ctx)
        elif act == "del":
            await feat_viewings.vw_delete(update, ctx)
        elif act == "card":
            await feat_viewings.vw_card(update, ctx)
        elif act == "more":
            await feat_viewings.vw_more(update, ctx)
        elif act == "date":
            await feat_viewings.vw_pick_date(update, ctx)
        elif act == "datepage":
            await feat_viewings.vw_date_page(update, ctx)
        elif act == "time":
            await feat_viewings.vw_pick_time(update, ctx)
        elif act == "timepage":
            await feat_viewings.vw_time_page(update, ctx)
        elif act == "c":
            if payload == "new":
                await feat_viewings.vw_new_from_more(update, ctx)
            else:
                await feat_viewings.vw_from_client(update, ctx)
        elif act == "lc":
            await feat_viewings.vw_from_listing(update, ctx)
        elif act == "cc":
            await feat_viewings.vw_pick(update, ctx)
        elif act == "lpick":
            sub, _, rest = payload.partition(":")
            if sub == "toggle":
                await feat_viewings.vw_lpick_toggle(update, ctx, rest)
            elif sub == "done":
                await feat_viewings.vw_lpick_done(update, ctx)
            elif sub == "back":
                await feat_viewings.vw_lpick_back(update, ctx)
            else:        # NUTBOT 08/12: unknown/old code must not leave the button spinning
                await _stale_callback(update, ctx)
        elif act == "fb":
            await feat_viewings.vw_feedback_start(update, ctx)
        elif act == "seen":
            await feat_viewings.vw_seen(update, ctx)
        elif act == "liked":
            await feat_viewings.vw_liked(update, ctx)
        elif act == "noshow":
            await feat_viewings.vw_noshow(update, ctx)
        elif act == "cancelrem":
            await feat_viewings.vw_cancelrem(update, ctx)
        elif act == "fbcancel":
            await feat_viewings.vw_feedback_cancel(update, ctx)
        elif act == "list":
            text, markup = feat_viewings._viewings_list(
                update.callback_query.from_user.id, int(payload or 0))
            await update.callback_query.answer()
            await update.callback_query.edit_message_text(
                text, parse_mode="HTML", reply_markup=markup)
        else:            # NUTBOT 08/12
            await _stale_callback(update, ctx)
    elif data.startswith("tpl:"):
        act, _ = feat_templates._parse_tpl_cb(data)
        if act == "list":
            await feat_templates.tpl_list_cb(update, ctx)
        elif act == "use":
            await feat_templates.tpl_use(update, ctx)
        elif act == "new":
            await feat_templates.tpl_new(update, ctx)
        elif act == "del":
            await feat_templates.tpl_delete(update, ctx)
        else:            # NUTBOT 08/12
            await _stale_callback(update, ctx)
    elif data.startswith("rpt:unpen:"):
        # admin /baocao "Gỡ phạt" (admin check inside)
        await feat_metrics.baocao_unpen_cb(update, ctx)
    elif data.startswith("rpt:page:"):
        await feat_metrics.baocao_page_cb(update, ctx)
    elif data.startswith("rpt:pen:") or data.startswith("rpt:dismiss:"):
        await feat_metrics.baocao_decide_cb(update, ctx)
    elif data.startswith("share:cancel:"):
        await feat_shares.share_cancel_cb(update, ctx)
    elif data.startswith("share:confirm:"):
        await feat_shares.share_confirm_cb(update, ctx)
    elif data.startswith("rf:"):
        if not feat_premium.requires_tier(update.callback_query.from_user.id,
                                          "refresh"):
            await update.callback_query.answer()
            await feat_premium.send_gate(update.callback_query, "refresh",
                                         update.callback_query.from_user.id,
                                         edit=True)
            return False
        else:
            return await feat_refresh.rf_action(update, ctx)
    elif data.startswith("stale:"):
        await feat_stale.stale_action_cb(update, ctx)
    elif data.startswith("dup:"):
        await feat_intake.dup_action_cb(update, ctx)
    elif data.startswith("imgdup:"):
        await feat_intake.imgdup_action_cb(update, ctx)
    elif data.startswith("deal:"):
        rest = data[len("deal:"):]
        if rest == "new":
            await feat_deals.deal_new(update, ctx)
        elif rest.startswith("pick:"):
            await feat_deals.deal_pick(update, ctx)
        elif rest.startswith("mc:"):
            await feat_deals.deal_pick_client(update, ctx)
        elif rest.startswith("ml:"):
            await feat_deals.deal_pick_listing(update, ctx)
        elif rest.startswith("tn:"):
            await feat_deals.deal_tn_start(update, ctx)
        elif rest.startswith("vw:"):
            await feat_deals.deal_vw_start(update, ctx)
        elif rest.startswith("lm:"):
            await feat_deals.deal_lease_pick(update, ctx)
        elif rest == "skip_auto":
            await feat_deals.deal_skip_auto(update, ctx)
        elif rest == "rent_skip":                      # NOCOMM Q3: free trial, «Bỏ qua» under the rent question
            await feat_deals.deal_rent_skip(update, ctx)
        elif rest == "save_auto":                      # NOCOMM 13/12: own client «Ghi nhận giao dịch cho khách này?»
            await feat_deals.deal_save_auto(update, ctx)
        elif rest.startswith("ed:"):
            await feat_deals.deal_edit_card(update, ctx)
        elif rest.startswith(("amt:", "dt:", "nt:")):
            await feat_deals.deal_edit_field(update, ctx)
        elif rest.startswith("delok:"):
            await feat_deals.deal_delete_confirm(update, ctx)
        elif rest.startswith("del:"):
            await feat_deals.deal_delete_ask(update, ctx)
        elif rest == "save" or rest.startswith("save:"):
            await feat_deals.deal_save_edit(update, ctx)
        elif rest == "nosave" or rest.startswith("nosave:"):
            await feat_deals.deal_cancel_edit(update, ctx)
        elif rest.startswith("st:"):
            await feat_deals.deal_client_status_after_delete(update, ctx)
        elif rest.startswith("ro:"):
            await feat_deals.deal_reopen_cb(update, ctx)
        else:            # NUTBOT 08/12
            await _stale_callback(update, ctx)
    elif data.startswith("cms:"):
        await feat_deals.cms_nav(update, ctx)
    elif data == "pay:receipt_yes":
        await feat_payment.receipt_yes_cb(update, ctx)
    elif data.startswith("pay:isbill:"):
        await feat_payment.photo_is_bill_cb(update, ctx)
    elif data == "pay:receipt_no":
        await feat_payment.receipt_no_cb(update, ctx)
    elif data.startswith("pay:pick:"):
        await feat_payment.bill_pick_cb(update, ctx)
    elif data.startswith("pay:confirm:"):
        await feat_payment.pay_confirm_cb(update, ctx)
    elif data.startswith("pay:reject:"):
        await feat_payment.pay_reject_cb(update, ctx)
    elif data == "clients:frompost" or data.startswith("clients:frompost:"):
        await feat_clients.client_from_post_cb(update, ctx)
    elif data.startswith("clients:list:"):
        await feat_clients.show_clients(update, ctx)
    elif data.startswith("clients:filter:"):
        await feat_clients.client_filter_picker(update, ctx)
    elif data.startswith("clients:more:"):
        await feat_clients.client_list_more(update, ctx)
    elif data == "clients:new":
        await feat_clients.client_add_start(update, ctx)
    elif data == "clients:cancel":
        await feat_clients.client_add_cancel(update, ctx)
    elif data.startswith("clients:addmode:"):
        await feat_clients.client_add_mode_cb(update, ctx)
    elif data.startswith(("clients:extrareq:more:", "clients:extrareq:new:")):
        await feat_clients.client_extrareq_pending_cb(update, ctx)
    elif data.startswith("clients:extrareq:skip:"):
        await feat_clients.client_extrareq_skip_cb(update, ctx)
    elif data in ("clients:pasteok", "clients:pasteapp", "clients:pastefix", "clients:fixback") or data.startswith("clients:pastearea:"):
        await feat_clients.client_paste_confirm_cb(update, ctx)
    elif data.startswith("clients:fixval:"):
        await feat_clients.client_paste_fixval_cb(update, ctx)
    elif data.startswith("clients:bedpick:"):
        await feat_clients.client_bedroom_picker_cb(update, ctx)
    elif data.startswith("clients:fixpage:"):
        await feat_clients.client_paste_fix_page(update, ctx)
    elif data.startswith("clients:fixchoice:"):
        await feat_clients.client_paste_choice_page(update, ctx)
    elif data.startswith("clients:fix:"):
        await feat_clients.client_paste_fix_cb(update, ctx)
    elif data.startswith("clients:reqbed:") or data.startswith("clients:reqarea:") or data == "clientadd:skipphone" or data.startswith("clientadd:urg:"):
        await feat_clients.client_add_urgency_cb(update, ctx)
    elif data.startswith("client:delconfirm:"):
        return await feat_clients.client_delete_confirm(update, ctx)
    elif data.startswith("client:delete:"):
        await feat_clients.client_delete_prompt(update, ctx)
    elif data.startswith("client:manual:"):
        await feat_clients.client_manual_page(update, ctx)
    elif data.startswith("client:more:"):
        await feat_clients.client_more_actions(update, ctx)
    elif data.startswith("client:send:"):
        import db.send_rules as send_rules
        client_id = data.split(":")[2] + ":" + data.split(":")[3]
        listing_id = ":".join(data.split(":")[4:])
        # Keep the established ownership reply from client_send_listing; the
        # shared send rule only runs once that handler has established owner.
        owned = db.gate.owned_client(update.callback_query.from_user.id, client_id)
        if owned and (refusal := send_rules.send_refusal(
                update.callback_query.from_user.id, [listing_id], client_id)):
            await update.callback_query.answer()
            await feat_sendclient.fresh_if_notice(update.callback_query).edit_message_text(
                refusal["text_vi"], reply_markup=menu_button_keyboard())    # KEEPMATCH: notice stays
            return
        await feat_clients.client_send_listing(update, ctx)
    elif data.startswith("openclients:"):
        await feat_clients.show_open_clients(update, ctx)
    elif data == "send2client" or data.startswith("send2client:"):
        if not feat_premium.requires_tier(update.callback_query.from_user.id,
                                          "send2client"):
            await update.callback_query.answer()
            await feat_premium.send_gate(update.callback_query, "send2client",
                                         update.callback_query.from_user.id,
                                         edit=True)
            return
        act, payload = feat_sendclient._parse_s2c_cb(data)
        if act == "start":
            await feat_sendclient.s2c_start(update, ctx)
        elif act == "page":
            await feat_sendclient.s2c_page(update, ctx)
        elif act == "toggle":
            await feat_sendclient.s2c_toggle(update, ctx)
        elif act == "done":
            await feat_sendclient.s2c_done(update, ctx)
        elif act == "avr":                                    # AVAIL L3: A9 / A8 / S4 of the question before sending
            await feat_sendclient.s2c_avail_rented(update, ctx)
        elif act == "avok":
            await feat_sendclient.s2c_avail_all(update, ctx)
        elif act == "avnever":
            await feat_sendclient.s2c_avail_never(update, ctx)
        elif act == "lang":
            await feat_sendclient.s2c_lang(update, ctx)
        elif act == "back":
            await feat_sendclient.s2c_back(update, ctx)
        elif act == "tplmenu":
            await feat_sendclient.s2c_tplmenu(update, ctx)
        elif act == "backtpl":
            await feat_sendclient.s2c_backtpl(update, ctx)
        elif act == "tpl":
            await feat_sendclient.s2c_tpl(update, ctx)
        elif act == "copy":
            await feat_sendclient.s2c_copy(update, ctx)
        elif act == "sent":
            await feat_sendclient.s2c_sent(update, ctx)
        elif act == "followup":
            await feat_sendclient.s2c_followup(update, ctx)
        elif act == "chose":
            await feat_sendclient.s2c_chose(update, ctx)
        elif act == "chooselater":
            await feat_sendclient.s2c_choose_later(update, ctx)
        elif act == "choosecancel":
            await feat_sendclient.s2c_choose_cancel(update, ctx)
        elif act == "nochoice":
            await feat_sendclient.s2c_nochoice(update, ctx)
        else:
            await feat_sendclient.s2c_unknown(update, ctx)
    elif data.startswith("client:xpost:"):
        await feat_match.match_xpost(update, ctx)
    elif data.startswith("client:xpostok:"):
        return await feat_match.match_xpost_confirm(update, ctx)
    elif data.startswith("xnudge:"):
        await feat_match.match_xnudge(update, ctx)
    elif data.startswith("client:reqs:"):
        await feat_match.match_requests_list(update, ctx)
    elif data.startswith("mreq:closeyes:"):
        await feat_match.match_request_close_confirm(update, ctx)
    elif data.startswith("mreq:close:"):
        await feat_match.match_request_close(update, ctx)
    elif data.startswith("mresp:view:"):
        await feat_match.match_responses_view(update, ctx)
    elif data.startswith("eve:"):
        act = data.split(":", 2)[1] if ":" in data else ""
        if act in ("now", "page"):
            await feat_evening.eve_now(update, ctx)
        elif act == "later":
            await feat_evening.eve_later(update, ctx)
        elif act == "done":
            await feat_evening.eve_done(update, ctx)
        elif act == "go":
            await feat_evening.eve_go(update, ctx)
    elif data.startswith("mresp:msg:") or data.startswith("mresp:back:"):
        await feat_match.match_relay_prompt(update, ctx)
    elif data.startswith("mresp:connect:"):
        await feat_match.match_connect_request(update, ctx)
    elif data.startswith("mresp:accept:"):
        await feat_match.match_connect_accept(update, ctx)
    elif data.startswith("mresp:decline:"):
        await feat_match.match_connect_decline(update, ctx)
    elif data == "mresp:cancel":
        await feat_match.match_relay_cancel(update, ctx)
    elif data == "enrich:start":
        await feat_clients.enrich_start_cb(update, ctx)
    elif data == "enrich:later":
        await feat_clients.enrich_later_cb(update, ctx)
    elif data.startswith("enrich:page:"):
        await feat_clients.enrich_page_cb(update, ctx)
    elif data == "enrich:more":
        await feat_clients.enrich_more_cb(update, ctx)
    elif data == "enrich:back":
        await feat_clients.enrich_back_cb(update, ctx)
    elif data.startswith("enrich:t:"):
        await feat_clients.enrich_toggle_cb(update, ctx)
    elif data == "enrich:next":
        await feat_clients.enrich_next_cb(update, ctx)
    elif data == "enrich:skip":
        await feat_clients.enrich_skip_cb(update, ctx)
    elif data == "enrich:done":
        await feat_clients.enrich_done_cb(update, ctx)
    elif data.startswith("client:match:"):
        await feat_clients.client_match(update, ctx)
    elif data.startswith("client:seturg:"):
        await feat_clients.client_set_urgency(update, ctx)
    elif data.startswith("client:setgender:"):
        await feat_clients.client_set_gender(update, ctx)
    elif data.startswith("client:editfield:"):
        await feat_clients.client_edit_field(update, ctx)
    elif data.startswith("client:edit:"):
        await feat_clients.client_edit_picker(update, ctx)
    elif data.startswith("client:setstatus:"):
        await feat_clients.client_set_status(update, ctx)
    elif data.startswith("client:status:"):
        await feat_clients.client_status_picker(update, ctx)
    elif data.startswith("client:note:"):
        await feat_clients.client_note_prompt(update, ctx)
    elif data.startswith("client:"):
        # opening a client card = leaving any step (see _LEAVE_STEP_BUTTONS)
        await _release_steps(update, ctx, keep_guided=True)
        await feat_clients.show_client_detail(update, ctx)
    elif data == "onboard:skip_phone":
        await onboard_skip_phone(update, ctx)
    elif data.startswith("onboard2:pronoun:"):
        await onboard2_pronoun_cb(update, ctx)
    elif data == "onboard2:skip_phone":
        await onboard2_skip_phone(update, ctx)
    elif data.startswith("onboard:pronoun:"):
        await onboard_pronoun_cb(update, ctx)
    elif data.startswith("onboard:dname:"):
        await onboard_dname_cb(update, ctx)
    elif (data.startswith(feat_intake.SUMMARY_CARD_PREFIXES)
          and await feat_intake.stale_summary_card_guard(update, ctx)):
        pass   # old card of a processed home: "Tin này đã xử lý rồi ạ" (thử 20/11, d)
    elif data.startswith("bdone:"):
        await feat_bridge.handled_tap_cb(update, ctx)
    elif data.startswith("cfm:save:"):
        await feat_intake.confirm_save_cb(update, ctx)
    elif data.startswith(("cfm:drop:", "cfm:dropyes:", "cfm:dropno:")):
        await feat_intake.draft_drop_cb(update, ctx)
    elif data.startswith("ldf:"):    # DEFAULTS1: first-save "set your 4 usual terms" steps
        from intake import defaults_onboard
        await defaults_onboard.ldf_cb(update, ctx)
    elif data.startswith(("cfm:area:", "cfm:area_keep:", "cfm:area0:",
                          "cfm:area1:", "cfm:area2:", "cfm:area3:",
                          "cfm:area4:")):
        await feat_intake.change_area_cb(update, ctx)
    elif data.startswith("savedskip:"):
        await feat_intake.saved_skip_optional_cb(update, ctx)
    elif data.startswith((pending_ask.SKIP_PREFIX, pending_ask.SKIPALL_PREFIX)):
        # PENDSKIP: "⏭ Để sau" / "⏭ Để sau tất cả" = left for later for good (K3)
        return await pending_ask.skip_cb(update, ctx)
    elif data.startswith(pending_ask.OPEN_PREFIX):     # PENDSKIP: a post's button under the grouped question
        return await pending_ask.open_cb(update, ctx)
    elif data.startswith("b70:"):
        await feat_intake.bundle70_cb(update, ctx)
    elif data == "drafts:resume":
        await feat_intake.drafts_resume_cb(update, ctx)
    elif data == "batch:more":
        await feat_intake.batch_more_cb(update, ctx)
    elif data == "batch:done":
        await feat_intake.batch_done_cb(update, ctx)
    elif data.startswith("cfm:hl_done:"):
        await feat_intake.hl_done_cb(update, ctx)
    elif data.startswith("cfm:add_hl:"):
        await feat_intake.hl_add_cb(update, ctx)
    elif data.startswith("cfm:edit:"):
        await feat_listings.confirm_edit_cb(update, ctx)
    elif data.startswith("contact:edit:"):
        await contact_edit_prompt(update, ctx)
    elif data.startswith("editpick:"):
        await feat_listings.edit_pick_cb(update, ctx)
    elif data.startswith(edit_pick.PREFIX):
        await edit_pick.callback(update, ctx)
    elif data.startswith(("editfield:", "editphone:")):
        await feat_listings.edit_field_cb(update, ctx)
    elif data.startswith("editval:"):
        await feat_listings.edit_value_cb(update, ctx)
    elif data.startswith("editcancel:"):
        await feat_listings.edit_cancel_cb(update, ctx)
    elif data.startswith("edit:"):
        await feat_listings.edit_from_detail(update, ctx)
    elif data.startswith("lclients:"):
        await feat_clients.listing_clients_cb(update, ctx)
    elif data.startswith("detail:"):
        await feat_listings.show_detail(update, ctx)
    elif data.startswith("photos:"):
        await feat_listings.view_photos_cb(update, ctx)
    elif data.startswith("addphoto:"):
        await feat_listings.add_photos_cb(update, ctx)
    elif data.startswith("qdetail:"):
        await feat_listings.show_query_detail(update, ctx)
    elif data.startswith("rented:"):
        await feat_listings.mark_rented(update, ctx)
    elif data.startswith("setstatus:"):
        await feat_listings.set_status_cb(update, ctx)
    elif data.startswith("refresh:"):
        await feat_listings.refresh_listing_cb(update, ctx)
    elif data.startswith("qrented:"):
        await feat_listings.mark_query_rented(update, ctx)
    elif data.startswith("delconfirm:"):
        return await feat_listings.delete_confirm_cb(update, ctx)
    elif data.startswith("delcancel:"):
        await feat_listings.delete_cancel_cb(update, ctx)
    elif data.startswith("delete:"):
        await feat_listings.delete_listing(update, ctx)
    elif data.startswith("notify:"):
        await feat_notify.notify_pref_toggle(update, ctx)
    elif data.startswith("referral:"):
        await feat_referral.handle_referral_callback(update, ctx)
    else:
        await _stale_callback(update, ctx)


CHOICE_LOCK_CALLBACK = "choice_lock:locked"
CHOICE_UNLOCK_CALLBACK = "choice_lock:choose_again"
CHOICE_LOCK_REGISTRY = (
    ("rf:renew:", "A", "Đã chọn"),
    ("rf:rented:", "A", "Đã chọn"),
    ("client:xpostok:", "G", "Đã gửi"),   # nút gửi thật của ux-broker-rest mục 8; handler phải trả True khi gửi xong
    ("client:delconfirm:", "K", "Đã xoá"),
    ("delconfirm:", "K", "Đã xoá"),
    ("pask:skip:", "A", "Để sau"),        # PENDSKIP: «✓ Để sau» + «↩ Chọn lại» (10 phút)
    ("pask:skipall:", "A", "Để sau"),     # PENDSKIP C5: cùng khoá
)
CHOICE_LOCK_TOASTS = {"A": "Đã chọn rồi", "G": "Đã gửi rồi", "K": "Đã xoá rồi"}


class _BrokerLockTexts:
    """Vietnamese texts of the broker bot's lock (the shared UI is tgkit.choice_lock_ui)."""

    @staticmethod
    def check(kind, lock, lang):
        if kind == "G":
            return choice_lock.sent_label()
        if kind == "K":
            return "✓ Đã xoá"
        if str(lock.get("callback_data") or "").startswith("pask:"):
            return "✓ Later" if lang == "en" else "✓ Để sau"   # PENDSKIP D7: lang from _pask_lock_lang
        return f"✓ {lock['chosen_label']}"

    @staticmethod
    def again(lang):
        return "↩ Change" if lang == "en" else "↩ Chọn lại"

    @staticmethod
    def toast(kind, lang):
        if lang == "en":       # TOASTEN 12/12 (Khanh duyet ca bang): G, K
            return {"A": "Already chosen", "G": "Already sent", "K": "Already deleted"}.get(kind, "Already chosen")
        return CHOICE_LOCK_TOASTS.get(kind, "Đã chọn rồi")

    @staticmethod
    def too_late(lang):
        if lang == "en":       # PENDSKIP lượt 4 (Khanh duyệt 04/12); lang is "en" only for an English pask: lock
            return "More than 10 minutes have passed, so you can't choose again."
        return "Đã quá 10 phút, không thể chọn lại."


def _pask_lock_lang(update):
    """PENDSKIP D7: the lock of a «⏭ Để sau» button speaks the language of its question (pending_ask._lang);
    every other lock of the broker bot stays Vietnamese (None).  Passed as lang_of, so check/again/toast all
    get it from the tap itself (a locked tap carries choice_lock:..., the lock row carries the pask: data)."""
    try:
        q = update.callback_query
        data = str(q.data or "")
        if not data.startswith("pask:"):
            from core import choice_lock
            lock = choice_lock.get(q.message.chat.id, q.message.message_id, bot=_CHOICE_LOCK_UI.bot)
            data = str((lock or {}).get("callback_data") or "")
        if not data.startswith("pask:"):
            return None
        row = pending_ask.book.get(int(data.rsplit(":", 1)[1])) or {}
        return "en" if pending_ask._lang(row.get("question_text")) == "en" else None
    except Exception:
        log.debug("pending lock language failed", exc_info=True)
        return None


def _mark_relay_choice_answered(q):
    from db import bridge

    marker = getattr(bridge, "mark_relay_answered", None)
    if marker is None:
        return
    try:
        marker(q.message.chat.id, q.message.message_id)
    except Exception:
        log.debug("mark_relay_answered failed", exc_info=True)


_CHOICE_LOCK_UI = choice_lock_ui.ChoiceLockUI(
    "broker", CHOICE_LOCK_REGISTRY, _BrokerLockTexts, locked_cb=CHOICE_LOCK_CALLBACK, lang_of=_pask_lock_lang,
    unlock_cb=CHOICE_UNLOCK_CALLBACK, exempt_suffixes=(":reopen",), after_success=_mark_relay_choice_answered,
    on_choose_again=lambda lock, ctx: pending_ask.choose_again(lock, ctx))


async def on_callback(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    data = q.data or ""
    if data == "noop:done":
        await q.answer("Đã xử lý rồi")
        return
    return await _CHOICE_LOCK_UI.handle(update, ctx, _dispatch_then_close_bridge)


async def _dispatch_then_close_bridge(update, ctx):
    """CHANNELQ: after a button answered a question the bridge also sent, its Zalo/WA rows close."""
    result = await _dispatch_callback(update, ctx)
    from intake import feat_bridge
    feat_bridge.close_answered_elsewhere(update.callback_query)
    return result


ERROR_REPLY = ("Em gặp trục trặc khi xử lý thao tác này 😥 {pn} thử lại giúp em,"
               " hoặc gõ /menu để quay về menu nhé.")


async def on_error(update, ctx: ContextTypes.DEFAULT_TYPE):
    """Application-wide error handler: full traceback to the log, one short
    line to the user. Without it PTB only logs and the user sees a button
    that does nothing."""
    err = getattr(ctx, "error", None)
    if isinstance(err, BadRequest) and "message is not modified" in str(
            err).lower():
        # re-tapping a button that would redraw the same text: harmless
        log.info("ignored 'message is not modified' for update %r",
                 getattr(update, "update_id", update))
        return
    if update is None and isinstance(err, (TimedOut, NetworkError)) and not isinstance(err, BadRequest):
        # MGFIX 14/12: getUpdates hit a 502 / dropped line; PTB's polling loop retries by itself (the log showed
        # normal traffic 4 min later). A WARNING without traceback, not an ERROR that reads as a bug.
        log.warning("Telegram polling trouble, PTB retries: %r", err)
        return
    log.error("unhandled error while handling update %r: %r",
              getattr(update, "update_id", update), err,
              exc_info=(type(err), err, err.__traceback__) if err else None)
    from db import pilot_log   # PILOTLOG: which broker, at which step (never raises)
    pilot_log.record_error("bot", broker_id=pilot_log.broker_of_update(update), step=pilot_log.update_step(update),
                           kind=type(err).__name__ if err else "unknown", detail=str(err) if err else "",
                           update_id=getattr(update, "update_id", None))
    if update is None:
        return
    try:
        q = getattr(update, "callback_query", None)
        if q is not None:
            try:
                await q.answer()
            except Exception:
                pass
        chat = getattr(update, "effective_chat", None)
        # apologise only in a private chat -- never into the broker group
        if chat is not None and getattr(chat, "type", None) == "private":
            await ctx.bot.send_message(chat.id, ERROR_REPLY.format(pn=get_pronoun(chat.id).capitalize()))
    except Exception as e:  # never let the error handler raise
        log.warning("error reply failed: %r", e)


# BROKERFLOOD (Khanh 16/11): > 60 messages a minute from one broker -> the extras are dropped before any handler
# runs, the broker is told once a minute, no violation is counted. One album (same media_group_id) counts once,
# so forwarding albums is not cut. Same counter as the renter bot (core.flood_gate). Kevin/ADMIN are exempt.
BROKER_FLOOD_LIMIT = 60
from core.flood_gate import FloodCounter, FloodGate  # noqa: E402
_broker_flood = FloodCounter(BROKER_FLOOD_LIMIT, lambda: vntime.now().timestamp(), album_as_one=True,  # ui-timer
                             limit_fn=lambda: db_settings.get("BROKER_FLOOD_LIMIT"))


def _broker_flood_text(uid):
    from db.brokers import broker_pronoun
    pn = broker_pronoun(uid).capitalize()
    return (f"{pn} gửi nhanh quá, em chưa nhận được các tin vừa rồi ạ. "
            f"{pn} chờ 1 phút rồi gửi lại những tin đó giúp em nhé.")


async def broker_flood_guard(update, context):
    """Runs only for a message over the limit: tell the broker once a minute, then stop every other handler."""
    uid = update.effective_user.id
    if _broker_flood.notice_due(uid):
        try:
            await update.message.reply_text(_broker_flood_text(uid))
        except Exception:
            log.debug("flood notice failed", exc_info=True)
    raise ApplicationHandlerStop


def _flood_exempt(uid):
    from db import gate
    return gate.is_unlimited(uid)


async def _group_flood(update):
    """GROUPINTAKE: a relayed group post counts against its sender's own flood limit; the notice goes private."""
    uid = update.effective_user.id
    if _flood_exempt(uid) or not _broker_flood.over(update):
        return False
    if _broker_flood.notice_due(uid):
        try:
            await update.message.reply_text(_broker_flood_text(uid))
        except Exception:
            log.debug("flood notice failed", exc_info=True)
    return True


async def _group_intake(update, context):
    from db import consent
    user = update.effective_user
    if user is None:
        return
    uid = user.id
    from db.brokers import get_broker
    if not get_broker(uid):
        from core import group_intake
        return await group_intake.relay(update, context, on_text=on_text,
                                        on_photo=feat_intake.on_photo, flood=_group_flood)
    if consent.state(uid) == "required":
        kind = consent.hold_kind(uid)
        if kind:
            from account.consent_gate import terms_markup
            from account.consent_text import TEXTS
            code = "T-HOLD" if kind == "full" else "T-HOLD-SHORT"
            from account.consent_gate import code_lang
            lang = code_lang(uid, code)   # BOTLANG 09/12: private message -> the broker's own language
            await context.bot.send_message(chat_id=uid, text=TEXTS[code][lang],
                                           reply_markup=terms_markup(lang))
        return
    from core import group_intake
    return await group_intake.relay(update, context, on_text=on_text,
                                    on_photo=feat_intake.on_photo, flood=_group_flood)


def install_flood_gate(app):
    """Group -2: after the consent gate and before ordinary message handlers."""
    app.add_handler(FloodGate(_broker_flood, broker_flood_guard, exempt=_flood_exempt), group=-2)


def install_group_gate(app):
    """GROUPGATE (Khanh 05/12): group -7, before every other reader: only test-group members use the broker bot
    (messages, commands, photos, forwards, buttons, group posts, inline @bot). Rule: core.group_gate."""
    from core import group_gate
    group_gate.install(app)


def install_consent_gate(app):
    """Group -3 is immediately after CHANNELQ scope (-4) and before every ordinary reader."""
    from account.consent_gate import gate
    app.add_handler(TypeHandler(Update, gate), group=-3)


def _single_instance_lock():
    """Hold an exclusive localhost port for the process lifetime.

    Two copies polling the same token race for updates (in-memory
    conversation state splits between them) and both run the outbox poller,
    so queued DMs/penalties go out once per copy. The OS releases the port
    when the process dies, so a crash never leaves a stale lock.
    """
    import os
    import socket
    port = int(os.environ.get("BOT_LOCK_PORT", "47831"))
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    if hasattr(socket, "SO_EXCLUSIVEADDRUSE"):  # Windows
        s.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
    try:
        s.bind(("127.0.0.1", port))
    except OSError:
        raise SystemExit(f"Another bot.py is already running (lock port {port}).")
    return s


async def _post_init(application):
    """Menu registration, then ALBUMRESTART: re-feed albums cut off by the last stop."""
    await feat_menu.post_init(application)
    db.purge_intake_events()
    try:
        from db import consent as _consent
        queued = _consent.detect_version_change()      # RECONSENT 06/12: once per new TOS/privacy version
        if queued:
            log.info("reconsent: %s brokers notified of new terms versions", queued)
    except Exception:
        log.exception("reconsent check failed")
    try:
        moved = review_queue.migrate_legacy_strays(application.user_data)
        if moved:
            log.info("moved %s loose-photo questions to the database", moved)
    except Exception:
        log.exception("stray migration failed")
    try:
        async def _duplicate_notifier(broker_id, hold):
            await feat_intake.send_duplicate_notice(application.bot, broker_id, hold)
        review_queue.set_duplicate_notifier(_duplicate_notifier)
    except Exception:
        log.exception("registering the duplicate notifier failed")
    try:
        from telegram.ext import CallbackContext

        def _ctx(uid):
            return CallbackContext(application, chat_id=uid, user_id=uid)

        await feat_intake.restore_pending_albums(application.bot, _ctx)
    except Exception:
        log.exception("restoring pending albums failed")
    try:
        await feat_intake.restore_quiet_photos(application.bot, _ctx)   # FIX5c
    except Exception:
        log.exception("restoring quiet photo holds failed")
    try:
        await feat_intake.restore_photo_question_timers(application.bot, _ctx)   # FIX4-4 (L5-E)
    except Exception:
        log.exception("restoring photo question timers failed")


DROP_WAIT_PILOTBUG_GROUP = 10   # CONSENTFIX 08/12: PILOTBUG «lệnh khác huỷ chờ»
DROP_WAIT_HOTRO_GROUP = 11      # CONSENTFIX 08/12: HOTRO «lệnh khác huỷ chờ phiếu»


def install_early_handlers(app):
    """Last-seen stamp (group -1, matches every update) and the web-photo disarm on commands.

    A group runs only its first matching handler, so the disarm must sit in an earlier
    group (-2, after the flood gate, which matches only over-limit messages and stops them);
    in group -1 it sat behind record_last_seen and never ran.
    """
    # CHANNELQ (Khanh 27/11): group -4, before everything: each update acts in its own
    # channel's summary-card slot (telegram / zalo / whatsapp), see core.confirm_channel.
    app.add_handler(TypeHandler(Update, _cc.scope_update), group=-4)
    # TOASTEN 12/12: remember who tapped each button (any chat, ENALL3) so the toast (answerCallbackQuery, no chat_id) of an
    # English broker goes out in English (tgkit.lang_request). Own group, before all (-5 is taken, see REMEMBER_GROUP).
    from tgkit import lang_request
    app.add_handler(TypeHandler(Update, lang_request.remember_callback), group=lang_request.REMEMBER_GROUP)
    from broker_clients import feat_secretary  # SECRETARY 29/11: business updates stop at group -5, before -4
    feat_secretary.register(app)
    from core import group_guard  # GROUPGUARD 29/11: silent in groups; a reply in a group still reaches on_group_reply
    from core import group_intake  # GROUPINTAKE 29/11: a post in a group goes to its sender's private intake
    group_guard.register(app, allow_group_replies=True, group_message=_group_intake)
    app.add_handler(ChatMemberHandler(group_intake.on_my_chat_member, ChatMemberHandler.MY_CHAT_MEMBER),
                    group=group_guard.GATE_GROUP)
    app.add_handler(MessageHandler(EDITED_PRIVATE_FILTER, reject_edited_private_message), group=-2)
    app.add_handler(MessageHandler(filters.COMMAND,
                    feat_intake.disarm_web_photo_target_on_command), group=-2)
    # CONSENTFIX 08/12: these two only clear a wait state (they never stop anything), and each needs a group of its own.
    # They sat in -3 and -4 beside TypeHandler(Update) gates (the consent gate and the channel scope): PTB runs only the
    # first matching handler of a group, so PILOTBUG's COMMAND handler shadowed the consent gate for every command
    # (/start slipped past it) and HOTRO's never ran. Groups 10 and 11 are used by nothing else; every gate has run by then.
    app.add_handler(MessageHandler(filters.COMMAND, feat_pilotbug.drop_wait_on_command), group=DROP_WAIT_PILOTBUG_GROUP)
    app.add_handler(MessageHandler(filters.COMMAND, feat_hotro.drop_wait_on_command), group=DROP_WAIT_HOTRO_GROUP)
    app.add_handler(TypeHandler(Update, apologize_for_late_update), group=-1)
    feat_guest.register(app)  # GUESTMODE 29/11: @bot in a chat the bot is not a member of


def main():
    if not config.BOT_TOKEN:
        raise SystemExit("Set TELEGRAM_BOT_TOKEN env var first. See README.md")
    _lock = _single_instance_lock()  # noqa: F841 — keep socket open
    db.init_db()
    from tgkit import tg_retry
    tg_retry.set_bot_kind("broker")
    builder = Application.builder().token(config.BOT_TOKEN)
    # CHANNELQ phần 2: typed-step keys are one slot per channel (core/confirm_channel.py)
    add_ct = getattr(builder, "context_types", None)
    if add_ct:
        builder = add_ct(ContextTypes(user_data=_cc.ChannelUserData))
    # TGNETRETRY 20/11: one shared request class retries short network trouble (3x, 1/2/4 s).
    add_request = getattr(builder, "request", None)
    # PTB's unset value is DefaultValue(None), not None: a plain `is None` check skipped this (no broker heartbeat file).
    if add_request and tg_retry.builder_request_unset(builder):  # a test harness may have set its own
        builder = add_request(tg_retry.make_request())
        add_gu = getattr(builder, "get_updates_request", None)
        if add_gu:
            builder = add_gu(tg_retry.make_get_updates_request())
    from tgkit import lang_request
    # BOTLANG dot 1: English for a broker who chose English, at the wire. INNERMOST on purpose: the relay and the
    # reply log above it still read the Vietnamese request, so Zalo / WhatsApp copies stay Vietnamese.
    lang_request.wrap_builder_request(builder)
    from intake import bridge_relay
    bridge_relay.wrap_builder_request(builder)
    from core import group_intake
    group_intake.wrap_builder_request(builder)  # GROUPINTAKE: never quote / react to a synthetic group message id
    from tgkit import reply_log_request
    reply_log_request.wrap_builder_request(builder)  # PILOTLOG: what Daisy sent/edited in a broker's chat
    tg_retry.wrap_builder_request(builder)  # MGFIX 14/12: retry OUTSIDE every wrapper above (they bypass the inner retry)
    # Some narrow test doubles predate PTB's post_init builder hook.
    # Production PTB always has it; retaining this fallback keeps startup
    # registration testable without weakening the real startup behavior.
    add_post_init = getattr(builder, "post_init", None)
    if add_post_init:
        builder = add_post_init(_post_init)
    # Intake waiting states (summary-card queue, stray photos, duplicate
    # questions, forward pairing) survive restarts (research 6/11).
    # CONCUR2 07/11: reuse SQLite connections (a new one costs ~2.9 ms here).
    from db.core import enable_connection_pool
    enable_connection_pool(wal=True)
    listing_parser.enable_parse_cache()
    # CONCUR 6/11: different brokers at once, each broker's updates in order.
    add_concurrency = getattr(builder, "concurrent_updates", None)
    if add_concurrency:
        from core import concurrency
        builder = add_concurrency(concurrency.PerUserUpdateProcessor())
    # 07/11: pace Bot API calls at Telegram's ~30/s; hearts are dropped
    # first, real messages wait and retry instead of ending in "trục trặc".
    add_rate_limiter = getattr(builder, "rate_limiter", None)
    if add_rate_limiter:
        from tgkit import tg_rate_limit
        builder = add_rate_limiter(tg_rate_limit.IntakeRateLimiter())
    add_persistence = getattr(builder, "persistence", None)
    if add_persistence:
        from core import state_persistence
        builder = add_persistence(state_persistence.IntakeStatePersistence())
    from tgkit import tg_safe
    tg_safe.install()  # STALEQ: late button presses must not drop the action
    app = builder.build()
    install_outbound_group_gate(app)
    install_group_gate(app)
    install_flood_gate(app)
    install_early_handlers(app)
    install_consent_gate(app)
    app.add_handler(CommandHandler("start", cmd_start))
    app.add_handler(CommandHandler("menu", cmd_menu))
    app.add_handler(CommandHandler("help", cmd_help))
    app.add_handler(CommandHandler("contacts", cmd_contacts))
    app.add_handler(CommandHandler("phone", cmd_phone))
    # Intake bridges: pairing codes; their drafts arrive via the outbox (intake.feat_bridge).
    app.add_handler(CommandHandler("linkzalo", feat_zalo.cmd_linkzalo))
    app.add_handler(CommandHandler("unlinkzalo", feat_zalo.cmd_unlinkzalo))
    app.add_handler(CommandHandler("linkwhatsapp", feat_whatsapp.cmd_linkwhatsapp))
    app.add_handler(CommandHandler("unlinkwhatsapp", feat_whatsapp.cmd_unlinkwhatsapp))
    app.add_handler(CommandHandler("edit", feat_listings.cmd_edit))
    app.add_handler(CommandHandler("clients", feat_clients.cmd_clients))
    app.add_handler(CommandHandler("viewings", feat_viewings.cmd_viewings))
    app.add_handler(CommandHandler("templates", feat_templates.cmd_templates))
    app.add_handler(CommandHandler("commission", feat_deals.cmd_commission))
    app.add_handler(CommandHandler("premium", feat_premium.cmd_premium))
    app.add_handler(CommandHandler("macdinh", feat_intake.cmd_macdinh))
    app.add_handler(CallbackQueryHandler(feat_intake.ldef_cb, pattern=r"^ldef:"))
    app.add_handler(CallbackQueryHandler(feat_renter_dispatch.nofit_cb, pattern=r"^nofit:"))
    app.add_handler(CallbackQueryHandler(feat_askq.callback, pattern=r"^askq:"))
    app.add_handler(CallbackQueryHandler(feat_share_questions.callback, pattern=r"^shq:"))   # SASKQ 08/12
    app.add_handler(CallbackQueryHandler(feat_availability.callback, pattern=r"^avl:"))      # AVAIL L3: A13 / A1c buttons
    app.add_handler(CommandHandler("approve", feat_premium.cmd_approve))
    app.add_handler(CommandHandler("testtier", feat_premium.cmd_test_tier))
    app.add_handler(CallbackQueryHandler(feat_premium.test_tier_cb,
                                         pattern=r"^testtier:"))
    app.add_handler(CommandHandler("pilotmode", feat_premium.cmd_pilot_mode))
    app.add_handler(CallbackQueryHandler(feat_premium.pilot_mode_cb,
                                         pattern=r"^pilotmode:"))
    app.add_handler(CommandHandler("matchstats", feat_match.cmd_matchstats))
    app.add_handler(CommandHandler("metrics", feat_metrics.cmd_metrics))
    app.add_handler(CommandHandler("deallog", feat_metrics.cmd_deallog))
    app.add_handler(CommandHandler("baocao", feat_metrics.cmd_baocao))
    app.add_handler(CommandHandler("shares", feat_shares.cmd_shares))
    # INLINEMODE 29/11: @bot <query> in any chat -> the broker's own listings as cards.
    from telegram.ext import InlineQueryHandler, ChosenInlineResultHandler
    from broker_clients import feat_inline
    # block=False: the per-person update lock would serialise a burst of keystrokes; the handler debounces itself.
    app.add_handler(InlineQueryHandler(feat_inline.inline_query_handler, block=False))
    app.add_handler(ChosenInlineResultHandler(feat_inline.chosen_inline_result_handler))
    app.add_handler(CommandHandler("skip", feat_listings.cmd_skip_photo_delete))
    app.add_handler(CommandHandler("hotro", feat_hotro.cmd_hotro))           # HOTRO 07/12
    app.add_handler(CommandHandler("baoloi", feat_hotro.cmd_hotro))          # HOTRO: /baoloi là tên khác của /hotro
    app.add_handler(CommandHandler("huy", feat_pilotbug.cmd_huy))            # huỷ báo lỗi đang chờ, không thì /huy cũ
    app.add_handler(CommandHandler("thongbao", feat_notify.cmd_thongbao))
    app.add_handler(CommandHandler("moi", feat_referral.cmd_moi))
    app.add_handler(CallbackQueryHandler(on_callback))
    # Group replies to broadcast messages (cross-broker matching).
    # Registered before on_text so group replies are caught first.
    app.add_handler(MessageHandler(
        filters.ChatType.GROUPS & filters.REPLY, feat_match.on_group_reply))
    app.add_handler(MessageHandler(
        filters.ChatType.PRIVATE & (
            filters.Sticker.ALL | filters.VOICE | filters.Document.ALL |
            filters.LOCATION | filters.VIDEO_NOTE | filters.VIDEO |
            filters.ANIMATION), on_unsupported_message))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, on_text))
    app.add_handler(MessageHandler(filters.PHOTO, feat_intake.on_photo))
    from account import feat_phone_verify  # BROKER-KHO: share-number button
    app.add_handler(MessageHandler(filters.ChatType.PRIVATE & filters.CONTACT, feat_phone_verify.on_contact))
    app.add_error_handler(on_error)
    register_jobs(app)
    import graceful_stop
    graceful_stop.register(app)
    log.info("Daisy is running…")
    # LO3 merge: GUESTMODE (guest_message) + SECRETARY (business_*) both widen the update list; ask for the union.
    _allowed = list(dict.fromkeys([str(t) for t in tg_guest.ALLOWED_UPDATES] + tg_business.allowed_updates()))
    app.run_polling(allowed_updates=_allowed)


if __name__ == "__main__":
    try:
        main()
    except SystemExit as e:
        _logsetup.log_system_exit("bot", e)
        raise

