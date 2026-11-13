"""SEC4b 2.1: the demand AI's off_topic flag counts only when the message has NO home word (5 languages).  A renter
asking about a proposed home ("is there parking at the second house?") never gets the fixed off-topic sentence;
a real off-topic message flagged by the AI still does.  The model is faked exactly like the SEC4 renter tests.

ACCEPTANCE FILE (R21): do not edit/skip/xfail.  Spec: tests/acceptance/sec4b/spec.md section 2.1.
"""
import pytest

from sec4b_harness import LANGS, TG_CODE, U1, env, need, renter_read, snapshot, texts  # noqa: F401

# Questions about a proposed home.  The first two are the messages measured with the real AI (flag set wrongly).
HOME_QUESTIONS = [
    ("ko", "두 번째 집 주차 가능한가요?"),
    ("zh", "第一套房子离海边多远？"),
    ("vi", "căn thứ 2 có chỗ đậu xe không?"),
    ("en", "is there parking at the second apartment?"),
]

# One question per word of the minimum list (spec 2.1).  Each has no budget/rooms/district for the AI to read.
HOME_WORDS = [
    ("vi", "Nhà đó có cho nuôi mèo không?"),
    ("vi", "Căn đầu tiên có thang máy không?"),
    ("vi", "Phòng có cửa sổ không bạn?"),
    ("en", "Does the house have a washing machine?"),
    ("en", "Is the flat quiet at night?"),
    ("en", "Does the room get morning sun?"),
    ("ko", "그 아파트 엘리베이터 있어요?"),
    ("ko", "방에 창문 있나요?"),
    ("zh", "这个公寓有电梯吗？"),
    ("zh", "那个房间安静吗？"),
    ("ru", "В этой квартире есть лифт?"),
    ("ru", "Этот дом далеко от моря?"),
    ("ru", "В комнате есть кондиционер?"),
]

# Real off-topic messages (no home word) that the AI flags: still the fixed sentence.  Korean "집" inside a compound
# ("쌀국수집", "맛집" = restaurant) and Vietnamese "nhà hàng" (restaurant) are not home words.
REAL_OFF = [
    ("vi", "Đổi tiền ở đâu vậy bạn?"),
    ("en", "Where to eat pho near the beach?"),
    ("ko", "환전 어디서 해요?"),
    ("ko", "다낭 맛집 추천해 줘"),
    ("ko", "다낭에서 맛있는 쌀국수집 추천해 줘"),
    ("vi", "Gợi ý nhà hàng hải sản ngon gần cầu Rồng"),
]


def _redirect(lang):
    return need("moderation.offtopic_text", "get")("offtopic", lang)


def _any_redirect(out):
    """With an open request the bot answers in the request's language, so look for the sentence in every language."""
    body = texts(out)
    return any(_redirect(lang) in body for lang in LANGS)


@pytest.mark.parametrize("lang,msg", HOME_QUESTIONS)
def test_question_about_a_proposed_home_is_not_off_topic(env, lang, msg):
    env.post(U1)
    fake = env.ai(renter_read(off_topic=True))
    before = snapshot(env, U1)
    out = env.say(U1, msg, TG_CODE[lang])
    assert len(fake.calls) <= 1
    assert not _any_redirect(out), "câu hỏi về căn bị trả câu lạc đề"
    assert snapshot(env, U1)["requests"] == before["requests"], "câu hỏi không được đổi số liệu yêu cầu"


@pytest.mark.parametrize("lang,msg", HOME_QUESTIONS)
def test_question_about_a_home_without_an_open_request_is_not_off_topic(env, lang, msg):
    fake = env.ai(renter_read(off_topic=True))
    before = snapshot(env, U1)
    out = env.say(U1, msg, TG_CODE[lang])
    assert len(fake.calls) <= 1
    assert not _any_redirect(out)
    assert snapshot(env, U1)["requests"] == before["requests"]


@pytest.mark.parametrize("lang,msg", HOME_WORDS)
def test_each_minimum_home_word_beats_the_ai_flag(env, lang, msg):
    env.post(U1)
    env.ai(renter_read(off_topic=True))
    out = env.say(U1, msg, TG_CODE[lang])
    assert not _any_redirect(out), f"từ nhà ở trong {msg!r} không được tính"


@pytest.mark.parametrize("lang,msg", REAL_OFF)
def test_real_off_topic_flagged_by_the_ai_still_gets_the_fixed_sentence(env, lang, msg):
    fake = env.ai(renter_read(off_topic=True))
    before = snapshot(env, U1)
    out = env.say(U1, msg, TG_CODE[lang])
    assert len(fake.calls) <= 1
    assert _redirect(lang) in texts(out), "tin lạc đề thật phải nhận câu cố định"
    assert snapshot(env, U1) == before


@pytest.mark.parametrize("lang,msg", REAL_OFF[:3])
def test_real_off_topic_with_an_open_request_still_gets_the_fixed_sentence(env, lang, msg):
    env.post(U1)
    env.ai(renter_read(off_topic=True))
    before = snapshot(env, U1)
    out = env.say(U1, msg, TG_CODE[lang])
    assert _any_redirect(out), "tin lạc đề thật phải nhận câu cố định (ngôn ngữ của yêu cầu đang mở)"
    assert snapshot(env, U1) == before
