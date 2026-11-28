"""BRIDGELOAD tron 10 trên main f47cb707 (điều phối 27/11): một môi giới có nháp Telegram và nháp
Zalo/WA cùng lúc, mỗi nháp hỏi giá.
1. Câu hỏi của nháp Telegram bị chép sang Zalo/WA (luật Y: việc Telegram không chép).
2. Giá trả ở Zalo/WA lại ghi vào nháp Telegram (luật A: tách chặt theo kênh).
"""
import json

import db
from core import confirm_channel as cc
from db import bridge as bridge_db
from test_bridgeack_fix_25_11 import _StrictRelayBot
from test_channelq2_27_11 import _Base2 as _Base   # ChannelUserData như bot.main

TG_NOPRICE = "Cho thuê căn hộ 3PN Cẩm Lệ, full nội thất, có ban công, liên hệ 0905123456"
BR_NOPRICE = "Cho thuê nhà nguyên căn 2PN Sơn Trà, có sân, liên hệ 0905654321"


def _rows(uid, channel):
    out = []
    for r in bridge_db.pending_relays(channel):
        if r["broker_id"] == uid:
            r = dict(r)
            r["options"] = json.loads(r.get("options_json") or "[]")
            out.append(r)
    return out


class TestTwoOpenDraftsKeepTheirChannels(_Base):
    async def _setup(self, channel):
        uid = self.broker()
        db.update_broker(uid, pronoun="anh")
        self.ctx(uid).bot = _StrictRelayBot(self.outbox)
        bridge_db.open_session(uid, channel)
        await self.post(uid, "tg1", TG_NOPRICE, "telegram")
        await self.post(uid, "br1", BR_NOPRICE, channel)
        ud = self.ctx(uid).user_data
        tg_lid = (ud.get(cc.card_key("telegram")) or {}).get("listing_id")
        br_lid = (ud.get(cc.card_key(channel)) or {}).get("listing_id")
        assert tg_lid and br_lid and tg_lid != br_lid, (tg_lid, br_lid)
        return uid, tg_lid, br_lid

    async def _both_ask_price(self, channel, tg_tap_on_copy=False):
        uid, tg_lid, br_lid = await self._setup(channel)
        if tg_tap_on_copy:
            # bộ đo BRIDGELOAD bấm nút trên tin bot gửi cuối; đó là bản sao thẻ của nháp cầu
            copy_mid = next(r["tg_message_id"] for r in reversed(_rows(uid, channel))
                            if r["tg_message_id"] is not None)
            await self._tap_on(uid, f"cfm:save:{tg_lid}", copy_mid)
        else:
            await self.tap(uid, f"cfm:save:{tg_lid}", "telegram")
        await self.tap(uid, f"cfm:save:{br_lid}", channel)
        return uid, tg_lid, br_lid

    async def _tap_on(self, uid, data, mid):
        from test_flows import MockCallbackQuery, MockUpdate, MockUser
        import bot
        q = MockCallbackQuery(self.outbox, data, MockUser(uid), self._msg(uid))
        q.message.message_id = mid
        await self._run(bot.on_callback, MockUpdate(callback_query=q), uid)

    async def _check(self, channel, other, tg_tap_on_copy=False):
        uid, tg_lid, br_lid = await self._both_ask_price(channel, tg_tap_on_copy)
        rows = _rows(uid, channel)
        tg_title = "3PN"
        leaked = [r["text"][:80] for r in rows if tg_title in r["text"] and "Cẩm Lệ" in r["text"]]
        assert leaked == [], ("câu của nháp Telegram không sang " + channel, leaked)
        asks = [r for r in rows if "Giá thuê" in r["text"]]
        assert asks, ("câu hỏi giá của nháp " + channel + " tới " + channel,
                      [r["text"][:60] for r in rows])
        assert _rows(uid, other) == []
        # trả lời giá ở kênh cầu -> ghi vào nháp của kênh cầu
        await self.typed(uid, "10 triệu", channel)
        tg = db.get_listing(tg_lid) or {}
        br = db.get_listing(br_lid) or {}
        assert (br.get("parsed") or {}).get("price_vnd") == 10_000_000, br.get("parsed")
        assert not (tg.get("parsed") or {}).get("price_vnd"), ("nháp Telegram không nhận giá", tg.get("parsed"))
        # trả lời ở Telegram -> nháp Telegram
        await self.typed(uid, "15 triệu", "telegram")
        tg = db.get_listing(tg_lid) or {}
        assert (tg.get("parsed") or {}).get("price_vnd") == 15_000_000, tg.get("parsed")
        assert ((db.get_listing(br_lid) or {}).get("parsed") or {}).get("price_vnd") == 10_000_000

    async def test_zalo(self):
        await self._check("zalo", "whatsapp")

    async def test_whatsapp(self):
        await self._check("whatsapp", "zalo")

    async def test_zalo_telegram_save_tapped_on_a_zalo_copy(self):
        await self._check("zalo", "whatsapp", tg_tap_on_copy=True)

    async def test_whatsapp_telegram_save_tapped_on_a_whatsapp_copy(self):
        await self._check("whatsapp", "zalo", tg_tap_on_copy=True)
