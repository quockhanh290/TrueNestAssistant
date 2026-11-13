"""Telegram send pacing for the broker bot (owner popup 07/11).

Measured 07/11 on the 100-brokers-at-once harness run: 7.2 Bot API calls per
post (3.4 sends, 1 edit, 2.8 heart reactions), peak 80 per second, 5-6 s above
Telegram's ~30/s.  Without pacing those calls end in RetryAfter, the handler
aborts and the broker reads the "trục trặc" error.

Replaying the same run through a plain 30/s queue added p95 6.3 s to the first
reply, because the hearts took the room.  So:
- real messages (send, edit, callback answers...) queue at 30/s and are
  retried after Telegram's RetryAfter wait, up to MAX_RETRIES times;
- cosmetic calls (heart reaction, "typing") go only when the queue has room
  right now and are dropped otherwise, and never retried.
Replay without the hearts: first reply +0 s, card +1.9 s at worst.
"""
from __future__ import annotations

import logging

from telegram.error import RetryAfter
from telegram.ext import AIORateLimiter

log = logging.getLogger(__name__)

COSMETIC_ENDPOINTS = frozenset({"setMessageReaction", "sendChatAction"})
OVERALL_PER_SECOND = 30
GROUP_PER_MINUTE = 20
MAX_RETRIES = 2
# CONCFIX (e): hearts/typing go only while >= SOFT_MIN_FREE of the 30 slots are free
# in the current window; otherwise dropped (no queue, no late send).
SOFT_MIN_FREE = 10


class IntakeRateLimiter(AIORateLimiter):
    def __init__(self, overall_max_rate=OVERALL_PER_SECOND, overall_time_period=1,
                 group_max_rate=GROUP_PER_MINUTE, group_time_period=60,
                 max_retries=MAX_RETRIES):
        super().__init__(overall_max_rate=overall_max_rate,
                         overall_time_period=overall_time_period,
                         group_max_rate=group_max_rate,
                         group_time_period=group_time_period,
                         max_retries=max_retries)
        self.dropped = 0

    def free_slots(self):
        """Free slots in the current overall window (real calls counted)."""
        base = self._base_limiter
        if base is None:
            return OVERALL_PER_SECOND
        base.has_capacity(0)  # leaks the bucket up to now
        return int(base.max_rate - base._level)

    def _room_now(self):
        base = self._base_limiter
        return (self._retry_after_event.is_set()
                and (base is None or base.has_capacity(SOFT_MIN_FREE)))

    async def process_request(self, callback, args, kwargs, endpoint, data,
                              rate_limit_args):
        if endpoint in COSMETIC_ENDPOINTS:
            if not self._room_now():
                self.dropped += 1
                return True
            try:
                return await self._run_request(
                    chat=data.get("chat_id") is not None, group=False,
                    callback=callback, args=args, kwargs=kwargs)
            except RetryAfter:
                self.dropped += 1
                return True
        return await super().process_request(
            callback, args, kwargs, endpoint, data, rate_limit_args)
