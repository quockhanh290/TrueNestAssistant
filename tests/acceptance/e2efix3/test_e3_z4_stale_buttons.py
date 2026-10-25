"""E2EFIX3 part Z4: an old or unknown button must be acknowledged and answered.

ACCEPTANCE FILE (rule R21): written by the gate. Codex must not edit, rename,
skip or xfail these tests. Make them pass by changing product code only.

Source (rule R8), E2E run C:\\tmp\\e2e_run\\latest-report.json, check Z4
(D:\\TrueNest\\TrueNestE2E\\scripts\\e2e\\scenarios\\z.py:240-290):
  - 'zzz:khong-ton-tai' is never answered: bot.on_callback (bot.py:974-1475)
    is an if/elif chain with no final else, so an unknown prefix gets no
    answer() (the button keeps spinning) and no message;
  - 'mresp:view:mr:...', 'mreq:close:mr:...', 'mresp:msg:mr:...:<id>' for a
    request that does not exist: feat_match.match_responses_view (1082),
    match_request_close (538) and match_relay_prompt (1105) answer() and then
    return without a word;
  - 'editval:tg:<missing>:pets:yes:0' answers "pets chưa hợp lệ ..." with no
    button: feat_listings._finish_edit (1192) maps every refusal, including
    kind "not_found", to a field error and edits the message without markup.
Every test below is red on main f030ddc for that reason (strict xfail).
"""
import re

import pytest

import db
from e3_harness import (OWNER, RAW_LEAK, Harness, buttons, lines, to_user)


DEAD_MATCH_TAPS = [
    "mresp:view:mr:000000000dead",
    "mreq:close:mr:000000000dead",
    "mresp:msg:mr:000000000dead:880999",
]


@pytest.fixture
def h(monkeypatch, tmp_path):
    harness = Harness(monkeypatch, tmp_path)
    yield harness
    harness.close()


def _assert_short_reply_with_exit(h, out, data):
    msgs = to_user(out)
    assert msgs, f"{data}: no message reached the broker (silent tap)"
    last = msgs[-1]
    assert buttons(last), f"{data}: reply has no button to leave ({last.get('text')!r})"
    assert len(lines(last.get("text"))) <= 3, f"{data}: reply longer than 3 lines: {last.get('text')!r}"
    assert not RAW_LEAK.search(last.get("text") or ""), f"{data}: raw code in reply: {last.get('text')!r}"


def test_unknown_button_is_acknowledged(h):
    h.tap(OWNER, "zzz:khong-ton-tai")
    assert h.last_query.answers, "unknown button: answer() was never called, the button keeps spinning"
    assert len(h.last_query.answers) == 1, f"answer() called {len(h.last_query.answers)} times"


def test_unknown_button_gets_a_short_reply_with_menu(h):
    out = h.tap(OWNER, "zzz:khong-ton-tai")
    _assert_short_reply_with_exit(h, out, "zzz:khong-ton-tai")
    datas = [getattr(b, "callback_data", None) for b in buttons(to_user(out)[-1])]
    assert "menu:home" in datas, f"stale-button reply should offer the Menu button, got {datas}"


def test_unknown_button_reply_uses_the_broker_word(h):
    # PRONOUN rule (owner 21/10, 23/10): the reader's own word, never a fixed one.
    h.broker(OWNER, pronoun="chị")
    out = h.tap(OWNER, "zzz:khong-ton-tai")
    msgs = to_user(out)
    assert msgs, "unknown button: silent"
    text = msgs[-1].get("text") or ""
    assert not re.search(r"\b[Aa]nh\b", text), f"broker chose 'chị' but the reply says 'anh': {text!r}"


@pytest.mark.parametrize("data", DEAD_MATCH_TAPS)
def test_button_of_a_missing_match_request_says_so(h, data):
    assert db.get_match_request("mr:000000000dead") is None, "setup: request must not exist"
    out = h.tap(OWNER, data)
    assert h.last_query.answers, f"{data}: not acknowledged"
    _assert_short_reply_with_exit(h, out, data)


def test_quick_value_button_of_a_missing_listing_has_an_exit(h):
    data = "editval:tg:000000000dead:pets:yes:0"
    out = h.tap(OWNER, data)
    assert h.last_query.answers, f"{data}: not acknowledged"
    _assert_short_reply_with_exit(h, out, data)
    text = to_user(out)[-1].get("text") or ""
    # the internal field code must not reach the broker
    assert "pets" not in text, f"internal field code shown to the broker: {text!r}"


# ----------------------------------------------------------------- controls
# Not xfail: these pass on main and must stay green after the lane.

def test_control_menu_button_still_answers(h):
    out = h.tap(OWNER, "menu:home")
    assert h.last_query.answers, "menu:home must stay acknowledged"
    assert to_user(out), "menu:home must still show the menu"


def test_control_stale_client_button_keeps_its_reply(h):
    out = h.tap(OWNER, "client:cli:000000000dead:0:a:a")
    assert to_user(out), "a stale client button already answers on main and must keep doing so"
