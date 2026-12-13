"""Shared reminder sender and five-minute dispatcher."""
import argparse
import asyncio
import datetime as dt
import inspect
import logging

from telegram import InlineKeyboardButton, InlineKeyboardMarkup
from telegram.error import Forbidden

import db
from db import remindlog, vntime
from db import remind_budget
from db import viewings
from db import premium

from reminders import feat_remind_viewings
from reminders import feat_remind_digests
from reminders import feat_remind_backlog
from core.utils import get_pronoun

log = logging.getLogger("linh")


async def premium_expiry(rs, now):
    """Tell each expired paid broker exactly once via remindlog."""
    if premium.premium_expiry_suppressed():
        return
    for row in premium.expired_pro_brokers(now=now):
        broker_id = row["user_id"]
        markup = InlineKeyboardMarkup([[InlineKeyboardButton(
            "💎 Xem gói", callback_data="premium:plans")]])
        await rs.send(
            "premium_expiry", broker_id,
            [(str(broker_id), str(row["tier_expires_at"]))],
            f"Gói Premium của {get_pronoun(broker_id)} đã hết hạn ạ. "
            "Từ nay tài khoản dùng gói Miễn phí; xem lại các gói bên dưới nhé.",
            markup=markup, pref="notify_trial", now=now)


async def pilot_nudge(rs, now):
    from account import feat_pilotbug
    await feat_pilotbug.nudge_run(rs, now)


HANDLERS = [
    # PILOTBUG 06/12: ngày 1/3/7 từ 10:00 VN. Đứng đầu để đếm «x/15 việc» trước khi bản tin của chính nhịp này
    # được gửi (bản tin gửi rồi sẽ tính là việc T14 đã làm).
    ("pilot_nudge", pilot_nudge),
    ("premium_expiry", premium_expiry),
    ("viewings", feat_remind_viewings.run),
    ("digests", feat_remind_digests.run),
    ("backlog", feat_remind_backlog.run),
]


class ReminderSender:
    def __init__(self, bot, dry_run=False):
        self.bot = bot
        self.dry_run = dry_run
        self.planned = []

    async def send(self, kind, broker_id, keys, text, markup=None, pref=None,
                   max_attempts=1, parse_mode="HTML", on_sent=None, now=None):
        now = now or vntime.now()
        now_ts = vntime.to_ts(now)
        from db import outbox_block
        if outbox_block.is_not_started(broker_id):
            return "deferred_not_started"
        # SIMFIX 2: the broker's own quiet hours hold every automatic message except the viewing reminder
        # (owner 25/10). Nothing is logged: the handler offers it again on the next tick, so it goes out
        # as soon as the quiet hours end, while the handler's own window is still open.
        if kind != "viewing_pre" and db.broker_quiet_until(broker_id, now_ts) > now_ts:
            return "deferred_quiet"
        if not remind_budget.may_send(broker_id, kind, now):
            for ref_id, window_key in keys:
                remindlog.record_skip(kind, ref_id, window_key, broker_id,
                                      "skipped_cap", now_ts)
            return "skipped_cap"
        if self.dry_run:
            if pref:
                db.get_notify_prefs(broker_id)[pref]
            buttons = []
            if markup:
                for row in markup.inline_keyboard:
                    buttons.extend({"label": b.text, "callback_data": b.callback_data} for b in row)
            self.planned.append({"kind": kind, "broker_id": broker_id, "keys": keys,
                                 "text": text, "buttons": buttons})
            return "planned"
        # GROUPGATE: a broker outside the test group is handled by the broker bot's one send door
        # (tgkit.tg_rate_limit, REMINDGATE2): the message is not sent, the log keeps it as handled.
        if pref and not db.get_notify_prefs(broker_id)[pref]:
            for ref_id, window_key in keys:
                remindlog.record_skip(kind, ref_id, window_key, broker_id,
                                      "skipped_pref", now_ts)
            return "skipped_pref"
        entries = [(kind, ref_id, window_key) for ref_id, window_key in keys]
        claimed = (remindlog.claim(kind, keys[0][0], keys[0][1], broker_id,
                                   now_ts, max_attempts) if len(keys) == 1
                   else remindlog.claim_many(entries, broker_id, now_ts, max_attempts=max_attempts))
        if not claimed:
            return "duplicate"
        try:
            await self.bot.send_message(broker_id, text, reply_markup=markup,
                                        parse_mode=parse_mode)
        except Forbidden as exc:
            not_started = outbox_block.is_not_started_error(exc)
            if not_started:
                outbox_block.mark_not_started(broker_id, str(exc))
            status = "skipped_not_started" if not_started else "skipped_blocked"
            for ref_id, window_key in keys:
                remindlog.mark_skipped(kind, ref_id, window_key, status)
            return status
        except Exception as exc:
            for ref_id, window_key in keys:
                remindlog.mark_failed(kind, ref_id, window_key, str(exc),
                                      error_obj=exc, now_ts=now_ts)
            return "failed"
        for ref_id, window_key in keys:
            remindlog.mark_sent(kind, ref_id, window_key, now_ts)
        if kind in ("viewing_pre", "viewing_feedback"):
            for ref_id, _window_key in keys:
                row = viewings.get_viewing(ref_id)
                if row:
                    mention_keys = ("viewing:%s" % ref_id,
                                    "client:%s" % row.get("client_id"))
                    if kind == "viewing_feedback":
                        mention_keys += ("feedback:%s" % ref_id,)
                    remind_budget.record_mentions(broker_id, mention_keys, now)
        if on_sent:
            result = on_sent()
            if inspect.isawaitable(result):
                await result
        return "sent"

    def once(self, kind, ref_id, window_key, now=None):
        now = now or vntime.now()
        if self.dry_run:
            return not remindlog.exists(kind, ref_id, window_key)
        if not remindlog.claim(kind, ref_id, window_key, 0, vntime.to_ts(now)):
            return False
        remindlog.mark_sent(kind, ref_id, window_key, vntime.to_ts(now))
        return True


def in_quiet_hours(now):
    local = now.astimezone(vntime.VN_TZ)
    return local.hour < 8 or local.hour >= 21


def off_button(pref):
    return InlineKeyboardButton("Tắt thông báo này", callback_data="notify:off:" + pref)


def three_day_bucket(day):
    return (day - dt.date(2026, 1, 1)).days // 3


async def reminder_tick(ctx, now=None):
    now = now or vntime.now()
    rs = ReminderSender(ctx.bot)
    for name, handler in HANDLERS:
        try:
            await handler(rs, now)
        except Exception:
            log.exception("reminder handler failed: %s", name)


async def purge_reminder_log_job(ctx):
    remindlog.purge_older_than(90, vntime.to_ts(vntime.now()))


async def _dry_run(now):
    rs = ReminderSender(None, dry_run=True)
    for name, handler in HANDLERS:
        try:
            await handler(rs, now)
        except Exception:
            log.exception("reminder handler failed: %s", name)
    for item in rs.planned:
        print(item)


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--now")
    args = parser.parse_args(argv)
    if not args.dry_run:
        parser.error("--dry-run is required")
    now = dt.datetime.fromisoformat(args.now).astimezone(vntime.VN_TZ) if args.now else vntime.now()
    asyncio.run(_dry_run(now))


if __name__ == "__main__":
    main()
