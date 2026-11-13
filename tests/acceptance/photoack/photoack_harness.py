"""Harness for the PHOTOACK acceptance tests (owner decision 5/11).

Virtual clock: asyncio.sleep and time.time run on one fake clock. A sleeping
task wakes only when advance() moves the clock to its wake-up time, so a test
can say "2 seconds after the photo" without waiting. Every message the bot
sends is stamped with the virtual seconds since T0. The AI reader is off
(rule parser only) and asyncio.to_thread runs inline, so the time the reader
is called is also a virtual time (reader_calls).
"""
import asyncio
import heapq
import os
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "paste_no_photo"))

from intake import feat_intake  # noqa: E402
from ai import listing_ai  # noqa: E402
import pnp_harness as P  # noqa: E402
from pnp_harness import Harness, fake_post  # noqa: E402,F401

REAL_SLEEP = P._REAL_SLEEP
REAL_TIME = P._REAL_TIME


class StampedOutbox(list):
    def __init__(self, clock):
        super().__init__()
        self._clock = clock

    def append(self, item):
        item["t"] = self._clock.now - self._clock.t0
        super().append(item)


class Clock:
    def __init__(self):
        self.t0 = REAL_TIME()
        self.now = self.t0
        self.heap = []
        self.seq = 0


class AckHarness(Harness):
    def __init__(self, monkeypatch, tmp_path):
        super().__init__(monkeypatch, tmp_path)
        self.clock = Clock()
        self.outbox = StampedOutbox(self.clock)
        self.reader_calls = []          # virtual seconds when read_listing ran
        clock = self.clock

        monkeypatch.setattr(time, "time", lambda: clock.now)

        async def vsleep(delay, result=None):
            if delay <= 0:
                await REAL_SLEEP(0)
                return result
            fut = asyncio.get_running_loop().create_future()
            clock.seq += 1
            heapq.heappush(clock.heap, (clock.now + delay, clock.seq, fut))
            return await fut

        async def inline_thread(func, *a, **k):
            return func(*a, **k)

        monkeypatch.setattr(asyncio, "sleep", vsleep)
        monkeypatch.setattr(asyncio, "to_thread", inline_thread)
        monkeypatch.setattr(feat_intake, "_flush_after", P._REAL_FLUSH)
        monkeypatch.setattr(listing_ai, "_call_model", lambda *_a, **_k: None)
        real_read = listing_ai.read_listing

        def spy(*a, **k):
            self.reader_calls.append(clock.now - clock.t0)
            return real_read(*a, **k)

        monkeypatch.setattr(listing_ai, "read_listing", spy)

    @property
    def t(self):
        return self.clock.now - self.clock.t0

    async def advance(self, seconds):
        end = self.clock.now + seconds
        while True:
            await self.drain(25)
            while self.clock.heap and self.clock.heap[0][2].done():
                heapq.heappop(self.clock.heap)
            if self.clock.heap and self.clock.heap[0][0] <= end:
                when, _s, fut = heapq.heappop(self.clock.heap)
                self.clock.now = max(self.clock.now, when)
                fut.set_result(None)
                continue
            self.clock.now = end
            await self.drain(25)
            return

    async def run_quiet(self, limit=60):
        """Advance until nothing is waiting (or limit virtual seconds)."""
        spent = 0.0
        while spent < limit:
            await self.drain(25)
            live = [e for e in self.clock.heap if not e[2].done()]
            if not live:
                return
            step = max(0.05, min(live)[0] - self.clock.now)
            await self.advance(step)
            spent += step

    # -- reading what the broker saw ----------------------------------
    def msgs(self, uid, since_t=0.0):
        return [m for m in self.to(uid) if m["t"] >= since_t - 1e-9]

    @staticmethod
    def is_ack(text):
        low = (text or "").lower()
        return ("ảnh" in low
                and any(w in low for w in ("đang", "đọc", "xử lý", "xem")))

    def cards(self, uid, since_t=0.0):
        """Summary cards: the message with the cfm:save button."""
        return [m for m in self.msgs(uid, since_t)
                if any((d or "").startswith("cfm:save")
                       for _t, d in self.buttons(m))]

    def acks(self, uid, since_t=0.0):
        """Messages telling the broker the photo arrived and is being
        processed (meaning check, not exact wording): mention the photo plus
        a working word. Summary cards are excluded."""
        cards = {id(m) for m in self.cards(uid, since_t)}
        return [m for m in self.msgs(uid, since_t)
                if id(m) not in cards and self.is_ack(m["text"])]
