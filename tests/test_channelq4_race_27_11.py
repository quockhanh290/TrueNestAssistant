"""BRIDGELOAD tron 100 (điều phối 27/11): KeyError 'confirming' ở _process_buffer.

Bài mới vào hàng chờ sau thẻ đang mở; trong lúc bot đang gửi câu "em hiện tin này tiếp" (await),
một việc khác của cùng người xoá thẻ đang mở (không đẩy hàng chờ). Trước đây đọc
ctx.user_data[confirming]["listing_id"] -> KeyError, bài bị bỏ. Nay bài đi đường thường: ra thẻ.
"""
from core import confirm_channel as cc
from test_channelq_27_11 import TG_POST, TG_POST2, ZL_POST, ZL_POST2, _Base, _ids


class TestCardClosedWhileQueueing(_Base):
    async def _race(self, channel, first, second):
        uid = self.broker()
        await self.post(uid, "a1", first, channel)
        first_id, queue = _ids(self.ctx(uid).user_data, channel)
        self.assertIsNotNone(first_id, "tiền đề: thẻ đầu đang mở")
        self.assertEqual(queue, [])

        bot = self.ctx(uid).bot
        real_send = bot.send_message

        async def send_and_close(chat_id, text, *a, **kw):
            res = await real_send(chat_id, text, *a, **kw)
            if "xác nhận tin trước xong" in str(text):
                # việc khác của cùng người (huỷ / đóng thẻ) chen vào giữa các await
                with cc.scope(channel):
                    dict.pop(self.ctx(uid).user_data, cc.card_key(channel), None)
            return res

        bot.send_message = send_and_close
        await self.post(uid, "a2", second, channel)
        bot.send_message = real_send
        card_id, queue = _ids(self.ctx(uid).user_data, channel)
        self.assertIsNotNone(card_id, "bài thứ hai không bị bỏ: có thẻ")
        self.assertNotEqual(card_id, first_id, "thẻ đang mở là của bài thứ hai")
        self.assertEqual(queue, [], "bài thứ hai không còn kẹt trong hàng chờ")
        return uid

    async def test_telegram(self):
        await self._race("telegram", TG_POST, TG_POST2)

    async def test_zalo(self):
        await self._race("zalo", ZL_POST, ZL_POST2)
