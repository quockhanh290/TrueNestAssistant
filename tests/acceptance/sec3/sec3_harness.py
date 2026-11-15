"""SEC3a acceptance harness (round 0, Opus, 10/11/2026). Spec: tests/acceptance/sec3/spec.md

ACCEPTANCE FILE: written by the gate. The coder must not edit, rename, skip or xfail anything in this folder;
make the tests pass by changing product code only (R21).

Reuses the RAWDESC world (own temporary SQLite file, urllib.urlopen = FakeAnthropic, real HTTPS refused) and the
SEC1 web fixture (real webapp.server on 127.0.0.1 with signed initData).  The budget clock is ai_budget._now,
the thread starter ai_budget._spawn runs inline, ai_budget._deliver is a recorder: nothing reaches Telegram.
"""
import datetime as dt
import importlib
import pathlib
import sys
import types

import pytest

HERE = pathlib.Path(__file__).resolve().parent
for p in (str(HERE.parent / "rawdesc"), str(HERE.parent / "sec1"), str(HERE.parents[2])):
    if p not in sys.path:
        sys.path.insert(0, p)

from rawdesc_harness import ADMIN, BROKER, OTHER, world  # noqa: E402,F401
from sec1_harness import KEVIN, app, sec  # noqa: E402,F401

VN = dt.timezone(dt.timedelta(hours=7))
T0 = dt.datetime(2026, 11, 10, 10, 0, tzinfo=VN)          # 10:00 Vietnam time
RENTER = 7501
HAIKU = "claude-haiku-5-5"


def need(module, attr=None):
    """New SEC3 product code: missing = a clear failure in that test (not a collection error)."""
    try:
        mod = importlib.import_module(module)
    except ImportError as exc:
        pytest.fail(f"{module} chưa có (SEC3 spec): {exc}")
    if attr is not None and not hasattr(mod, attr):
        pytest.fail(f"{module}.{attr} chưa có (SEC3 spec)")
    return getattr(mod, attr) if attr else mod


class Budget:
    def __init__(self, mp, w):
        self.w = w
        self.mod = need("ai.ai_budget")
        for name in ("_now", "_spawn", "_deliver", "_db", "reserve", "settle", "acting_as",
                     "calls_today", "spent_today_usd", "cost_usd", "PRICES"):
            if not hasattr(self.mod, name):
                pytest.fail(f"ai_budget.{name} chưa có (SEC3 spec mục 2)")
        self.t = T0.timestamp()
        self.sent = []                                   # (role, chat_id, text)
        mp.setattr(self.mod, "_now", lambda: self.t)
        mp.setattr(self.mod, "_spawn", lambda fn, *a, **k: fn(*a, **k))

        def deliver(role, chat_id, text):
            self.sent.append((role, int(chat_id), text))
            return True
        mp.setattr(self.mod, "_deliver", deliver)
        # SECFIX15c: BROKER is an established broker (one saved listing) so the 100/day cap tests keep their
        # premise; a broker with no saved listing draws from the new-broker pool (test_secfix15c_newpool).
        if hasattr(w, "listing"):
            w.listing(broker=BROKER)

    def at(self, when):
        self.t = when.timestamp()

    def fill(self, uid, role, n, module="listing_ai"):
        """n calls already made today by uid (each one reserved and settled with zero tokens)."""
        for i in range(n):
            ticket = self.mod.reserve(module, actor=(uid, role))
            assert ticket is not None, f"call {i + 1} of {n} for {uid} was blocked"
            self.mod.settle(ticket, HAIKU, 0, 0)

    def spend(self, usd):
        """Unattributed spend of exactly ``usd`` today (Haiku input tokens only)."""
        ticket = self.mod.reserve("translate")
        assert ticket is not None, "spend(): the budget was already closed"
        self.mod.settle(ticket, HAIKU, int(round(usd * 1e7)), 0)

    def to(self, chat_id):
        return [s for s in self.sent if s[1] == chat_id]


@pytest.fixture
def bud(world, monkeypatch):
    return Budget(monkeypatch, world)


@pytest.fixture
def sbud(sec, monkeypatch):
    """Budget on the SEC1 world (ADMIN and Kevin are UNLIMITED_TELEGRAM_IDS, as config does)."""
    return Budget(monkeypatch, sec)


def text(key, lang, **slots):
    return need("ai.ai_budget_text", "text")(key, lang, **slots)


def reply(fake, raw):
    """Make the FakeAnthropic answer with model text ``raw``."""
    fake.reply = raw
    return fake


ns = types.SimpleNamespace
