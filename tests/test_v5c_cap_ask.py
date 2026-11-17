"""V5c (Khanh 17/11): at five kept posts the bot ASKS before dropping the oldest; nothing is deleted silently."""
import asyncio
import time

import bot
import db
from core import config
from core.utils import _buffers
from db import paste_drafts
from intake import feat_intake, review_queue
from test_flows import (MockCallbackQuery, MockChat, MockContext, MockMessage,
                        MockUpdate, MockUser)


def _post(i):
    return f"Cho thuê căn {2 + i % 2}PN An Hải Bắc giá {10 + i}tr, 60m2, liên hệ 09051234{50 + i}"


NEW_POST = "Cho thuê nhà 3PN Hòa Xuân giá 40tr, diện tích 120m2, liên hệ 0905123499"


def _setup(tmp_path, monkeypatch, name, uid, fill=5):
    monkeypatch.setattr(config, "DB_PATH", str(tmp_path / f"{name}.sqlite"))
    db.init_db()
    db.get_or_create_broker(uid, name, "Anh " + name)
    db.update_broker(uid, pronoun="anh")
    t0 = time.time() - 1000
    ids = []
    for i in range(fill):
        row, _ = db.create_paste_draft(uid, uid, _post(i), [], source="text", now=t0 + i)
        ids.append(row["id"])
    outbox = []
    return MockContext(outbox), outbox, ids


def _live_ids(uid):
    return [r["id"] for r in db.list_paste_drafts(uid)]


def _pending_rows(uid):
    import sqlite3
    con = sqlite3.connect(config.DB_PATH)
    try:
        return con.execute(
            "SELECT id FROM paste_drafts WHERE broker_id=? AND source LIKE 'cap_pending:%'",
            (uid,)).fetchall()
    finally:
        con.close()


def _paste(uid, text, ctx, outbox):
    msg = MockMessage(outbox, MockChat(uid), MockUser(uid), text=text)

    async def go():
        await bot.on_text(MockUpdate(message=msg), ctx)
        buf = _buffers.pop(uid)
        await feat_intake._process_buffer(uid, buf, ctx)

    asyncio.run(go())


def _tap(uid, data, ctx, outbox):
    msg = MockMessage(outbox, MockChat(uid), MockUser(uid), text="x")
    q = MockCallbackQuery(outbox, data, MockUser(uid), msg)
    asyncio.run(feat_intake.kept_paste_callback(MockUpdate(callback_query=q), ctx))
    return [o for o in outbox if o.get("kind") == "edit"][-1]


def _question_ok(text):
    assert text.startswith("Anh đang có 5 bài chờ ảnh rồi nên em chưa giữ thêm được bài này: "), text
    assert "\nEm bỏ bài cũ nhất (" in text and text.endswith(") để giữ bài mới nhé?"), text


# ---------------------------------------------------------------- the ask, six paths
def test_direct_paste_at_cap_asks_and_deletes_nothing(tmp_path, monkeypatch):
    uid = 885001
    ctx, outbox, ids = _setup(tmp_path, monkeypatch, "c1", uid)
    _paste(uid, NEW_POST, ctx, outbox)
    assert _live_ids(uid) == ids, "không được xoá bài nào khi chưa hỏi"
    assert len(_pending_rows(uid)) == 1
    _question_ok(ctx.bot.edits[-1][0])


def test_hold_duplicate_path_asks_and_deletes_nothing(tmp_path, monkeypatch):
    uid = 885002
    ctx, outbox, ids = _setup(tmp_path, monkeypatch, "c2", uid)
    msg = MockMessage(outbox, MockChat(uid), MockUser(uid), text=NEW_POST)
    res = asyncio.run(feat_intake.hold_duplicate_intake(
        MockUpdate(message=msg), ctx, uid, NEW_POST, [], {}))
    assert res is None
    assert _live_ids(uid) == ids
    sent = [o for o in outbox if o.get("kind") == "send"]
    _question_ok(sent[-1]["text"])
    data = [b.callback_data for r in sent[-1]["markup"].inline_keyboard for b in r]
    assert [d.split(":")[1] for d in data] == ["capyes", "capno"]


def test_guided_save_path_asks_and_deletes_nothing(tmp_path, monkeypatch):
    uid = 885003
    ctx, outbox, ids = _setup(tmp_path, monkeypatch, "c3", uid)
    ctx.user_data["guided"] = {"answers": {"photos": ["ph1"]}}
    asyncio.run(feat_intake.stop_guided_for_new_intake(uid, ctx, uid))
    assert _live_ids(uid) == ids
    sent = [o for o in outbox if o.get("kind") == "send"]
    assert sent and sent[-1]["text"].startswith("Anh đang có 5 bài chờ ảnh rồi"), sent
    assert not any("Em đã giữ phần tin" in o["text"] for o in sent)


def test_make_new_bot_parks_and_web_refuses_without_losing_the_photos(tmp_path, monkeypatch):
    uid = 885004
    ctx, outbox, ids = _setup(tmp_path, monkeypatch, "c4", uid)
    hold_id = db.hold_photos_for_choice(uid, ["p1"])
    assert hold_id
    web = review_queue.make_new(uid, hold_id, source="web", allow_park=False)
    assert web["ok"] is False and web["reason"] == "cap_full" and web["text_vi"]
    assert _live_ids(uid) == ids and not _pending_rows(uid)
    again = review_queue.make_new(uid, hold_id, source="bot")
    assert again["ok"], "ảnh lạc phải còn nguyên sau khi web từ chối"
    assert paste_drafts.is_cap_pending(again["row"])
    assert _live_ids(uid) == ids


# ---------------------------------------------------------------- the answers
def test_yes_drops_the_oldest_and_keeps_the_new_post(tmp_path, monkeypatch):
    uid = 885010
    ctx, outbox, ids = _setup(tmp_path, monkeypatch, "c5", uid)
    _paste(uid, NEW_POST, ctx, outbox)
    pend = _pending_rows(uid)[0][0]
    edit = _tap(uid, f"paste:capyes:{pend}", ctx, outbox)
    assert edit["text"].startswith("Em đã bỏ bài cũ (")
    assert ") và giữ bài mới: " in edit["text"]
    assert "Anh gửi giúp em ít nhất 1 ảnh của căn này, em sẽ ghép vào và lưu tin ngay. Bài được giữ trong 5 ngày." in edit["text"]
    assert edit["text"].endswith("Nếu không đăng nữa anh bấm Hủy bài này nhé.")
    live = _live_ids(uid)
    assert ids[0] not in live and pend in live and len(live) == 5
    assert not _pending_rows(uid)
    assert edit["markup"].inline_keyboard[0][0].callback_data == f"paste:cancel:{pend}"


def test_no_keeps_the_five_and_drops_the_new_post_saying_so(tmp_path, monkeypatch):
    uid = 885011
    ctx, outbox, ids = _setup(tmp_path, monkeypatch, "c6", uid)
    _paste(uid, NEW_POST, ctx, outbox)
    pend = _pending_rows(uid)[0][0]
    edit = _tap(uid, f"paste:capno:{pend}", ctx, outbox)
    assert edit["text"].startswith("Dạ, em giữ nguyên 5 bài cũ và chưa lưu bài mới (")
    assert edit["text"].endswith("rồi dán lại bài mới cho em nhé.")
    assert _live_ids(uid) == ids and not _pending_rows(uid)


def test_tapping_an_answered_question_again_says_it_is_gone(tmp_path, monkeypatch):
    uid = 885012
    ctx, outbox, ids = _setup(tmp_path, monkeypatch, "c7", uid)
    _paste(uid, NEW_POST, ctx, outbox)
    pend = _pending_rows(uid)[0][0]
    _tap(uid, f"paste:capno:{pend}", ctx, outbox)
    edit = _tap(uid, f"paste:capyes:{pend}", ctx, outbox)
    assert "hết hạn" in edit["text"]
    assert _live_ids(uid) == ids


# ---------------------------------------------------------------- expiry (10 minutes)
def test_unanswered_question_expires_after_ten_minutes_silently(tmp_path, monkeypatch):
    uid = 885020
    ctx, outbox, ids = _setup(tmp_path, monkeypatch, "c8", uid)
    t0 = time.time()
    row, _ = db.create_paste_draft(uid, uid, NEW_POST, [], source="text", now=t0)
    assert paste_drafts.is_cap_pending(row)
    assert paste_drafts.CAP_PENDING_TTL == 600
    # never visible as a kept post, even before expiry
    assert row["id"] not in _live_ids(uid)
    later = t0 + 601
    assert paste_drafts.resolve_cap_pending(uid, row["id"], True, now=later) is None
    assert paste_drafts.get_paste_draft(row["id"], broker_id=uid, now=later) is None
    assert all(r["id"] != row["id"] for r in paste_drafts.expired_for_digest(uid, now=later + 10 ** 7))
    assert _live_ids(uid) == ids


def test_pending_post_is_not_counted_as_a_kept_post(tmp_path, monkeypatch):
    uid = 885021
    ctx, outbox, ids = _setup(tmp_path, monkeypatch, "c9", uid, fill=4)
    row, _ = db.create_paste_draft(uid, uid, NEW_POST, [], source="text")
    assert not paste_drafts.is_cap_pending(row), "mới 4 bài thì bài thứ 5 giữ bình thường"
    assert len(_live_ids(uid)) == 5


def test_two_unanswered_questions_both_stay_and_each_works(tmp_path, monkeypatch):
    """A newer post must not erase the earlier one that is still waiting for its answer."""
    uid = 885030
    ctx, outbox, ids = _setup(tmp_path, monkeypatch, "c10", uid)
    _paste(uid, NEW_POST, ctx, outbox)
    _paste(uid, "Cho thuê căn 1PN Mỹ An giá 9tr, 40m2, liên hệ 0905123488", ctx, outbox)
    pend = [r[0] for r in _pending_rows(uid)]
    assert len(pend) == 2 and _live_ids(uid) == ids
    for pid in pend:
        _tap(uid, f"paste:capyes:{pid}", ctx, outbox)
    live = _live_ids(uid)
    assert len(live) == 5 and all(pid in live for pid in pend)
    assert ids[0] not in live and ids[1] not in live
