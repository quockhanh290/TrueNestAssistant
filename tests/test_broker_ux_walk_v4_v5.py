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


# ---- V5b (staging 17/11): dán lại bài đang giữ nhưng SỬA VÀI CHỮ vẫn là bài đó ----
EDIT_A = ("Cho thuê căn hộ 2 phòng ngủ 2 phòng tắm, hồ bơi, sân thượng, full nội thất, "
          "25tr/tháng. Liên hệ 0905123456 Zalo.")
EDIT_B = ("Cho thuê ngay căn hộ 2PN 2WC, hồ bơi, tầng thượng, full nội thất, "
          "25tr/tháng. Liên hệ 0905123456 Zalo/WhatsApp.")


def _fresh(tmp_path, monkeypatch, name, uid):
    monkeypatch.setattr(config, "DB_PATH", str(tmp_path / f"{name}.sqlite"))
    db.init_db()
    db.get_or_create_broker(uid, name, "Anh " + name)
    db.update_broker(uid, pronoun="anh")
    outbox = []
    return MockContext(outbox), outbox


def test_v5b_repasting_with_a_few_words_changed_is_still_the_held_post(tmp_path, monkeypatch):
    uid = 884010
    ctx, outbox = _fresh(tmp_path, monkeypatch, "v5c", uid)
    _paste_once(uid, EDIT_A, ctx, outbox)
    assert len(db.list_paste_drafts(uid)) == 1
    _paste_once(uid, EDIT_B, ctx, outbox)
    assert len(db.list_paste_drafts(uid)) == 1, "sửa vài chữ không được tạo bài giữ thứ hai"
    assert ctx.bot.edits[-1][0].startswith("Bài này em đang giữ rồi:"), ctx.bot.edits[-1][0]


def test_v5b_other_floor_or_price_is_a_different_post(tmp_path, monkeypatch):
    uid = 884011
    ctx, outbox = _fresh(tmp_path, monkeypatch, "v5d", uid)
    _paste_once(uid, "Cho thuê 1PN Võ Như Hưng tầng 2, 13,5tr, 0368278468", ctx, outbox)
    _paste_once(uid, "Cho thuê 1PN Võ Như Hưng tầng 9, 13,5tr, 0368278468", ctx, outbox)
    assert len(db.list_paste_drafts(uid)) == 2          # khác tầng = căn khác
    _paste_once(uid, EDIT_A, ctx, outbox)
    _paste_once(uid, EDIT_A.replace("25tr", "27tr"), ctx, outbox)
    assert len(db.list_paste_drafts(uid)) == 4          # khác giá = bài khác
