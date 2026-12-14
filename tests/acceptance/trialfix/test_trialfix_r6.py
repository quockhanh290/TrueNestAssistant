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

    async def test_conflicting_price_on_pending_card_is_written_without_asking(self):
        # FIXEDIT 13/12 (Khanh «Đổi luôn»): thẻ đang chờ lưu nên «giá 13tr» đổi ngay, không hỏi Đổi/Giữ
        # (câu hỏi đó chỉ còn cho căn đã lưu, tests/test_fixedit_13_12.py). Thay ca 5/11 «vẫn hỏi».
        uid = self.broker()
        listing_id = await self.summary_waiting(uid)
        mark = len(self.outbox)

        await self.text(uid, "giá 13tr")

        self.assertEqual(
            db.get_listing(listing_id)["parsed"]["price_vnd"], 13_000_000)
        self.assertTrue(self.outbox[mark:][-1]["text"].startswith("Em cập nhật rồi nhé ✓"))
        callbacks = self.data_since(mark)
        self.assertFalse(any(
            data.startswith("paste:conflict-") for data in callbacks))
