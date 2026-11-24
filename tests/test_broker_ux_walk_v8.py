"""V8 (đi thử 16/11): /huy hiện số tin chờ + nút hủy tất cả (có hỏi lại)."""
import asyncio

import db
from core import config


# ---- V8: /huy hiện số tin chờ + nút hủy tất cả (có hỏi lại, không tự xóa) ----
import db.paste_drafts as paste_drafts
from intake import feat_intake
from listings import feat_listings
from test_flows import MockCallbackQuery, MockChat, MockContext, MockMessage, MockUpdate, MockUser


def _setup_holds(tmp_path, monkeypatch, n):
    monkeypatch.setattr(config, "DB_PATH", str(tmp_path / "walk8.db"))
    db.init_db()
    uid = 7702
    db.get_or_create_broker(uid, "walker8", "Walker8")
    for i in range(n):
        paste_drafts.keep_buffer(uid, uid, [f"Cho thuê căn {i + 1}PN Hải Châu 10tr/tháng LH 090512345{i}"], [])
    return uid


def _cb(uid, data, outbox, ctx, message=None):
    message = message or MockMessage(outbox, MockChat(uid), MockUser(uid), text="x")
    q = MockCallbackQuery(outbox, data, MockUser(uid), message)
    asyncio.run(feat_intake.kept_paste_callback(MockUpdate(callback_query=q), ctx))
    return message


def test_huy_offers_cancel_all_but_deletes_nothing_until_confirmed(tmp_path, monkeypatch):
    uid = _setup_holds(tmp_path, monkeypatch, 3)
    outbox = []
    ctx = MockContext(outbox)
    msg = MockMessage(outbox, MockChat(uid), MockUser(uid), text="/huy")
    asyncio.run(feat_listings.cmd_cancel_addphoto(MockUpdate(message=msg), ctx))
    offer = [o for o in outbox if "tin chờ" in str(o.get("text")) and o.get("markup")]
    assert offer, outbox
    assert "Hủy tất cả 3 tin" in str(offer[-1]["markup"].inline_keyboard)
    # 17/11: the count is split by reason
    assert "Còn 3 tin chờ em đang giữ: 3 bài chờ ảnh." in offer[-1]["text"], offer[-1]["text"]
    n_before = len(feat_intake._cancellable_held(uid))
    assert n_before == 3
    # bấm "Hủy tất cả" chỉ hỏi lại: chưa xóa
    question = _cb(uid, "paste:cancelall:3", outbox, ctx)
    assert len(feat_intake._cancellable_held(uid)) == 3
    assert "Có, hủy 3 tin" in str(outbox[-1]["markup"].inline_keyboard)
    # "Giữ lại" không xóa
    _cb(uid, "paste:cancelallno:0", outbox, ctx, question)
    assert len(feat_intake._cancellable_held(uid)) == 3
    # "Giữ lại" đã trả lời câu cũ; mở câu hỏi mới rồi xác nhận mới xóa.
    question = _cb(uid, "paste:cancelall:3", outbox, ctx)
    _cb(uid, "paste:cancelallyes:3", outbox, ctx, question)
    assert feat_intake._cancellable_held(uid) == []
    assert "hủy 3 tin" in outbox[-1]["text"]


def test_huy_without_held_posts_shows_no_cancel_all_button(tmp_path, monkeypatch):
    uid = _setup_holds(tmp_path, monkeypatch, 0)
    outbox = []
    ctx = MockContext(outbox)
    msg = MockMessage(outbox, MockChat(uid), MockUser(uid), text="/huy")
    asyncio.run(feat_listings.cmd_cancel_addphoto(MockUpdate(message=msg), ctx))
    assert "Hủy tất cả" not in str(outbox)


def test_huy_group_quick_action_cancels_only_that_group(tmp_path, monkeypatch):
    uid = _setup_holds(tmp_path, monkeypatch, 2)
    db.hold_photos_for_choice(uid, ["pz1"])
    outbox = []
    ctx = MockContext(outbox)
    asyncio.run(feat_intake.offer_cancel_all_held(ctx, uid, uid))
    kb = str(outbox[-1]["markup"].inline_keyboard)
    assert "Hủy 2 bài chờ ảnh" in kb and "paste:cancelkind:hold" in kb and "Hủy tất cả 3 tin" in kb
    question = _cb(uid, "paste:cancelkind:hold", outbox, ctx)
    assert len(feat_intake._cancellable_held(uid)) == 3, "chỉ hỏi lại"
    _cb(uid, "paste:cancelkindyes:hold", outbox, ctx, question)
    left = feat_intake._cancellable_held(uid)
    assert [i["kind"] for i in left] == ["stray"] and "hủy 2 bài chờ ảnh" in outbox[-1]["text"]
