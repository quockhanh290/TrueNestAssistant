"""OPSACT turn 3 acceptance harness. Spec: .coord/opsact/spec.md section 4 + contract .coord/opsact/spec-3.md.

ACCEPTANCE FILE: written by the gate. The coder must not edit, rename, skip or xfail anything in this folder.

Built on the turn 2 world (`w`: temp DB, NOW = 22/11/2026 00:30 VN, fake Telegram, no network).
* ai_budget: _spawn runs inline, _deliver is a recorder (nothing reaches Telegram); time comes from the r2 clock.
* AI spend is seeded through ai_budget.reserve/settle only (Haiku input tokens: usd * 1e7 tokens = usd).
* /s/ spend is seeded inside translate.public_visitor(ip, token=...), the way a share page render does it.
"""
import datetime as dt
import importlib
import json
import sqlite3
import sys
import uuid

import pytest

from opsact_r2_harness import (ADMIN, BROKER, BROKER2, BROKER3, DAY, HOUR, NOW, STRANGER, VN, Race,  # noqa: F401
                               coded, flat, json_values, need, outbox_rows)

HAIKU = "claude-haiku-5-5"
TOK_A = "Kx7qWm2pLsQ9"
TOK_B = "Zr4tYb8nHcV3"
IP = "203.0.113.7"


def vn(day, hour, minute=0):
    return dt.datetime(2026, 11, day, hour, minute, tzinfo=VN).timestamp()


NEXT_DAY = vn(23, 0, 5)          # 23/11 00:05 VN, a new Vietnam day
MIDNIGHT = vn(23, 0, 0)

SIGNALS = ("ai_spend", "ai_cap", "ai_new_broker", "ai_share", "spam_lock", "report_fake")
# (signal, code, asks first, undo code)
ACTIONS = [("ai_spend", "ai_lock", False, "ai_unlock"), ("ai_spend", "cap_up", True, None),
           ("ai_cap", "cap_up", True, None), ("ai_new_broker", "ai_lock", False, "ai_unlock"),
           ("ai_share", "share_off", False, "share_on"), ("spam_lock", "unlock", True, None),
           ("spam_lock", "lock", True, "unlock"), ("report_fake", "revoke", True, None)]


def need3(module, attr=None):
    try:
        mod = importlib.import_module(module)
    except ImportError as exc:
        pytest.fail(f"OPSACT r3: {module} chưa có ({exc})")
    if attr is None:
        return mod
    if not hasattr(mod, attr):
        pytest.fail(f"OPSACT r3: {module}.{attr} chưa có")
    return getattr(mod, attr)


class Calls:
    """Count every entry into `fn` (however the caller imported it)."""

    def __init__(self, fn):
        self.code, self.n = fn.__code__, 0

    def __enter__(self):
        def prof(frame, event, arg):
            if event == "call" and frame.f_code is self.code:
                self.n += 1
        self._old = sys.getprofile()
        sys.setprofile(prof)
        import threading
        threading.setprofile(prof)
        return self

    def __exit__(self, *exc):
        import threading
        sys.setprofile(self._old)
        threading.setprofile(None)


class R3:
    def __init__(self, w, mp):
        self.w, self.mp = w, mp
        self.bud = need3("ai.ai_budget")
        self.delivered = []
        mp.setattr(self.bud, "_spawn", lambda fn, *a, **k: fn(*a, **k))

        def deliver(role, chat_id, text):
            self.delivered.append((role, int(chat_id), text))
            return True
        mp.setattr(self.bud, "_deliver", deliver)

    # ------------------------------------------------------------- passthrough
    def __getattr__(self, name):
        return getattr(self.w, name)

    # ------------------------------------------------------------- seeding
    def established(self, uid):
        """A broker with one complete listing: out of the new-broker pool."""
        self.w.sql("INSERT INTO tg_listings (id, broker_id, parsed, status, created_at, updated_at) "
                   "VALUES (?, ?, '{}', 'submitted', ?, ?)", (f"est{uid}{uuid.uuid4().hex[:6]}", uid,
                                                            self.w.t - 30 * DAY, self.w.t - 30 * DAY))

    def created(self, uid, days_ago):
        self.w.sql("UPDATE brokers SET created_at=? WHERE user_id=?", (self.w.t - days_ago * DAY, uid))

    def call(self, uid=None, role="broker", usd=0.0, module="listing_ai"):
        actor = None if uid is None else (uid, role)
        ticket = self.bud.reserve(module, actor=actor)
        assert ticket is not None, f"seeding: call for {uid} was blocked"
        self.bud.settle(ticket, HAIKU, int(round(usd * 1e7)), 0)

    def calls(self, uid, n, usd=0.0, role="broker"):
        for _ in range(n):
            self.call(uid, role, usd)

    def spend(self, usd):
        self.call(None, None, usd, module="translate")

    def visitor(self, token):
        pv = need3("ai.translate", "public_visitor")
        try:
            return pv(IP, token=token)
        except TypeError as exc:
            pytest.fail(f"OPSACT r3: translate.public_visitor(ip, token=...) chưa nhận token ({exc})")

    def share_spend(self, token, usd):
        with self.visitor(token):
            ticket = self.bud.reserve("translate")
            assert ticket is not None, "seeding: /s/ call was blocked"
            self.bud.settle(ticket, HAIKU, int(round(usd * 1e7)), 0)

    def ai_rows(self):
        return self.w.sql("SELECT * FROM ai_calls ORDER BY id")

    def listing(self, uid=BROKER, district="Hải Châu"):
        lid = "lst" + uuid.uuid4().hex[:8]
        self.w.sql("INSERT INTO tg_listings (id, broker_id, parsed, status, created_at, updated_at) "
                   "VALUES (?, ?, ?, 'submitted', ?, ?)",
                   (lid, uid, json.dumps({"district": district}, ensure_ascii=False), self.w.t - DAY, self.w.t - DAY))
        return lid

    def penalty(self, uid=BROKER, reason="rented"):
        from db import share
        lid = self.listing(uid)
        rid = share.create_listing_report("shr" + uuid.uuid4().hex[:9], lid, uid, reason, path=self.w.path)
        assert rid
        assert share.approve_listing_report_penalty(rid, path=self.w.path)
        return rid

    def strikes(self, uid=BROKER, n=2, kind="duplicate"):
        from db import spam
        for _ in range(n):
            spam.record_spam_violation(uid, kind, path=self.w.path)

    # ------------------------------------------------------------- scenarios
    def seed(self, signal):
        if signal == "ai_spend":                 # 3 x 1.05 = 3.15 of 5.00 at 00:30 VN, top = Minh (3 calls)
            self.established(BROKER2)
            self.calls(BROKER2, 3, usd=1.05)
        elif signal == "ai_cap":                 # exactly the 5.00 budget, no call refused yet
            self.spend(5.0)
        elif signal == "ai_new_broker":          # Lan Anh, created 1 day ago, 30 calls = AI_NEW_BROKER_DAILY_CAP
            self.created(BROKER, 1)
            self.calls(BROKER, 30)
        elif signal == "ai_share":               # 0.70 + 0.40 = 1.10 of 1.00, top link TOK_A
            self.share_spend(TOK_A, 0.7)
            self.share_spend(TOK_B, 0.4)
        elif signal == "spam_lock":              # strike 2 = muted 1 hour
            self.strikes(BROKER, 2)
        elif signal == "report_fake":
            return self.penalty(BROKER)
        else:
            raise AssertionError(signal)
        return None

    def ready(self, signal):
        """Seed, scan, return (seed result, alert id, text, [(label, code)])."""
        need3("account.ops_signals_ai")
        made = self.seed(signal)
        before = len(self.w.sink.delivered)
        self.w.scan()
        rows = self.w.alerts(signal)
        assert len(rows) == 1, f"OPSACT r3: {signal} must raise exactly one alert, got {rows}"
        aid = rows[0]["id"]
        for text, buttons in self.w.sink.delivered[before:]:
            if any(d.startswith(f"act:{self.w.env}:{aid}:") for _, d in flat(buttons)):
                return made, aid, text, coded(buttons, aid)
        pytest.fail(f"OPSACT r3: {signal} alert {aid} was not sent with act:{self.w.env}:{aid}:<code> buttons")

    def audit(self):
        have = {r["name"] for r in self.w.sql("SELECT name FROM sqlite_master WHERE type='table'")}
        if "ops_admin_audit" not in have:
            return []
        return self.w.sql("SELECT * FROM ops_admin_audit ORDER BY id")


@pytest.fixture
def r3(w, monkeypatch):
    return R3(w, monkeypatch)


def paragraphs(text):
    return text.split("\n\n")
