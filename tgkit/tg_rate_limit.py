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

BRIDGELANE (27/11, Khanh duyệt hướng c): the bridge re-posts each Zalo/WA original into the
broker's Telegram chat (2 calls per post). Measured at 100 brokers posting Zalo + WA + TG
together: ~70 calls/s wanted against 30/s, replies/cards waited p95 5-6 s, max 12.9 s.
Those re-posts are LOW priority: they wait while any normal call is queued here or while
fewer than LOW_RESERVE slots are free, but never longer than LOW_MAX_WAIT (no starvation).

CHATPACE (27/11, Khanh duyệt cổng "gửi dồn 10 tin: 0 lần 429"): Telegram asks for at most ~1
message/second in one chat, short bursts tolerated (Bot FAQ; burst size not documented). A bridge
post puts ~7 calls into the broker's own chat within ~6 s; a broker forwarding several posts at
once overran it and, after MAX_RETRIES, messages failed. Each private chat now has its own bucket:
PER_CHAT_BURST messages at once, then PER_CHAT_RATE per second. Only calls that create a message
are paced (edits, callback answers, hearts, "typing" are not; groups keep their 20/min limiter).
"""
from __future__ import annotations

import asyncio
import logging
import time

from aiolimiter import AsyncLimiter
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
LOW_RESERVE = 10       # slots a re-post leaves free for replies/cards
LOW_MAX_WAIT = 4.0     # seconds a re-post may be held back, then it queues like the rest
LOW_POLL = 0.05
PER_CHAT_RATE = 1.0    # messages/second into one private chat
PER_CHAT_BURST = 3     # messages one chat may get at once before pacing starts
PER_CHAT_KEEP = 2000   # idle per-chat buckets are pruned above this many
MESSAGE_ENDPOINTS = frozenset({
    "sendMessage", "sendPhoto", "sendMediaGroup", "sendDocument", "sendVideo", "sendAnimation",
    "sendAudio", "sendVoice", "sendVideoNote", "sendSticker", "sendLocation", "sendVenue",
    "sendContact", "sendPoll", "sendDice", "sendInvoice", "sendPaidMedia", "copyMessage",
    "copyMessages", "forwardMessage", "forwardMessages"})


def stand_in_result(endpoint, chat_id):
    """What Telegram would answer, with message_id 0 (no real message has id 0): callers keep working, nothing is
    retried, and the send is never mistaken for «the broker blocked the bot» (no Forbidden is raised)."""
    if endpoint in ("copyMessage",):
        return {"message_id": 0}
    if endpoint in ("copyMessages", "forwardMessages"):
        return [{"message_id": 0}]
    message = {"message_id": 0, "date": int(time.time()), "chat": {"id": int(chat_id), "type": "private"}}
    if endpoint == "sendMediaGroup":
        return [message]
    return message


def is_low_priority():
    """True inside the bridge's re-post of an original (intake.bridge_relay.suppress_relay)."""
    try:
        from intake import bridge_relay
        return bool(bridge_relay._suppressed.get())
    except Exception:  # noqa: BLE001 - priority is an optimisation, never an error
        return False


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
        self.high_waiting = 0      # normal calls inside process_request that have not started yet
        self.low_held = 0          # re-posts held back at least once (for logs/tests)
        self._chat_buckets = {}    # private chat id -> (FIFO lock, AsyncLimiter) (CHATPACE)
        self.chat_paced = 0        # messages that had to wait for their chat's bucket
        self.gate_bot = None       # REMINDGATE2: set by bot.py once the broker bot exists (None = no group check)
        self.gate_dropped = 0      # messages not sent: recipient outside the test group

    def _chat_bucket(self, endpoint, data):
        if endpoint not in MESSAGE_ENDPOINTS:
            return None
        try:
            chat_id = int((data or {}).get("chat_id"))
        except (TypeError, ValueError):
            return None              # @channel usernames etc.: not a private chat
        if chat_id <= 0:
            return None              # groups/channels: group limiter applies
        bucket = self._chat_buckets.get(chat_id)
        if bucket is None:
            if len(self._chat_buckets) >= PER_CHAT_KEEP:
                for cid in [c for c, (lock, b) in self._chat_buckets.items()
                            if not lock.locked() and b.has_capacity(PER_CHAT_BURST)]:
                    del self._chat_buckets[cid]
            # asyncio.Lock wakes waiters first-come first-served; AsyncLimiter alone does not,
            # and messages into one chat must keep the order they were asked in.
            bucket = (asyncio.Lock(), AsyncLimiter(PER_CHAT_BURST, PER_CHAT_BURST / PER_CHAT_RATE))
            self._chat_buckets[chat_id] = bucket
        return bucket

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

    async def _group_gate_drop(self, endpoint, data, rate_limit_args):
        """REMINDGATE2 door 1: stand-in result when a new message to a private chat must not go out, else None.
        Only new messages to a private chat (chat_id > 0) without business_connection_id (a customer's chat in the
        Business secretary is not a broker); edits, callback answers, getChatMember and group posts pass untouched."""
        if self.gate_bot is None or endpoint not in MESSAGE_ENDPOINTS:
            return None
        data = data or {}
        if data.get("business_connection_id"):
            return None
        try:
            chat_id = int(data.get("chat_id"))
        except (TypeError, ValueError):
            return None
        if chat_id <= 0:
            return None
        from core import group_gate
        if group_gate.is_pass(rate_limit_args):
            return None
        try:
            if await group_gate.outbound_allowed(chat_id, self.gate_bot, endpoint):
                return None
        except Exception:  # noqa: BLE001 - the gate never breaks a send; allowed_async has its own grace rule
            log.warning("groupgate check failed for a send; sent anyway", exc_info=True)
            return None
        self.gate_dropped += 1
        return stand_in_result(endpoint, chat_id)

    async def process_request(self, callback, args, kwargs, endpoint, data,
                              rate_limit_args):
        dropped = await self._group_gate_drop(endpoint, data, rate_limit_args)
        if dropped is not None:
            return dropped
        if isinstance(rate_limit_args, dict):      # our marker; AIORateLimiter takes an int (max retries) or None
            rate_limit_args = rate_limit_args.get("max_retries")
        if endpoint in COSMETIC_ENDPOINTS:
            if not self._room_now():
                self.dropped += 1
                return True
            try:
                return await self._run_request(
                    chat=data.get("chat_id") is not None, group=False,
                    allow_paid_broadcast=data.get("allow_paid_broadcast", False),   # PTB 22.8 requires it
                    callback=callback, args=args, kwargs=kwargs)
            except RetryAfter:
                self.dropped += 1
                return True
        bucket = self._chat_bucket(endpoint, data)
        if bucket is not None:
            lock, limiter = bucket
            async with lock:
                if not limiter.has_capacity():
                    self.chat_paced += 1
                await limiter.acquire()
        if is_low_priority():
            deadline = time.monotonic() + LOW_MAX_WAIT
            held = False
            while time.monotonic() < deadline and (
                    self.high_waiting > 0 or not self._has_room(LOW_RESERVE)):
                held = True
                await asyncio.sleep(LOW_POLL)
            self.low_held += held
            return await super().process_request(
                callback, args, kwargs, endpoint, data, rate_limit_args)
        self.high_waiting += 1
        started = []

        async def run(*a, **k):
            if not started:
                started.append(True)
                self.high_waiting -= 1
            return await callback(*a, **k)

        try:
            return await super().process_request(
                run, args, kwargs, endpoint, data, rate_limit_args)
        finally:
            if not started:
                self.high_waiting -= 1

    def _has_room(self, slots):
        base = self._base_limiter
        return base is None or base.has_capacity(slots)
