"""A lone video (not in an album), owner popup 07/11: like an album video,
its caption is a post of its own and the video is not stored. Before, the bot
answered "Em hiểu chữ và ảnh ạ" and the caption was lost."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(__file__))
import test_flows as tf  # noqa: E402  (sets BOT_DB_PATH, imports bot)
from test_flows import LinhFlowTest, MockUpdate  # noqa: E402

import bot  # noqa: E402
import db  # noqa: E402

POST = ("Cho thuê căn hộ 2PN Sơn Trà, full nội thất, view biển, "
        "giá 8tr/tháng, LH 0905123456")


class TestLoneVideo(LinhFlowTest):

    async def video(self, uid, caption=None):
        msg = self._msg(uid, caption=caption)
        msg.video = object()
        await bot.on_unsupported_message(MockUpdate(message=msg), self.ctx(uid))

    async def test_caption_of_a_lone_video_becomes_the_post(self):
        uid = self.broker(phone="0905123456")
        await self.video(uid, caption=POST)
        said = self.texts()
        self.assertFalse(any("Em hiểu chữ và ảnh" in t for t in said), said)
        self.assertEqual(sum("video em chưa lưu" in t for t in said), 1, said)
        await self.photo(uid, "p1")
        await self.fire_flush(uid)
        data = self.ctx(uid).user_data
        self.assertIn("confirming", data, self.texts())
        row = db.get_listing(data["confirming"]["listing_id"])
        self.assertEqual(row["parsed"].get("price_vnd"), 8_000_000)
        self.assertIn("p1", str(row.get("photo_file_ids")))

    async def test_lone_video_without_caption_asks_for_photos(self):
        uid = self.broker(phone="0905123456")
        await self.video(uid)
        said = self.texts()
        self.assertEqual(said[-1:], [bot.LONE_VIDEO_NOTE], said)
        self.assertNotIn(uid, tf._buffers)
        self.assertEqual(db.list_paste_drafts(uid), [])


if __name__ == "__main__":
    unittest.main()
