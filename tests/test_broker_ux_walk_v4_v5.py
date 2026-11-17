import asyncio

import bot
import db
from core import config
from core.utils import _buffers
from intake import feat_intake
from test_flows import MockChat, MockContext, MockMessage, MockUpdate, MockUser


POST = "Cho thuê nhà 3PN Hòa Xuân giá 40tr, diện tích 120m2, liên hệ 0905123456"


def test_v4_text_only_receipt_becomes_the_kept_notice(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "DB_PATH", str(tmp_path / "v4.sqlite"))
    db.init_db()
    uid = 884001
    db.get_or_create_broker(uid, "v4", "Anh V4")
    db.update_broker(uid, pronoun="anh")
    outbox = []
    ctx = MockContext(outbox)
    msg = MockMessage(outbox, MockChat(uid), MockUser(uid), text=POST)

    async def go():
        await bot.on_text(MockUpdate(message=msg), ctx)
        buf = _buffers.pop(uid)
        await feat_intake._process_buffer(uid, buf, ctx)

    asyncio.run(go())

    # PROPOSAL V4: bot.py receipt is one short bubble before intake finishes.
    assert outbox == [{
        "kind": "reply", "text": "Em nhận bài của anh rồi 📥 Em đang đọc...",
        "markup": None,
    }]
    assert len(ctx.bot.edits) == 1
    final_text, chat_id, message_id = ctx.bot.edits[0]
    # PROPOSAL V4 / feat_intake._kept_notice: the same bubble ends as the kept notice.
    assert final_text.startswith(
        "Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhất 1 ảnh của căn")
    assert chat_id == uid
    assert message_id == msg.message_id
    rows = db.list_paste_drafts(uid)
    assert len(rows) == 1
    markup = feat_intake._kept_markup(rows[0])
    assert markup.inline_keyboard[0][0].text == "Hủy bài này"
    assert markup.inline_keyboard[0][0].callback_data == f"paste:cancel:{rows[0]['id']}"


# ---- V5: dán lại đúng bài đang giữ -> "đang giữ rồi", không tạo bài thứ hai ----
def _paste_once(uid, text, ctx, outbox):
    msg = MockMessage(outbox, MockChat(uid), MockUser(uid), text=text)

    async def go():
        await bot.on_text(MockUpdate(message=msg), ctx)
        buf = _buffers.pop(uid)
        await feat_intake._process_buffer(uid, buf, ctx)

    asyncio.run(go())


def test_v5_repeat_of_a_held_post_says_already_held_and_makes_no_second_draft(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "DB_PATH", str(tmp_path / "v5.sqlite"))
    db.init_db()
    uid = 884002
    db.get_or_create_broker(uid, "v5", "Anh V5")
    db.update_broker(uid, pronoun="anh")
    outbox = []
    ctx = MockContext(outbox)
    _paste_once(uid, POST, ctx, outbox)
    assert len(db.list_paste_drafts(uid)) == 1
    # lần hai: chỉ khác khoảng trắng/dấu câu
    _paste_once(uid, POST.replace(", ", " ,  ") + "  ", ctx, outbox)
    assert len(db.list_paste_drafts(uid)) == 1, "dán lại không được tạo bài thứ hai"
    last_edit = ctx.bot.edits[-1][0]
    assert last_edit.startswith("Bài này em đang giữ rồi:"), last_edit
    assert "Anh gửi ảnh là em lưu nhé." in last_edit


def test_v5_a_different_post_is_still_kept_as_a_new_draft(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "DB_PATH", str(tmp_path / "v5b.sqlite"))
    db.init_db()
    uid = 884003
    db.get_or_create_broker(uid, "v5b", "Anh V5b")
    db.update_broker(uid, pronoun="anh")
    outbox = []
    ctx = MockContext(outbox)
    _paste_once(uid, POST, ctx, outbox)
    _paste_once(uid, "Cho thuê căn 2PN An Hải Bắc giá 18tr, 60m2, liên hệ 0905123457", ctx, outbox)
    assert len(db.list_paste_drafts(uid)) == 2
    assert not ctx.bot.edits[-1][0].startswith("Bài này em đang giữ rồi")


def test_v4_real_flush_path_edits_the_receipt_instead_of_sending_a_second_message(tmp_path, monkeypatch):
    """Staging 17/11: text-only paste goes through _flush_after_inner (not _process_buffer); it sent a 2nd message."""
    monkeypatch.setattr(config, "DB_PATH", str(tmp_path / "v4real.sqlite"))
    db.init_db()
    uid = 884004
    db.get_or_create_broker(uid, "v4real", "Anh V4r")
    db.update_broker(uid, pronoun="anh")
    outbox = []
    ctx = MockContext(outbox)
    msg = MockMessage(outbox, MockChat(uid), MockUser(uid), text=POST)

    async def go():
        await bot.on_text(MockUpdate(message=msg), ctx)
        _buffers[uid]["deadline"] = 0
        await feat_intake._flush_after_inner(uid, ctx)

    asyncio.run(go())
    sent = [o for o in outbox if o.get("kind") != "reply"]
    assert [o["text"] for o in outbox if o.get("kind") == "reply"] == ["Em nhận bài của anh rồi 📥 Em đang đọc..."]
    assert not sent, f"không được gửi tin thứ hai: {sent}"
    assert len(ctx.bot.edits) == 1 and ctx.bot.edits[0][0].startswith("Em đã giữ bài của anh rồi")
