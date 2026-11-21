"""Telegram adapter that sends cross-bot outage and recovery notifications."""
from __future__ import annotations

import logging
import time

from core import config
from tgkit import bot_health

log = logging.getLogger(__name__)


async def monitor_job(context):
    own_kind = context.job.data["bot_kind"]
    own = bot_health.status(own_kind)
    states = {kind: bot_health.status(kind) for kind in bot_health.BOT_KINDS}
    if own["delayed"]:
        if all(item["delayed"] for item in states.values()):
            log.error("Both Telegram bots are delayed; no live bot can notify admin")
        return
    admin_id = config.ADMIN_TELEGRAM_ID
    if not admin_id:
        log.warning("ADMIN_TELEGRAM_ID missing; Telegram bot health alerts stay in logs")
        return
    now = time.time()
    for kind, item in states.items():
        if item["delayed"]:
            failure_since = now - item["silence_seconds"]
            if not bot_health.claim_down(kind, failure_since):
                continue
            try:
                await context.bot.send_message(admin_id, bot_health.down_text(kind))
            except Exception:
                bot_health.release_down(kind)
                log.exception("Could not send Telegram outage alert for %s", kind)
        else:
            claim = bot_health.claim_recovery(kind)
            if claim is None:
                continue
            claimed, failure_since = claim
            try:
                await context.bot.send_message(
                    admin_id, bot_health.recovered_text(kind, int(now - failure_since)))
            except Exception:
                bot_health.finish_recovery(claimed, False, kind)
                log.exception("Could not send Telegram recovery alert for %s", kind)
            else:
                bot_health.finish_recovery(claimed, True, kind)
