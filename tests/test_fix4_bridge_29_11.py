"""FIX4 lỗi 2 (thử thật 29/11): câu trả lời / câu trích trên cầu Zalo và WhatsApp hiện nguyên chữ nội bộ
"bridge callback".  Tin giả của handle_bridge_answer mang chữ đó làm nội dung tin câu hỏi; các nút sửa tin cũ
(q.edit_message_text(q.message.text + "Đã chọn: …")) chép nó vào tin, rồi cầu gửi tin sửa sang Zalo/WA.
Đúng: tin giả mang chữ thật của câu hỏi (bản đã gửi qua cầu, bỏ khối "Gõ số để chọn:").

Run: python -m pytest tests/test_fix4_bridge_29_11.py -q
"""
import asyncio
import types

import pytest

QUESTION = "Bài Căn hộ 2PN Sơn Trà đang chờ ảnh, chưa thành căn. Anh bỏ bài này nhé?"
ROW_TEXT = QUESTION + "\nGõ số để chọn:\n1️⃣ Bỏ bài này\n2️⃣ Giữ lại"


def _ctx():
    from telegram import Bot
    q = asyncio.Queue()
    return types.SimpleNamespace(bot=Bot("123456:FIX4"), application=types.SimpleNamespace(update_queue=q)), q


def _question(upd, kind):
    return upd.callback_query.message if kind == "callback" else upd.message.reply_to_message


@pytest.mark.parametrize("channel", ["zalo", "whatsapp"])
@pytest.mark.parametrize("kind", ["callback", "text"])
def test_fix4_loi2_bridge_answer_carries_the_real_question(monkeypatch, channel, kind):
    from intake import feat_bridge
    import db.bridge as bridge_db
    seen = []

    def latest_version(broker_id, ch, tg_message_id, **kw):
        seen.append((broker_id, ch, tg_message_id))
        if tg_message_id == 4242:
            return {"text": ROW_TEXT, "options": [], "tg_message_id": 4242}
        return None

    monkeypatch.setattr(bridge_db, "latest_version", latest_version)
    monkeypatch.setattr(bridge_db, "add_source", lambda *a, **k: None)
    ctx, q = _ctx()
    payload = {"broker_id": 9001, "channel": channel, "kind": kind, "tg_message_id": 4242,
               "data": "paste:rentdrop:abc", "text": "1"}
    asyncio.run(feat_bridge.handle_bridge_answer(ctx, payload))
    question = _question(q.get_nowait(), kind)
    assert "bridge" not in (question.text or "")
    assert question.text == QUESTION
    assert (9001, channel, 4242) in seen

    # Không tìm được câu hỏi: không còn chữ nội bộ nào.
    payload["tg_message_id"] = 77
    asyncio.run(feat_bridge.handle_bridge_answer(ctx, payload))
    question = _question(q.get_nowait(), kind)
    assert "bridge" not in (question.text or "")
