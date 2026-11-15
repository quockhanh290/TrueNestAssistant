import unittest
from unittest.mock import patch

from test_flows import LinhFlowTest

import db
from intake import feat_intake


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

        # feat_intake.py:252-256 and utils.py:796-866 — one collection path.
        self.assertEqual(len(self.texts()), 2)
        self.assertNotIn("đủ chưa", "\n".join(self.texts()))
        summary = self.last_text("send")
        self.assertIn("Cọc: 1 tháng", summary)
        self.assertIn("Thuê tối thiểu: 1 tháng", summary)
        btns = self.sent_buttons()
        self.assertTrue(any(d.startswith("cfm:save:") for _, d in btns),
                        f"no save button: {btns}")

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
