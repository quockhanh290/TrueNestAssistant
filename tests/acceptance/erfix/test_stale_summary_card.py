"""Old summary cards after the post is processed (Telegram Web trial 20/11, item d).

A card of a home that is no longer an unsaved draft (saved, rented, dropped as a duplicate) still had live
buttons. A tap must only answer "Tin này đã xử lý rồi ạ" and do nothing; when the post is processed, the
other cards of that home whose message id is known lose their keyboard.
"""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tests" / "acceptance" / "canxem"))

import cx_harness  # noqa: E402
from cx_harness import Harness, OWNER  # noqa: E402
import db  # noqa: E402

PREFIXES = ("cfm:save:", "cfm:edit:", "cfm:area:", "cfm:hl_done:", "cfm:add_hl:")
DONE = "Tin này đã xử lý rồi ạ"


@pytest.fixture
def h(monkeypatch, tmp_path):
    harness = Harness(monkeypatch, tmp_path)
    harness.cleared = []

    async def edit_markup(self, chat_id=None, message_id=None, reply_markup=None, **_kw):
        harness.cleared.append((chat_id, message_id))
        return True
    monkeypatch.setattr(cx_harness.FakeBot, "edit_message_reply_markup", edit_markup, raising=False)
    return harness


def _row(h, lid):
    return h.rows("SELECT status, parsed FROM tg_listings WHERE id=?", (lid,))


@pytest.mark.parametrize("status", ("submitted", "rented", "deleted"))
@pytest.mark.parametrize("prefix", PREFIXES)
def test_tap_on_a_processed_card_only_says_done(h, prefix, status):
    lid = h.listing(OWNER, status=status)
    before = _row(h, lid)
    out = h.tap(OWNER, prefix + lid)
    answers = [e["text"] for e in out if e["kind"] == "answer"]
    assert any(DONE in t for t in answers), out
    assert not [e for e in out if e["kind"] in ("send", "reply")], out
    assert _row(h, lid) == before
    assert "confirming" not in h.ctx(OWNER).user_data


def test_a_draft_card_still_works(h):
    lid = h.listing(OWNER, status="draft")
    out = h.tap(OWNER, f"cfm:hl_done:{lid}")
    assert not any(DONE in (e["text"] or "") for e in out), out


def test_saving_removes_the_keyboard_of_the_older_cards(h):
    lid = h.listing(OWNER, status="draft")
    db.remember_summary_card_link(OWNER, OWNER, 501, lid)
    db.remember_summary_card_link(OWNER, OWNER, 502, lid)
    h.tap(OWNER, f"cfm:save:{lid}")
    assert _row(h, lid)[0]["status"] not in ("draft", "pending_info")
    assert {(OWNER, 501), (OWNER, 502)} <= set(h.cleared), h.cleared
