"""FLOODFIX 1 (Khanh duyet 16/11): bo dem tin don dem theo gio Telegram nhan tin (message.date).

So do staging 16/11: 25 tin trong 55 giay toi bot khach (tran 20/phut) -> 23 tin duoc tra loi. Bot xu ly
tuan tu 2-3 giay/tin va bo dem lay gio xu ly, nen cua so 60 giay troi theo va nha them tin.
Quyet dinh: dem theo message.date cho ca bot khach va bot moi gioi; gio gui o tuong lai hoac qua xa
trong qua khu (dong ho sai) thi kep ve gio hien tai, khong de lach tran.
"""
import asyncio
import datetime as dt
import pathlib
import sys
import types

HERE = pathlib.Path(__file__).resolve().parent
for sub in ("clientbot", "rawdesc"):
    sys.path.insert(0, str(HERE.parent / sub))

import pytest  # noqa: E402

from rawdesc_harness import world  # noqa: E402,F401

UTC = dt.timezone.utc
T0 = dt.datetime(2026, 11, 16, 2, 0, 0, tzinfo=UTC)


class Clock:
    def __init__(self):
        self.t = T0

    def now(self):
        return self.t


def _gate_from(app):
    # GROUPGUARD 884f292b: group -5 now holds the group-chat guard, so the flood gate is no longer the very
    # first handler. Pick the FloodGate itself, earliest group first.
    from core.flood_gate import FloodGate
    for group in sorted(app.handlers):
        for handler in app.handlers[group]:
            if isinstance(handler, FloodGate):
                return handler
    raise AssertionError("no FloodGate installed")


@pytest.fixture
def clock(monkeypatch):
    from db import vntime
    c = Clock()
    monkeypatch.setattr(vntime, "now", c.now)
    return c


@pytest.fixture
def renter_gate(world, clock):
    from renter import feat_renter
    feat_renter._flood.clear()
    yield _gate_from(feat_renter.build_application("123456:TEST-not-a-real-token")), 20
    feat_renter._flood.clear()


@pytest.fixture
def broker_gate(world, clock, monkeypatch):
    import bot
    from db import brokers
    from telegram.ext import Application
    monkeypatch.setattr(brokers, "broker_pronoun", lambda uid, *a, **k: "anh")
    bot._broker_flood.clear()
    app = Application.builder().token("123456:TEST-not-a-real-token").build()
    bot.install_flood_gate(app)
    yield _gate_from(app), bot.BROKER_FLOOD_LIMIT
    bot._broker_flood.clear()


def _send(gate, uid, sent):
    """One message with Telegram send time ``sent`` through the real gate. True = it reaches the bot."""
    from telegram.ext import ApplicationHandlerStop

    async def reply_text(*a, **k):
        return None

    async def send_message(*a, **k):
        return None
    msg = types.SimpleNamespace(date=sent, media_group_id=None, text="hello", reply_text=reply_text,
                                chat=types.SimpleNamespace(id=uid))
    user = types.SimpleNamespace(id=uid, language_code="en", first_name="T")
    upd = types.SimpleNamespace(message=msg, effective_user=user, effective_chat=msg.chat,
                                effective_message=msg)
    ctx = types.SimpleNamespace(bot=types.SimpleNamespace(send_message=send_message), user_data={},
                                chat_data={}, application=None, args=[])
    if not gate.check_update(upd):
        return True
    try:
        asyncio.run(gate.callback(upd, ctx))
    except ApplicationHandlerStop:
        pass
    return False


def _slow_backlog(gate, clock, uid, count, gap, lag_per_msg):
    """``count`` messages sent ``gap`` s apart; the bot reaches message i at sent_i + i * lag_per_msg."""
    passed = 0
    for i in range(count):
        sent = T0 + dt.timedelta(seconds=i * gap)
        clock.t = sent + dt.timedelta(seconds=i * lag_per_msg)
        passed += _send(gate, uid, sent)
    return passed


@pytest.mark.parametrize("which", ["renter_gate", "broker_gate"])
def test_slow_bot_still_lets_only_the_limit_through(which, request, clock):
    gate, limit = request.getfixturevalue(which)
    count = limit + 5
    gap = 55.0 / count                       # every message sent inside 55 s
    passed = _slow_backlog(gate, clock, 900001, count, gap, lag_per_msg=1.5)   # bot reaches each 2-3 s apart
    assert passed == limit, f"{passed}/{count} tin qua bo dem (tran {limit}/phut, gui trong 55 giay)"


def test_renter_staging_case_25_messages_in_55_seconds(renter_gate, clock):
    gate, _ = renter_gate
    passed = _slow_backlog(gate, clock, 900002, 25, 55.0 / 25, lag_per_msg=0.8)   # bot 3 s/tin
    assert passed == 20, f"ca do staging: {passed}/25 tin qua (tran 20)"


def test_far_past_send_time_is_clamped_to_now(renter_gate, clock):
    gate, limit = renter_gate
    clock.t = T0 + dt.timedelta(hours=2)
    # 1-2 h old, each in its own minute: a wrong clock, not a slow bot; counted as-is it never fills a window
    passed = sum(_send(gate, 900003, T0 + dt.timedelta(seconds=61 * i)) for i in range(limit + 3))
    assert passed == limit, f"gio gui qua xa trong qua khu mo cua cho {passed} tin (tran {limit})"


def test_future_send_time_is_clamped_to_now(renter_gate, clock):
    gate, limit = renter_gate
    clock.t = T0
    passed = sum(_send(gate, 900004, T0 + dt.timedelta(seconds=61 * (i + 1))) for i in range(limit + 3))
    assert passed == limit, f"gio gui o tuong lai mo cua cho {passed} tin (tran {limit})"


def test_window_still_reopens_after_a_minute_of_send_time(renter_gate, clock):
    gate, limit = renter_gate
    for i in range(limit + 1):
        clock.t = T0 + dt.timedelta(seconds=i)
        _send(gate, 900005, clock.t)
    clock.t = T0 + dt.timedelta(seconds=62)
    assert _send(gate, 900005, clock.t), "het mot phut theo gio gui van bi chan"
