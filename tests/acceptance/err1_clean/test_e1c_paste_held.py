"""ERR1-CLEAN acceptance, owner decision 23/10 on held paste drafts.

ACCEPTANCE FILE (rule R21): Codex must not edit, rename, skip or xfail these
tests.

NEEDS PASTE-NOPHOTO MERGED FIRST (spec section 6). The held drafts (db/paste_drafts.py
and the feat_intake.py paths that turn one into a listing) exist only on the
PASTE-NOPHOTO lane (worktree D:\\TrueNest\\TrueNestCodex39, rounds 3-4). On a tree
without it each test stops at its first assert ("needs PASTE-NOPHOTO"), which
keeps it a strict xfail; once PASTE-NOPHOTO is on main the tests run for real
and stay red until ERR1-CLEAN checks the limit at those paths.

Owner rule: the hourly limit is checked AGAIN when a held draft becomes a
listing (a photo, the chosen post, or the missing description arrives). Over
the limit: the draft stays held (not lost), no listing is created, the broker
is told to resend later with the same not-saved line as typed messages
(spec 3.5, owner Q9 and Q11), and the strike follows the album rule (one per
album, owner Q8).

Paths (rule R7), as read in wt39 on 23/10:
  feat_intake.on_photo -> _handle_single_photo / _flush_media_group ->
    db.route_photo "attach" -> _complete_kept_photo -> _process_buffer.
  feat_intake.kept_paste_callback ("paste:pick:<draft>:<hold>") ->
    take_held_photos -> _complete_kept_photo -> _process_buffer (no gate there).
  bot.on_text -> db.route_text -> feat_intake.complete_photo_first_text ->
    _process_buffer (before the gate at bot.py on_text "Tier-based rate limit").
"""
import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

import bot
import db
from intake import feat_intake
import e1c_pron_harness as P
from test_e1c_strike import TYPED, _photo, album, assert_photo_line, photo_ctx

XF = dict(strict=True, raises=AssertionError)
DESC = ("Cho thuê căn hộ 2 phòng ngủ Sơn Trà, giá 9 triệu/tháng, full nội thất, "
        "liên hệ 0905123456")


def _need_paste():
    assert hasattr(db, "create_paste_draft") and hasattr(feat_intake, "kept_paste_callback"), \
        "needs PASTE-NOPHOTO merged first (spec section 6)"


def _setup(monkeypatch, tmp_path, uid, pronoun, name):
    _need_paste()
    P.fresh_db(monkeypatch, tmp_path, name)
    P.make_broker(uid, pronoun)
    monkeypatch.setattr(bot, "natural_delay", AsyncMock())
    feat_intake._buffers.pop(uid, None)
    limit = P.fill_hour_limit(uid)
    return limit


def _typed_any(uid, text):
    """bot.on_text for a typed text; returns every text sent (reply_text and
    bot.send_message), since the photo-first completion answers by send_message."""
    msg = SimpleNamespace(text=text, caption=None, photo=None, media_group_id=None,
                          forward_from_chat=None, forward_from=None, forward_sender_name=None,
                          forward_origin=None, chat=SimpleNamespace(id=uid), chat_id=uid,
                          message_id=1, reply_text=AsyncMock(), set_reaction=AsyncMock())
    update = SimpleNamespace(message=msg, effective_user=SimpleNamespace(id=uid),
                             effective_chat=SimpleNamespace(id=uid, send_action=AsyncMock()),
                             callback_query=None)
    ctx = photo_ctx()
    asyncio.run(bot.on_text(update, ctx))
    out = [((c.args[0] if c.args else c.kwargs.get("text")) or "") for c in msg.reply_text.await_args_list]
    out += [c.kwargs.get("text") or (c.args[1] if len(c.args) > 1 else "") for c in ctx.bot.send_message.await_args_list]
    return out


def _held_text(uid, raw=DESC):
    row, _dropped = db.create_paste_draft(uid, uid, raw_text=raw, photo_file_ids=[], source="text")
    return row["id"]


def _draft_kept(uid, draft_id, raw=None, photos=None):
    rows = {r["id"]: r for r in db.list_paste_drafts(uid)}
    assert draft_id in rows, ("the held draft was lost", list(rows))
    if raw is not None:
        assert rows[draft_id]["raw_text"] == raw, rows[draft_id]
    if photos is not None:
        assert rows[draft_id]["photo_file_ids"] == photos, rows[draft_id]


def _no_new_listing(uid, limit):
    assert db.count_recent_listings(uid, hours=1) == limit, \
        (db.count_recent_listings(uid, hours=1), limit)


def test_photo_for_held_draft_at_the_limit_keeps_the_draft(monkeypatch, tmp_path):
    uid = 7901
    limit = _setup(monkeypatch, tmp_path, uid, None, "e1c_held_photo.db")
    draft = _held_text(uid)
    assert db.route_photo(uid, ["x"], "")["kind"] == "attach"     # guard: this photo completes the draft
    replies = _photo(uid, 1)
    _draft_kept(uid, draft, raw=DESC)
    _no_new_listing(uid, limit)
    assert P.strikes(uid) == 1, P.strikes(uid)
    assert len(replies) == 1, replies
    assert_photo_line(replies[0], None, 1, uid)


def test_album_for_held_draft_at_the_limit_keeps_the_draft(monkeypatch, tmp_path):
    uid = 7902
    limit = _setup(monkeypatch, tmp_path, uid, "chị", "e1c_held_album.db")
    draft = _held_text(uid)
    assert db.route_photo(uid, ["x"], "")["kind"] == "attach"
    replies = album(uid, f"mg{uid}")
    _draft_kept(uid, draft, raw=DESC)
    _no_new_listing(uid, limit)
    assert P.strikes(uid) == 1, P.strikes(uid)
    assert len(replies) == 1, replies
    assert_photo_line(replies[0], "chị", 1, uid)


def test_choosing_a_post_for_held_photos_at_the_limit_keeps_the_draft(monkeypatch, tmp_path):
    """Photos were held for a choice below the limit; the broker reaches the
    limit, then taps "Bài 1". kept_paste_callback has no gate today."""
    uid = 7903
    _need_paste()
    P.fresh_db(monkeypatch, tmp_path, "e1c_held_pick.db")
    P.make_broker(uid, None)
    feat_intake._buffers.pop(uid, None)
    d1 = _held_text(uid, DESC)
    _held_text(uid, DESC.replace("Sơn Trà", "Hải Châu"))
    hold = db.hold_photos_for_choice(uid, [f"hp{n}" for n in range(10)])  # one album held
    limit = P.fill_hour_limit(uid)
    q = SimpleNamespace(answer=AsyncMock(), from_user=SimpleNamespace(id=uid),
                        data=f"paste:pick:{d1}:{hold}", edit_message_text=AsyncMock(),
                        message=SimpleNamespace(chat_id=uid))
    update = SimpleNamespace(callback_query=q, effective_user=SimpleNamespace(id=uid),
                             effective_chat=SimpleNamespace(id=uid), message=None)
    ctx = photo_ctx()
    asyncio.run(feat_intake.kept_paste_callback(update, ctx))
    sent = [((c.args[0] if c.args else c.kwargs.get("text")) or "") for c in q.edit_message_text.await_args_list]
    sent += [c.kwargs.get("text") or (c.args[1] if len(c.args) > 1 else "") for c in ctx.bot.send_message.await_args_list]
    _no_new_listing(uid, limit)
    _draft_kept(uid, d1, raw=DESC)
    assert P.strikes(uid) == 1, P.strikes(uid)
    lines = [t for t in sent if P.NOT_SAVED in t.lower()]
    assert len(lines) == 1, sent
    assert_photo_line(lines[0], None, 1, uid)
    assert all(P.KEPT not in t.lower() and P.NOT_PENALISED not in t.lower() for t in sent), sent


def test_description_for_held_photo_draft_at_the_limit_keeps_the_draft(monkeypatch, tmp_path):
    uid = 7904
    limit = _setup(monkeypatch, tmp_path, uid, "anh", "e1c_held_photofirst.db")
    photos = [f"pf{n}" for n in range(3)]
    row, _ = db.create_paste_draft(uid, uid, raw_text="", photo_file_ids=photos, source="photo")
    assert db.route_text(uid) and db.route_text(uid)["id"] == row["id"]   # guard: the text completes it
    sent = _typed_any(uid, TYPED)
    _draft_kept(uid, row["id"], raw="", photos=photos)
    _no_new_listing(uid, limit)
    assert P.strikes(uid) == 1, (P.strikes(uid), sent)
    lines = [t for t in sent if P.NOT_SAVED in t.lower()]
    assert len(lines) == 1, sent
    P.assert_unsaved_line(lines[0], "anh", 1, uid)
    assert all(P.KEPT not in t.lower() and P.NOT_PENALISED not in t.lower() for t in sent), sent
