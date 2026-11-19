"""ER-02b / ER-04a / ER-02c from the fake-bot sweep (run-harness-new.md, 17/11).

ER-02b (blocking leak): a stranger broker tapping ``cfm:hl_done:<id>`` or ``cfm:add_hl:<id>`` of
another broker's listing got that listing's summary card back (address, price, area, landlord phone).
ER-04a: the owner double-tapping those two buttons added one more summary_card_listing_links row.
ER-02c: ``enrich:page:<n>`` with no ``ids`` left in user_data (bot restarted) raised KeyError.
"""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tests" / "acceptance" / "canxem"))

from cx_harness import FakeChat, FakeMessage, FakeQuery, FakeUpdate, FakeUser, Harness, OTHER, OWNER  # noqa: E402
import asyncio  # noqa: E402
import bot  # noqa: E402
import db  # noqa: E402

CFM_PREFIXES = ("cfm:save:", "cfm:edit:", "cfm:area:", "cfm:hl_done:", "cfm:add_hl:")
SECRETS = ("0905123456", "Sơn Trà", "12.000.000", "12tr", "12 triệu", "12,000,000", "12000000")


@pytest.fixture
def h(monkeypatch, tmp_path):
    return Harness(monkeypatch, tmp_path)


def _blob(entries):
    return " | ".join(str(e.get("text") or "") for e in entries)


def _links(h, uid, lid):
    return h.rows("SELECT message_id FROM summary_card_listing_links WHERE broker_id=? AND listing_id=?",
                  (uid, lid))


@pytest.mark.parametrize("prefix", CFM_PREFIXES)
def test_stranger_gets_nothing_of_another_brokers_listing(h, prefix):
    lid = h.listing(OWNER, status="draft")
    out = h.tap(OTHER, prefix + lid)
    text = _blob(out)
    assert out, "the stranger must still get an answer"
    assert not [s for s in SECRETS if s in text], text
    assert "confirming" not in h.ctx(OTHER).user_data
    assert not _links(h, OTHER, lid)


@pytest.mark.parametrize("prefix", ("cfm:hl_done:", "cfm:add_hl:"))
def test_stranger_is_treated_exactly_like_a_missing_listing(h, prefix):
    lid = h.listing(OWNER, status="draft")
    stranger = [e["text"] for e in h.tap(OTHER, prefix + lid) if e["kind"] == "edit"]
    gone = [e["text"] for e in h.tap(OTHER, prefix + "doesnotexist01") if e["kind"] == "edit"]
    assert stranger and stranger == gone


def test_stranger_cannot_make_the_owners_listing_leave_the_owners_state(h):
    lid = h.listing(OWNER, status="draft")
    before = h.rows("SELECT * FROM tg_listings WHERE id=?", (lid,))
    h.tap(OTHER, f"cfm:hl_done:{lid}")
    h.tap(OTHER, f"cfm:add_hl:{lid}")
    assert h.rows("SELECT * FROM tg_listings WHERE id=?", (lid,)) == before


def test_owner_still_gets_the_summary_card_after_hl_done(h):
    lid = h.listing(OWNER, status="draft")
    text = _blob(h.tap(OWNER, f"cfm:hl_done:{lid}"))
    assert "0905123456" in text or "Sơn Trà" in text, text


def test_owner_still_enters_the_highlights_step_from_add_hl(h):
    lid = h.listing(OWNER, status="draft")
    h.tap(OWNER, f"cfm:add_hl:{lid}")
    confirming = h.ctx(OWNER).user_data.get("confirming") or {}
    assert confirming.get("listing_id") == lid and confirming.get("awaiting_highlights") is True


def _tap_same_card(h, uid, data, message):
    """Two taps on the SAME Telegram message, as a real double tap is."""
    q = FakeQuery(h, data, FakeUser(uid), message)

    async def go():
        await bot.on_callback(FakeUpdate(callback_query=q), h.ctx(uid))
    asyncio.run(go())


@pytest.mark.parametrize("prefix", ("cfm:hl_done:", "cfm:add_hl:"))
def test_owner_double_tap_on_one_card_adds_no_second_link(h, prefix):
    lid = h.listing(OWNER, status="draft")
    card = FakeMessage(h, FakeChat(OWNER), FakeUser(OWNER))
    _tap_same_card(h, OWNER, prefix + lid, card)
    after_first = len(_links(h, OWNER, lid))
    _tap_same_card(h, OWNER, prefix + lid, card)
    assert after_first == 1 and len(_links(h, OWNER, lid)) == 1


def test_reply_to_an_older_card_of_the_same_listing_still_finds_the_listing(h):
    """Sweep 19/11: every card the bot showed for one home stays a reply target, so a reply to the
    older card edits the right home (ER-04a's exclusive delete made it lose the route)."""
    lid = h.listing(OWNER, status="draft")
    h.tap(OWNER, f"cfm:add_hl:{lid}")
    h.tap(OWNER, f"cfm:hl_done:{lid}")
    ids = [r["message_id"] for r in _links(h, OWNER, lid)]
    assert len(ids) == 2, ids
    chat = h.rows("SELECT chat_id FROM summary_card_listing_links WHERE broker_id=? AND listing_id=?",
                  (OWNER, lid))[0]["chat_id"]
    for mid in ids:
        link = db.get_summary_card_link(OWNER, chat, mid)
        assert link and link["listing_id"] == lid, mid


def test_double_tap_on_one_card_still_one_row_when_other_cards_exist(h):
    lid = h.listing(OWNER, status="draft")
    h.tap(OWNER, f"cfm:add_hl:{lid}")
    card = FakeMessage(h, FakeChat(OWNER), FakeUser(OWNER))
    _tap_same_card(h, OWNER, f"cfm:hl_done:{lid}", card)
    _tap_same_card(h, OWNER, f"cfm:hl_done:{lid}", card)
    assert len(_links(h, OWNER, lid)) == 2


def test_enrich_page_with_lost_state_says_the_button_expired(h):
    assert not h.ctx(OWNER, fresh=True).user_data
    out = h.tap(OWNER, "enrich:page:3")
    assert out and any("hết" in str(e.get("text") or "").lower() for e in out if e["kind"] == "edit"), out


def test_enrich_page_with_lost_state_changes_nothing_in_user_data(h):
    ctx = h.ctx(OWNER, fresh=True)
    h.tap(OWNER, "enrich:page:3")
    assert "enrich" not in ctx.user_data or ctx.user_data["enrich"].get("ids")


def test_enrich_page_with_live_state_still_pages(h):
    lid = h.listing(OWNER, status="draft", drop=("deposit_months", "bathrooms"))
    h.ctx(OWNER, fresh=True).user_data["enrich"] = {"ids": [lid], "pos": 0, "page": 0}
    out = h.tap(OWNER, "enrich:page:0")
    assert any(e["kind"] == "edit" and "Cập nhật tin" in str(e.get("text") or "") for e in out), out
