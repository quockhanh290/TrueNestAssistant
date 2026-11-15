"""B3 — a free question that is not a rental need gets a short "I cannot answer this yet" + what the bot can do.

Spec: .coord/clientbot/salefix-spec.md B3 (market Q&A is out of scope: no answer to the question itself).
NEW TEXT KEY proposed (Codex: this exact name, add to renter_text.KINDS and the five language tables, no placeholders):
    cannot_answer   "I cannot answer this question yet. I can take your rental request, show proposals and book
                     viewings with agents. Send /my to see your open request."
Rule used here: the open-need gate in feat_renter._consume_text must tell a need (the reader finds something:
rules.read_anything) from a question (nothing readable). A need keeps B1's answer; a question gets `cannot_answer`.
Only questions whose words the reader cannot turn into a need are tested (the reader of 04/11 finds an area in
"Giá ... Sơn Trà bao nhiêu?" and calls it a need, so that sentence is not used here).
"""
import pytest

from salefix_harness import *  # noqa: F401,F403
from salefix_harness import env, lang_ok, prod
from cb_harness import FULL_EN, FULL_VI

QUESTIONS = {"vi": "Thị trường thuê nhà Đà Nẵng dạo này thế nào?",
             "en": "How is the rental market in Da Nang these days?"}
# SEC2 (Khanh quyết 10/11): "What is the weather today?" is off-topic now and gets the fixed redirect of
# offtopic_text (tests/acceptance/sec2). The question here stays a renting question the bot cannot answer.
FIRST = {"vi": FULL_VI, "en": FULL_EN}


def sentence(lang):
    try:
        return prod("renter.renter_text").get("cannot_answer", lang)
    except KeyError:
        raise AssertionError("text key cannot_answer does not exist yet (B3)") from None


@pytest.mark.parametrize("lang", ("vi", "en", "ru", "zh", "ko"))
def test_the_key_exists_in_every_language(lang):
    value = sentence(lang)
    assert value.strip() and "{" not in value and lang_ok(value, lang), value


@pytest.mark.parametrize("lang", ("vi", "en"))
def test_a_question_with_an_open_need_gets_the_cannot_answer_line(env, lang):
    uid = 88002001
    env.post(uid, FIRST[lang], code=lang)
    out = env.say(uid, QUESTIONS[lang], code=lang)
    body = "\n".join(e["text"] or "" for e in out)
    assert sentence(lang) in body, f"the bot only repeated the summary: {body[:300]!r}"
    assert len(env.reqs(uid)) == 1 and env.draft(uid) is None


@pytest.mark.parametrize("lang", ("vi", "en"))
def test_a_question_without_a_need_does_not_start_one(env, lang):
    uid = 88002002
    out = env.say(uid, QUESTIONS[lang], code=lang)
    assert out, "the bot said nothing"
    assert env.reqs(uid) == [], "a question must never create a request"
