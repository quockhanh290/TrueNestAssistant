"""Regression coverage for the durable "căn khác" duplicate decision."""
import asyncio
import os
import sys
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests" / "acceptance" / "canxem"))
sys.path.insert(0, str(ROOT / "tests" / "acceptance" / "dupfix"))

import db  # noqa: E402
from cx_harness import (  # noqa: E402
    FakeChat, FakeMessage, FakeUpdate, FakeUser, Harness, OWNER,
)
from dupfix_common import H  # noqa: E402
from intake import feat_intake, review_queue  # noqa: E402
from listings import write_core  # noqa: E402


@pytest.fixture
def h(monkeypatch, tmp_path):
    harness = Harness(monkeypatch, tmp_path)
    if os.environ.get("REASKFIX_MUTATION"):
        # Mutation proof for spec gate 1: remove the product's durable filter.
        monkeypatch.setattr(review_queue, "answered_old_ids", lambda *_a: set())
    return harness


def _home(h, status, *hashes):
    lid = h.listing(OWNER, status=status, raw=f"REASKFIX {status} {len(h.live_listings())} " + "x" * 50)
    for index, value in enumerate(hashes):
        db.add_photo_hash(lid, f"https://example.com/reaskfix/{lid}/{index}.jpg", value)
    return lid


def _answer_other(h, status="draft"):
    old = _home(h, "submitted", H["a"], H["b"])
    new = _home(h, status, H["a"], H["b"])
    hold = review_queue.notice_duplicate(OWNER, new)
    assert hold and hold["old_ids"] == [old]  # spec §Lỗi: notice_duplicate is the known-good path.
    result = review_queue.dup_new(OWNER, hold["token"], source="bot")
    assert result["ok"] is True  # review_queue.dup_new marks the durable "căn khác" answer.
    return old, new


def _holds(new):
    return db.listing_dupupdate.list_holds_for_draft(OWNER, new)


def test_web_submit_does_not_reask_answered_pair(h):
    old, new = _answer_other(h)
    before = len(_holds(new))
    result = write_core.submit_listing(
        OWNER, new, source="webapp", duplicate_action="ask", check_missing=True)
    assert result["kind"] != "possible_duplicate"  # spec §Cổng 1: web/write_core asks zero times.
    assert len(_holds(new)) == before  # spec §Việc: DB answer suppresses only this pair.
    assert old in review_queue.answered_old_ids(OWNER, new)


def test_attach_photos_does_not_reask_answered_pair(h):
    _old, new = _answer_other(h, status="pending_info")
    before = len(_holds(new))
    result = write_core.attach_photos(OWNER, new, ["reask-extra"], source="bot")
    assert result["kind"] != "possible_duplicate"  # spec §Cổng 1: adding a draft photo asks zero times.
    assert len(_holds(new)) == before  # spec §Việc: no duplicate hold is born after the answer.


def test_bot_restart_with_empty_user_data_does_not_reask(h):
    _old, new = _answer_other(h)
    ctx = h.ctx(OWNER, fresh=True)
    assert ctx.user_data == {}  # spec §Cổng 1: restart is represented by empty user_data.
    message = FakeMessage(h, FakeChat(OWNER), FakeUser(OWNER), text="x")
    before = len(_holds(new))
    submitted = asyncio.run(feat_intake._try_final_submit(
        FakeUpdate(message=message), ctx, OWNER, new, OWNER, "anh", False))
    assert submitted is True  # spec §Việc: the bot proceeds instead of asking the answered pair.
    assert len(_holds(new)) == before  # spec §Cổng 1: zero new duplicate questions after restart.


def test_different_unanswered_old_home_is_still_asked(h):
    old_answered = _home(h, "submitted", H["a"], H["b"])
    new = _home(h, "draft", H["a"], H["b"])
    hold = db.create_duplicate_hold(OWNER, new, "listing", [old_answered])
    assert review_queue.dup_new(OWNER, hold["token"], source="bot")["ok"] is True
    old_fresh = _home(h, "submitted", H["a"], H["b"])
    result = write_core.submit_listing(
        OWNER, new, source="webapp", duplicate_action="ask", check_missing=True)
    duplicate = result.get("duplicate") or {}
    named = {candidate["id"] for candidate in duplicate.get("candidates") or [duplicate]}
    assert result["kind"] == "possible_duplicate"  # spec §Việc: another unasked old home still asks.
    assert named == {old_fresh}  # spec §Việc: filter only the pair already answered.

