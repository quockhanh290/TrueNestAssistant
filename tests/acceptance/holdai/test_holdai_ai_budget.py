"""HOLDAI round 0 (Opus, 12/11/2026). Spec: .coord/_spec_holdai.md.

ACCEPTANCE FILE (rule R21): written by the gate. Do not edit, rename, skip or xfail anything here; change product
code only.

The AI path of the renter bot (feat_renter._consume_text -> demand_ai.read_demand_ex) must apply the SAME
deposit / holding-money / fee rule (and the RUIFIX15 listing-code rule) as the rule path
(client_request._budgets via _deposit_or_fee_before, client_request.py:234 and _full_digit_cue, :167).
Today demand_ai._validated (demand_ai.py:44-50) keeps any AI max_price_vnd in 1-200 million and
fill_missing_from_rules (demand_ai.py:35) only fills EMPTY fields, so a holding amount the AI calls the budget is
saved as the renter's budget.

Real path (R7): feat_renter.on_text with fake Telegram objects; the AI is faked at the HTTP layer
(urllib.request.urlopen, cb_harness.FakeAI), never by stubbing read_demand. Meaning only (G10): max_price of the saved
draft, in VND.
"""
import datetime as dt
import pathlib
import sys

import pytest

HERE = pathlib.Path(__file__).resolve().parent
for p in (str(HERE.parent / "clientbot"), str(HERE.parents[2])):
    if p not in sys.path:
        sys.path.insert(0, p)

from cb_harness import env  # noqa: E402,F401

U = 881501


@pytest.fixture
def renv(env, monkeypatch):
    from ai import ai_budget
    monkeypatch.setattr(ai_budget, "_now", env.clock.ts)
    monkeypatch.setattr(ai_budget, "_spawn", lambda fn, *a, **k: fn(*a, **k))
    monkeypatch.setattr(ai_budget, "_deliver", lambda *a, **k: True)
    return env


def _ai_reply(budget, bedrooms=(2,), districts=("Sơn Trà",)):
    # demand_ai.py:121 - the keys the model must return
    return {"max_price_vnd": budget, "bedrooms": list(bedrooms), "districts": list(districts),
            "move_in": None, "off_topic": False}


def _saved_budget(env, uid):
    draft = env.draft(uid)
    return None if draft is None else draft["parsed"].get("max_price")


def _rule_budget(text):
    # the rule path the bot uses without a key (feat_renter.py:467) - renter_rules.read_request
    from renter import renter_rules
    return (renter_rules.read_request(text, dt.datetime(2026, 11, 12, 10, 0))["parsed"] or {}).get("max_price")


def _run(renv, text, ai_budget_value, **kw):
    ai = renv.ai(_ai_reply(ai_budget_value, **kw))
    renv.say(U, text, "vi")
    assert len(ai.calls) == 1, "the AI reader must be used for this message"   # the AI path, not the rule path
    return _saved_budget(renv, U)


# ---- 1. the AI calls a holding / deposit / fee amount the budget: it must be dropped (red on 4fd471b) -------------

DROP = [
    ("Cần thuê căn 2 phòng ngủ Sơn Trà, giữ chỗ 5.000.000", 5_000_000),
    ("Khách muốn giữ chỗ: 10.000.000 tháng", 10_000_000),          # the case the coordinator asked to record
    ("Tìm căn 2 phòng ngủ Sơn Trà, tiền giữ chỗ 5tr", 5_000_000),
    ("Căn 2PN Sơn Trà, phí giữ chỗ 5tr", 5_000_000),
    ("Cần 2 phòng ngủ Sơn Trà, đặt cọc 6 triệu", 6_000_000),
    ("Looking for a 2 bedroom in Son Tra, deposit 15 million", 15_000_000),
]


@pytest.mark.parametrize("text,ai_value", DROP)
def test_1_ai_holding_amount_is_not_the_budget(renv, text, ai_value):
    assert _rule_budget(text) is None, text            # the rule path already says: no budget (RUIFIX7 / RUIFIX15 2)
    got = _run(renv, text, ai_value)
    assert got is None, (text, got)                    # bot AI path = rule path


# ---- 2. a real budget in the same sentence is still taken (red on 4fd471b when the AI picks the holding amount) ---

KEEP_REAL = [
    ("Căn 2PN Sơn Trà, giữ chỗ 5.000.000, ngân sách 10tr", 5_000_000, 10_000_000),
    ("Cần 2PN Sơn Trà, giá 4tr, giữ chỗ 5tr", 5_000_000, 4_000_000),
    ("Cần 2PN Sơn Trà, tiền giữ chỗ 5.000.000, ngân sách 4.000.000", 5_000_000, 4_000_000),
]


@pytest.mark.parametrize("text,ai_value,want", KEEP_REAL)
def test_2_wrong_ai_pick_falls_back_to_the_real_budget(renv, text, ai_value, want):
    assert _rule_budget(text) == want, text
    got = _run(renv, text, ai_value)
    assert got == want, (text, got)


# ---- 3. guards: the AI reads the real budget, it stays (green on 4fd471b) -----------------------------------------

GUARD = [
    ("Căn 2PN Sơn Trà, ngân sách 12tr, cọc 1 tháng", 12_000_000),
    ("Căn 2PN Sơn Trà, giữ chỗ 5.000.000, ngân sách 10tr", 10_000_000),
    ("Cần 2PN Sơn Trà, giá 4tr, giữ chỗ 5tr", 4_000_000),
    ("Căn 2PN Sơn Trà, ngân sách 12tr, giữ chỗ 12tr", 12_000_000),     # same amount is ALSO the budget: keep
    ("Căn 2PN Sơn Trà khoảng 9 triệu, không cần cọc", 9_000_000),
    ("Giữ cho mình căn 2PN tầng cao Sơn Trà, ngân sách 12tr", 12_000_000),
    ("2 bedroom in Son Tra, budget 15 million, deposit 1 month", 15_000_000),
    ("Ищу квартиру с 2 спальнями в Шон Тра, бюджет 500 долларов", 12_500_000),  # AI conversion, no such number in text
    ("Cần 2PN Sơn Trà, mã căn A12, ngân sách 12.000.000", 12_000_000),
]


@pytest.mark.parametrize("text,ai_value", GUARD)
def test_3_guard_real_budget_from_the_ai_stays(renv, text, ai_value):
    got = _run(renv, text, ai_value)
    assert got == ai_value, (text, got)


# ---- 4. listing code written like a number (RUIFIX15 3) on the AI path (red on 4fd471b) - Default (Opus) ---------

def test_4_ai_listing_code_is_not_the_budget(renv):
    text = "Cần 2PN Sơn Trà, mã căn 1.234.567"
    assert _rule_budget(text) is None
    got = _run(renv, text, 1_234_567)
    assert got is None, got


def test_4_code_and_holding_beside_a_budget_keep_only_the_budget(renv):
    text = "Căn 2PN Sơn Trà, ngân sách 12tr, mã căn 13.456.789, giữ chỗ 5tr"
    assert _rule_budget(text) == 12_000_000
    got = _run(renv, text, 5_000_000)
    assert got == 12_000_000, got


def test_4_guard_code_beside_a_budget_ai_right(renv):
    text = "Căn 2PN Sơn Trà, ngân sách 12tr, mã căn 13.456.789, giữ chỗ 5tr"
    got = _run(renv, text, 12_000_000)
    assert got == 12_000_000, got


# ---- 5. the dropped budget does not wipe the other AI fields, and the budget step is asked (red on 4fd471b) -------

def test_5_other_ai_fields_stay_and_budget_is_asked(renv):
    text = "Cần thuê căn 2 phòng ngủ Sơn Trà, giữ chỗ 5.000.000"
    _run(renv, text, 5_000_000)
    draft = renv.draft(U)
    assert draft is not None
    assert draft["parsed"].get("max_price") is None
    assert draft["parsed"].get("district") == "Sơn Trà"          # demand_ai._validated, demand_ai.py:68
    assert draft["parsed"].get("bedrooms") == 2                    # demand_ai.py:57
    assert draft["step"] == "budget"                               # renter_rules.missing_steps: budget first (renter_rules.py:119)


# ---- 6. guard against an over-wide fix: an AI budget the rules cannot read at all still stays (green on 4fd471b) --
# Removing every AI budget the rules do not confirm would pass sections 1-5; it must not pass this one.

AI_ONLY = [
    ("Ищу квартиру с 2 спальнями в Шон Тра, бюджет 12 000 тыс.", 12_000_000),
    ("선짜 침실 2개 아파트, 예산 천만 동", 10_000_000),
    ("山茶区两居室，预算一千万越南盾", 10_000_000),
]


@pytest.mark.parametrize("text,ai_value", AI_ONLY)
def test_6_guard_ai_only_budget_stays(renv, text, ai_value):
    assert _rule_budget(text) != ai_value, text        # precondition: the rules alone do not give this amount
    got = _run(renv, text, ai_value)
    assert got == ai_value, (text, got)
