"""Shared harness for the GROUPC acceptance tests (gate round 0, 25/10/2026).

Spec: _spec_groupc.md at the repo root (items T2, T3, V1, V11, L1, L2, L7, E1 of
docs/reviews/e2e-gaps-ranked-2026-10-25.md, "bớt tin / bớt chạm").

Built on the GROUPB harness (tests/acceptance/groupb/gb_harness.py, read-only,
imported, not copied) plus:
  - photo messages and albums through the real bot.on_photo / bot.on_text, run in
    ONE event loop so the buffer timers (feat_intake._flush_after,
    _flush_media_group) really fire; the windows are shortened (COLLECT_WINDOW
    0.4 s in feat_intake, utils and bot, MEDIA_GROUP_WINDOW 0.3 s) and the random reply pauses set to 0, the
    order of events is unchanged;
  - a reminder day: feat_reminders.reminder_tick(ctx, now=t) every 30 minutes
    with the shared Vietnam clock (db.vntime.now) pinned to t, as the real
    5-minute job does (bot.py:114), sends collected per broker and per kind
    from reminder_log.

ACCEPTANCE FILE (rule R21): written by the gate. Codex must not edit, rename,
skip or xfail anything in this folder; make the tests pass in product code.
Every test gets a fresh temporary SQLite file (BOT_DB_PATH, never broker_bot.db).
"""
import asyncio
import datetime as dt
import random
import sqlite3
import sys
from contextlib import closing
from pathlib import Path

_GB = Path(__file__).resolve().parents[1] / "groupb"
if str(_GB) not in sys.path:
    sys.path.insert(0, str(_GB))

import bot  # noqa: E402
import db  # noqa: E402
from gb_harness import (FULL_PARSED, OTHER, OWNER, FakeChat, FakeMessage,  # noqa: E402,F401
                        FakeUpdate, FakeUser, Harness, button_with, buttons,
                        find_button, labels, to_user)

XF = "GROUPC round 0: red on main 57668a7 until the lane lands"

# The plan's full post (e2e-sim-plan L1): 12 required fields in words, pets included.
FULL_POST = ("Cho thuê căn hộ SIM-TOWER-C, Sơn Trà, 2 phòng ngủ, 2 WC, 60m2, "
             "full nội thất, cọc 1 tháng, thuê tối thiểu 3 tháng, không nuôi thú cưng, "
             "12 triệu/tháng, trống từ 01/11, liên hệ 0901234567")


class PhotoSize:
    def __init__(self, file_id):
        self.file_id = file_id
        self.file_unique_id = "u-" + file_id
        self.width = 800
        self.height = 600


def new_messages(entries, uid=OWNER):
    """Messages the bot STARTED for uid (send / reply); edits of an existing
    message are not new messages."""
    return [e for e in to_user(entries, uid) if e.get("kind") in ("send", "reply")]


def texts(entries, uid=OWNER):
    return [e.get("text") or "" for e in to_user(entries, uid)]


class GCHarness(Harness):
    def __init__(self, monkeypatch, tmp_path):
        super().__init__(monkeypatch, tmp_path)
        from intake import feat_intake
        from core import utils
        monkeypatch.setattr(feat_intake, "COLLECT_WINDOW", 0.4)
        monkeypatch.setattr(feat_intake, "MEDIA_GROUP_WINDOW", 0.3)
        monkeypatch.setattr(utils, "COLLECT_WINDOW", 0.4)
        monkeypatch.setattr(utils, "MEDIA_GROUP_WINDOW", 0.3)
        monkeypatch.setattr(bot, "COLLECT_WINDOW", 0.4)
        utils._media_groups.clear()
        monkeypatch.setattr(random, "uniform", lambda a, b: 0.0)
        for mod in (feat_intake, utils):
            if hasattr(mod, "react_heart"):
                async def _no(*_a, **_k):
                    return None
                monkeypatch.setattr(mod, "react_heart", _no)
        self.taps = 0
        import gb_harness
        monkeypatch.setattr(gb_harness, "NODE_PAGE", Path(__file__).resolve().parent / "gc_page.js")

    # -- one event loop: messages, photos, taps, waits --------------------
    def run_steps(self, uid, steps, settle=2.5):
        """steps: ("text", str) | ("photo", file_id, media_group_id or None,
        caption or None) | ("tap", callback_data) | ("tap_label", words...) |
        ("wait", seconds). Returns the outbox entries of the run."""
        cursor = len(self.outbox)

        async def go():
            for step in steps:
                kind = step[0]
                if kind == "text":
                    msg = FakeMessage(self, FakeChat(uid), FakeUser(uid), text=step[1])
                    await bot.on_text(FakeUpdate(message=msg), self.ctx(uid))
                elif kind == "photo":
                    msg = FakeMessage(self, FakeChat(uid), FakeUser(uid))
                    msg.photo = [PhotoSize(step[1])]
                    msg.media_group_id = step[2] if len(step) > 2 else None
                    msg.caption = step[3] if len(step) > 3 else None
                    from intake import feat_intake
                    await feat_intake.on_photo(FakeUpdate(message=msg), self.ctx(uid))
                elif kind == "tap":
                    await self._tap_in_loop(uid, step[1])
                elif kind == "tap_label":
                    b = find_button(self.outbox[cursor:], *step[1:])
                    assert b is not None and getattr(b, "callback_data", None), \
                        f"no button {step[1:]} in {[labels(e) for e in to_user(self.outbox[cursor:], uid)]}"
                    await self._tap_in_loop(uid, b.callback_data)
                elif kind == "wait":
                    await asyncio.sleep(step[1])
                for _ in range(8):
                    await asyncio.sleep(0)
            await asyncio.sleep(settle)
        asyncio.run(go())
        return self.outbox[cursor:]

    async def _tap_in_loop(self, uid, data):
        from gb_harness import FakeQuery
        msg = FakeMessage(self, FakeChat(uid), FakeUser(uid))
        q = FakeQuery(self, data, FakeUser(uid), msg)
        self.last_query = q
        self.taps += 1
        await bot.on_callback(FakeUpdate(callback_query=q), self.ctx(uid))
        for _ in range(12):
            await asyncio.sleep(0)

    def new_listing_ids(self, before, uid=OWNER):
        return [l["id"] for l in db.list_broker_listings(uid, limit=1000, statuses=None)
                if l["id"] not in before]

    def listing_ids(self, uid=OWNER):
        return {l["id"] for l in db.list_broker_listings(uid, limit=1000, statuses=None)}

    # -- reminder days ----------------------------------------------------
    def tick(self, when):
        """One reminder tick at the aware datetime ``when`` (Vietnam clock pinned)."""
        from reminders import feat_reminders
        self.pin_clock(when)
        cursor = len(self.outbox)
        asyncio.run(feat_reminders.reminder_tick(self.ctx(0), now=when))
        return self.outbox[cursor:]

    def run_day(self, day, start=(7, 30), end=(22, 30), step_min=30, actions=None):
        """Tick every step_min minutes over one Vietnam day. actions maps
        "HH:MM" -> callable(h) run right after that tick. Returns entries."""
        from db import vntime
        cursor = len(self.outbox)
        t = dt.datetime(day.year, day.month, day.day, start[0], start[1], tzinfo=vntime.VN_TZ)
        stop = dt.datetime(day.year, day.month, day.day, end[0], end[1], tzinfo=vntime.VN_TZ)
        while t <= stop:
            self.tick(t)
            fn = (actions or {}).get(t.strftime("%H:%M"))
            if fn:
                fn(self)
            t += dt.timedelta(minutes=step_min)
        return self.outbox[cursor:]

    def sent_log(self, broker_id=OWNER):
        """reminder_log rows actually sent to the broker: [(kind, ref_id, sent_at)]."""
        with closing(sqlite3.connect(self.db_path)) as conn:
            rows = conn.execute(
                "SELECT kind, ref_id, sent_at FROM reminder_log "
                "WHERE broker_id = ? AND status = 'sent' ORDER BY sent_at", (broker_id,)).fetchall()
        return rows


def vn(day, hh, mm=0):
    from db import vntime
    return dt.datetime(day.year, day.month, day.day, hh, mm, tzinfo=vntime.VN_TZ)


def next_vn_day(offset=1):
    from db import vntime
    return vntime.today() + dt.timedelta(days=offset)
