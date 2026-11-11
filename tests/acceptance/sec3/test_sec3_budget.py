"""SEC3a acceptance: ai_budget core rules (spec sections 2, 3.1, 3.2, 3.4, 3.7)."""
import datetime as dt
import threading

import pytest

from sec3_harness import (  # noqa: F401
    ADMIN, BROKER, HAIKU, KEVIN, OTHER, RENTER, T0, VN, bud, need, sbud, sec, text, world,
)


# --- 2. prices -------------------------------------------------------------------------------------------
def test_price_table_and_cost_come_from_usage(bud):
    b = bud.mod
    assert HAIKU in b.PRICES
    pin, pout = b.PRICES[HAIKU]
    assert (pin, pout) == (0.10, 0.50)                       # the repo's Haiku 5.5 constants, unchanged
    assert b.cost_usd(HAIKU, 1500, 90) == pytest.approx((1500 * pin + 90 * pout) / 1e6)
    highest = max(b.PRICES.values(), key=lambda p: p[0] + p[1])
    assert b.cost_usd("claude-unknown-9", 1_000_000, 1_000_000) == pytest.approx(highest[0] + highest[1])
    assert b.cost_usd(HAIKU, None, "x") == 0


def test_settle_records_cost_and_none_ticket_is_harmless(bud):
    b = bud.mod
    ticket = b.reserve("reply_ai", actor=(BROKER, "broker"))
    assert ticket is not None
    cost = b.settle(ticket, HAIKU, 1500, 90)
    assert cost == pytest.approx(b.cost_usd(HAIKU, 1500, 90))
    assert b.spent_today_usd() == pytest.approx(cost)
    assert b.calls_today(BROKER, role="broker", module="reply_ai") == 1
    assert b.settle(None, HAIKU, 1500, 90) == 0


# --- 3.1 per-account caps ----------------------------------------------------------------------------------
def test_broker_call_100_passes_and_101_is_blocked(bud):
    bud.fill(BROKER, "broker", 99)
    assert bud.mod.reserve("listing_ai", actor=(BROKER, "broker")) is not None   # the 100th
    assert bud.mod.reserve("listing_ai", actor=(BROKER, "broker")) is None       # the 101st
    assert bud.mod.calls_today(BROKER) == 100
    assert bud.mod.reserve("listing_ai", actor=(OTHER, "broker")) is not None    # another broker is not affected


def test_renter_call_10_passes_and_11_is_blocked(bud):
    bud.fill(RENTER, "renter", 9, module="demand_ai")
    assert bud.mod.reserve("demand_ai", actor=(RENTER, "renter")) is not None
    assert bud.mod.reserve("demand_ai", actor=(RENTER, "renter")) is None


def test_every_module_counts_toward_one_cap(bud):
    for module in ("listing_ai", "desc_ai", "reply_ai", "translate"):
        bud.fill(BROKER, "broker", 25, module=module)
    assert bud.mod.calls_today(BROKER) == 100
    for module in ("listing_ai", "desc_ai", "reply_ai", "translate"):
        assert bud.mod.reserve(module, actor=(BROKER, "broker")) is None


def test_actor_comes_from_acting_as_context(bud):
    b = bud.mod
    with b.acting_as(BROKER, "broker"):
        assert b.current_actor()[:2] == (BROKER, "broker")
        t = b.reserve("listing_ai")
    assert b.current_actor() is None
    assert t is not None and b.calls_today(BROKER, role="broker") == 1


def test_caps_are_admin_settings_with_owner_defaults(bud):
    settings = need("db.settings")
    assert settings.get("AI_BROKER_DAILY_CAP") == 100
    assert settings.get("AI_RENTER_DAILY_CAP") == 10
    assert settings.get("AI_DAILY_BUDGET_USD") == pytest.approx(5.0)
    assert "DESC_AI_DAILY_CAP" not in settings.REGISTRY     # replaced by the new caps (spec 3.5)


def test_day_is_vietnam_midnight_not_utc_and_not_rolling(bud):
    bud.at(dt.datetime(2026, 11, 10, 23, 0, tzinfo=VN))      # 16:00 UTC
    bud.fill(BROKER, "broker", 100)
    bud.at(dt.datetime(2026, 11, 10, 23, 59, 59, tzinfo=VN))
    assert bud.mod.reserve("listing_ai", actor=(BROKER, "broker")) is None
    bud.at(dt.datetime(2026, 11, 11, 0, 0, 0, tzinfo=VN))    # still 10/11 in UTC, one hour after the 100 calls
    assert bud.mod.reserve("listing_ai", actor=(BROKER, "broker")) is not None
    assert bud.mod.calls_today(BROKER) == 1


def test_kevin_and_admin_have_no_personal_cap(sbud):
    for uid in (KEVIN, ADMIN):
        sbud.fill(uid, "broker", 150)
    assert sbud.mod.calls_today(KEVIN) == 150                # still written in the ledger
    assert not sbud.to(KEVIN) and not sbud.to(ADMIN)


def test_admin_id_alone_is_exempt(bud):
    # rawdesc world: UNLIMITED_TELEGRAM_IDS is empty, only config.ADMIN_TELEGRAM_ID is set
    bud.fill(ADMIN, "broker", 120)


def test_unattributed_calls_skip_the_personal_cap(bud):
    for _ in range(120):
        assert bud.mod.reserve("translate") is not None
    assert bud.mod.calls_today(module="translate") == 120
    assert bud.sent == []


# --- 3.4 user notice ---------------------------------------------------------------------------------------
def test_broker_is_told_once_per_vietnam_day(bud):
    bud.fill(BROKER, "broker", 100)
    for _ in range(3):
        assert bud.mod.reserve("listing_ai", actor=(BROKER, "broker")) is None
    assert bud.to(BROKER) == [("broker", BROKER, text("broker_cap", "vi"))]
    bud.at(T0 + dt.timedelta(days=1))
    bud.fill(BROKER, "broker", 100)
    assert bud.mod.reserve("listing_ai", actor=(BROKER, "broker")) is None
    assert bud.mod.reserve("listing_ai", actor=(BROKER, "broker")) is None
    assert len(bud.to(BROKER)) == 2


def test_renter_is_told_in_the_language_of_the_chat(bud):
    b = bud.mod
    bud.fill(RENTER, "renter", 10, module="demand_ai")
    with b.acting_as(RENTER, "renter", lang="ru"):
        assert b.reserve("demand_ai") is None
        assert b.reserve("demand_ai") is None
    assert bud.to(RENTER) == [("renter", RENTER, text("renter_cap", "ru"))]


def test_renter_without_language_gets_english(bud):
    bud.fill(RENTER, "renter", 10, module="demand_ai")
    assert bud.mod.reserve("demand_ai", actor=(RENTER, "renter")) is None
    assert bud.to(RENTER) == [("renter", RENTER, text("renter_cap", "en"))]


# --- 3.2 system budget -------------------------------------------------------------------------------------
def test_warning_at_80_percent_once(bud):
    bud.spend(3.9)
    assert bud.to(ADMIN) == []
    bud.spend(0.2)                                           # 4.1 of 5.0
    assert len(bud.to(ADMIN)) == 1 and bud.to(ADMIN)[0][0] == "broker"
    bud.spend(0.1)
    bud.spend(0.1)
    assert len(bud.to(ADMIN)) == 1
    assert bud.mod.reserve("listing_ai", actor=(BROKER, "broker")) is not None   # 4.3 < 5: still open


def test_system_cap_blocks_everyone_admin_told_once_users_told_once(bud):
    bud.spend(5.0)
    warned = len(bud.to(ADMIN))                              # the 80 % warning (0 or 1, crossed in one call)
    assert warned <= 1
    assert bud.mod.reserve("listing_ai", actor=(BROKER, "broker")) is None
    assert len(bud.to(ADMIN)) == warned + 1                  # told at once
    for _ in range(3):
        assert bud.mod.reserve("listing_ai", actor=(BROKER, "broker")) is None
        assert bud.mod.reserve("reply_ai", actor=(OTHER, "broker")) is None
        assert bud.mod.reserve("translate") is None
    assert len(bud.to(ADMIN)) == warned + 1                  # once a day
    assert bud.to(BROKER) == [("broker", BROKER, text("broker_cap", "vi"))]
    assert bud.to(OTHER) == [("broker", OTHER, text("broker_cap", "vi"))]


def test_admin_raising_the_budget_reopens_today(bud):
    settings = need("db.settings")
    bud.spend(5.0)
    assert bud.mod.reserve("listing_ai", actor=(BROKER, "broker")) is None
    settings.set("AI_DAILY_BUDGET_USD", 10.0, ADMIN, path=bud.w.path)
    assert bud.mod.reserve("listing_ai", actor=(BROKER, "broker")) is not None


def test_system_budget_resets_at_vietnam_midnight(bud):
    bud.spend(5.0)
    assert bud.mod.reserve("translate") is None
    bud.at(dt.datetime(2026, 11, 11, 0, 0, tzinfo=VN))
    assert bud.mod.spent_today_usd() == 0
    assert bud.mod.reserve("translate") is not None


# --- 3.7 safety --------------------------------------------------------------------------------------------
def test_parallel_reserves_do_not_pass_the_cap_by_more_than_one(bud):
    bud.fill(BROKER, "broker", 95)
    gate = threading.Barrier(30)
    got, errors = [], []

    def one():
        try:
            gate.wait()
            got.append(bud.mod.reserve("listing_ai", actor=(BROKER, "broker")))
        except Exception as exc:          # a raised error is a failure too
            errors.append(exc)
    threads = [threading.Thread(target=one) for _ in range(30)]
    for t in threads:
        t.start()
    for t in threads:
        t.join(30)
    assert errors == []
    granted = sum(1 for g in got if g is not None)
    assert 5 <= granted <= 6
    assert 100 <= bud.mod.calls_today(BROKER) <= 101


def test_ledger_failure_at_reserve_blocks_quietly(bud, monkeypatch):
    def broken(*a, **k):
        raise RuntimeError("database is locked")
    monkeypatch.setattr(bud.mod, "_db", broken)
    assert bud.mod.reserve("listing_ai", actor=(BROKER, "broker")) is None
    assert bud.mod.settle(object(), HAIKU, 10, 10) is not None   # never raises


def test_notice_delivery_failure_is_ignored(bud, monkeypatch):
    def boom(*a, **k):
        raise OSError("telegram down")
    monkeypatch.setattr(bud.mod, "_deliver", boom)
    bud.fill(BROKER, "broker", 100)
    assert bud.mod.reserve("listing_ai", actor=(BROKER, "broker")) is None


# --- owner decisions 10/11 ---------------------------------------------------------------------------------
def test_exempt_accounts_pass_the_system_cap(sbud):
    """Q1: Kevin and ADMIN still call the AI after the system budget is used up; their cost still counts."""
    sbud.spend(5.0)
    assert sbud.mod.reserve("listing_ai", actor=(BROKER, "broker")) is None     # an ordinary broker is blocked
    before = sbud.mod.spent_today_usd()
    for uid in (KEVIN, ADMIN):
        ticket = sbud.mod.reserve("listing_ai", actor=(uid, "broker"))
        assert ticket is not None, uid
        sbud.mod.settle(ticket, HAIKU, 1500, 90)
    assert sbud.mod.spent_today_usd() == pytest.approx(before + 2 * sbud.mod.cost_usd(HAIKU, 1500, 90))
    assert sbud.mod.calls_today(KEVIN) == 1 and sbud.mod.calls_today(ADMIN) == 1
    assert not sbud.to(KEVIN)
    assert not [s for s in sbud.to(ADMIN) if s[2] == text("broker_cap", "vi")]


def test_reply_ai_own_caps_stay(bud):
    """Q3: the reply_ai caps (30 per broker, 1500 system) are kept on top of the shared cap."""
    settings = need("db.settings")
    assert settings.get("REPLY_AI_DAILY_CAP") == 30
    assert settings.get("REPLY_AI_GLOBAL_DAILY_CAP") == 1500
