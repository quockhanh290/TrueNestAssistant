"""BTNLOCK lượt 1 harness (24/11/2026). Spec: docs/specs/btnlock-2026-11-24.md

ACCEPTANCE FILE (rule R21): written by the gate. Codex must not edit, rename, skip or xfail anything in this
folder; make the tests pass by changing product code only.

Builds on the GROUPB harness (temporary SQLite file per test, fake bot, real bot.on_callback) and the DEAL30
helpers (TrueNest viewing rows, Vietnam clock). The one addition: tap_on() taps a button on ONE fixed message, so a
second tap is a real second tap on the same question (a fresh FakeMessage would be a different message id).
"""
import asyncio
import datetime as dt
import pathlib
import sys
import time

import pytest

_HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(_HERE.parent / "groupb"))
sys.path.insert(0, str(_HERE.parent / "deal30"))

from core import config  # noqa: E402
import db  # noqa: E402
from db import vntime  # noqa: E402
import bot  # noqa: E402
from gb_harness import (OTHER, OWNER, FakeChat, FakeMessage, FakeQuery, FakeUpdate, FakeUser,  # noqa: E402,F401
                        Harness, buttons, to_user)
from deal30_harness import Clock, at, truenest_renter, with_prefix, callbacks  # noqa: E402,F401

ADMIN = 7799
GROUP_ID = -1007770001


class Question:
    """One bot message carrying a question; every tap_on() on it reuses the same message id."""

    def __init__(self, h, uid):
        self.msg = FakeMessage(h, FakeChat(uid), FakeUser(uid))
        self.uid = uid


def tap_on(h, question, data):
    cursor = len(h.outbox)
    q = FakeQuery(h, data, FakeUser(question.uid), question.msg)
    h.last_query = q

    async def go():
        await bot.on_callback(FakeUpdate(callback_query=q), h.ctx(question.uid))
        await h._drain()
    asyncio.run(go())
    return h.outbox[cursor:]


def texts(entries):
    return "\n".join(e.get("text") or "" for e in entries)


def sends(entries, chat_id=None):
    """Messages SENT (not edits of the tapped message)."""
    return [e for e in entries if e.get("kind") == "send"
            and (chat_id is None or e.get("chat_id") == chat_id)]


@pytest.fixture
def h(monkeypatch, tmp_path):
    clock = Clock(at(8, 0))
    monkeypatch.setattr(time, "time", clock)
    monkeypatch.setattr(vntime, "now", lambda: dt.datetime.fromtimestamp(clock(), vntime.VN_TZ))
    harness = Harness(monkeypatch, tmp_path)
    harness.clock = clock
    monkeypatch.setattr(config, "ADMIN_TELEGRAM_ID", ADMIN)
    monkeypatch.setattr(config, "BROKER_GROUP_ID", str(GROUP_ID))
    harness.broker(ADMIN, "anh", "pro")
    harness.broker(OTHER, "chị", "pro")
    yield harness
    harness.close()
