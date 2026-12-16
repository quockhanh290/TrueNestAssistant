"""GROUPNOPHOTO 16/12 the later photo is a picture of the first post.  Pins today's behaviour (waiting for Khanh's decision), see test_groupnophoto_16_12.py."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_groupnophoto_16_12 import (NoPhotoBase, BLD, BLD_1WORD, BLD_PRICE, NOBLD, NOBLD_PRICE)  # noqa: E402


class GroupNoPhotoSamePictureTest(NoPhotoBase):
    async def test_e_same_picture_later_asks_when_the_second_listing_is_made(self):
        # contrast with a-d: the question comes from the PHOTO tier at the moment the kept draft gets its photo
        # (before any Luu), not from the text-only repost and not from Luu.
        out = await self.case(BLD, BLD_PRICE, later_photo="f-1-z")
        self.assertEqual((out["listings"], out["holds"], out["asked"]), (1, [], []), out)
        self.assertEqual(out["bot"], ["Em nhận bài của bạn rồi 📥 Em đang đọc..."], out)
        after = out["after_photo"]
        self.assertEqual((after["listings"], after["holds"]), (2, [("open", "duplicate")]), out)
        self.assertEqual(len(after["asked"]), 1, out)
        self.assertIn("Giá thuê: 12tr → 11tr", after["asked"][0])
        self.assertEqual(out["after_save"]["asked"], after["asked"], out)       # saving asks nothing more
