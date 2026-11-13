"""PARSER4 (B): the old image-duplicate question (feat_intake._ask_image_dup_confirm) loses its
buttons when it is answered, closed from elsewhere, or tapped after it expired. Same helpers as
FIXPACK (close_duplicate_messages / _close_tapped_expired). Tests check ideas, words folded."""
import asyncio
import sys
import time
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests" / "acceptance" / "canxem"))
sys.path.insert(0, str(ROOT / "tests"))

import db  # noqa: E402
from cx_harness import OWNER, Harness, fold  # noqa: E402
from test_fixpack import EditBot, _buttons, _ctx, _status  # noqa: E402

DAY = 86400.0


@pytest.fixture
def h(monkeypatch, tmp_path):
    return Harness(monkeypatch, tmp_path)


def _question(h):
    """The bot's real old-style question, backed by a durable hold; returns (bot, hold, sent)."""
    from intake import feat_intake
    old = h.listing()
    new = h.listing(price_vnd=12_500_000)
    hold = db.create_duplicate_hold(OWNER, new, "listing", [old])
    bot = EditBot()
    asyncio.run(feat_intake._ask_image_dup_confirm(
        _ctx(bot), OWNER, OWNER, "anh", new, dict(db.get_listing(old))))
    assert bot.sent, "the question must be sent"
    h.ctx(OWNER).user_data["imgdup_check"] = {"new_id": new, "old_id": old}
    return bot, hold, bot.sent[-1]


def _edits(out):
    return [e for e in out if e["kind"] == "edit"]


def test_b1_answered_question_loses_buttons_and_says_what_was_chosen(h):
    """RED on a1c3859: the answer replaces the text and hangs a menu button on the message."""
    _bot, hold, _sent = _question(h)
    out = h.tap(OWNER, "imgdup:keep")
    edits = _edits(out)
    assert edits, out
    assert _buttons(edits[-1]["markup"]) == [], edits[-1]
    assert "giu tin moi" in fold(edits[-1]["text"]), edits[-1]
    assert _status(hold["token"]) != "open"


def test_b1_update_answer_uses_the_button_words(h, monkeypatch):
    from intake import feat_intake

    async def no_hashes(_ids):
        return {}
    monkeypatch.setattr(feat_intake, "_duplicate_photo_hashes", no_hashes)
    _question(h)
    out = h.tap(OWNER, "imgdup:update")
    edits = _edits(out)
    assert edits and _buttons(edits[0]["markup"]) == [], out
    assert "cap nhat can cu" in fold(edits[0]["text"]), edits[0]


def test_b2_question_is_recorded_and_closed_on_expiry(h):
    """RED on a1c3859: the message is never recorded, so nothing can edit it later."""
    import bot as bot_mod
    bot, hold, sent = _question(h)
    msgs = db.get_duplicate_hold(OWNER, hold["token"]).get("messages") or []
    assert sent["message_id"] in [m["message_id"] for m in msgs], msgs
    h.sql("UPDATE listing_duplicate_holds SET created_at=? WHERE token=?",
          (time.time() - 4 * DAY, hold["token"]))
    asyncio.run(bot_mod._expire_duplicate_holds_job(_ctx(bot)))
    final = bot.state[(sent["chat_id"], sent["message_id"])]
    assert _buttons(final["markup"]) == [], final
    assert "het han" in fold(final["text"]), final


def test_b2_question_closed_elsewhere_is_closed_in_chat(h):
    """Mini app answered it: the outbox note takes the buttons off the old-style message too."""
    from broker_clients import feat_match
    bot, hold, sent = _question(h)
    db.queue_notification("dup_question_closed", payload={
        "broker_id": OWNER, "token": hold["token"], "note": "Đã xử lý trên app: Vẫn giữ tin mới"})
    asyncio.run(feat_match.process_outbox_notifications(_ctx(bot), _release_expired=False))
    final = bot.state[(sent["chat_id"], sent["message_id"])]
    assert _buttons(final["markup"]) == [], final
    assert "da xu ly tren app" in fold(final["text"]), final


@pytest.mark.parametrize("data", ["imgdup:keep", "imgdup:update", "imgdup:view"])
def test_b3_tap_on_expired_question_does_nothing_but_close(h, data):
    """RED on a1c3859: the tap still runs the action."""
    _bot, hold, _sent = _question(h)
    h.sql("UPDATE listing_duplicate_holds SET created_at=? WHERE token=?",
          (time.time() - 4 * DAY, hold["token"]))
    out = h.tap(OWNER, data)
    edits = _edits(out)
    assert edits, out
    assert _buttons(edits[-1]["markup"]) == [], edits[-1]
    assert "het han" in fold(edits[-1]["text"]), edits[-1]
    assert "da cap nhat" not in fold(" ".join(str(e["text"]) for e in out)), out
    assert _status(hold["token"]) == "expired"


def test_b3_tap_on_answered_question_does_nothing_but_close(h):
    _bot, hold, _sent = _question(h)
    h.tap(OWNER, "imgdup:keep")
    h.ctx(OWNER).user_data["imgdup_check"] = h.ctx(OWNER).user_data.get("imgdup_check") or {
        "new_id": hold["draft_id"], "old_id": hold["old_ids"][0]}
    out = h.tap(OWNER, "imgdup:update")
    edits = _edits(out)
    assert edits and _buttons(edits[-1]["markup"]) == [], out
    assert "da cap nhat" not in fold(" ".join(str(e["text"]) for e in out)), out
