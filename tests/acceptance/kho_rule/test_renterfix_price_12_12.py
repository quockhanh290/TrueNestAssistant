"""RENTERFIX 12/12 (lỗi 1, 2) + Khanh 12/12 «Giữ hoãn» (lỗi 6): the price-changed question.

1. «Vẫn xem» in the bot when the price changed AGAIN: one message with the new question and its two buttons, not the old
   message edited to the same words without buttons plus a second message.
2. The question is asked in the app and in the bot; an answer in one place stops the other: an unsent bot question is
   dropped, a sent one answers «no longer active». «Bỏ căn này» in the app is told to the server (POST .../skip).
6. The bot question still waits for the end of quiet hours (not changed; locked here).
"""
import pytest

from khorule_ask_harness import (  # noqa: F401
    M, RENTER_TG, STOCK, app, no_ops_send, prod, rw,
)
from cb3_harness import OTHER_TG
from test_kr_n_changed import NO, QUESTION, YES, Renter, press, price, proposed, stale_page
import re

STALE = prod("renter.renter_text").get("stale", "vi")


def questions(chat, sent, old, new):
    """Every message the renter has with the question old -> new: (text, button labels)."""
    out = []
    for item in chat.out:
        if item.get("text") and re.search(QUESTION % (old, new), item["text"]):
            markup = item.get("markup")
            out.append((item["text"], [b.text for row in (markup.inline_keyboard if markup else []) for b in row]))
    for call in sent:
        if re.search(QUESTION % (old, new), call["text"]):
            markup = call["kw"].get("reply_markup")
            out.append((call["text"], [b.text for row in (markup.inline_keyboard if markup else []) for b in row]))
    return out


def edit_buttons(chat):
    edits = [o for o in chat.out if o.get("kind") == "edit"]
    assert edits, chat.out
    markup = edits[-1].get("markup")
    return {b.text: b.callback_data for row in (markup.inline_keyboard if markup else []) for b in row}


# ---- lỗi 1


def test_changed_again_in_the_bot_is_one_question_with_its_two_buttons(app, rw):
    s = stale_page(app, rw)
    press(app, s.rid, s.before)
    chat = Renter(rw)
    yes = chat.question("11", "12")[YES]
    price(rw, s.lid, 13 * M)
    chat.tap(yes)
    found = questions(chat, rw.told_calls(rw.tick()), "12", "13")
    assert found == [(found[0][0], [YES, NO])], found


def test_yes_on_the_edited_question_sends_at_the_newest_price(app, rw):
    s = stale_page(app, rw)
    press(app, s.rid, s.before)
    chat = Renter(rw)
    yes = chat.question("11", "12")[YES]
    price(rw, s.lid, 13 * M)
    chat.tap(yes)
    chat.tap(edit_buttons(chat)[YES])
    assert proposed(rw) == {s.lid}


# ---- lỗi 2


def test_yes_in_the_app_drops_the_unsent_bot_question(app, rw):
    s = stale_page(app, rw)
    press(app, s.rid, s.before)                      # the app shows the question; the bot one is queued
    press(app, s.rid, {s.key: 12 * M})               # «Vẫn xem» in the app
    assert proposed(rw) == {s.lid}
    assert questions(Renter(rw), rw.told_calls(rw.tick()), "11", "12") == []


def test_skip_in_the_app_is_told_to_the_server_and_drops_the_bot_question(app, rw):
    s = stale_page(app, rw)
    press(app, s.rid, s.before)
    status, body = app.call("POST", STOCK + s.rid + "/skip", uid=RENTER_TG, body={"key": s.key, "price_vnd": 12 * M})
    assert status == 200 and body.get("ok"), (status, body)
    assert questions(Renter(rw), rw.told_calls(rw.tick()), "11", "12") == []
    assert proposed(rw) == set()


def test_skip_of_another_renters_request_is_refused(app, rw):
    s = stale_page(app, rw)
    press(app, s.rid, s.before)
    status, _body = app.call("POST", STOCK + s.rid + "/skip", uid=OTHER_TG, body={"key": s.key, "price_vnd": 12 * M})
    assert status in (401, 403, 404), status
    assert len(questions(Renter(rw), rw.told_calls(rw.tick()), "11", "12")) == 1, "the owner's bot question stays"


@pytest.mark.parametrize("answer", ["yes", "skip"])
def test_a_sent_bot_question_answered_in_the_app_is_no_longer_active(app, rw, answer):
    s = stale_page(app, rw)
    press(app, s.rid, s.before)
    chat = Renter(rw)
    taps = chat.question("11", "12")                 # the bot question is out
    if answer == "yes":
        press(app, s.rid, {s.key: 12 * M})
    else:
        app.call("POST", STOCK + s.rid + "/skip", uid=RENTER_TG, body={"key": s.key, "price_vnd": 12 * M})
    chat.tap(taps[NO if answer == "yes" else YES])
    assert chat.answers and chat.answers[-1]["text"] == STALE, chat.answers
    assert proposed(rw) == ({s.lid} if answer == "yes" else set())


# ---- lỗi 6 (Khanh 12/12 «Giữ hoãn»): locked, not changed


def test_the_bot_question_waits_for_the_end_of_quiet_hours(app, rw):
    rw.at(0, 23)
    s = stale_page(app, rw)
    press(app, s.rid, s.before)
    chat = Renter(rw)
    assert questions(chat, rw.told_calls(rw.tick()), "11", "12") == []
    rw.at(1, 9)
    assert len(questions(chat, rw.told_calls(rw.tick()), "11", "12")) == 1
