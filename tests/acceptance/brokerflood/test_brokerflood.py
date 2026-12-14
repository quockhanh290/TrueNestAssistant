"""BROKERFLOOD (Khanh duyet 16/11 "60/phut, album = 1").

Lo hong: bot moi gioi khong co tran so tin/phut (chi co tran so can/gio va tran AI). So do 16/11 (chi tai khoan
thu): dinh 10 tin/60 giay = album 9 anh; tinh album la 1 thi dinh 2. Quyet dinh:
  - bot moi gioi: > 60 tin/phut/nguoi -> bo tin thua, moi phut bao mot lan; mot album (cung media_group_id)
    tinh la 1 tin, anh sau cua album theo phan quyet cua anh dau;
  - khong tinh vi pham; tai khoan mien tru (Kevin/ADMIN) khong bi chan;
  - dung chung bo dem voi bot khach (core.flood_gate).
"""
import asyncio
import datetime as dt
import pathlib
import sys
import types

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "rawdesc"))

import pytest  # noqa: E402

from rawdesc_harness import world  # noqa: E402,F401

LIMIT = 60
T0 = dt.datetime(2026, 11, 16, 9, 0, 0)


class Clock:
    def __init__(self):
        self.t = T0

    def now(self):
        return self.t

    def advance(self, seconds):
        self.t = self.t + dt.timedelta(seconds=seconds)


@pytest.fixture
def gate(world, monkeypatch):
    import bot
    from db import brokers, vntime
    from telegram.ext import Application
    clock = Clock()
    monkeypatch.setattr(vntime, "now", clock.now)
    monkeypatch.setattr(brokers, "broker_pronoun", lambda uid, *a, **k: "anh")
    bot._broker_flood.clear()
    app = Application.builder().token("123456:TEST-not-a-real-token").build()
    bot.install_flood_gate(app)
    first = min(app.handlers)
    g = app.handlers[first][0]
    g.clock = clock
    yield g
    bot._broker_flood.clear()


def _send(g, uid, album=None):
    """One message through the broker gate. Returns (stopped, replies)."""
    from telegram.ext import ApplicationHandlerStop
    replies = []

    async def reply_text(text, *a, **k):
        replies.append(text)
    msg = types.SimpleNamespace(media_group_id=album, reply_text=reply_text, text="x")
    upd = types.SimpleNamespace(message=msg, effective_user=types.SimpleNamespace(id=uid),
                                effective_chat=types.SimpleNamespace(id=uid))
    stopped = False
    if g.check_update(upd):
        try:
            asyncio.run(g.callback(upd, types.SimpleNamespace()))
        except ApplicationHandlerStop:
            stopped = True
    return stopped, replies


def test_gate_runs_before_every_broker_handler(gate):
    import inspect

    import bot
    from core.flood_gate import FloodGate
    assert isinstance(gate, FloodGate), "bot moi gioi phai dung bo dem chung core.flood_gate"
    src = inspect.getsource(bot.main)
    assert "install_flood_gate(app)" in src, "main() khong lap bo chan"
    assert src.index("install_flood_gate(app)") < src.index("app.add_handler("), "bo chan lap sau handler khac"


def test_gate_group_is_before_the_last_seen_group(world):
    import bot
    from telegram.ext import Application
    app = Application.builder().token("123456:TEST-not-a-real-token").build()
    bot.install_flood_gate(app)
    assert min(app.handlers) < -1, "nhom -1 da co TypeHandler khop moi update: bo chan phai o nhom truoc do"


def test_61st_message_in_a_minute_is_dropped_and_told_once(gate):
    uid = 7701
    for i in range(LIMIT):
        assert _send(gate, uid) == (False, []), f"tin {i + 1}/{LIMIT} bi chan"
    stopped, out = _send(gate, uid)
    assert stopped, "tin thu 61 trong mot phut van vao bot"
    assert len(out) == 1 and "nhanh" in out[0].lower() and out[0].startswith("Anh"), out
    assert _send(gate, uid) == (True, []), "bao qua mot lan moi phut"
    assert _send(gate, 7702) == (False, []), "nguoi khac bi chan theo"
    gate.clock.advance(61)
    assert _send(gate, uid) == (False, []), "het phut van bi chan"


def test_an_album_counts_once(gate):
    uid = 7703
    for _ in range(LIMIT - 1):
        _send(gate, uid)
    for _ in range(10):
        assert _send(gate, uid, album="mg-1") == (False, []), "anh trong album bi tinh tung tin"
    assert _send(gate, uid)[0], "album tinh 1 thi tin tiep theo la tin thu 61"


def test_rest_of_a_dropped_album_is_dropped_too(gate):
    uid = 7704
    for _ in range(LIMIT):
        _send(gate, uid)
    results = [_send(gate, uid, album="mg-2")[0] for _ in range(5)]
    assert results == [True] * 5, "anh dau album bi bo ma anh sau lot vao (bai bi cat nua)"


def test_exempt_account_is_never_dropped(gate, monkeypatch):
    from db import gate as dbgate
    monkeypatch.setattr(dbgate, "is_unlimited", lambda tid: tid == 7705)
    for _ in range(LIMIT + 20):
        assert _send(gate, 7705) == (False, [])


def test_renter_bot_uses_the_same_shared_gate():
    from core.flood_gate import FloodGate
    from renter import feat_renter
    from core import group_guard
    app = feat_renter.build_application("123456:TEST-not-a-real-token")
    # GROUPGUARD 884f292b put the group-chat guard in group -5, ahead of the flood gate. The flood gate
    # must still be the first handler a private message meets: only the guard may sit before it.
    groups = sorted(app.handlers)
    gate_groups = [g for g in groups if any(isinstance(h, FloodGate) for h in app.handlers[g])]
    assert gate_groups, "bot khach khong lap bo dem chung core.flood_gate"
    # RENTERGATE 05/12 (renter_gate, group -4) and RCONSENT (renter_consent_gate, group -3) also sit ahead of the flood
    # gate: they only answer renters outside the trial / without consent and touch no flood count. Nothing else may.
    from core import renter_gate, renter_consent_gate
    allowed = [group_guard.GATE_GROUP, renter_gate.GATE_GROUP, renter_consent_gate.GATE_GROUP]
    before = [g for g in groups if g < gate_groups[0]]
    assert before == sorted(allowed) or set(before) <= set(allowed), f"co handler chen truoc bo chan: nhom {before}"
    assert isinstance(app.handlers[gate_groups[0]][0], FloodGate)
