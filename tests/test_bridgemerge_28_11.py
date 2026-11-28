"""BRIDGEMERGE 28/11 (Khanh duyệt popup): mỗi bài cầu tối đa 3 tin bot vào chat Telegram.

Đo 28/11 (bridge_load don10 zalo): bài thứ 2+ khi thẻ trước còn mở ra 4 tin: album đăng lại,
"Đã nhận ảnh…", câu "Em đã lưu nháp… xác nhận tin trước xong" và thẻ đang chờ gửi lại (Q1
BRIDGEACK 25/11: qua cầu phải gửi lại thẻ vì Zalo không cuộn lên bấm được). Gộp: câu báo hàng
chờ nằm ở đầu thẻ gửi lại, một tin thay hai. Trên Telegram (không cầu) giữ nguyên câu báo riêng.
"""
from db import bridge as bridge_db
from test_channelq_27_11 import TG_POST, TG_POST2, ZL_POST, ZL_POST2, _Base, _ids

QUEUED = "xác nhận tin trước xong"


def _datas(m):
    kb = m.get("markup")
    rows = getattr(kb, "inline_keyboard", None) or []
    return [getattr(b, "callback_data", None) for row in rows for b in row]


class TestQueuedNoteFoldedIntoCard(_Base):
    async def _second(self, channel, first_post, second_post):
        uid = self.broker()
        if channel != "telegram":
            bridge_db.open_session(uid, channel)
        await self.post(uid, "p1", first_post, channel)
        first_id, _ = _ids(self.ctx(uid).user_data, channel)
        mark = len(self.outbox)
        await self.post(uid, "p2", second_post, channel)
        self.assertEqual(len(_ids(self.ctx(uid).user_data, channel)[1]), 1, "bài 2 vào hàng chờ")
        return first_id, self.outbox[mark:]

    async def test_zalo_queued_post_sends_one_card_with_the_note(self):
        first_id, out = await self._second("zalo", ZL_POST, ZL_POST2)
        notes = [m for m in out if QUEUED in (m.get("text") or "")]
        cards = [m for m in out if f"cfm:save:{first_id}" in _datas(m)]
        self.assertEqual(len(cards), 1, "thẻ đang chờ gửi lại qua cầu đúng một lần")
        self.assertEqual(notes, cards, [m.get("text") for m in out])

    async def test_telegram_queued_post_keeps_its_own_note_and_no_resend(self):
        first_id, out = await self._second("telegram", TG_POST, TG_POST2)
        notes = [m for m in out if QUEUED in (m.get("text") or "")]
        self.assertEqual(len(notes), 1)
        self.assertFalse(any(f"cfm:save:{first_id}" in _datas(m) for m in out))
