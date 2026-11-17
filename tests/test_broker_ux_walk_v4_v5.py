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
    assert markup.inline_keyboard[0][0].text == "Huỷ bài này"
    assert markup.inline_keyboard[0][0].callback_data == f"paste:cancel:{rows[0]['id']}"
