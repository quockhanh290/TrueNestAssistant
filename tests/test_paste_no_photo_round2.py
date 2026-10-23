import unittest
from unittest.mock import patch

from test_flows import LinhFlowTest

import db
import feat_intake


class TestPasteNoPhotoRound2(LinhFlowTest):
    async def test_photo_then_text_uses_one_collection_path(self):
        uid = self.broker(phone="0905123456")
        async def no_hint(*_args, **_kwargs):
            return None

        with patch.object(feat_intake, "maybe_send_hint_to_chat", no_hint):
            await self.photo(uid, "photo-1")
            await self.text(
                uid,
                "Cho thuê căn 2PN ở Sơn Trà, 12tr/tháng full nội thất 1 WC "
                "apartment available now thuê tối thiểu 1 tháng cọc 1 tháng "
                "pet allowed",
            )
            await self.fire_flush(uid)
            await self.cb(uid, "buf:done")

        # feat_intake.py:2012 — photo-only waiting reply.
        # feat_intake.py:265 — 1-text + 1-photo completion question.
        # feat_intake.py:303 — processing acknowledgement.
        # feat_intake.py:544 — confirmation summary.
        self.assertEqual(
            self.texts(),
            [
                "Em nhận 1 ảnh rồi! Đang đợi text mô tả... 📝\n(anh gửi trong 5s nhé, em chờ)",
                "Em nhận được 1 đoạn text + 1 ảnh rồi. Anh gửi đủ chưa ạ? 🤔",
                "Ok, em đang xử lý... ⏳",
                "Em tóm tắt lại tin này nhé:\n\n"
                "🏠 Loại: Căn hộ 2PN\n"
                "📍 Địa chỉ: Sơn Trà, căn 2PN\n"
                "💰 Giá: 12tr/tháng\n"
                "🛏️ Phòng ngủ: 2 | 🛁 Phòng tắm: 1\n"
                "🛋️ Nội thất: Full\n"
                "🐾 Pet: Cho phép\n"
                "📱 SĐT: 0905123456 (SĐT của anh)\n"
                "📅 Tình trạng: Còn trống\n"
                "📸 Ảnh: 1 ảnh\n\n"
                "✨ Anh có muốn thêm điểm nào để thu hút khách không?\n"
                "(vd: \"view siêu đẹp\", \"chủ dễ tính\", \"khu yên tĩnh\")\n"
                "Gõ thêm hoặc bấm nút bên dưới nhé 👇",
            ],
        )
        self.assertNotIn("Em đã nhận ảnh rồi", "\n".join(self.texts()))

    def test_should_keep_text_buffer_before_next_text_contract(self):
        # db/paste_drafts.py:161 — only text-only buffers split before text.
        self.assertTrue(db.should_keep_text_buffer_before_next_text(["text"], []))
        self.assertFalse(db.should_keep_text_buffer_before_next_text([], ["photo"]))
        self.assertFalse(db.should_keep_text_buffer_before_next_text(["text"], ["photo"]))
        self.assertFalse(
            db.should_keep_text_buffer_before_next_text(["text"], [], guided=True)
        )


if __name__ == "__main__":
    unittest.main()
