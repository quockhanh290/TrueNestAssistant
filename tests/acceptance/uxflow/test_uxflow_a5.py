"""UX luồng bot môi giới, lượt A mục 5 (spec docs/specs/ux-broker-flow-2026-11-24.md, A5).

ACCEPTANCE FILE (rule R21): written by the gate. Codex must not edit, rename, skip or xfail these tests.

"Khách chọn căn" (send2client:chose) must not write anything before the broker gives a time or taps
"Chưa có giờ, lưu căn đã chọn". Runs on top of BTNLOCK P9 (main 01afd585): one answer per question.
"""
import pathlib
import sys

import pytest

_HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(_HERE.parent / "groupb"))

import db  # noqa: E402
from gb_harness import OWNER, Harness, buttons, labels, to_user  # noqa: E402


@pytest.fixture
def h(monkeypatch, tmp_path):
    harness = Harness(monkeypatch, tmp_path)
    yield harness
    harness.close()


def _setup(h):
    lid = h.listing()
    cid = h.client(name="Chị Lan")
    h.ctx(OWNER).user_data["send2client"] = {"client_id": cid, "followup": True}
    return cid, lid


def _client(cid):
    return db.get_client(cid, broker_id=OWNER)


def _btn(entries, *words):
    for e in reversed(to_user(entries)):
        for b in buttons(e):
            if any(w.lower() in (b.text or "").lower() for w in words):
                return b
    return None


def test_a5_choosing_writes_nothing_yet(h):                                      # RED
    cid, lid = _setup(h)
    before = _client(cid)
    out = h.tap(OWNER, f"send2client:chose:{lid}")
    after = _client(cid)
    assert after["status"] == before["status"], "client status changed before a time was given"
    assert not after.get("client_choice"), "the choice was written before a time was given"
    text = "\n".join(e.get("text") or "" for e in to_user(out))
    assert "Chị Lan" in text and "đúng không" in text, text
    assert _btn(out, "Chưa có giờ") is not None, [labels(e) for e in to_user(out)]
    assert _btn(out, "Hủy") is not None


def test_a5_cancel_leaves_the_client_as_it_was(h):                               # RED
    cid, lid = _setup(h)
    before = _client(cid)
    out = h.tap(OWNER, f"send2client:chose:{lid}")
    cancel = _btn(out, "Hủy")
    assert cancel is not None
    h.tap(OWNER, cancel.callback_data)
    after = _client(cid)
    assert after["status"] == before["status"]
    assert not after.get("client_choice")


def test_a5_no_time_yet_saves_the_choice_only(h):                                # RED
    cid, lid = _setup(h)
    out = h.tap(OWNER, f"send2client:chose:{lid}")
    later = _btn(out, "Chưa có giờ")
    assert later is not None
    done = h.tap(OWNER, later.callback_data)
    after = _client(cid)
    assert after.get("client_choice"), "the choice was not saved"
    assert after["status"] == "pending_viewing", after["status"]
    assert "send2client" not in h.ctx(OWNER).user_data or \
        not h.ctx(OWNER).user_data["send2client"].get("awaiting_dt")
    assert to_user(done), "no answer on screen"


def test_a5_typed_time_writes_choice_and_viewing(h):                             # GUARD
    cid, lid = _setup(h)
    h.tap(OWNER, f"send2client:chose:{lid}")
    out = h.text(OWNER, "mai 9h sáng")
    after = _client(cid)
    assert after.get("client_choice"), "typed time did not save the choice"
    assert after["status"] == "scheduled", after["status"]
    assert "Đã đặt lịch xem" in "\n".join(e.get("text") or "" for e in to_user(out))


def test_a5_second_tap_after_answer_is_refused(h):                               # RED (setup needs the new button; rule is BTNLOCK P9)
    cid, lid = _setup(h)
    out = h.tap(OWNER, f"send2client:chose:{lid}")
    later = _btn(out, "Chưa có giờ")
    assert later is not None
    h.tap(OWNER, later.callback_data)
    again = h.tap(OWNER, f"send2client:chose:{lid}")
    text = "\n".join(e.get("text") or "" for e in to_user(again))
    assert "Chưa có giờ" not in " ".join(b.text for e in to_user(again) for b in buttons(e)), text
