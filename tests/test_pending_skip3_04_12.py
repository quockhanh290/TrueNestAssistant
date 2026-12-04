"""PENDSKIP lượt 3 (Khanh duyệt 04/12, popup sau lượt 2).

(1) Dòng C14 «còn hỏi: …» dùng TÊN NGẮN (bảng 12 trường vi + en, duyệt nguyên văn); trường ngoài bảng giữ nhãn dài.
(2) Trả lời gõ cho câu hỏi lại C1: gõ ngay sau C1, hoặc trích dẫn (reply) tin C1 -> giá/trường vào CĂN CŨ, không vào
    bài mới. Cả hai thứ tự: gõ trước khi lưu thẻ bài mới; và sau khi lưu thẻ bài mới (khi đó «12tr» không được thành
    câu trả lời câu hỏi kế của bài mới). Telegram và cầu Zalo/WA (cùng đường bot.on_text).
"""
from contextlib import closing
from types import SimpleNamespace

import bot
import db
from intake import feat_intake, pending_ask
from test_flows import MockUpdate
from test_pending_skip_04_12 import POST_B, _Base, _age_asks, _asks

SHORT_VI = {"price_vnd": "giá", "primary_phone": "SĐT", "district": "quận", "photos": "ảnh",
            "bedrooms": "phòng ngủ", "bathrooms": "phòng tắm", "property_type": "loại nhà",
            "furnishing": "nội thất", "available_from": "ngày trống", "min_lease_months": "thời hạn thuê",
            "deposit_months": "tiền cọc", "pet_policy": "thú cưng"}
SHORT_EN = {"price_vnd": "price", "primary_phone": "phone", "district": "district", "photos": "photos",
            "bedrooms": "bedrooms", "bathrooms": "bathrooms", "property_type": "type",
            "furnishing": "furnishing", "available_from": "move-in date", "min_lease_months": "lease term",
            "deposit_months": "deposit", "pet_policy": "pets"}


def _price(listing_id):
    return ((db.get_listing(listing_id) or {}).get("parsed") or {}).get("price_vnd")


class TestShortNamesC14:
    def test_every_table_field_short_vi_en(self):
        for f in SHORT_VI:
            assert pending_ask.fields_text([f], "vi", short=True) == SHORT_VI[f]
            assert pending_ask.fields_text([f], "en", short=True) == SHORT_EN[f]

    def test_two_then_ellipsis_and_long_label_outside_table(self):
        assert pending_ask.fields_text(["district", "bathrooms"], "vi", short=True) == "quận, phòng tắm"
        assert pending_ask.fields_text(["district", "bathrooms", "price_vnd"], "vi", short=True) == "quận, phòng tắm…"
        assert pending_ask.fields_text(["area_m2"], "vi", short=True) == "diện tích"

    def test_c14_uses_short_names(self, monkeypatch):
        monkeypatch.setattr(pending_ask.book, "skipped_rows", lambda uid: [{
            "kind": "field", "ref_id": "tg:x", "question_text": "Quận nào ạ?", "skipped_at": 1_800_000_000,
            "detail": {"fields": ["district", "bathrooms"]}}])
        monkeypatch.setattr(pending_ask.db, "get_listing", lambda lid: {"id": lid})
        monkeypatch.setattr(pending_ask.listing_rules, "critical_missing_fields",
                            lambda listing, **kw: ["district", "bathrooms"])
        assert pending_ask.canxem_marks(1)["tg:x"]["sub"] == "còn hỏi: quận, phòng tắm"


class _Typed(_Base):
    async def _c1_for_price(self, channel="telegram"):
        uid = self.ready_broker()
        old = self.listing(uid, status="pending_info", price_vnd=None)["id"]
        await feat_intake._ask_missing(uid, uid, old, "price_vnd", self.ctx(uid), [])
        _age_asks(uid)
        if channel != "telegram":   # the question was asked on that channel (the reask stays on its channel)
            with closing(db.connect()) as conn:
                conn.execute("UPDATE pending_asks SET channel=? WHERE broker_id=?", (channel, uid))
                conn.commit()
        start = len(self.outbox)
        await self.post(uid, POST_B, "mB", channel)
        self.assertIsNotNone(self.card_index(start))
        self.assertEqual(len(self.reasks(start)), 1, [m["text"] for m in self.outbox[start:]])
        return uid, old, start

    async def _typed_before_save(self, channel):
        uid, old, start = await self._c1_for_price(channel)
        s2 = len(self.outbox)
        await self.type_text(uid, "12tr", channel)
        said = [m.get("text") or "" for m in self.outbox[s2:]]
        self.assertEqual(_price(old), 12_000_000, said)
        self.assertFalse(any("Đổi hay Giữ" in t for t in said), "12tr is not a price change of the new post")

    async def test_typed_right_after_c1_goes_to_old_home_telegram(self):
        await self._typed_before_save("telegram")

    async def test_typed_right_after_c1_goes_to_old_home_zalo(self):
        await self._typed_before_save("zalo")

    async def test_typed_right_after_c1_goes_to_old_home_whatsapp(self):
        await self._typed_before_save("whatsapp")

    async def test_typed_after_saving_new_card_goes_to_old_home(self):
        uid, old, start = await self._c1_for_price()
        await self.save_card(uid, start)
        nxt = (self.ctx(uid).user_data.get("awaiting") or {})
        self.assertTrue(nxt and nxt.get("listing_id") != old, f"setup: the new post asks its own question: {nxt}")
        s2 = len(self.outbox)
        await self.type_text(uid, "12tr")
        said = [m.get("text") or "" for m in self.outbox[s2:]]
        self.assertEqual(_price(old), 12_000_000, said)
        self.assertFalse(any("giúp em nhé?" in t for t in said), f"12tr is not the new post's answer: {said}")
        # the new post's question is still waiting for its own answer
        self.assertEqual((self.ctx(uid).user_data.get("awaiting") or {}).get("listing_id"), nxt["listing_id"])

    async def test_reply_quoting_c1_goes_to_old_home(self):
        uid, old, start = await self._c1_for_price()
        await self.save_card(uid, start)
        nxt = dict(self.ctx(uid).user_data.get("awaiting") or {})
        # first typed text answers the new post (not a price) -> it goes there
        first = {"bathrooms": "2", "bedrooms": "2", "pet_policy": "Không"}.get(nxt.get("field"))
        self.assertIsNotNone(first, f"setup: unexpected question of the new post {nxt}")
        await self.type_text(uid, first)
        self.assertFalse(_price(old))
        row = [a for a in _asks(uid) if a["ref_id"] == old][0]
        msg = self._msg(uid, text="12tr")
        msg.reply_to_message = SimpleNamespace(message_id=row["asked_msg_id"], text="C1",
                                               from_user=SimpleNamespace(is_bot=True, id=0))
        s2 = len(self.outbox)
        await self._run(bot.on_text, MockUpdate(message=msg), uid, "telegram")
        self.assertEqual(_price(old), 12_000_000, [m.get("text") for m in self.outbox[s2:]])

    async def test_new_post_right_after_c1_is_still_a_new_post(self):
        uid, old, start = await self._c1_for_price()
        await self.type_text(uid, "CHO THUÊ CĂN HỘ 2PN đường Trần Phú, quận Hải Châu, Đà Nẵng\n"
                                  "Giá 11 triệu/tháng, 2 phòng ngủ 2 phòng tắm, full nội thất, căn hộ, LH 0905123456")
        self.assertFalse(_price(old), "a whole post is not the old home's price")
