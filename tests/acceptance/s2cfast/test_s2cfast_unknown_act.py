"""ACCEPTANCE FILE (rule R21): written by the gate (S2CFAST gate-2, Opus).
Do not edit, rename, skip or xfail. Spec: .coord/s2cfast/spec.md section 1.

Khanh approved 11/11: a send2client callback whose act no handler knows
("send2client:<unknown>", or no act at all: "send2client" / "send2client:")
is still a tap Telegram waits on. On f7e7e94 bot.on_callback's if/elif chain
calls nothing for it, so the tap is never answered and the spinner keeps going.

Wanted, with or without an open picker session:
  * the tap is answered exactly once (not 0, not 2);
  * no screen change and no new message;
  * no error reaches bot.on_error;
  * ctx.user_data["send2client"] is left exactly as it was (or stays absent).
Behaviour only, no literal texts.
"""
import copy

import pytest

from s2c_harness import Harness

A = 83121


@pytest.fixture
def h(monkeypatch, tmp_path):
    harness = Harness(monkeypatch, tmp_path, strict=True)
    harness.broker(A)
    return harness


def _picker_open(h):
    h.listings(A, 2)
    cid = h.client(A)
    h.tap(A, f"send2client:start:{cid}")
    assert h.errors == [], h.errors
    assert h.ctx(A).user_data.get("send2client"), "picker session not opened"
    return cid


def _assert_quiet_single_answer(h, data, had_session):
    before = copy.deepcopy(h.ctx(A).user_data.get("send2client"))
    cur, qid = h.tap(A, data)
    assert h.errors == [], h.errors
    got = h.answers_of(qid)
    assert len(got) == 1, [(a["data"], a["text"], a["show_alert"]) for a in got]
    assert h.to(A, cur) == [], h.to(A, cur)
    after = h.ctx(A).user_data.get("send2client")
    if had_session:
        assert after == before, (before, after)
    else:
        assert not after, after


@pytest.mark.parametrize("data", [
    "send2client:nosuchact",
    "send2client:nosuchact:123",
    "send2client:",
    "send2client",
])
def test_unknown_act_with_open_picker_answers_once_and_keeps_session(h, data):
    _picker_open(h)
    _assert_quiet_single_answer(h, data, had_session=True)


@pytest.mark.parametrize("data", [
    "send2client:nosuchact",
    "send2client:",
    "send2client",
])
def test_unknown_act_without_session_answers_once(h, data):
    assert not h.ctx(A).user_data.get("send2client")
    _assert_quiet_single_answer(h, data, had_session=False)


def test_picker_still_works_after_unknown_act(h):
    """The swallowed tap must not break the next real tap of the session."""
    cid = _picker_open(h)
    h.tap(A, "send2client:nosuchact")
    lids = [l for l in h.ctx(A).user_data["send2client"].get("selected", [])]
    cur, qid = h.tap(A, f"send2client:page:{cid}:0")
    assert h.errors == [], h.errors
    assert len(h.answers_of(qid)) == 1
    assert h.ctx(A).user_data.get("send2client")
    assert h.ctx(A).user_data["send2client"].get("selected", []) == lids
