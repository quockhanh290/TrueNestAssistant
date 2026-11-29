"""ACCEPTANCE FILE: FIX5b quyết định 3 (Khanh 29/11) — chữ tới SAU ảnh không chữ khi thẻ tóm tắt đang chờ.

Màn môi giới: thẻ tóm tắt 2PN Võ Nguyên Giáp 14tr đang chờ xác nhận, có bài chữ chờ ảnh (từ 2 căn trở lên, nên ảnh
không chữ được giữ im 5 phút). Môi giới gửi một ảnh không chữ, rồi gõ một dòng chữ:
- Chữ có giá VÀ có đường/toà KHÁC thẻ ("Studio Nguyễn Văn Thoại 6,5tr") = bài mới của ảnh đó: thành một căn mới có ảnh,
  không hỏi ghép, không hỏi Đổi/Giữ; giá của thẻ giữ 14tr.
- Chữ chỉ có giá ("giá 8tr") = sửa thẻ như cũ (SEC-R20 20/11): không tạo căn mới, bot hỏi Đổi/Giữ cho giá của thẻ
  (luật c2 TRIALFIX2), bấm Đổi thì thẻ thành 8tr; ảnh vẫn được giữ, chưa vào căn nào.
Luật code: db/listing_rules.photo_first_text_is_post.

Run: LISTING_AI=0 python -m pytest tests/acceptance/fix5b -q
"""
import os
import sys
import unittest

os.environ["LISTING_AI"] = "0"
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
for p in (os.path.join(ROOT, "tests"), ROOT):
    if p not in sys.path:
        sys.path.insert(0, p)

import db  # noqa: E402
from intake import feat_intake  # noqa: E402
import test_fix5_photo_then_text_29_11 as fix5  # noqa: E402  (module import: its class is not collected here)

ASK = "muốn ghép ảnh này vào"
CARD_POST = ("Cho thuê căn hộ 2PN đường Võ Nguyên Giáp, Sơn Trà, 70m2, full nội thất, giá 14tr/tháng, cọc 1 tháng.\n"
             "Liên hệ: 0905123456")
KEPT = ["Cho thuê căn hộ 1PN Phạm Văn Đồng, Sơn Trà, 9tr/tháng, cọc 1 tháng",
        "Cho thuê studio đường Hà Bổng, Sơn Trà, 6tr/tháng, full nội thất"]
NEW_POST = "Studio Nguyễn Văn Thoại 6,5tr"
PRICE_ONLY = "giá 8tr"


class TextAfterQuietPhotoTest(fix5.Fix5PhotoThenTextTest):
    async def screen(self, uid):
        """Card 2PN VNG 14tr waiting + two kept text posts, then a photo without text (held quietly)."""
        await self.private_photo(uid, "card0", caption=CARD_POST)
        await self.finish(uid)
        cfm = self.ctx(uid).user_data.get("confirming")
        self.assertIsNotNone(cfm, "điều kiện thử sai: không có thẻ tóm tắt %r" % self.said(uid))
        card_id = cfm["listing_id"]
        self.assertEqual(db.get_listing(card_id)["parsed"]["price_vnd"], 14_000_000)
        old = fix5.time.time() - 3600
        for i, t in enumerate(KEPT):
            db.keep_buffer(uid, uid, [t], [], now=old + i)
        before = {r["id"] for r in db.list_broker_listings(uid, limit=50)}
        mark = len(self.outbox)
        await self.private_photo(uid, "p1")
        self.assertEqual((feat_intake._quiet_photos.get(uid) or {}).get("photos"), ["p1"],
                         "ảnh không chữ không được giữ im")
        return card_id, before, mark

    def since(self, mark):
        return self.outbox[mark:]

    def callbacks(self, mark):
        return [b.callback_data or "" for m in self.since(mark)
                for row in (getattr(m.get("markup"), "inline_keyboard", None) or []) for b in row]

    def texts(self, mark):
        return [m.get("text") or "" for m in self.since(mark)]

    async def test_other_street_with_price_is_a_new_post_and_card_keeps_14tr(self):
        uid = self.broker(phone="0905123456")
        card_id, before, mark = await self.screen(uid)
        await self.private_text(uid, NEW_POST)
        said = self.texts(mark)
        self.assertFalse(any(ASK in t for t in said), "hỏi ghép ảnh: %r" % said)
        self.assertFalse(any(d.startswith("paste:conflict-") for d in self.callbacks(mark)),
                         "đọc nhầm là sửa giá thẻ: %r" % said)
        self.assertFalse(any("Đổi hay Giữ" in t for t in said), said)
        new = [db.get_listing(r["id"]) for r in db.list_broker_listings(uid, limit=50) if r["id"] not in before]
        self.assertEqual(len(new), 1, "phải có đúng một căn mới: %r" % said)
        self.assertIn("Nguyễn Văn Thoại", new[0].get("raw_text") or "")
        self.assertEqual(new[0]["photo_file_ids"], ["p1"])
        self.assertEqual(new[0]["parsed"].get("price_vnd"), 6_500_000)
        card = db.get_listing(card_id)
        self.assertEqual(card["parsed"]["price_vnd"], 14_000_000, "giá thẻ bị đổi")
        self.assertNotIn("p1", card["photo_file_ids"] or [])
        self.assertNotIn(uid, feat_intake._quiet_photos, "ảnh vẫn bị giữ sau khi có bài")

    async def test_price_only_is_an_edit_of_the_card(self):
        uid = self.broker(phone="0905123456")
        card_id, before, mark = await self.screen(uid)
        await self.private_text(uid, PRICE_ONLY)
        said = self.texts(mark)
        self.assertFalse(any(ASK in t for t in said), "hỏi ghép ảnh: %r" % said)
        after = {r["id"] for r in db.list_broker_listings(uid, limit=50)}
        self.assertEqual(after, before, "chữ chỉ có giá mà tạo căn mới: %r" % said)
        # The card's c2 rule (TRIALFIX2 4/11): a different price on the open card is asked Đổi/Giữ, not written yet.
        self.assertEqual(db.get_listing(card_id)["parsed"]["price_vnd"], 14_000_000)
        change = [d for d in self.callbacks(mark) if d.startswith("paste:conflict-change:")]
        self.assertEqual(len(change), 1, "không hỏi Đổi/Giữ cho thẻ: %r" % said)
        self.assertTrue(any("14tr" in t and "8tr" in t for t in said), said)
        await self.cb(uid, change[0])
        self.assertEqual(db.get_listing(card_id)["parsed"]["price_vnd"], 8_000_000, "bấm Đổi mà thẻ không sang 8tr")
        self.assertEqual({r["id"] for r in db.list_broker_listings(uid, limit=50)}, before)
        self.assertEqual((feat_intake._quiet_photos.get(uid) or {}).get("photos"), ["p1"],
                         "ảnh phải còn được giữ (chưa có bài của ảnh)")
        for rid in after:
            self.assertNotIn("p1", db.get_listing(rid)["photo_file_ids"] or [])


for _name in [n for n in dir(fix5.Fix5PhotoThenTextTest) if n.startswith("test_")]:
    if _name not in TextAfterQuietPhotoTest.__dict__:
        setattr(TextAfterQuietPhotoTest, _name, None)


if __name__ == "__main__":
    unittest.main()
