"""Khoá hai nhánh sửa giá theo quyết định Khanh 5/11."""

import sys
from pathlib import Path


_INTAKE2 = Path(__file__).resolve().parents[1] / "intake2"
if str(_INTAKE2) not in sys.path:
    sys.path.insert(0, str(_INTAKE2))

from test_intake2 import A_PRICE, IntakeCase, db  # noqa: E402


class TestTrialfixR6CorrectionIntent(IntakeCase):
    async def test_paste_fix_button_writes_conflicting_price_without_asking(self):
        uid = self.broker()
        listing_id = await self.summary_waiting(uid)
        mark = len(self.outbox)

        await self.text(uid, "Cần thuê 2PN Sơn Trà 10tr")
        fixes = [data for data in self.data_since(mark)
                 if data.startswith("paste:fix:")]
        self.assertEqual(len(fixes), 1)

        callback_mark = len(self.outbox)
        await self.cb(uid, fixes[0])
        await self.drain()

        self.assertEqual(
            db.get_listing(listing_id)["parsed"]["price_vnd"], 10_000_000.0)
        callbacks = self.data_since(callback_mark)
        self.assertFalse(any(
            data.startswith("paste:conflict-") for data in callbacks))

    async def test_conflicting_price_without_paste_fix_button_still_asks(self):
        uid = self.broker()
        listing_id = await self.summary_waiting(uid)
        mark = len(self.outbox)

        await self.text(uid, "giá 13tr")

        self.assertEqual(
            db.get_listing(listing_id)["parsed"]["price_vnd"], A_PRICE)
        # feat_intake.py:_send_supplement_result is the public conflict template.
        # BWFIX G 28/11: câu hỏi nói rõ giá cũ → giá mới.
        self.assertRegex(
            self.outbox[mark:][-1]["text"],
            r"^Giá thuê trên thẻ đang là \S+, tin mới ghi \S+ \(\S+ → \S+\)\. Bạn muốn Đổi hay Giữ ạ\?$")
        callbacks = self.data_since(mark)
        self.assertTrue(any(
            data.startswith("paste:conflict-change:")
            for data in callbacks))
        self.assertTrue(any(
            data.startswith("paste:conflict-keep:")
            for data in callbacks))
