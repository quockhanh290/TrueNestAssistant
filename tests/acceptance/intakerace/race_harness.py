"""Clocked harness for the INTAKERACE acceptance tests (gate round 0).

ACCEPTANCE FILE (rule R21): written by the gate. Codex must not edit, rename,
skip or xfail anything in this folder; make the tests pass in product code.

Why a new helper (pnp_harness.py is not edited):
pnp_harness makes every asyncio.sleep return at once and turns the 5 s text
basket timer (feat_intake._flush_after) into a no-op that only settle() runs.
That cannot show the INTAKERACE bugs, which are races between two real timers:
  - the text basket closes 5 s after the last text (+0.5 s polling slack,
    feat_intake._flush_after_inner),
  - a manual album is handled only after 2 s without a new album photo
    (utils.MEDIA_GROUP_WINDOW, feat_intake._flush_media_group_inner).
With pnp_harness an album is flushed the moment the test yields, so "the
basket closes while the album is still collecting" never happens.

What this helper adds (smallest change that reproduces production timing):
  - VIRTUAL SLEEP chosen by task, not by function name: any asyncio.sleep
    awaited in a detached task (basket flush, album flush, or any helper they
    are split into) waits until the shared fake clock reaches its wake time.
    Sleeps inside the test's own awaited handler chain (typing delay,
    natural_delay, short pauses) still return at once, as in pnp_harness.
  - h.run(coro): runs a test body with a 120 s real-time cap; a hang is a red
    AssertionError, never a stuck suite.
  - Frozen integer-based clock, so 15.0 s and 600 s boundaries are exact.
  - The REAL feat_intake._flush_after is put back, so the basket closes by
    itself at its true deadline instead of by settle().
  - advance(seconds) moves the clock in 0.1 s steps, waking due sleepers and
    draining the loop after each step, so events happen in production order.
  - album(..., spread=s) sends the album photos spread over s seconds of clock.
  - text_at / photo_with_caption helpers; log capture of feat_intake/bot.

Clock source: pnp_harness patches time.time and db.vntime.now with one offset;
this helper only moves that offset.
"""
import asyncio
import logging
import os
import sys
from pathlib import Path

_HERE = Path(__file__).resolve().parent
_PNP = _HERE.parent / "paste_no_photo"
if str(_PNP) not in sys.path:
    sys.path.insert(0, str(_PNP))

import pnp_harness  # noqa: E402
from pnp_harness import FakeUpdate, Harness  # noqa: E402

import bot  # noqa: E402
import db  # noqa: E402
from intake import feat_intake  # noqa: E402
import time  # noqa: E402
from core.utils import _buffers, _media_groups  # noqa: E402

STEP = 0.1

# Texts the broker sees today (cited for R8; tests check meaning words only).
# feat_intake._kept_notice: "Em đã giữ bài của anh rồi ... gửi giúp em ít nhất 1 ảnh"
KEPT_WORDS = "giữ bài"
# feat_intake._flush_media_group_inner route "ask": "... muốn ghép ảnh này vào căn/bài nào ạ?"
ASK_PICK_WORDS = "ghép ảnh này vào"
# bot.on_text step 5: "Em nhận text rồi! Đang đợi ảnh... 📥"
WAITING_PHOTO_WORDS = "Đang đợi ảnh"
# feat_intake._ack_photo_batch: "Đã nhận ảnh, em đang đọc tin của anh…"
PHOTO_ACK_WORDS = "Đã nhận ảnh"


class _VirtualClockSleep:
    """asyncio.sleep replacement, chosen by WHO waits, never by function name.

    - A sleep awaited inside the test's own task (the handler chain the test
      awaits: natural_delay, typing pauses, short UI pauses) returns at once,
      exactly as in pnp_harness, so a test step can never hang on it.
    - A sleep with delay > 0 awaited inside any OTHER task (the detached
      timers: text basket flush, album flush, duplicate timeout, and any helper
      Codex may split them into) waits until the fake clock reaches its wake
      time. advance() moves that clock.
    """

    def __init__(self, harness):
        self.h = harness
        self.waiters = []   # (wake_ts, future, result)

    def __call__(self, delay=0, result=None, *args, **kwargs):
        try:
            task = asyncio.current_task()
        except RuntimeError:
            task = None
        background = task is not None and task is not self.h.main_task
        if background and delay and delay > 0:
            loop = asyncio.get_running_loop()
            fut = loop.create_future()
            self.waiters.append((time.time() + float(delay), fut, result))
            return fut
        return pnp_harness._instant()

    def wake_due(self):
        now = time.time()
        keep = []
        for wake, fut, result in self.waiters:
            if fut.done():
                continue
            if wake <= now:
                fut.set_result(result)
            else:
                keep.append((wake, fut, result))
        self.waiters = keep

    def pending(self):
        return [w for w in self.waiters if not w[1].done()]


class _LogCapture(logging.Handler):
    def __init__(self):
        super().__init__(level=logging.DEBUG)
        self.lines = []

    def emit(self, record):
        try:
            self.lines.append(record.getMessage())
        except Exception:
            self.lines.append(str(record.msg))


class RaceHarness(Harness):
    def __init__(self, monkeypatch, tmp_path):
        # The basket reader and album reader must not call the AI: the bugs are
        # about timers and routing, and the AI adds 2-5 s of network time and
        # non-determinism. Same choice as tests/acceptance/latephoto.
        monkeypatch.setenv("LISTING_AI", "0")
        super().__init__(monkeypatch, tmp_path)
        # Frozen clock: time.time() = integer base + offset, so boundary tests
        # (15.0 s, 600 s) are exact and real elapsed time never leaks in.
        self.base = float(int(pnp_harness._REAL_TIME()))
        monkeypatch.setattr(time, "time", lambda: self.base + self.offset)
        self.offset = 0.0
        self.main_task = None
        self.vsleep = _VirtualClockSleep(self)
        monkeypatch.setattr(asyncio, "sleep", self.vsleep)
        # Put the real 5 s basket timer back (pnp_harness made it a no-op).
        monkeypatch.setattr(feat_intake, "_flush_after", pnp_harness._REAL_FLUSH)
        self.log = _LogCapture()
        self._old_level = logging.getLogger("linh").level
        logging.getLogger("linh").setLevel(logging.INFO)
        for name in ("linh",):
            logging.getLogger(name).addHandler(self.log)
        self._log_names = ("linh",)
        self.sent_at = {}   # outbox index -> clock seconds since start
        self.t0 = time.time()

    def close(self):
        for name in self._log_names:
            logging.getLogger(name).removeHandler(self.log)
        logging.getLogger("linh").setLevel(self._old_level)
        super().close()

    # -- running ------------------------------------------------------
    def run(self, coro, timeout=120):
        """Run one test body; a hang becomes a red AssertionError, not a stuck run."""
        async def main():
            self.main_task = asyncio.current_task()
            return await coro
        async def guarded():
            try:
                return await asyncio.wait_for(main(), timeout)
            except asyncio.TimeoutError:
                raise AssertionError(f"test body still running after {timeout} s real time (hang)")
        return asyncio.run(guarded())

    def set_clock(self, ts):
        self.offset = ts - self.base

    # -- clock --------------------------------------------------------
    def now(self):
        return time.time() - self.t0

    async def advance(self, seconds):
        """Let `seconds` of clock pass in production order."""
        steps = max(1, int(round(seconds / STEP)))
        start = self.offset
        for i in range(steps):
            self.offset = start + seconds * (i + 1) / steps
            self.vsleep.wake_due()
            await self.drain(20)
        self.vsleep.wake_due()
        await self.drain(20)

    async def run_out(self, seconds=15):
        """Let every pending basket/album timer finish."""
        await self.advance(seconds)

    # -- sending ------------------------------------------------------
    async def photo_with_caption(self, uid, file_id, caption):
        msg = self._msg(uid, photo_ids=[file_id], caption=caption)
        await feat_intake.on_photo(FakeUpdate(message=msg), self.ctx(uid))
        await self.drain()
        return msg

    async def album(self, uid, file_ids, mg_id="race-album", caption=None,
                    spread=1.0):
        """Album photos arrive one by one over `spread` seconds of clock;
        the caption (if any) rides on the first photo, as in Telegram."""
        n = len(file_ids)
        gap = spread / (n - 1) if n > 1 else 0
        for i, fid in enumerate(file_ids):
            if i and gap:
                await self.advance(gap)
            msg = self._msg(uid, photo_ids=[fid], media_group_id=mg_id,
                            caption=caption if i == 0 else None)
            await feat_intake.on_photo(FakeUpdate(message=msg), self.ctx(uid))
            await self.drain()

    # -- reading ------------------------------------------------------
    def texts_since(self, uid, mark):
        return [m["text"] or "" for m in self.to(uid, mark)]

    def any_text_has(self, uid, mark, words):
        return [t for t in self.texts_since(uid, mark) if words in t]

    def data_since(self, uid, mark):
        return [d for m in self.to(uid, mark) for _t, d in self.buttons(m) if d]

    def listings(self, uid):
        return db.list_broker_listings(
            uid, limit=50, statuses=["draft", "submitted", "pending_info"])

    def listing_with(self, uid, phrase):
        return [r for r in self.listings(uid)
                if phrase in (r.get("raw_text") or "")]

    def kept(self, uid):
        return db.list_paste_drafts(uid)

    def shape(self, uid):
        return {"listings": [((r.get("raw_text") or "")[:30], r.get("photo_file_ids"))
                             for r in self.listings(uid)],
                "kept": [((r.get("raw_text") or "")[:30], r.get("photo_file_ids"))
                         for r in self.kept(uid)],
                "confirming": (self.ctx(uid).user_data.get("confirming") or {}).get("listing_id")}

    def album_route_lines(self):
        return [line for line in self.log.lines if "album" in line.lower()]
