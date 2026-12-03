"""A9 (Khanh 03/12/2026): the renter request reader cannot be used to drain the shared AI budget.

ACCEPTANCE FILE (rule R21): written by the gate. Do not edit, rename, skip or xfail anything here; change product
code only.

Approved 03/12 (coordinator relay):
1. A renter pool: all renter AI calls of one Vietnam day together stop at AI_RENTER_DAILY_USD (default 1.5 USD);
   brokers keep the AI when the renter pool is spent.
2. The same renter sending the same request text (after whitespace/case folding) within 24 hours reuses the earlier
   AI answer: no second HTTP call and no second ledger row. Failed AI calls are not reused.
3. max_tokens of the demand reader = 400.
4. The per-renter 10 calls/day cap and the 2000-character input cut stay.
5. When the system budget or the renter pool is spent, the renter gets the new approved notice (key
   "renter_system"), not the "limit used up" one; the per-renter cap keeps "renter_cap".
"""
import pytest

from ria_harness import env  # noqa: F401

from ai import ai_budget, ai_budget_text, demand_ai
from core import config

RENTER, RENTER2, BROKER = 7100001, 7100002, 7100900
TEXT = "Cần căn hộ 2 phòng ngủ ở Sơn Trà, tối đa 15 triệu, gần biển"
ANSWER = {"max_price_vnd": 15000000, "bedrooms": [2], "property_type": "apartment", "softreq_keys": ["near_beach"]}

SYSTEM_VI = "Hôm nay mình đọc tin bằng bộ đọc tiêu chuẩn tới 0:00, bạn kiểm lại thông tin trên thẻ nhé."
SYSTEM_EN = ("Today I'm using the standard reader until midnight (Vietnam time). "
             "Please double-check the details on the card.")
CAP_VI = "Hôm nay đã hết lượt đọc thông minh. Tới 0:00 mình dùng bộ đọc tiêu chuẩn."


@pytest.fixture
def ledger(env, monkeypatch):
    monkeypatch.setattr(config, "ADMIN_TELEGRAM_ID", 0, raising=False)
    monkeypatch.setattr(config, "UNLIMITED_TELEGRAM_IDS", frozenset(), raising=False)
    sent = []
    monkeypatch.setattr(ai_budget, "_send", lambda role, chat_id, text: sent.append((role, chat_id, text)))
    monkeypatch.setattr(ai_budget, "_spawn", lambda fn, *a: fn(*a))
    env.sent = sent
    return env


def _spend(role, usd, actor=999):
    conn = ai_budget._db()
    try:
        ai_budget._migrate(conn)
        conn.execute("INSERT INTO ai_calls (actor_id, role, module, called_at, vn_day, cost_usd) VALUES (?,?,?,?,?,?)",
                     (actor, role, "demand_ai", ai_budget._now(), ai_budget._day(), float(usd)))
        conn.commit()
    finally:
        conn.close()


def _rows(role=None):
    return ai_budget.calls_today(role=role)


# ---- 1. renter pool 1.5 USD ---------------------------------------------------------------------------------------
def test_renter_pool_spent_blocks_renters_but_not_brokers(ledger):
    _spend("renter", 1.5)
    assert ai_budget.reserve("demand_ai", actor=(RENTER, "renter")) is None
    assert ai_budget.reserve("listing_ai", actor=(BROKER, "broker")) is not None


def test_renter_pool_below_cap_allows_renters(ledger):
    _spend("renter", 1.49)
    assert ai_budget.reserve("demand_ai", actor=(RENTER, "renter")) is not None


def test_broker_spend_does_not_fill_the_renter_pool(ledger):
    _spend("broker", 3.0)
    assert ai_budget.reserve("demand_ai", actor=(RENTER, "renter")) is not None


def test_renter_pool_is_a_setting(ledger, monkeypatch):
    real = ai_budget._setting
    monkeypatch.setattr(ai_budget, "_setting",
                        lambda key, default, path=None: 0.5 if key == "AI_RENTER_DAILY_USD" else real(key, default, path))
    _spend("renter", 0.6)
    assert ai_budget.reserve("demand_ai", actor=(RENTER, "renter")) is None


# ---- 5. notices ---------------------------------------------------------------------------------------------------
def test_renter_pool_notice_is_the_approved_system_text(ledger):
    _spend("renter", 1.5)
    with ai_budget.acting_as(RENTER, "renter", "vi"):
        assert ai_budget.reserve("demand_ai") is None
    assert [t for _r, c, t in ledger.sent if c == RENTER] == [SYSTEM_VI]


def test_system_budget_notice_is_the_approved_system_text(ledger):
    _spend("broker", 5.0)
    with ai_budget.acting_as(RENTER, "renter", "en"):
        assert ai_budget.reserve("demand_ai") is None
    assert [t for _r, c, t in ledger.sent if c == RENTER] == [SYSTEM_EN]


def test_per_renter_cap_keeps_the_old_text(ledger):
    for _ in range(10):
        _spend("renter", 0.0001, actor=RENTER)
    with ai_budget.acting_as(RENTER, "renter", "vi"):
        assert ai_budget.reserve("demand_ai") is None
    assert [t for _r, c, t in ledger.sent if c == RENTER] == [CAP_VI]


def test_system_notice_once_a_day(ledger):
    _spend("renter", 1.5)
    with ai_budget.acting_as(RENTER, "renter", "vi"):
        ai_budget.reserve("demand_ai")
        ai_budget.reserve("demand_ai")
    assert len([1 for _r, c, _t in ledger.sent if c == RENTER]) == 1


def test_system_text_in_five_languages():
    assert ai_budget_text.text("renter_system", "vi") == SYSTEM_VI
    assert ai_budget_text.text("renter_system", "en") == SYSTEM_EN
    for lang in ("ru", "zh", "ko"):
        body = ai_budget_text.text("renter_system", lang)
        assert body and body != SYSTEM_EN and "0:00" in body


# ---- 2. same text within 24 h -------------------------------------------------------------------------------------
def _read(text, uid=RENTER):
    with ai_budget.acting_as(uid, "renter", "vi"):
        return demand_ai.read_demand_ex(text, ledger_now())


def ledger_now():
    from db import vntime
    return vntime.now()


def test_same_text_same_renter_calls_ai_once(ledger):
    fake = ledger.ai(ANSWER)
    first = _read(TEXT)
    second = _read("  " + TEXT.upper() + "  ")
    assert len(fake.calls) == 1
    assert _rows("renter") == 1
    assert second == first
    assert first["parsed"].get("max_price") == 15000000


def test_same_text_other_renter_calls_ai_again(ledger):
    fake = ledger.ai(ANSWER)
    _read(TEXT, RENTER)
    _read(TEXT, RENTER2)
    assert len(fake.calls) == 2


def test_other_text_calls_ai_again(ledger):
    fake = ledger.ai(ANSWER)
    _read(TEXT)
    _read(TEXT + ", có chỗ đậu ô tô")
    assert len(fake.calls) == 2


def test_reuse_ends_after_24_hours(ledger, monkeypatch):
    fake = ledger.ai(ANSWER)
    t0 = ai_budget._now()
    monkeypatch.setattr(ai_budget, "_now", lambda: t0)
    _read(TEXT)
    monkeypatch.setattr(ai_budget, "_now", lambda: t0 + 23 * 3600)
    _read(TEXT)
    assert len(fake.calls) == 1
    monkeypatch.setattr(ai_budget, "_now", lambda: t0 + 24 * 3600 + 60)
    _read(TEXT)
    assert len(fake.calls) == 2


def test_failed_ai_call_is_not_reused(ledger):
    fake = ledger.ai(OSError("down"), ANSWER)
    _read(TEXT)
    second = _read(TEXT)
    assert len(fake.calls) == 2
    assert second["parsed"].get("max_price") == 15000000


def test_reused_answer_is_a_copy(ledger):
    ledger.ai(ANSWER)
    first = _read(TEXT)
    first["parsed"]["max_price"] = 1
    assert _read(TEXT)["parsed"].get("max_price") == 15000000


# ---- 3./4. request size ---------------------------------------------------------------------------------------------
def test_max_tokens_is_400(ledger):
    fake = ledger.ai(ANSWER)
    _read(TEXT)
    assert fake.calls[0]["body"]["max_tokens"] == 400


def test_input_still_cut_at_2000_characters(ledger):
    fake = ledger.ai(ANSWER)
    _read(TEXT + " " + "a" * 5000)
    assert len(fake.sent_text()) <= 2000


def test_per_renter_daily_cap_still_10(ledger):
    fake = ledger.ai(ANSWER)
    for i in range(12):
        _read(f"{TEXT} lần {i}")
    assert len(fake.calls) == 10
