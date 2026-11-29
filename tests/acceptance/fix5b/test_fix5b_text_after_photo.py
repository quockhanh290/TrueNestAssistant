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
        # FIX5c (Khanh 29/11, popup): the text was read as an edit of the card, so the held photo joins THAT card
        self.assertNotIn(uid, feat_intake._quiet_photos, "ảnh còn nằm trong giữ im")
        self.assertIn("p1", db.get_listing(card_id)["photo_file_ids"] or [])
        self.assertTrue(any(d.startswith("paste:unphoto:") for d in self.callbacks(mark)), "thiếu nút bỏ ảnh")


for _name in [n for n in dir(fix5.Fix5PhotoThenTextTest) if n.startswith("test_")]:
    if _name not in TextAfterQuietPhotoTest.__dict__:
        setattr(TextAfterQuietPhotoTest, _name, None)


if __name__ == "__main__":
    unittest.main()
