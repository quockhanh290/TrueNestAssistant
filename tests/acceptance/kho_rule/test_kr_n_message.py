"""Decisions 14, 18, 22, 23 in the broker bot. The wording waits for approval; the number and the silence about who do not.

Kept apart from test_kr_n_consent.py: these can only be green once a wording is approved (turn 3b).
"""
import re

import pytest

from khorule_ask_harness import (  # noqa: F401
    L, M, T, app, no_ops_send, of_other_broker, pair, prod, put, rw, scheduled, sql,
)
from cb2b_harness import buttons  # after the KHO harness, which puts its folder on sys.path

ELEVEN = re.compile(r"(?<![\d.,])11(?:[.,]0)?(?:\s*(?:tr|triệu|trieu|mil|M\b)|[.,]000[.,]000)")
MOVED = re.compile(r"(?<![\d.,:])1[01][.,]5(?:00[.,]000)?(?![\d:])")      # 10.5 or 11.5, the price of now


def delivered(rw, when):
    bot = rw.deliver()
    if when == "nudge":
        rw.at(0, 20, 5)                                      # 12 hours later, before the quiet hours
        rw.bind()
        assert prod("db.renter").queue_viewing_nudges(rw.clock.t), "fixture: the brokers are nudged"
        first = len(bot.calls)
        rw.deliver(bot)
        assert len(bot.calls) > first, "fixture: the nudge went out"
        return bot.calls[first:]
    return list(bot.calls)


def sent(calls, uid):
    found = [c for c in calls if c["method"] == "send_message" and c["chat_id"] == uid]
    assert found, "nothing was sent to broker %s" % uid
    return found[-1]["text"]


@pytest.mark.parametrize("when", ["ask", "nudge"])
def test_n_the_bot_tells_the_dearer_broker_the_lower_price_and_not_who(app, rw, when):
    s = scheduled(app, rw)
    text = sent(delivered(rw, when), L)
    assert ELEVEN.search(text), text
    for secret in of_other_broker(T, s.cheap):
        assert secret not in text, secret


@pytest.mark.parametrize("when", ["ask", "nudge"])
def test_n_the_lowest_broker_is_not_shown_a_price_question(app, rw, when):
    scheduled(app, rw)
    text = sent(delivered(rw, when), T)
    if when == "nudge":
        assert not ELEVEN.search(text), text
        return
    # 1c (Khanh duyệt nguyên văn 12/12, bản A): another broker posts this home, so the invitation says the price he
    # takes the renter at (his own, 11) and how many others post it.
    assert text.startswith("Có khách đặt lịch xem căn ") and "Mức giá nhận khách: 11 triệu." in text, text
    assert "Căn này còn 1 môi giới khác cùng đăng." in text, text


@pytest.mark.parametrize("when", ["ask", "nudge"])
@pytest.mark.parametrize("how", ["lower", "rise", "rented"])
def test_n_decision_22_the_bot_still_says_the_price_the_renter_saw(app, rw, when, how):
    s = scheduled(app, rw)
    if how == "rented":
        rw.set_status(s.cheap, "rented")
    else:
        sql(rw, "UPDATE tg_listings SET parsed=json_set(parsed, '$.price_vnd', ?) WHERE id=?",
            (int((10.5 if how == "lower" else 11.5) * M), s.cheap))
    text = sent(delivered(rw, when), L)
    assert ELEVEN.search(text), text
    # Decision 79 (23/11): a dearer broker is also told the market lowest of now, in its own sentence; decision 22 is
    # about the price he takes the renter at, so the price of now may appear only in that sentence.
    held = re.sub(r"Giá thấp nhất trên thị trường[^\n.]*\.", "", text)
    assert not MOVED.search(held), text


@pytest.mark.parametrize("when", ["ask", "nudge"])
def test_n_decision_23_the_message_has_a_button_to_choose_the_homes(app, rw, when):
    """Decision 23 adds a button to choose homes. Its label and shape wait for approval: only that it is added."""
    def build(rw):
        dear, cheap = pair(rw)
        put(rw, L, 9 * M)
        return dear, cheap
    s = scheduled(app, rw, build=build)
    calls = [c for c in delivered(rw, when) if c["method"] == "send_message" and c["chat_id"] == L]
    assert calls, "nothing was sent to B"
    assert ELEVEN.search(calls[-1]["text"]), calls[-1]["text"]
    targets = set()
    for button in buttons(calls[-1]):
        web = getattr(button, "web_app", None)
        target = web.url if web else (button.url or button.callback_data)
        assert button.text and target
        targets.add(target)
    assert any(s.rid in target for target in targets), targets
    assert len(targets) >= 2, "the time button alone is the message of today: %s" % targets
    for secret in of_other_broker(T, s.cheap):
        assert secret not in calls[-1]["text"] + " ".join(targets), secret
