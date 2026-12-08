"""Harness for UX-FIX 23/11 acceptance (Q1-B, Q4, Q5). Spec: docs/specs/ux-fix-2026-11-23.md.

ACCEPTANCE FILE (rule R21): written by the gate before any code. Codex must not edit, rename, skip or
xfail anything in this folder; make the tests pass by changing product code only.

Real paths only: the public page POST /s/<token>/book and the broker API go through webapp/server.py on a
local port (renterui1 rui_harness.Web / mt_harness.Harness.web, demo auth); the bot side runs the real jobs
(broker_clients.feat_match.send_outbox_notifications, renter.feat_renter_dispatch.send_tick) and the real
callback handler (bot.on_callback). Every test uses a fresh temporary SQLite file (mt_harness.Harness points
config.DB_PATH at tmp_path; never broker_bot.db). Time = the shared fake clock (Harness.offset).
"""
import asyncio
import json
import pathlib
import re
import sqlite3
import sys
import types
from contextlib import closing

_HERE = pathlib.Path(__file__).resolve().parent
for sub in ("renterui1", "multi"):
    p = str(_HERE.parent / sub)
    if p not in sys.path:
        sys.path.insert(0, p)

from rui_harness import BROKER, Harness, Web, listing, set_vn_clock, setup_broker, share_page  # noqa: E402,F401
from mt_harness import FakeBot, FakeCtx, _in_thread  # noqa: E402,F401
import db  # noqa: E402

PHONE = "0938471256"                    # test number, not a real person
MASKED = "•" * (len(PHONE) - 3) + PHONE[-3:]   # renter/renter_schedule.py:49-51 _mask, spec 1.3
HEAD = PHONE[:7]                        # the part that must never show before Xác nhận
INTL = "84" + PHONE[1:]                 # 84938471256 (wa.me / t.me form, spec 1.6)
DAY = "2026-11-11"                      # Wednesday, the day after the clock (Tue 10/11 08:00 VN)
BAND = "afternoon"
HOUR = "14"
CHANNELS = ("call", "zalo", "telegram", "whatsapp")


def flat(text):
    """Text with separators between digits removed, so '0938 471 256' and '0938.471.256' read as one run."""
    return re.sub(r"(?<=\d)[ .\- ](?=\d)", "", str(text or ""))


def leaks(value, head=HEAD):
    """True when the first 7 digits of the number (or the +84 form) appear anywhere in value."""
    text = flat(json.dumps(value, ensure_ascii=False) if not isinstance(value, str) else value)
    return head in text or ("84" + head[1:]) in text


def world(monkeypatch, tmp_path, hour=8):
    h = Harness(monkeypatch, tmp_path)
    monkeypatch.delenv("GOOGLE_MAPS_KEY", raising=False)
    set_vn_clock(h, 2026, 11, 10, hour, 0)
    setup_broker(h)
    from db import renter
    renter.migrate(h.db_path)
    return h


def book(h, *, channel="zalo", phone=PHONE, name="Khach Thu", note="", lid=None, token=None, send_channel=True):
    """POST /s/<token>/book like the page does. Returns (status, body, token, listing id)."""
    lid = lid or listing("UXFIX Toa A")
    token = token or share_page([lid])
    body = {"listing_id": lid, "name": name, "phone": phone, "note": note,
            "preferred_date": DAY, "band": BAND, "lang": "vi", "consent": True}
    if send_channel:
        body["contact_channel"] = channel
    with Web() as w:
        status, out = w.call("POST", f"/s/{token}/book", body)
    return status, out, token, lid


def q(h, sql, *args):
    with closing(sqlite3.connect(h.db_path)) as conn:
        conn.row_factory = sqlite3.Row
        return [dict(r) for r in conn.execute(sql, args).fetchall()]


def columns(h, table):
    with closing(sqlite3.connect(h.db_path)) as conn:
        return {r[1] for r in conn.execute(f"PRAGMA table_info({table})")}


def outbox_rows(h, ntype="booking_created"):
    return q(h, "SELECT * FROM outbox_notifications WHERE ntype=? ORDER BY created_at", ntype)


def queue_rows(h, kind=None):
    try:
        if kind:
            return q(h, "SELECT * FROM send_queue WHERE kind=? ORDER BY id", kind)
        return q(h, "SELECT * FROM send_queue ORDER BY id")
    except sqlite3.OperationalError:
        return []


class FlakyBot(FakeBot):
    """FakeBot whose next sends raise the given exceptions (one per call), then work."""

    def __init__(self, h, errors=()):
        super().__init__(h)
        self.errors = list(errors)
        self.calls = 0

    async def send_message(self, chat_id, text, reply_markup=None, **kwargs):
        self.calls += 1
        if self.errors:
            raise self.errors.pop(0)
        return await super().send_message(chat_id, text, reply_markup=reply_markup, **kwargs)


def ctx_with(bot):
    return types.SimpleNamespace(bot=bot, user_data={}, chat_data={}, application=None, args=[])


def run_outbox(h, bot=None):
    from broker_clients import feat_match
    ctx = ctx_with(bot or FakeBot(h))
    _in_thread(lambda: asyncio.run(feat_match.send_outbox_notifications(ctx)))


def run_send_tick(h, bot=None):
    from renter import feat_renter_dispatch
    ctx = ctx_with(bot or FakeBot(h))
    return _in_thread(lambda: asyncio.run(feat_renter_dispatch.send_tick(ctx)))


def deliver(h, bot=None):
    """Everything the bot does with a fresh booking: drain the outbox, then the send queue (Q4 moves the
    message from the first to the second; before Q4 the outbox sends it itself). Clock moves 2 s so the
    send queue's 1-message-per-second pacing never hides a row."""
    bot = bot or FakeBot(h)
    run_outbox(h, bot)
    h.move_clock(2)
    run_send_tick(h, bot)
    h.move_clock(2)


def to_broker(h, since=0):
    return [m for m in h.outbox[since:] if m["chat_id"] == BROKER]


def all_buttons(msgs):
    out = []
    for m in msgs:
        mk = m.get("markup")
        for row in (getattr(mk, "inline_keyboard", None) or []):
            for b in row:
                out.append(b)
    return out


def urls(msgs):
    return [getattr(b, "url", None) for b in all_buttons(msgs) if getattr(b, "url", None)]


def callbacks(msgs):
    return [getattr(b, "callback_data", None) for b in all_buttons(msgs) if getattr(b, "callback_data", None)]


def api(h, path):
    status, body = h.web("GET", path, None, BROKER)
    assert status == 200, (path, status, str(body)[:300])
    return body


def confirm_in_bot(h, vid, hour=HOUR):
    """Broker taps the hour button of the booking message (feat_viewings.band_hour_rows, vw:cfh:<HH>:<vid>)."""
    since = h.tap(BROKER, f"vw:cfh:{hour}:{vid}")
    v = db.get_viewing(vid)
    assert v and v["status"] == "scheduled", f"confirm did not schedule the viewing: {v and v.get('status')}"
    return since


def prod_attr(module, name):
    import importlib
    mod = importlib.import_module(module)
    try:
        return getattr(mod, name)
    except AttributeError:
        raise AssertionError(f"{module}.{name} does not exist yet (spec ux-fix-2026-11-23)") from None
