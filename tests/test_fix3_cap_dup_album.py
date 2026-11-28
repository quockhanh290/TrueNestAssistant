"""FIX3 lỗi 1 (28/11): album 10 ảnh trùng một căn đã đăng, gửi khi đã có 5 bài chờ.

Chọn «bỏ bài cũ» thì: không xin «ít nhất 1 ảnh» (bài đã có ảnh), hỏi tiếp câu cùng-bài,
bài giữ đủ 10 ảnh; ghép thêm 1 ảnh lẻ thì bài có 11 ảnh.
"""
import asyncio

import db
from intake import feat_intake
from test_flows import MockMessage, MockChat, MockUser, MockUpdate
from test_v5c_cap_ask import NEW_POST, _pending_rows, _setup, _tap

PHOTOS = [f"album_ph_{i}" for i in range(10)]


def _park_duplicate_album(tmp_path, monkeypatch, name, uid):
    ctx, outbox, ids = _setup(tmp_path, monkeypatch, name, uid)
    db.create_listing(uid, raw_text=NEW_POST, photo_file_ids=["old_ph"])
    dup = db.find_same_post(uid, raw_text=NEW_POST)
    assert dup and dup.get("match_by") == "same_post"
    msg = MockMessage(outbox, MockChat(uid), MockUser(uid), text=NEW_POST)
    res = asyncio.run(feat_intake.hold_duplicate_intake(
        MockUpdate(message=msg), ctx, uid, NEW_POST, list(PHOTOS), dup))
    assert res is None  # đỗ vì trần 5 bài, đang hỏi
    pend = _pending_rows(uid)[0][0]
    return ctx, outbox, ids, pend


def test_drop_old_keeps_album_and_asks_same_post(tmp_path, monkeypatch):
    uid = 886101
    ctx, outbox, ids, pend = _park_duplicate_album(tmp_path, monkeypatch, "f3a", uid)
    before = len(outbox)
    edit = _tap(uid, f"paste:capyes:{pend}", ctx, outbox)
    after = outbox[before:]
    texts = [o.get("text") or "" for o in after]
    assert not any("ít nhất 1 ảnh" in t for t in texts), texts
    assert edit["text"].startswith("Em đã bỏ bài cũ ("), edit["text"]
    assert any("Bài này anh đã đăng thành căn" in t and "Căn còn trống không anh?" in t
               for t in texts), texts
    row = db.get_paste_draft(pend, broker_id=uid)
    assert row and row["photo_file_ids"] == PHOTOS
    assert ids[0] not in [r["id"] for r in db.list_paste_drafts(uid)]


def test_late_single_photo_is_added_to_the_album(tmp_path, monkeypatch):
    uid = 886102
    ctx, outbox, _ids, pend = _park_duplicate_album(tmp_path, monkeypatch, "f3b", uid)
    _tap(uid, f"paste:capyes:{pend}", ctx, outbox)
    row = db.get_paste_draft(pend, broker_id=uid)
    seen = {}

    async def fake_process(_uid, buf, _ctx, **_kw):
        seen["photos"] = list(buf["photos"])
        return None

    monkeypatch.setattr(feat_intake, "_process_buffer", fake_process)
    asyncio.run(feat_intake._complete_kept_photo(uid, row, ["late_ph"], ctx))
    assert seen["photos"] == PHOTOS + ["late_ph"]
    # ảnh trùng không đếm hai lần, và không vượt trần 20 ảnh
    asyncio.run(feat_intake._complete_kept_photo(uid, row, [PHOTOS[0], "late_ph"], ctx))
    assert seen["photos"] == PHOTOS + ["late_ph"]
    asyncio.run(feat_intake._complete_kept_photo(
        uid, row, [f"more_{i}" for i in range(15)], ctx))
    assert len(seen["photos"]) == 20 and seen["photos"][:10] == PHOTOS
