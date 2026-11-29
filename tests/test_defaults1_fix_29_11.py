"""DEFAULTS1 fix (Opus review 29/11/2026): the open defaults question must not block the next post,
a second "Đúng rồi" must not ask/save twice, double taps must not crash.

Spec: docs/specs/defaults1-2026-11-29.md (6.4: an abandoned question never blocks the next post).
Real paths only: feat_intake._process_buffer and bot.on_callback through the acceptance harness.
Each test < 30 s. Cases marked "already green" were correct before the fix (guards, not new work).
"""
import asyncio
import pathlib
import sys

import pytest
from telegram.error import BadRequest

ACC = pathlib.Path(__file__).resolve().parent / "acceptance"
sys.path.insert(0, str(ACC))
sys.path.insert(0, str(ACC / "groupb"))
from gb_harness import OWNER, Harness, FakeQuery, FakeBot, buttons  # noqa: E402
from test_defaults1_bot import _paste, _save, _question, _btns, _set_all, _step_entry  # noqa: E402

import db  # noqa: E402
from db import listing_defaults as LD  # noqa: E402
from intake import defaults_onboard as DO  # noqa: E402

OTHER = 777000111
ALL_SKIP = {f: None for f in LD.FIELDS}


@pytest.fixture
def h(monkeypatch, tmp_path):
    harness = Harness(monkeypatch, tmp_path)
    yield harness
    harness.close()


def _texts(entries):
    return [e.get("text") or "" for e in entries]


def _has_missing_question(entries):
    return any("còn thiếu" in t.lower() or "mở form" in " ".join(x.lower() for x, _ in _btns(e))
               for e in entries for t in [e.get("text") or ""])


def _went_on(entries):
    """The save went on after the question: 'Ok …, em lưu nháp rồi nhé' (feat_intake.py _finalize_after_confirm)."""
    return any("em lưu nháp rồi nhé" in t for t in _texts(entries))


def _cards_for(entries, lid):
    return [e for e in entries if any((getattr(b, "callback_data", "") or "") == f"cfm:save:{lid}"
                                      for _t, b in _btns(e))]


def test_a_new_post_while_question_open_shows_its_own_card(h):
    """(a) red before the fix: the next post got 'xác nhận tin trước xong' and no card."""
    lid1, _ = _paste(h, "rid1")
    _question(_save(h, lid1))
    lid2, out2 = _paste(h, "rid13")
    # feat_intake.py:3531 is the queue note this must NOT be
    assert not any("xác nhận tin trước xong" in t for t in _texts(out2)), _texts(out2)
    assert _cards_for(out2, lid2), "the new post must show its own summary card"
    assert h.ctx(OWNER).user_data[_cc_key()]["listing_id"] == lid2


def _cc_key():
    from intake import feat_intake
    return feat_intake._cc.CK()


def test_a2_answering_old_question_keeps_the_new_posts_state(h):
    """Resume of listing 1 must not pop the confirmation state that now belongs to listing 2."""
    lid1, _ = _paste(h, "rid1")
    q = _question(_save(h, lid1))
    lid2, _ = _paste(h, "rid13")
    _seen, out = _set_all(h, [q], ALL_SKIP)
    cur = h.ctx(OWNER).user_data.get(_cc_key())
    assert cur and cur["listing_id"] == lid2, cur
    assert _went_on(out)      # the old one went on with its save


def test_b_second_dung_roi_while_question_open_does_not_ask_twice(h):
    """(b) red before the fix: missing-field question + draft save happened at the second tap."""
    lid, _ = _paste(h, "rid1")
    first = _save(h, lid)
    _question(first)
    status_before = db.get_listing(lid)["status"]
    again = _save(h, lid)
    assert not _has_missing_question(again), _texts(again)
    assert db.get_listing(lid)["status"] == status_before
    # the open question is shown again, for the same listing
    q = _question(again)
    assert all(f":{lid}" in b.callback_data for _t, b in _btns(q))
    # answering it once continues the save once
    _seen, out = _set_all(h, again, ALL_SKIP)
    missing = [e for e in out if _has_missing_question([e])]
    assert missing, "after the answer the missing-field step must run"
    assert len([t for t in _texts(out) if "em lưu nháp rồi nhé" in t]) == 1


def test_b2_summary_card_loses_its_buttons_when_question_is_sent(h, monkeypatch):
    """Red before the fix: the card kept "Đúng rồi" under the open question."""
    cleared = []

    async def rec(self, chat_id=None, message_id=None, reply_markup="x", **_kw):
        cleared.append((message_id, reply_markup))
    monkeypatch.setattr(FakeBot, "edit_message_reply_markup", rec, raising=False)
    lid, _ = _paste(h, "rid1")
    links = db.summary_card_links_for(OWNER, lid)
    assert links, "setup: the harness records the card message id"
    _question(_save(h, lid))
    assert cleared and {l["message_id"] for l in links} <= {m for m, mk in cleared if mk is None}


def _raise_if_same_text(monkeypatch):
    """Telegram answers 'message is not modified' (BadRequest) when an edit repeats the text."""
    last = {}
    orig = FakeQuery.edit_message_text

    async def edit(self, text, reply_markup=None, **kw):
        key = self.message.chat.id
        if last.get(key) == text:
            raise BadRequest("Message is not modified: specified new message content and reply markup "
                             "are exactly the same")
        last[key] = text
        return await orig(self, text, reply_markup=reply_markup, **kw)
    monkeypatch.setattr(FakeQuery, "edit_message_text", edit)


def test_c_same_step_button_twice_does_not_raise(h, monkeypatch):
    """(c) red before the fix: the second identical edit raised BadRequest out of the handler."""
    _raise_if_same_text(monkeypatch)
    lid, _ = _paste(h, "rid13")
    q = _question(_save(h, lid))
    skip = [b for t, b in _btns(q) if "từng căn" in t.lower()][0]
    h.tap(OWNER, skip.callback_data)
    h.tap(OWNER, skip.callback_data)          # must not raise
    assert LD.onboarding_outcome(OWNER) == "asked"


def test_c2_edit_failure_at_last_step_still_resumes_the_save(h, monkeypatch):
    """C2/C3 edits are decoration: when Telegram refuses them the save must still go on."""
    lid, _ = _paste(h, "rid1")
    q = _question(_save(h, lid))
    seen = {"n": 0}
    orig = FakeQuery.edit_message_text

    async def edit(self, text, reply_markup=None, **kw):
        if "Đã lưu mặc định" in text or "không đặt mặc định" in text:
            seen["n"] += 1
            raise BadRequest("Message is not modified")
        return await orig(self, text, reply_markup=reply_markup, **kw)
    monkeypatch.setattr(FakeQuery, "edit_message_text", edit)
    _seen, out = _set_all(h, [q], ALL_SKIP)
    assert seen["n"] == 1
    assert _went_on(out)
    assert LD.onboarding_outcome(OWNER) == "set"


def test_c3_edit_failure_on_decline_still_resumes_the_save(h, monkeypatch):
    lid, _ = _paste(h, "rid1")
    q = _question(_save(h, lid))

    async def edit(self, text, reply_markup=None, **kw):
        raise BadRequest("Message is not modified")
    monkeypatch.setattr(FakeQuery, "edit_message_text", edit)
    decline = [b for t, b in _btns(q) if "không dùng mặc định" in t.lower()][0]
    out = h.tap(OWNER, decline.callback_data)
    assert LD.onboarding_outcome(OWNER) == "declined"
    assert _went_on(out)


def test_d_last_step_twice_answers_already_recorded(h):
    """(d) already green before the fix (outcome guard in ldf_cb)."""
    lid, _ = _paste(h, "rid13")
    q = _question(_save(h, lid))
    _seen, out = _set_all(h, [q], ALL_SKIP)
    last_cb = f"{DO.PREFIX}4:-,-,-,-:{lid}"
    n = len(h.outbox)
    h.tap(OWNER, last_cb)
    assert h.last_query.answers[-1]["text"] == DO.DONE_ALREADY["vi"]
    assert not h.outbox[n:], _texts(h.outbox[n:])


def test_e_other_brokers_button_is_gone(h):
    """(e) already green before the fix."""
    lid, _ = _paste(h, "rid13")
    q = _question(_save(h, lid))
    h.broker(OTHER)
    cb = [b for _t, b in _btns(q)][0].callback_data
    n = len(h.outbox)
    h.tap(OTHER, cb)
    assert h.last_query.answers[-1] == {"text": DO.GONE["vi"], "show_alert": True}
    assert not h.outbox[n:]
    assert LD.onboarding_outcome(OWNER) == "asked"


def test_f_restart_between_question_and_answer_still_goes_on(h):
    """(f) already green before the fix: state lives in callback_data + DB, not in user_data."""
    lid, _ = _paste(h, "rid1")
    q = _question(_save(h, lid))
    h.ctx(OWNER).user_data.clear()            # the bot restarted
    _seen, out = _set_all(h, [q], {"deposit_months": "2", "min_lease_months": None,
                                   "pet_policy": None, "available_from": None})
    assert LD.onboarding_outcome(OWNER) == "set"
    assert LD.get_defaults(OWNER) == {"deposit_months": "2"}
    assert _went_on(out)


def test_g_abandoned_question_for_another_listing_does_not_ask_again(h):
    """Spec 6.4: a later post saves without a second question (the open one belongs to listing 1)."""
    lid1, _ = _paste(h, "rid1")
    _question(_save(h, lid1))
    lid2, _ = _paste(h, "rid13")
    out = _save(h, lid2)
    assert not any("không dùng mặc định" in t.lower() for e in out for t, _ in _btns(e))
    assert LD.open_question_listing(OWNER) == lid1


def test_h_step_markup_two_per_row_uses_the_shared_limit():
    from tgkit.keyboard_policy import ROW_LABEL_LIMIT
    markup = DO.step_markup(2, ["2"], "L1")
    rows = [len(r) for r in markup.inline_keyboard]
    assert max(rows) <= 2
    for row in markup.inline_keyboard:
        if len(row) == 2:
            assert all(len(b.text) <= ROW_LABEL_LIMIT[2] for b in row)


def test_i_queued_post_card_shows_at_once_when_first_save_asks_the_defaults(h):
    """Two posts waiting, new broker, nothing asked yet: saving the first one sends the defaults
    question AND the queued post's own card in the same step; the question never holds it back."""
    lid1, _ = _paste(h, "rid1")
    lid2, out2 = _paste(h, "rid13")            # card 1 still open -> this one is queued, no card yet
    cur = h.ctx(OWNER).user_data.get(_cc_key())
    assert cur and cur["listing_id"] == lid1, ("condition: post 1 must hold the card, post 2 queued", cur)
    out = _save(h, lid1)
    _question(out)
    assert _cards_for(out, lid2), ("queued card did not show", _texts(out))
    assert h.ctx(OWNER).user_data[_cc_key()]["listing_id"] == lid2
