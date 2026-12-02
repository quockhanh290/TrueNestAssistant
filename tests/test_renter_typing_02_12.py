"""RENTERTYPING 02/12: the renter bot shows "typing" at once and keeps it while the AI reads a text."""
import asyncio
import time
import types

import pytest

from ai import demand_ai
from renter import feat_renter, typing_keeper


class FakeChat:
    def __init__(self, fail=False):
        self.events, self.fail = [], fail

    async def send_action(self, action):
        self.events.append(("typing", action))
        if self.fail:
            raise RuntimeError("telegram down")


def _typing(chat):
    return len([e for e in chat.events if e[0] == "typing"])


def _update(chat):
    return types.SimpleNamespace(effective_chat=chat)


def _slow_ai(chat, seconds):
    def read(raw, now):
        chat.events.append(("ai_start", None))
        time.sleep(seconds)
        chat.events.append(("ai_end", None))
        return {"parsed": {}, "off_topic": False}
    return read


def test_typing_sent_before_the_ai_call_and_stops_after(monkeypatch):
    chat = FakeChat()
    monkeypatch.setattr(demand_ai, "read_demand_ex", _slow_ai(chat, 0.05))

    async def go():
        out = await feat_renter._read_demand_typing(_update(chat), "long english text", None)
        n = _typing(chat)
        await asyncio.sleep(0.2)
        return out, n

    out, n = asyncio.run(go())
    assert out["off_topic"] is False
    kinds = [e[0] for e in chat.events]
    assert kinds.index("typing") < kinds.index("ai_start")
    assert _typing(chat) == n, "no typing after the reply"


def test_typing_renewed_while_ai_is_slow(monkeypatch):
    chat = FakeChat()
    monkeypatch.setattr(typing_keeper, "TYPING_INTERVAL", 0.05)
    monkeypatch.setattr(demand_ai, "read_demand_ex", _slow_ai(chat, 0.4))
    asyncio.run(feat_renter._read_demand_typing(_update(chat), "x", None))
    assert len([e for e in chat.events if e[0] == "typing"]) >= 4


def test_typing_failure_never_blocks_the_reply(monkeypatch):
    chat = FakeChat(fail=True)
    monkeypatch.setattr(typing_keeper, "TYPING_INTERVAL", 0.05)
    monkeypatch.setattr(demand_ai, "read_demand_ex", _slow_ai(chat, 0.15))
    out = asyncio.run(feat_renter._read_demand_typing(_update(chat), "x", None))
    assert out == {"parsed": {}, "off_topic": False}


def test_typing_stops_when_the_ai_raises(monkeypatch):
    chat = FakeChat()
    monkeypatch.setattr(typing_keeper, "TYPING_INTERVAL", 0.05)

    def boom(raw, now):
        raise ValueError("ai down")
    monkeypatch.setattr(demand_ai, "read_demand_ex", boom)

    async def go():
        with pytest.raises(ValueError):
            await feat_renter._read_demand_typing(_update(chat), "x", None)
        n = _typing(chat)
        await asyncio.sleep(0.2)
        return n

    assert asyncio.run(go()) == _typing(chat)


def test_typing_stops_on_cancellation(monkeypatch):
    chat = FakeChat()
    monkeypatch.setattr(typing_keeper, "TYPING_INTERVAL", 0.05)
    monkeypatch.setattr(demand_ai, "read_demand_ex", _slow_ai(chat, 0.5))

    async def go():
        t = asyncio.ensure_future(feat_renter._read_demand_typing(_update(chat), "x", None))
        await asyncio.sleep(0.12)
        t.cancel()
        with pytest.raises(asyncio.CancelledError):
            await t
        n = _typing(chat)
        await asyncio.sleep(0.2)
        return n

    assert asyncio.run(go()) == _typing(chat)


def test_no_chat_means_no_typing_and_no_crash(monkeypatch):
    monkeypatch.setattr(demand_ai, "read_demand_ex", lambda raw, now: {"parsed": {}, "off_topic": False})
    out = asyncio.run(feat_renter._read_demand_typing(types.SimpleNamespace(), "x", None))
    assert out["off_topic"] is False

