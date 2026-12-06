"""Proactive bot notifications + /thongbao preferences.

Khanh 2026-10-16: bot must proactively notify brokers when needed —
matching leads, quality drops, trial expiry, new bookings.
"""
import logging
import html
import sqlite3

from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update, WebAppInfo
from telegram.ext import ContextTypes

import db
import db.listing_rules as listing_rules
from db.viewings import format_share_booking_lines
from core.utils import get_pronoun, viewing_detail_url, webapp_url

log = logging.getLogger("linh")


async def send_listing_match_notice(ctx, payload):
    """Render the domain-produced S8 notice as a Telegram message."""
    from db.listing_match_notice import new_listing_match_notice
    from telegram.error import Forbidden
    from db import remindlog
    broker_id = payload.get("broker_id")
    now_ts = payload.get("now_ts") or db.core._now()
    notice = new_listing_match_notice(broker_id, payload.get("listing_id"), now_ts)
    if not notice:
        return
    rows = [[InlineKeyboardButton(b["text"], callback_data=b["callback_data"])]
            for b in notice["buttons"]]
    # T13FIX 06/12: close the claimed reminder_log rows like reminders/feat_reminders.py does; before this they stayed
    # 'claimed' and pilot_progress T13 («Nhận tin căn phù hợp với khách») never counted. Errors still propagate.
    claims = notice.get("claims") or []
    try:
        await ctx.bot.send_message(chat_id=broker_id, text=notice["text"],
                                   parse_mode="HTML",
                                   reply_markup=InlineKeyboardMarkup(rows))
    except Forbidden:
        for ref_id, window_key in claims:
            remindlog.mark_skipped("listing_match", ref_id, window_key, "skipped_blocked")
        raise
    except Exception as exc:
        for ref_id, window_key in claims:
            remindlog.mark_failed("listing_match", ref_id, window_key, str(exc), error_obj=exc, now_ts=now_ts)
        raise
    sent_at = db.core._now()
    for ref_id, window_key in claims:
        remindlog.mark_sent("listing_match", ref_id, window_key, sent_at)


async def send_client_match_notice(ctx, payload):
    """PILOTBUG D (T13): M1 «căn sẵn có hợp khách vừa nhập»; đóng reminder_log như send_listing_match_notice."""
    from db.client_match_notice import client_match_notice
    from telegram.error import Forbidden
    from db import remindlog
    broker_id = payload.get("broker_id")
    now_ts = payload.get("now_ts") or db.core._now()
    notice = client_match_notice(broker_id, payload.get("client_id"), now_ts)
    if not notice:
        return
    rows = [[InlineKeyboardButton(notice["open_label"], web_app=WebAppInfo(url=webapp_url(notice["open_path"])))],
            [InlineKeyboardButton(notice["off_label"], callback_data=notice["off_callback"])]]
    claims = notice["claims"]
    try:
        await ctx.bot.send_message(chat_id=broker_id, text=notice["text"], parse_mode="HTML",
                                   reply_markup=InlineKeyboardMarkup(rows))
    except Forbidden:
        for ref_id, window_key in claims:
            remindlog.mark_skipped("listing_match", ref_id, window_key, "skipped_blocked")
        raise
    except Exception as exc:
        for ref_id, window_key in claims:
            remindlog.mark_failed("listing_match", ref_id, window_key, str(exc), error_obj=exc, now_ts=now_ts)
        raise
    sent_at = db.core._now()
    for ref_id, window_key in claims:
        remindlog.mark_sent("listing_match", ref_id, window_key, sent_at)


def _prefs_text(uid):
    prefs = db.get_notify_prefs(uid)
    lines = [f"🔔 <b>Thông báo của {get_pronoun(uid)}:</b>", ""]
    for pref, label in db.NOTIFY_PREF_LABELS.items():
        state = "✅ Bật" if prefs.get(pref) else "❌ Tắt"
        lines.append(f"• {label}: {state}")
    return "\n".join(lines)




def _prefs_kb(uid, page=0):
    prefs = db.get_notify_prefs(uid)
    entries = list(db.NOTIFY_PREF_LABELS.items())
    per_page = 3
    visible = entries[page * per_page:(page + 1) * per_page]
    rows = [[InlineKeyboardButton(
        f"{'✅' if prefs.get(pref, True) else '❌'} {label}",
        callback_data=f"notify:pref:{pref}")] for pref, label in visible]
    nav = []
    if page:
        nav.append(InlineKeyboardButton("⬅️", callback_data=f"notify:page:{page - 1}"))
    if (page + 1) * per_page < len(entries):
        nav.append(InlineKeyboardButton("➡️ Xem thêm", callback_data=f"notify:page:{page + 1}"))
    if nav:
        rows.append(nav)
    rows.append([InlineKeyboardButton("☰ Trang chính", callback_data="menu:back")])
    return InlineKeyboardMarkup(rows)


async def cmd_thongbao(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """Show notification preferences with toggle buttons."""
    uid = update.effective_user.id
    await update.message.reply_text(
        _prefs_text(uid), parse_mode="HTML",
        reply_markup=_prefs_kb(uid))


async def notify_pref_toggle(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """Toggle one preference. Callback: notify:pref:<pref> or notify:off:<pref>."""
    q = update.callback_query
    await q.answer()
    uid = q.from_user.id
    parts = (q.data or "").split(":")
    if len(parts) >= 3 and parts[1] == "page":
        await q.edit_message_text(_prefs_text(uid), parse_mode="HTML",
                                  reply_markup=_prefs_kb(uid, int(parts[2])))
        return
    pref = parts[2] if len(parts) > 2 else ""
    if pref not in db.NOTIFY_PREFS:
        return
    if parts[1] == "off":
        # one-tap unsubscribe from a proactive DM
        db.set_notify_pref(uid, pref, False)
        await q.edit_message_text(
            f"Đã tắt thông báo <b>{db.NOTIFY_PREF_LABELS[pref]}</b>.\n"
            f"Bật lại bằng /thongbao nhé.",
            parse_mode="HTML")
        return
    # toggle
    prefs = db.get_notify_prefs(uid)
    new_val = not prefs.get(pref, True)
    db.set_notify_pref(uid, pref, new_val)
    try:
        await q.edit_message_text(
            _prefs_text(uid), parse_mode="HTML",
            reply_markup=_prefs_kb(uid))
    except Exception as e:
        log.warning("prefs edit failed: %s", e)


async def notify_quality_drop(ctx, broker_id, listing_id, old_score, new_score,
                              top_missing):
    """DM broker when a listing's quality score drops below 50."""
    prefs = db.get_notify_prefs(broker_id)
    if not prefs.get("notify_quality", True):
        return
    lst = db.get_listing(listing_id)
    if not lst:
        return
    p = lst.get("parsed") or {}
    import html
    title = html.escape(listing_rules.listing_display_name(p))
    tips = "\n".join(f"• {html.escape(str(m))}" for m in (top_missing or [])[:3])
    try:
        await ctx.bot.send_message(
            chat_id=broker_id,
            text=(
                f"📉 Tin <b>{title}</b> của {get_pronoun(broker_id)} đang có điểm {new_score}đ"
                f" (trước {old_score}đ)\n\n"
                f"💡 Bổ sung để tăng điểm:\n{tips}\n\n"
                f"Tin điểm cao dễ được khách chọn hơn!"),
            parse_mode="HTML",
            reply_markup=InlineKeyboardMarkup([[
                InlineKeyboardButton(
                    "✏️ Bổ sung ngay",
                    web_app=WebAppInfo(url=webapp_url(
                        "/listings/" + listing_id + "/edit")))]]),   # APPLINK2: the form, not the view
        )
    except Exception as e:
        log.warning("quality drop notify failed: %s", e)


async def notify_trial_expiring(ctx, broker_id, feature, remaining):
    """DM broker when 1 trial remains for a gated feature."""
    prefs = db.get_notify_prefs(broker_id)
    if not prefs.get("notify_trial", True):
        return
    feature_names = {
        "send2client": "Gửi tin cho khách",
        "xbroker_match": "Liên môi giới",
    }
    tier = db.TRIAL_TIER.get(feature, "pro") if hasattr(db, "TRIAL_TIER") else "pro"
    try:
        await ctx.bot.send_message(
            chat_id=broker_id,
            text=(
                f"🎁 {get_pronoun(broker_id).capitalize()} còn <b>1/3</b> lượt dùng thử"
                f" <b>{feature_names.get(feature, feature)}</b>\n\n"
                f"Nâng cấp gói {tier.upper()} để dùng không giới hạn nhé!"),
            parse_mode="HTML",
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton(
                    "⭐ Xem gói",
                    callback_data="menu:premium")],
                [InlineKeyboardButton(
                    "🔕 Tắt thông báo này",
                    callback_data="notify:off:notify_trial")],
            ]),
        )
    except Exception as e:
        log.warning("trial expiring notify failed: %s", e)


async def notify_velocity_warning(ctx, broker_id, count, window_min):
    """DM broker when refresh velocity looks suspicious (Khanh 2026-10-16)."""
    prefs = db.get_notify_prefs(broker_id)
    if not prefs.get("notify_quality", True):
        return
    try:
        await ctx.bot.send_message(
            chat_id=broker_id,
            text=(
                f"⚠️ {get_pronoun(broker_id).capitalize()} vừa cập nhật <b>{count} tin</b>"
                f" trong {window_min} phút\n\n"
                "Tốc độ này khó có thể kiểm tra kỹ từng tin.\n"
                "Hệ thống sẽ ưu tiên kiểm tra ngẫu nhiên các tin này.\n\n"
                "Nếu phát hiện báo sai, điểm uy tín sẽ bị trừ."),
            parse_mode="HTML",
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton(
                    "🔕 Tắt thông báo này",
                    callback_data="notify:off:notify_quality")],
            ]),
        )
    except Exception as e:
        log.warning("velocity warning notify failed: %s", e)


def build_booking_message(broker_id, booking, nudge=False):
    """(text, keyboard rows) of the /s/ booking message, or None when the broker turned booking notices off.

    The number comes from the database now (hidden until the broker confirms, UX-FIX Q1-B); `nudge` adds the
    6-hour reminder line (Q5) in front of the same lines and keyboard."""
    prefs = db.get_notify_prefs(broker_id)
    if not prefs.get("notify_booking", True):
        return None
    try:
        lst = db.get_listing(booking.get("listing_id")) if booking.get("listing_id") else None
    except sqlite3.OperationalError:
        # Legacy databases may not have tg_listings yet; missing data is safe.
        lst = None
    payload = {**booking, "broker_id": broker_id}
    stored = db.share.get_share_booking(booking.get("booking_id")) if booking.get("booking_id") else None
    if stored:
        payload.pop("phone", None)       # UX-FIX Q1-B: the number is read from the database now, never from the queue
        view = db.share.contact_view(stored)
        payload.update(view)
        payload["note"] = view.get("note", stored.get("note") or "")
        payload["name"] = payload.get("name") or stored.get("name")
    else:
        payload["phone_hidden"] = False  # old queued row from before Q1-B (no booking id): shown as before
    p = (lst.get("parsed") if lst else {}) or {}
    if not payload.get("listing_label"):
        payload["listing_label"] = listing_rules.listing_display_name(p)
    lines = format_share_booking_lines(payload)
    if nudge:
        from db.brokers import broker_pronoun
        lines = [f"⏰ Khách đặt lịch xem 6 giờ trước, {broker_pronoun(broker_id)} chưa trả lời", ""] + lines[2:]
    text = "\n".join(lines)
    vid = booking.get("viewing_id", "")
    # APPLINK2 (Khanh 29/11): v3 opens this very viewing; v2 has no /viewings/:id and keeps the pending tab.
    detail_url = viewing_detail_url(vid) or webapp_url("/viewings", tab="pending")
    detail_row = [InlineKeyboardButton("👀 Xem chi tiết", web_app=WebAppInfo(url=detail_url))]
    rows = [[
        InlineKeyboardButton("✅ Xác nhận", callback_data=f"vw:cf:{vid}"),
        InlineKeyboardButton("🕙 Đổi giờ", callback_data=f"vw:rs:{vid}"),
        InlineKeyboardButton("🚫 Từ chối", callback_data=f"vw:dc:{vid}")], detail_row]
    try:
        import datetime as _dt
        from db import viewing_bands, vntime
        from broker_clients.feat_viewings import band_hour_rows
        pending = db.get_viewing(vid) if vid else None
        band = (pending or {}).get("preferred_band")
        if band in viewing_bands.BANDS:
            day = _dt.datetime.fromtimestamp(pending["scheduled_at"], vntime.VN_TZ).date()
            rows = band_hour_rows(vid, viewing_bands.confirmable_hours(day, band)) + [detail_row]
    except Exception as e:
        log.warning("booking notify band hours failed: %s", e)
    try:
        contact = db.share.released_contact_for_viewing(vid) if vid else None
    except sqlite3.OperationalError:
        contact = None  # legacy/partial databases without share_bookings keep the old no-link notice
    if contact and contact.get("link"):
        from db.share import CONTACT_CHANNEL_LABEL
        label = CONTACT_CHANNEL_LABEL.get(contact["contact_channel"], "Gọi")
        rows.append([InlineKeyboardButton(f"Nhắn {label}", url=contact["link"])])
    return text, rows


async def notify_new_booking(ctx, broker_id, booking, raise_errors=False):
    """DM broker in real-time when a client books via share page.

    booking: dict with name, listing_id, preferred_date, token. With raise_errors a failed send is raised so
    the persistent send queue can retry it (Q4); otherwise it is only logged.
    """
    import html

    if booking.get("kind") == "amenity_report":
        if not db.get_notify_prefs(broker_id).get("notify_booking", True):
            return
        lst = db.get_listing(booking.get("listing_id")) or {}
        p = lst.get("parsed") or {}
        title = html.escape(listing_rules.listing_display_name(p))
        try:
            await ctx.bot.send_message(
                chat_id=broker_id,
                text=("⚠️ <b>Khách báo tiện ích chưa đúng</b>\n\n"
                      f"🏠 {title}\nHãy kiểm tra và sửa tin nếu cần."),
                parse_mode="HTML")
        except Exception as e:
            log.warning("amenity report notify failed: %s", e)
        return
    built = build_booking_message(broker_id, booking)
    if built is None:
        return
    text, rows = built
    try:
        await ctx.bot.send_message(
            chat_id=broker_id,
            text=text,
            parse_mode="HTML",
            reply_markup=InlineKeyboardMarkup(rows),
        )
    except Exception as e:
        log.warning("booking notify failed: %s", e)
        if raise_errors:
            raise


async def notify_stale_listings(ctx, broker_id, stale):
    """DM broker about listings older than 14 days.

    stale: list of (listing_id, title, age_days). Respects the
    notify_quality preference (freshness is a quality signal).
    """
    prefs = db.get_notify_prefs(broker_id)
    if not prefs.get("notify_quality", True):
        return
    if not stale:
        return
    n = len(stale)
    import html
    lines = "\n".join(
        f"• {html.escape(str(t))} ({int(a)} ngày)" for _, t, a in stale[:5]
    )
    if n > 5:
        lines += f"\n• ... và {n - 5} tin khác"
    try:
        await ctx.bot.send_message(
            chat_id=broker_id,
            text=(
                f"📅 <b>{n} tin của {get_pronoun(broker_id)} đã cũ (&gt;14 ngày)</b>\n\n"
                f"{lines}\n\n"
                f"Tin cũ khó được khách chọn. Cập nhật trạng thái nhé!"),
            parse_mode="HTML",
            reply_markup=InlineKeyboardMarkup([[
                InlineKeyboardButton(
                    "🔄 Cập nhật trong web app",
                    web_app=WebAppInfo(url=webapp_url()))]]),
        )
    except Exception as e:
        log.warning("stale notify failed: %s", e)


async def sweep_stale_listings(ctx):
    """Weekly sweeper: DM every broker that has listings >14 days stale.

    Intended trigger: bot job_queue weekly run (parent wires the schedule).
    Uses confirmed_at (last "still available" confirmation, db.confirmed_ts).
    """
    import time
    now = time.time()
    cutoff = now - 14 * 86400
    try:
        brokers = db.list_brokers()
    except Exception as e:
        log.warning("stale sweep: list_brokers failed: %s", e)
        return
    for b in brokers:
        uid = b.get("user_id")
        if not uid:
            continue
        try:
            rows = db.list_broker_listings(
                uid, limit=200, offset=0,
                statuses=("submitted", "active", "uncertain"))
        except Exception:
            continue
        stale = []
        for r in rows:
            ts = db.fresh_ts(r)
            age_d = (now - ts) / 86400
            if age_d > 14:
                p = r.get("parsed") or {}
                title = listing_rules.listing_display_name(p)
                stale.append((r["id"], title, age_d))
        if stale:
            await notify_stale_listings(ctx, uid, stale)


async def notify_false_refresh(ctx, broker_id, listing_title, old_score,
                               new_score, false_count):
    """DM broker a reputation warning after a false refresh claim.

    Called when a listing the broker marked "available" via refresh is
    later found to be rented. -10 profile points per strike; 3 strikes ->
    7-day propose cooldown.
    """
    import html
    from core.utils import broker_profile_score  # noqa: E402
    _ = broker_profile_score  # referenced for clarity; scores passed in
    if false_count >= db.FALSE_REFRESH_BAN_COUNT:
        tail = (f"🚫 {get_pronoun(broker_id).capitalize()} đã bị hạn chế quyền đề xuất trong 7 ngày.")
    else:
        left = db.FALSE_REFRESH_BAN_COUNT - false_count
        tail = (f"Báo sai {left} lần nữa sẽ bị hạn chế quyền propose.")
    try:
        await ctx.bot.send_message(
            chat_id=broker_id,
            text=(
                f"⚠️ <b>Cảnh báo uy tín</b>\n\n"
                f"Tin \"{html.escape(str(listing_title))}\" {get_pronoun(broker_id)} báo \"còn trống\"\n"
                f"nhưng thực tế đã cho thuê.\n\n"
                f"Điểm uy tín: {'—' if old_score is None else old_score} → {'—' if new_score is None else new_score} (-10đ)\n"
                f"{tail}"),
            parse_mode="HTML",
        )
    except Exception as e:
        log.warning("false refresh notify failed: %s", e)


async def penalize_false_refresh(ctx, listing_id):
    """Apply the full false-refresh penalty pipeline for a listing.

    Returns the penalty dict from db.flag_false_refresh, or None.
    Intended callers: dedup flow, client feedback handler, admin check.
    """
    from core.utils import broker_profile_score  # noqa: E402
    lst = db.get_listing(listing_id)
    if not lst:
        return None
    broker_id = lst.get("broker_id")
    before = broker_profile_score(broker_id).get("score")
    result = db.flag_false_refresh(listing_id)
    if not result:
        return None
    after = broker_profile_score(broker_id).get("score")
    p = lst.get("parsed") or {}
    title = html.escape(listing_rules.listing_display_name(p))
    await notify_false_refresh(ctx, broker_id, title, before, after,
                               result["false_count"])
    return result


async def penalize_false_amenity(ctx, listing_id):
    """Apply penalty for false amenities/highlights (gaming the score).

    Same penalty track as false refresh: -10đ per incident, 7-day propose
    ban at 3 strikes. (Khanh 2026-10-16: punish score gaming.)
    """
    from core.utils import broker_profile_score  # noqa: E402
    lst = db.get_listing(listing_id)
    if not lst:
        return None
    broker_id = lst.get("broker_id")
    before = broker_profile_score(broker_id).get("score")
    result = db.flag_false_refresh(listing_id)  # same counter/penalty
    if not result:
        return None
    after = broker_profile_score(broker_id).get("score")
    p = lst.get("parsed") or {}
    title = html.escape(listing_rules.listing_display_name(p))
    pn = get_pronoun(broker_id)
    msg = (
        f"⚠️ <b>Cảnh báo uy tín</b>\n\n"
        f"Tin \"{title}\" của {pn} bị khách báo "
        f"<b>tiện ích không đúng thực tế</b>.\n\n"
        f"Điểm uy tín: {'—' if before is None else before} → {'—' if after is None else after} (-10đ)\n"
        f"Số lần vi phạm: {result['false_count']}\n\n"
        f"💡 Chỉ ghi những tiện ích <b>có thật</b>. "
        f"Khai khống để lấy điểm sẽ bị phạt nặng."
    )
    if result["false_count"] >= 3:
        msg += "\n\n🚫 {pn} đã vi phạm 3 lần — bị cấm propose 7 ngày.".format(pn=pn)
    try:
        await ctx.bot.send_message(broker_id, msg, parse_mode="HTML")
    except Exception:
        pass
    return result
