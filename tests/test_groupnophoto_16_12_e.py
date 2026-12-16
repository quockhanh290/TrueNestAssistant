"""GROUPNOPHOTO 16/12 the later photo is a picture of the first post.  Pins today's behaviour (waiting for Khanh's decision), see test_groupnophoto_16_12.py."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_groupnophoto_16_12 import (NoPhotoBase, BLD, BLD_1WORD, BLD_PRICE, NOBLD, NOBLD_PRICE)  # noqa: E402


class GroupNoPhotoSamePictureTest(NoPhotoBase):
    async def test_e_same_picture_later_is_still_one_question(self):
        # NOPHOTODUP 16/12: the question now comes with the text-only repost (before: from the PHOTO tier when the
        # kept draft got its picture).  A later picture of the first post joins the held post: still one question.
        self.pin_asks_once(await self.case(BLD, BLD_PRICE, later_photo="f-1-z"))
