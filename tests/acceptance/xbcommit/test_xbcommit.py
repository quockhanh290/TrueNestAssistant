"""XBCOMMIT acceptance (AUD1 finding, owner decision 29/10).

Posting a client's requirement to the broker group (client:broadcast:<id>,
feat_match.match_broadcast_send) must never leave a group message without a
match_requests row:
- the row exists before the group message is sent, and the group message id is
  stored on it after the send;
- a failed send leaves no row and does not use the broker's broadcast quota;
- a double tap posts once.
"""
import pathlib
import sqlite3
import sys
from contextlib import closing

import pytest

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "groupb"))
from gb_harness import OWNER, FakeBot, Harness  # noqa: E402

from core import config  # noqa: E402
import db  # noqa: E402

GROUP = -1009990001


@pytest.fixture
def h(monkeypatch, tmp_path):
    harness = Harness(monkeypatch, tmp_path)
    harness.broker(OWNER, tier="max")        # group broadcast is a Max feature
    monkeypatch.setattr(config, "BROKER_GROUP_ID", str(GROUP))
    for _ in range(10):                      # can_broadcast: >= 10 submitted listings
        harness.listing()
    yield harness
    harness.close()


def _rows(h, cid):
    with closing(sqlite3.connect(h.db_path)) as conn:
        conn.row_factory = sqlite3.Row
        return [dict(r) for r in conn.execute(
            "SELECT * FROM match_requests WHERE client_id = ?", (cid,))]


def _group_sends(entries):
    return [e for e in entries if str(e.get("chat_id")) == str(GROUP)]


def test_row_exists_before_group_send_and_keeps_message_id(h, monkeypatch):
    cid = h.client(urgency="urgent")
    seen = []
    orig = FakeBot.send_message

    async def spy(self, chat_id=None, text=None, reply_markup=None, **kw):
        if str(chat_id) == str(GROUP):
            seen.append(len([r for r in _rows(h, cid) if r["status"] in ("open", "matched")]))
        return await orig(self, chat_id=chat_id, text=text, reply_markup=reply_markup, **kw)
    monkeypatch.setattr(FakeBot, "send_message", spy)

    out = h.tap(OWNER, f"client:broadcast:{cid}")
    assert len(_group_sends(out)) == 1
    assert seen == [1], "the request must be stored before the group message is sent"
    rows = _rows(h, cid)
    assert len(rows) == 1
    assert rows[0]["group_message_id"] is not None


def test_failed_group_send_leaves_no_row_and_no_quota_used(h, monkeypatch):
    cid = h.client(urgency="urgent")
    before = db.broadcast_stats(OWNER)
    orig = FakeBot.send_message

    async def boom(self, chat_id=None, text=None, reply_markup=None, **kw):
        if str(chat_id) == str(GROUP):
            raise RuntimeError("telegram down")
        return await orig(self, chat_id=chat_id, text=text, reply_markup=reply_markup, **kw)
    monkeypatch.setattr(FakeBot, "send_message", boom)

    h.tap(OWNER, f"client:broadcast:{cid}")
    assert [r for r in _rows(h, cid) if r["status"] in ("open", "matched")] == []
    after = db.broadcast_stats(OWNER)
    assert (after["last_24h"] or 0) == (before["last_24h"] or 0)
    # the broker is told it failed and can try again right away
    monkeypatch.setattr(FakeBot, "send_message", orig)
    out = h.tap(OWNER, f"client:broadcast:{cid}")
    assert len(_group_sends(out)) == 1
    assert len([r for r in _rows(h, cid) if r["status"] in ("open", "matched")]) == 1


def test_double_tap_posts_once(h):
    cid = h.client(urgency="urgent")
    first = h.tap(OWNER, f"client:broadcast:{cid}")
    second = h.tap(OWNER, f"client:broadcast:{cid}")
    assert len(_group_sends(first)) + len(_group_sends(second)) == 1
    assert len(_rows(h, cid)) == 1
