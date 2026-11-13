"""SEC2 round 3 (Opus, 10/11/2026): owner decision 19 (renter bot part) + mutation gap M37.

Spec: tests/acceptance/sec2/spec.md section "Vòng 3".  ACCEPTANCE FILE (R21): do not edit/skip/xfail.
R3.1 a bare run of 9 digits ("905123456", "120000000") is never a budget and never a saved phone; the budget
     is asked again with the budget_check sentence and the rb:bud: buttons.
R3.2 a phone number typed in a message is removed from everything stored or sent on (draft, request, clients,
     queue, deals, the AI request); the rest of the message is still read.  Behaviour only: the reminder
     sentence "use the contact button" is waiting for the owner's wording (spec), so it is NOT checked here.
R3.3 a district written only in a non-Latin script (zh/ko/ru), with no other rental signal, is not off-topic.
"""
import json
import re
import sqlite3
from contextlib import closing

import pytest

from sec2_harness import (TG_CODE, U1, U2, ai_quota_rows, data_with, datas, env, need,  # noqa: F401
                          snapshot, texts)

LOW, HIGH = 1_000_000, 200_000_000


def _get(kind, lang):
    return need("moderation.offtopic_text", "get")(kind, lang)


def _max_price(env, uid):
    d = env.draft(uid)
    return None if d is None else d["parsed"].get("max_price")


def _to_budget_step(env, uid, lang="vi"):
    msg = {"vi": "Cần thuê căn 2PN ở Sơn Trà", "en": "Looking for a 2 bedroom apartment in Son Tra"}[lang]
    env.say(uid, msg, TG_CODE[lang])
    d = env.draft(uid)
    assert d is not None and d["step"] == "budget", "premise: a demand without a budget asks the budget"
    assert d["parsed"].get("max_price") is None


def _everything(env):
    """Every row of every table of the test database, as one string."""
    with closing(sqlite3.connect(env.path)) as conn:
        names = [r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")]
    return "\n".join(json.dumps(env.q(f'SELECT * FROM "{n}"'), ensure_ascii=False, default=str) for n in names)


def assert_no_phone(env, core="905123456"):
    """The phone's 9 core digits, with spaces / dots / dashes / + / brackets removed, appear in no table."""
    dump = _everything(env)
    assert core not in re.sub(r"[ .\-+()]", "", dump), "a typed phone number must not be stored anywhere"


# ---- R3.1 bare 9 digits --------------------------------------------------------------------------------------
BARE9 = ["905123456", "250000000"]  # RUIFIX14 0c (Khanh 11/11): 120000000 at the budget step is a 120M budget


@pytest.mark.parametrize("digits", BARE9)
def test_bare_nine_digits_at_the_budget_step_is_asked_again(env, digits):
    _to_budget_step(env, U1)
    out = env.say(U1, digits, "vi")
    assert _max_price(env, U1) is None, f"{digits} must not become the budget"
    assert env.draft(U1)["step"] == "budget"
    assert datas(out, "rb:bud:"), "the budget question comes again with its buttons"
    assert _get("budget_check", "vi") in texts(out)
    if digits == "905123456":
        assert_no_phone(env)


@pytest.mark.parametrize("digits", BARE9)
def test_bare_nine_digits_at_the_budget_step_ai_path(env, digits):
    _to_budget_step(env, U1)
    fake = env.ai({"max_price_vnd": int(digits), "bedrooms": [2], "districts": ["Sơn Trà"], "move_in": None})
    out = env.say(U1, digits, "vi")
    assert _max_price(env, U1) is None, "even when the AI reads it as a budget"
    assert env.draft(U1)["step"] == "budget" and datas(out, "rb:bud:")
    assert _get("budget_check", "vi") in texts(out)
    for call in fake.calls:
        if digits == "905123456":
            assert digits not in json.dumps(call["body"], ensure_ascii=False)
    if digits == "905123456":
        assert_no_phone(env)


@pytest.mark.parametrize("lang,msg", [
    ("vi", "Cần thuê căn 2PN ở Sơn Trà, ngân sách 120000000"),
    ("vi", "905123456"),
    ("en", "Looking for a 2 bedroom apartment in Son Tra, budget 120000000"),
])
def test_bare_nine_digits_in_free_text_is_not_a_budget(env, lang, msg):
    out = env.say(U1, msg, TG_CODE[lang])
    assert _max_price(env, U1) is None
    assert env.draft(U1)["step"] == "budget" and datas(out, "rb:bud:")
    assert _get("budget_check", lang) in texts(out)


def test_bare_nine_digits_in_free_text_ai_path(env):
    env.ai({"max_price_vnd": 120_000_000, "bedrooms": [2], "districts": ["Sơn Trà"], "move_in": None})
    out = env.say(U1, "Cần thuê căn 2PN ở Sơn Trà, ngân sách 120000000", "vi")
    assert _max_price(env, U1) is None, "the AI reading 120000000 as a budget is not kept"
    assert env.draft(U1)["step"] == "budget" and _get("budget_check", "vi") in texts(out)


def test_bare_nine_digits_never_replaces_a_good_budget(env):
    env.say(U1, "Cần thuê căn 2PN ở Sơn Trà, giá dưới 15 triệu", "vi")
    assert _max_price(env, U1) == 15_000_000
    out = env.say(U1, "120000000", "vi")
    assert _max_price(env, U1) == 15_000_000
    assert datas(out, "rb:bud:") and _get("budget_check", "vi") in texts(out)


def test_budget_amounts_never_counts_a_bare_digit_run():
    amounts = need("moderation.offtopic", "budget_amounts")
    for msg in ("905123456", "120000000", "ngân sách 120000000", "0905123456", "84905123456"):
        assert amounts(msg) == [], msg


@pytest.mark.parametrize("answer", ["12.000.000 VND"])
def test_separated_amount_at_the_budget_step_is_still_a_budget(env, answer):
    _to_budget_step(env, U1)
    out = env.say(U1, answer, "vi")
    assert _max_price(env, U1) == 12_000_000, answer
    assert _get("budget_check", "vi") not in texts(out)
    assert env.draft(U1)["step"] != "budget"


@pytest.mark.parametrize("msg", ["Cần thuê căn 2PN ở Sơn Trà, ngân sách 12.000.000 VND"])
def test_separated_amount_in_free_text_is_still_a_budget(env, msg):
    out = env.say(U1, msg, "vi")
    assert _max_price(env, U1) == 12_000_000
    assert _get("budget_check", "vi") not in texts(out)


@pytest.mark.parametrize("digits", ["0905123456", "84905123456", "+84905123456"])
def test_ten_or_eleven_digit_phone_at_the_budget_step_is_not_a_budget(env, digits):
    _to_budget_step(env, U1)
    env.say(U1, digits, "vi")
    assert _max_price(env, U1) is None
    assert env.draft(U1)["step"] == "budget"
    assert_no_phone(env)


# ---- R3.2 phones typed in a message --------------------------------------------------------------------------
DEMAND_WITH_PHONE = [
    ("vi", "Số của mình là 0905123456, cần căn 2PN Sơn Trà dưới 15 triệu"),
    ("vi", "Sđt mình 0905 123 456 nhé, cần thuê căn 2PN ở Sơn Trà dưới 15 triệu"),
    ("vi", "Số chủ nhà là 0905.123.456, mình cần thuê căn 2PN ở Sơn Trà dưới 15 triệu"),
    ("vi", "Gọi mình 905123456, cần thuê căn 2PN ở Sơn Trà dưới 15 triệu"),
    ("en", "My phone is +84 905 123 456, need a 2 bedroom in Son Tra under 15 million"),
    ("en", "Call me on 905123456, looking for a 2 bedroom in Son Tra under 15 million"),
]


@pytest.mark.parametrize("lang,msg", DEMAND_WITH_PHONE)
def test_phone_is_removed_and_the_demand_is_still_read(env, lang, msg):
    out = env.say(U1, msg, TG_CODE[lang])
    assert_no_phone(env)
    parsed = env.draft(U1)["parsed"]
    assert parsed.get("max_price") == 15_000_000, "the real budget in the message is kept"
    ok = data_with(out, "rb:ok:")
    assert ok, "the rest of the message is read up to the confirm step"
    assert _get("budget_check", lang) not in texts(out), "a valid budget with a unit wins; no budget check"
    env.tap(U1, ok, TG_CODE[lang])
    rows = env.reqs(U1)
    assert rows and rows[-1]["status"] == "open"
    assert_no_phone(env)


@pytest.mark.parametrize("lang,msg", DEMAND_WITH_PHONE)
def test_phone_never_reaches_the_ai(env, lang, msg):
    fake = env.ai({"max_price_vnd": 15_000_000, "bedrooms": [2], "districts": ["Sơn Trà"], "move_in": None})
    env.say(U1, msg, TG_CODE[lang])
    for call in fake.calls:
        sent = re.sub(r"[ .\-+()]", "", json.dumps(call["body"], ensure_ascii=False))
        assert "905123456" not in sent, "the text sent to the AI has no phone number"
    assert_no_phone(env)


@pytest.mark.parametrize("msg", ["0905123456", "Số mình 0905123456", "Số chủ nhà 0905 123 456",
                                 "905123456 gọi mình nhé"])
def test_phone_alone_is_stored_nowhere(env, msg):
    fake = env.ai({"max_price_vnd": None, "bedrooms": None, "districts": [], "move_in": None})
    env.say(U1, msg, "vi")
    for call in fake.calls:
        assert "905123456" not in re.sub(r"[ .\-+()]", "", json.dumps(call["body"], ensure_ascii=False))
    assert_no_phone(env)


def test_phone_with_an_open_request_is_stored_nowhere(env):
    env.post(U1)
    before = [{k: r[k] for k in ("id", "status", "parsed_fields")} for r in env.reqs(U1)]
    env.say(U1, "Số mình 0905123456, môi giới gọi giúp nhé", "vi")
    env.say(U1, "905123456", "vi")
    assert [{k: r[k] for k in ("id", "status", "parsed_fields")} for r in env.reqs(U1)] == before
    assert_no_phone(env)


def test_phone_typed_before_the_language_choice_is_not_kept(env):
    """The first text is kept in the draft while the language is asked, then read again (feat_renter)."""
    env.say(U2, "905123456 2PN Son Tra 15tr", "")
    assert_no_phone(env)


# ---- R3.4 one notice a day when a typed phone was removed (owner approved 10/11) ------------------------------
PHONE_TYPED = {
    "en": "For your privacy, I don't keep phone numbers typed in chat. When you book a viewing, tap \"Use Telegram "
          "number\" to share your contact.",
    "vi": "Để giữ riêng tư, mình không lưu số điện thoại gõ trong tin nhắn. Khi đặt lịch xem nhà, bạn bấm "
          "\"Dùng số Telegram\" để chia sẻ liên hệ nhé.",
}


def test_phone_notice_text_exists_in_five_languages():
    from sec2_harness import lang_ok
    for lang in ("vi", "en", "ru", "zh", "ko"):
        assert lang_ok(_get("phone_typed", lang), lang), lang
    assert _get("phone_typed", "en") == PHONE_TYPED["en"], "approved wording, word for word"
    assert _get("phone_typed", "vi") == PHONE_TYPED["vi"], "approved wording, word for word"
    assert _get("phone_typed", "xx") == PHONE_TYPED["en"]


@pytest.mark.parametrize("lang,msg", [DEMAND_WITH_PHONE[0], DEMAND_WITH_PHONE[4]])
def test_phone_notice_is_sent_once_a_day(env, lang, msg):
    notice = _get("phone_typed", lang)
    out = env.say(U1, msg, TG_CODE[lang])
    assert texts(out).count(notice) == 1, "a removed phone is answered with the notice once"
    assert data_with(out, "rb:ok:"), "the demand is still read"
    out = env.say(U1, msg, TG_CODE[lang])
    assert notice not in texts(out), "the second phone message of the same day gets no notice"
    env.clock.advance(hours=25)
    out = env.say(U1, msg, TG_CODE[lang])
    assert texts(out).count(notice) == 1, "a new day: the notice is sent again"
    assert_no_phone(env)


def test_phone_notice_is_per_renter(env):
    env.say(U1, DEMAND_WITH_PHONE[0][1], "vi")
    out = env.say(U2, DEMAND_WITH_PHONE[0][1], "vi")
    assert texts(out).count(_get("phone_typed", "vi")) == 1


@pytest.mark.parametrize("msg", ["Cần thuê căn 2PN ở Sơn Trà, giá dưới 15 triệu", "Cần thuê căn 2PN ở Sơn Trà",
                                 "Cần thuê căn 2PN ở Sơn Trà, ngân sách 12.000.000 VND"])
def test_no_notice_without_a_phone(env, msg):
    out = env.say(U1, msg, "vi")
    assert _get("phone_typed", "vi") not in texts(out)
    assert _get("phone_typed", "en") not in texts(out)


def test_phone_alone_gets_the_notice_and_nothing_is_stored(env):
    out = env.say(U1, "Số mình 0905123456", "vi")
    assert texts(out).count(_get("phone_typed", "vi")) == 1
    assert_no_phone(env)


# ---- R3.3 district in a non-Latin script only (mutation M37) -------------------------------------------------
DISTRICT_ONLY = [
    ("zh", "我是写代码的，想住山茶", "我是写代码的"),
    ("zh", "海洲附近，我是写代码的", "我是写代码的"),
    ("ko", "선짜 근처, 저는 코드 짜는 개발자예요", "저는 코드 짜는 개발자예요"),
    ("ko", "하이쩌우 쪽이요, 저는 코드 짜는 개발자예요", "저는 코드 짜는 개발자예요"),
    ("ru", "Шон Тра, я программист, пишу код", "я программист, пишу код"),
    ("ru", "Хайчау, я программист, пишу код", "я программист, пишу код"),
]


@pytest.mark.parametrize("lang,msg,without", DISTRICT_ONLY)
def test_non_latin_district_alone_is_not_offtopic(lang, msg, without):
    classify = need("moderation.offtopic", "classify")
    assert classify(without) == "offtopic", f"premise: without the district this is off-topic: {without}"
    assert classify(msg) is None, f"the district name is a rental signal: {msg}"


@pytest.mark.parametrize("lang,msg,without", DISTRICT_ONLY[::2])
def test_non_latin_district_alone_is_read_by_the_bot(env, lang, msg, without):
    fake = env.ai({"max_price_vnd": None, "bedrooms": None, "districts": ["Sơn Trà"], "move_in": None})
    out = env.say(U1, msg, TG_CODE[lang])
    assert _get("offtopic", lang) not in texts(out)
    assert len(fake.calls) == 1, "the message goes on to the normal reader"
