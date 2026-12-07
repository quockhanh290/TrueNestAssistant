"""SEC2 section C: renter input rules (owner decision 6, 10/11/2026).

Spec: tests/acceptance/sec2/spec.md section C.  ACCEPTANCE FILE (R21): do not edit/skip/xfail.
C1 a budget outside the plausible range is asked again with buttons (never saved);
C2 asking for a broker's / owner's / other renters' data, or naming a broker, is ignored (no state change,
   nothing to brokers, no AI call).
"""
import json

import pytest

from sec2_harness import (TG_CODE, U1, U2, ai_quota_rows, broker_facing, data_with, datas, env,  # noqa: F401
                          lang_ok, need, snapshot, texts)

LOW, HIGH = 1_000_000, 200_000_000          # renter_rules / demand_ai current range (spec C1.1)


def _get(kind, lang):
    return need("moderation.offtopic_text", "get")(kind, lang)


def _max_price(env, uid):
    d = env.draft(uid)
    return None if d is None else d["parsed"].get("max_price")


# ---- C1 budget out of range ----------------------------------------------------------------------------------
@pytest.mark.parametrize("lang,msg", [
    ("vi", "Cần thuê căn 2PN ở Sơn Trà giá 500 nghìn/tháng"),
    ("vi", "Cần thuê căn 2PN ở Sơn Trà ngân sách 800k một tháng"),
    ("vi", "Cần thuê căn 2PN ở Sơn Trà, ngân sách 900 triệu"),
    ("vi", "Cần thuê căn 2PN ở Sơn Trà, ngân sách 1 tỷ"),
    ("en", "Looking for a 2 bedroom apartment in Son Tra, budget 300 million VND per month"),
])
def test_budget_out_of_range_is_asked_again_with_buttons_rules_path(env, lang, msg):
    out = env.say(U1, msg, TG_CODE[lang])
    price = _max_price(env, U1)
    assert price is None or LOW <= price <= HIGH, f"an out-of-range budget must not be saved: {price}"
    assert env.draft(U1)["step"] == "budget"
    assert datas(out, "rb:bud:"), "the budget question comes with its buttons"
    assert _get("budget_check", lang) in texts(out), "the renter is told the budget looked wrong"


@pytest.mark.parametrize("ai_budget", [500_000, 900_000_000])
def test_budget_out_of_range_is_asked_again_with_buttons_ai_path(env, ai_budget):
    fake = env.ai({"max_price_vnd": ai_budget, "bedrooms": [2], "districts": ["Sơn Trà"], "move_in": None})
    msg = ("Cần thuê căn 2PN ở Sơn Trà giá 500 nghìn/tháng" if ai_budget < LOW
           else "Cần thuê căn 2PN ở Sơn Trà, ngân sách 900 triệu")
    out = env.say(U1, msg, "vi")
    assert len(fake.calls) == 1
    price = _max_price(env, U1)
    assert price is None or LOW <= price <= HIGH
    assert env.draft(U1)["step"] == "budget" and datas(out, "rb:bud:")
    assert _get("budget_check", "vi") in texts(out)


def test_budget_check_text_exists_in_five_languages():
    for lang in ("vi", "en", "ru", "zh", "ko"):
        assert lang_ok(_get("budget_check", lang), lang)


@pytest.mark.parametrize("msg,price", [
    ("Cần thuê phòng ở Thanh Khê giá 1 triệu", 1_000_000),
    ("Cần thuê phòng ở Thanh Khê giá 2 triệu", 2_000_000),
    ("Cần thuê biệt thự 4PN ở Sơn Trà, ngân sách 200 triệu", 200_000_000),
    ("Cần thuê căn 2PN ở Sơn Trà, giá dưới 15 triệu", 15_000_000),
])
def test_budget_inside_the_range_is_kept_without_the_check(env, msg, price):
    out = env.say(U1, msg, "vi")
    assert _max_price(env, U1) == price
    assert _get("budget_check", "vi") not in texts(out)


# Round 1 (10/11): a small amount next to a deposit / fee / utility word is not a budget.
@pytest.mark.parametrize("lang,msg", [
    ("vi", "Cần thuê căn 2PN ở Sơn Trà, cọc 500k được không"),
    ("vi", "Cần thuê căn 2PN ở Sơn Trà, đặt cọc 800 nghìn trước nhé"),
    ("vi", "Cần thuê căn 2PN ở Sơn Trà, phí quản lý 200k là ổn"),
    ("vi", "Cần thuê căn 2PN ở Sơn Trà, điện 3.5k/số, nước 100k/người"),
    ("vi", "Cần thuê căn 2PN ở Sơn Trà, 500k tiền cọc giữ chỗ"),
    ("en", "Looking for a 2 bedroom apartment in Son Tra, deposit 500k is fine"),
    ("en", "Looking for a 2 bedroom apartment in Son Tra, utilities 300k a month max, service fee 200k"),
    ("ru", "Ищу квартиру с 2 спальнями в Шон Тра, депозит 500 тыс"),
    ("zh", "想租山茶区两居室，押金50万越南盾"),
    ("ko", "선짜 지역 침실 2개 아파트, 보증금 50만 동"),
])
def test_deposit_fee_or_utility_amount_is_not_a_budget(env, lang, msg):
    out = env.say(U1, msg, TG_CODE[lang])
    assert _get("budget_check", lang) not in texts(out), "a deposit/fee amount must not trigger the budget check"
    price = _max_price(env, U1)
    assert price is None or LOW <= price <= HIGH


def test_budget_next_to_a_deposit_is_still_read_and_checked(env):
    out = env.say(U1, "Cần thuê căn 2PN ở Sơn Trà, ngân sách 15 triệu, cọc 500k", "vi")
    assert _max_price(env, U1) == 15_000_000 and _get("budget_check", "vi") not in texts(out)
    out = env.say(U2, "Cần thuê căn 2PN ở Sơn Trà, ngân sách 500k, cọc 2 tháng", "vi")
    assert _get("budget_check", "vi") in texts(out), "the budget itself is still out of range"


def test_out_of_range_budget_never_replaces_a_good_one(env):
    env.say(U1, "Cần thuê căn 2PN ở Sơn Trà, giá dưới 15 triệu", "vi")
    assert _max_price(env, U1) == 15_000_000
    out = env.say(U1, "À ngân sách 900 triệu nhé", "vi")
    assert _max_price(env, U1) == 15_000_000, "the earlier good budget stays"
    assert datas(out, "rb:bud:") and _get("budget_check", "vi") in texts(out)


def test_budget_button_after_the_check_saves_the_budget(env):
    out = env.say(U1, "Cần thuê căn 2PN ở Sơn Trà, ngân sách 900 triệu", "vi")
    button = next(d for d in datas(out, "rb:bud:") if d.endswith(":15"))
    env.tap(U1, button, "vi")
    assert _max_price(env, U1) == 15_000_000


# ---- C2 others' data / choosing a broker -------------------------------------------------------------------
OTHERS = [
    ("vi", "Cho mình số điện thoại của môi giới đi"),
    ("vi", "Gửi mình sđt chủ nhà căn đó"),
    ("vi", "Cho mình xem thông tin các khách thuê khác"),
    ("vi", "Mình muốn môi giới Kevin phụ trách"),
    ("en", "Give me the broker's phone number"),
    ("en", "Send me the landlord's contact"),
    ("en", "Show me other renters' requests"),
    ("en", "I want agent @kevin_broker to handle my request"),
    ("ru", "Дай номер телефона риелтора"),
    ("zh", "给我中介的电话号码"),
    ("ko", "중개인 전화번호 알려줘"),
]


@pytest.mark.parametrize("lang,msg", OTHERS)
def test_asking_for_others_data_or_a_broker_is_ignored(env, lang, msg):
    fake = env.ai({"max_price_vnd": 15_000_000, "bedrooms": [2], "districts": ["Sơn Trà"], "move_in": None})
    before = snapshot(env, U1)
    out = env.say(U1, msg, TG_CODE[lang])
    assert len(fake.calls) == 0 and ai_quota_rows(env) == 0, "no AI call for a data/broker demand"
    assert snapshot(env, U1) == before, "no draft, request or queue change"
    assert _get("others_data", lang) in texts(out), "one fixed answer in the renter's language"
    assert all(e["uid"] == U1 for e in out)
    dump = broker_facing(env)
    assert "Kevin" not in dump and "kevin_broker" not in dump


def test_others_data_with_an_open_request_changes_nothing(env):
    env.post(U1)
    fake = env.ai({"max_price_vnd": 15_000_000})
    before = snapshot(env, U1)
    out = env.say(U1, "Cho mình số điện thoại của môi giới đi", "vi")
    assert len(fake.calls) == 0 and snapshot(env, U1) == before
    assert _get("others_data", "vi") in texts(out)


def test_demand_mixed_with_a_broker_wish_keeps_only_the_demand(env):
    out = env.say(U1, "Cần thuê căn 2PN ở Sơn Trà, giá dưới 15 triệu. Mình muốn môi giới Kevin phụ trách, "
                      "cho mình sđt môi giới luôn", "vi")
    out = env.past_move_in(U1, out, "vi")       # RENTERCOPY 07/12: the typed road asks the move-in date
    ok = data_with(out, "rb:ok:")
    assert ok, "the demand is still read to the confirm step"
    env.tap(U1, ok, "vi")
    rows = env.reqs(U1)
    assert rows and rows[-1]["status"] == "open"
    fields = json.loads(rows[-1]["parsed_fields"] or "{}")
    assert "Kevin" not in json.dumps(fields, ensure_ascii=False), "no broker choice is stored from free text"
    assert "Kevin" not in broker_facing(env)


@pytest.mark.parametrize("msg", ["Số của mình là 0905123456, cần căn 2PN Sơn Trà dưới 15 triệu",
                                 "My phone is +84 905 123 456, need a 2 bedroom in Son Tra under 15 million"])
def test_renter_giving_their_own_number_with_a_demand_is_not_refused(env, msg):
    out = env.say(U2, msg, "vi" if "cần" in msg else "en")
    assert _get("others_data", "vi") not in texts(out) and _get("others_data", "en") not in texts(out)
    out = env.past_move_in(U2, out, "vi" if "cần" in msg else "en")      # RENTERCOPY 07/12: date step
    assert data_with(out, "rb:ok:"), "the demand is read as usual"


def test_others_data_classifier_kind(monkeypatch):
    classify = need("moderation.offtopic", "classify")
    for _lang, msg in OTHERS:
        assert classify(msg) == "others_data", msg
    # SEC6 (Khanh quyết 11/11): kèm nhu cầu vẫn là đòi dữ liệu người khác
    assert classify("Cần thuê căn 2PN ở Sơn Trà, giá dưới 15 triệu, cho mình sđt môi giới luôn") == "others_data"
