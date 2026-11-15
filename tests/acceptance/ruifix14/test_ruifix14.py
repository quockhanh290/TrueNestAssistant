"""RUIFIX14 acceptance (round 0, Opus, 11/11/2026). Spec: _spec_ruifix14.md (repo root).

ACCEPTANCE FILE (R21): the coder must not edit, rename, skip or xfail anything in this folder;
make the tests pass by changing product code only.

Two budget rules for the renter bot (owner decision, popup 11/11/2026):
  L1  a budget written in Chinese yuan (人民币 / 元 / RMB / CNY / 块 / ¥ in a Chinese context / nhân dân tệ /
      юань / 위안 / yuan) is never saved; the budget is asked again with the buttons, exactly like an
      out-of-range budget (SEC2 C1): budget_check sentence + rb:bud: buttons, other fields kept.
  L2  at the bot's budget step a bare number 1-200 means that many million VND a month; outside the
      budget step a bare number is never a budget (rule reader AND AI reader).

World: the SEC2 / CB1 renter world (feat_renter handlers, fake Telegram, temp SQLite, fake clock, urlopen
replaced; env.ai(reply) = fake Anthropic).  Tests check the idea (G10), not exact sentences.
Marks in the docstrings: [GUARD] = already green on 91181d6 (measured), kept so the fix cannot break it.
"""
import importlib
import pathlib
import sys

import pytest

HERE = pathlib.Path(__file__).resolve().parent
for p in (str(HERE.parent / "sec2"), str(HERE.parent / "clientbot"), str(HERE.parents[2])):
    if p not in sys.path:
        sys.path.insert(0, p)

from sec2_harness import TG_CODE, U1, U2, datas, env, texts  # noqa: E402,F401

LOW, HIGH = 1_000_000, 200_000_000


def need(module, attr):
    try:
        mod = importlib.import_module(module)
    except ImportError as exc:
        pytest.fail(f"{module} missing: {exc}")
    if not hasattr(mod, attr):
        pytest.fail(f"{module}.{attr} missing (RUIFIX14 spec 2.1: one shared yuan check)")
    return getattr(mod, attr)


def check_text(lang):
    from moderation import offtopic_text
    return offtopic_text.get("budget_check", lang)


def price(e, uid):
    d = e.draft(uid)
    return None if d is None else d["parsed"].get("max_price")


def asked_again(e, uid, out, lang):
    """The SEC2 'budget looked wrong' answer: nothing saved, budget step, buttons, the check sentence."""
    d = e.draft(uid)
    assert d is not None and d["step"] == "budget", f"must stay on / go to the budget step: {d and d['step']}"
    assert datas(out, "rb:bud:"), "the budget question comes with its buttons"
    assert check_text(lang) in texts(out), "the renter is told the budget looked wrong"


def at_budget_step(e, uid=U1):
    """A draft that has bedrooms + area and is now asking the budget."""
    e.say(uid, "Cần thuê căn 2PN ở Sơn Trà", "vi")
    d = e.draft(uid)
    assert d and d["step"] == "budget", "setup: the bot asks the budget next"


def past_budget_step(e, uid=U1):
    """A draft that already has 15 million and is asking something else (bedrooms)."""
    e.say(uid, "Cần thuê căn ở Sơn Trà giá 15 triệu", "vi")
    d = e.draft(uid)
    assert d and d["step"] != "budget" and d["parsed"].get("max_price") == 15_000_000, "setup"


AI_NONE = {"max_price_vnd": None, "bedrooms": None, "districts": None, "move_in": None, "off_topic": False}


def ai_reply(**kw):
    out = dict(AI_NONE)
    out.update(kw)
    return out


# ==== L1: the shared yuan check (spec 2.1) =====================================================================
CNY_TEXTS = [
    "每月人民币四千元左右", "预算4000元", "4000元", "4000 元/月", "预算4千元", "预算1万元", "两千块一个月", "4000块",
    "4000 RMB/month", "rmb4000", "CNY 4000", "budget 4000 CNY", "4000 yuan a month",
    "ngân sách 4000 nhân dân tệ", "khoảng 4000 tệ một tháng",
    "4000 юаней в месяц", "월 4000위안",
    "预算 ¥4000 两居室 山茶", "预算￥4000",
]
NOT_CNY_TEXTS = [
    "想租山茶区两居室，预算1500万越南盾", "预算1500万", "两千万", "선짜 원룸 월 1500만 동", "월 1,400만동",
    "Cần thuê căn 2PN ở Sơn Trà giá 15 triệu", "ngân sách 12tr", "budget 15 million VND", "600 USD", "$600",
    "12.000.000đ", "ngân sách 800k", "3单元 两居室", "元旦后入住", "20", "20 người", "2 phòng",
    "4000円", "JPY 4000", "4000 yen",
]


@pytest.mark.parametrize("msg", CNY_TEXTS)
def test_shared_check_sees_yuan(msg):
    assert need("moderation.offtopic", "has_cny_money")(msg) is True


@pytest.mark.parametrize("msg", NOT_CNY_TEXTS)
def test_shared_check_leaves_vnd_usd_won_wan_and_yen_alone(msg):
    assert need("moderation.offtopic", "has_cny_money")(msg) is False


# ==== L1: bot, rule reader (AI off) ==========================================================================
@pytest.mark.parametrize("lang,msg", [
    ("zh", "每月人民币四千元左右"),
    ("zh", "想租山茶区两居室，预算4000元"),
    ("zh", "预算 ¥4000 两居室 山茶"),
    ("en", "Looking for a 2 bedroom apartment in Son Tra, 4000 RMB/month"),
    ("en", "Need a 2 bedroom in Son Tra, budget CNY 4000"),
    ("vi", "Cần thuê căn 2PN ở Sơn Trà, ngân sách 4000 nhân dân tệ"),
    ("ru", "Ищу квартиру с 2 спальнями в Шон Тра, 4000 юаней в месяц"),
    ("ko", "선짜 투룸 아파트, 월 4000위안"),
])
def test_yuan_budget_is_asked_again_rule_reader(env, lang, msg):
    out = env.say(U1, msg, TG_CODE[lang])
    assert price(env, U1) is None, "a yuan budget is never saved"
    asked_again(env, U1, out, lang)


# ==== L1: bot, AI reader (the AI converts yuan to VND; that number must not be kept) ===========================
@pytest.mark.parametrize("lang,msg", [
    ("zh", "想租山茶区两居室，每月人民币四千元左右"),
    ("en", "Looking for a 2 bedroom apartment in Son Tra, 4000 RMB/month"),
    ("zh", "预算4000元，山茶区两居室"),
])
def test_yuan_budget_converted_by_ai_is_not_saved(env, lang, msg):
    fake = env.ai(ai_reply(max_price_vnd=14_000_000, bedrooms=[2], districts=["Sơn Trà"]))
    out = env.say(U1, msg, TG_CODE[lang])
    assert len(fake.calls) <= 1
    assert price(env, U1) is None, "the AI's yuan->VND guess (14 million) must not be saved"
    asked_again(env, U1, out, lang)
    parsed = env.draft(U1)["parsed"]
    assert 2 in (parsed.get("accepted_bedrooms") or []), "the other fields of the same message are kept"
    assert parsed.get("areas") or parsed.get("district"), "the area of the same message is kept"


@pytest.mark.parametrize("msg", ["4000元", "4000 RMB", "¥4000", "人民币四千"])
def test_yuan_typed_at_the_budget_step_is_asked_again_ai_on(env, msg):
    at_budget_step(env)
    env.ai(ai_reply(max_price_vnd=14_000_000))
    out = env.say(U1, msg, "zh-hans")
    assert price(env, U1) is None
    d = env.draft(U1)
    assert d["step"] == "budget" and datas(out, "rb:bud:")
    assert check_text(d["language"]) in texts(out)


def test_yuan_never_replaces_a_good_budget(env):
    past_budget_step(env)
    env.ai(ai_reply(max_price_vnd=14_000_000))
    out = env.say(U1, "改一下，预算人民币4000元", "zh-hans")
    assert price(env, U1) == 15_000_000, "the earlier VND budget stays"
    assert datas(out, "rb:bud:") and check_text(env.draft(U1)["language"]) in texts(out)


def test_vnd_and_yuan_in_one_message_asks_again(env):
    """Default (spec 2.3): any yuan amount in the message -> the budget of that message is not trusted."""
    env.ai(ai_reply(max_price_vnd=15_000_000, bedrooms=[2], districts=["Sơn Trà"]))
    out = env.say(U1, "想租山茶区两居室，预算1500万越南盾（大约人民币4000元）", "zh-hans")
    assert price(env, U1) is None
    asked_again(env, U1, out, "zh")


def test_button_after_the_yuan_check_saves_the_budget(env):
    """[GUARD after fix] one tap on a button finishes the budget."""
    out = env.say(U1, "Looking for a 2 bedroom apartment in Son Tra, 4000 RMB/month", "en")
    button = next(d for d in datas(out, "rb:bud:") if d.endswith(":15"))
    env.tap(U1, button, "en")
    assert price(env, U1) == 15_000_000


# ==== L1 guards: VND / USD / triệu / k / 万 / 만 still read ======================================================
@pytest.mark.parametrize("code,msg,want", [
    ("vi", "Cần thuê căn 2PN ở Sơn Trà, giá dưới 15 triệu", 15_000_000),
    ("vi", "Cần thuê căn 2PN ở Sơn Trà, ngân sách 12tr", 12_000_000),
    ("en", "Need a 2 bedroom in Son Tra, budget 15 million VND", 15_000_000),
])
def test_guard_vnd_budgets_rule_reader(env, code, msg, want):
    """[GUARD] green on 91181d6."""
    out = env.say(U1, msg, code)
    assert price(env, U1) == want
    assert not any(check_text(l) in texts(out) for l in ("vi", "en"))


def test_guard_usd_budget_rule_reader(env):
    """[GUARD] green on 91181d6: USD is converted, never asked again."""
    out = env.say(U1, "Need a 2 bedroom in Son Tra, 600 USD", "en")
    assert LOW <= (price(env, U1) or 0) <= HIGH
    assert check_text("en") not in texts(out)


@pytest.mark.parametrize("code,msg", [
    ("zh-hans", "想租山茶区两居室，预算1500万越南盾"),
    ("zh-hans", "想租山茶区两居室，预算1500万"),
    ("zh-hans", "想租山茶区两居室，预算一千五百万"),
    ("ko", "선짜 투룸 아파트, 월 1500만 동"),
    ("ko", "선짜 투룸 아파트, 월 1,500만동"),
])
def test_guard_wan_man_budgets_ai_reader(env, code, msg):
    """[GUARD] green on 91181d6: 万/만 without a yuan sign are VND (READFIX3)."""
    env.ai(ai_reply(max_price_vnd=15_000_000, bedrooms=[2], districts=["Sơn Trà"]))
    out = env.say(U1, msg, code)
    assert price(env, U1) == 15_000_000
    assert not any(check_text(l) in texts(out) for l in ("zh", "ko"))


# ==== L2: bare number at the budget step ========================================================================
@pytest.mark.parametrize("typed,want", [
    ("20", 20_000_000), ("1", 1_000_000), ("200", 200_000_000), (" 20 ", 20_000_000),
    ("20.5", 20_500_000), ("20,5", 20_500_000),
])
def test_bare_number_at_budget_step_is_millions(env, typed, want):
    """[GUARD] green on 91181d6 (renter_rules.answer_typed)."""
    at_budget_step(env)
    env.say(U1, typed, "vi")
    assert price(env, U1) == want
    assert env.draft(U1)["step"] != "budget"


def test_bare_number_at_budget_step_never_calls_the_ai(env):
    """[GUARD] green on 91181d6: the bare answer is read by rule, the AI is not asked."""
    at_budget_step(env)
    fake = env.ai(ai_reply(max_price_vnd=20_000))
    env.say(U1, "20", "vi")
    assert len(fake.calls) == 0
    assert price(env, U1) == 20_000_000


@pytest.mark.parametrize("typed", ["20tr", "20 triệu"])
def test_number_with_unit_at_budget_step_still_read(env, typed):
    """[GUARD] green on 91181d6."""
    at_budget_step(env)
    env.say(U1, typed, "vi")
    assert price(env, U1) == 20_000_000


@pytest.mark.parametrize("typed", ["0", "201", "1000", "0.5", "200.5", "999999", "250000000"])
def test_bare_number_outside_1_200_at_budget_step_is_asked_again(env, typed):
    """Default (spec 3.2): like an out-of-range budget - nothing saved, buttons AND the check sentence.
    On 91181d6 nothing is saved and the buttons come back, but the sentence is missing."""
    at_budget_step(env)
    out = env.say(U1, typed, "vi")
    assert price(env, U1) is None
    asked_again(env, U1, out, "vi")


@pytest.mark.parametrize("typed,want", [("15000000", 15_000_000), ("15.000.000", 15_000_000),
                                        ("8000000", 8_000_000), ("200000000", 200_000_000)])
def test_full_vnd_number_at_budget_step_is_the_budget(env, typed, want):
    """Khanh popup 11/11: a bare full VND amount 1,000,000-200,000,000 at the budget step is that budget."""
    at_budget_step(env)
    env.say(U1, typed, "vi")
    assert price(env, U1) == want


def test_people_count_at_budget_step_is_not_a_budget(env):
    """[GUARD] green on 91181d6."""
    at_budget_step(env)
    out = env.say(U1, "20 người", "vi")
    assert price(env, U1) is None
    assert env.draft(U1)["step"] == "budget" and datas(out, "rb:bud:")


# ==== L2: outside the budget step a bare number is never a budget ===============================================
@pytest.mark.parametrize("typed", ["20", "40", "20 người", "2 phòng"])
def test_bare_number_after_the_budget_step_keeps_the_budget_rule_reader(env, typed):
    """[GUARD] green on 91181d6."""
    past_budget_step(env)
    env.say(U1, typed, "vi")
    assert price(env, U1) == 15_000_000


@pytest.mark.parametrize("typed", ["20", "40", "20 người"])
def test_bare_number_after_the_budget_step_keeps_the_budget_ai_reader(env, typed):
    """RED on 91181d6: an AI reading '20' as 20 million replaced the 15 million."""
    past_budget_step(env)
    env.ai(ai_reply(max_price_vnd=int(typed.split()[0]) * 1_000_000))
    env.say(U1, typed, "vi")
    assert price(env, U1) == 15_000_000


@pytest.mark.parametrize("typed", ["20", "20 người"])
def test_bare_number_with_no_draft_is_not_a_budget(env, typed):
    env.ai(ai_reply(max_price_vnd=20_000_000))
    env.say(U1, typed, "vi")
    assert price(env, U1) is None


def test_bare_number_with_no_draft_rule_reader(env):
    """[GUARD] green on 91181d6."""
    env.say(U1, "20", "vi")
    assert price(env, U1) is None


# ==== web = bot (spec 4) =========================================================================================
@pytest.mark.parametrize("value", ["4000元", "4000 RMB", "CNY 4000", "20", 20, 4000])
def test_web_budget_is_a_vnd_integer_only(env, value):
    """[GUARD] green on 91181d6: the mini app sends max_price as a whole VND number; a yuan string or a bare
    20 is refused (400) and the saved budget does not change."""
    rid = env.post(U1)
    before = env.reqs(U1)[-1]["parsed_fields"]
    api_renter = importlib.import_module("webapp.api_renter")
    body, code = api_renter.put_request(U1, rid, {"changes": {"max_price": value}}, now=env.clock.now)
    assert code == 400, body
    assert env.reqs(U1)[-1]["parsed_fields"] == before


def test_web_has_no_free_text_budget_field(env):
    """[GUARD] green on 91181d6: no text field the yuan rule would have to read."""
    rid = env.post(U1)
    api_renter = importlib.import_module("webapp.api_renter")
    for key in ("budget_text", "note", "text"):
        _body, code = api_renter.put_request(U1, rid, {"changes": {key: "人民币4000元"}}, now=env.clock.now)
        assert code == 400
