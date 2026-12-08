"""Process Telegram updates of different people at once, each person in order.

CONCUR 6/11 (owner popup): the bot handled one update at a time, so one
broker's post waiting for the AI held every other broker. Measured on the
harness (AI ~3 s): 10 brokers at once -> 95% of first replies in 14.9 s,
cards in 24 s; with this processor (3 runs each) first replies 0.53-0.78 s,
cards 9.3-10.1 s (the rest is the 5 s collect window + AI). All intake state
(ctx.user_data, _buffers, _media_groups, forward pairing) is per person, so
one asyncio.Lock per person keeps each person's messages in arrival order.
"""
import asyncio
import logging
import time
from concurrent.futures import ThreadPoolExecutor

from telegram.ext import BaseUpdateProcessor

MAX_CONCURRENT_UPDATES = 32
# CONCUR2 07/11: AI reads and photo uploads run in asyncio.to_thread, whose
# default pool here is min(32, cpu+4) = 20 threads. 100 posts at once, each
# AI call holding a thread ~3 s, queued in 5 waves (paste cards p95 15-17 s).
# These threads mostly wait on the network, so a larger pool costs little CPU.
IO_THREADS = 64

# RANUT 08/12 buoc 5: one line per button press, like the web app's access log ("bot.callback <kind> <total>ms
# wait=<ms>"): total = from the update reaching this processor to its handlers finishing (answer + edits/sends),
# wait = the part spent behind the same person's earlier updates or the 32-slot cap. <kind> is the callback data
# before its first ':' (no ids, no text).
cb_log = logging.getLogger("bot.callback")


def callback_kind(update):
    query = getattr(update, "callback_query", None)
    if query is None:
        return None
    data = getattr(query, "data", None) or ""
    return (data.split(":", 1)[0][:24] or "-") if isinstance(data, str) else "-"


def update_key(update):
    """The person an update belongs to; the chat when there is no user."""
    user = getattr(update, "effective_user", None)
    if user is not None:
        return ("user", user.id)
    chat = getattr(update, "effective_chat", None)
    if chat is not None:
        return ("chat", chat.id)
    return ("none", None)


class PerUserUpdateProcessor(BaseUpdateProcessor):
    """Different people concurrently; one person's updates first-in first-out."""

    def __init__(self, max_concurrent_updates=MAX_CONCURRENT_UPDATES):
        super().__init__(max_concurrent_updates)
        self._locks = {}
        self._waiting = {}

    async def initialize(self):
        asyncio.get_running_loop().set_default_executor(
            ThreadPoolExecutor(max_workers=IO_THREADS, thread_name_prefix="bot-io"))

    async def shutdown(self):
        return None

    async def process_update(self, update, coroutine):
        """Hand over to do_process_update WITHOUT taking a slot first.

        S2CFAST 11/11: the base class (PTB 21.6, _baseupdateprocessor.py:152,
        marked @final only as a typing hint) takes a slot before
        do_process_update waits for the person's lock, so one person's queued
        taps held slots other people needed. Overridden on purpose: the slot
        is taken inside do_process_update, after the person's lock, so the cap
        limits updates that RUN, not updates waiting for their own turn.
        """
        await self.do_process_update(update, coroutine)

    async def do_process_update(self, update, coroutine):
        key = update_key(update)
        lock = self._locks.setdefault(key, asyncio.Lock())
        self._waiting[key] = self._waiting.get(key, 0) + 1
        kind = callback_kind(update)
        t0 = time.perf_counter()
        t_run = None
        try:
            async with lock:
                async with self._semaphore:
                    t_run = time.perf_counter()
                    await coroutine
        finally:
            if kind is not None:
                end = time.perf_counter()
                cb_log.info("bot.callback %s %dms wait=%dms", kind, (end - t0) * 1000,
                            ((t_run or end) - t0) * 1000)
            left = self._waiting[key] - 1
            if left:
                self._waiting[key] = left
            else:
                self._waiting.pop(key, None)
                self._locks.pop(key, None)
