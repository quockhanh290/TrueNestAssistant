"""DUPWAIT 16/12: the duplicate question of an album waits until every photo has its hash.

Before: asked after each photo's store, so on 2 of 3 hashes it said "+1 ảnh mới" for three copies.
Run: python -m pytest tests/test_groupdup_16_12_d.py -q
"""
import os
import sys
from unittest.mock import patch

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import groupdup_env_16_12 as env  # noqa: E402
from groupdup_env_16_12 import POST_1WORD, POST_PRICE  # noqa: E402
import db  # noqa: E402
from media import photos as photos_mod  # noqa: E402
from media import photo_store  # noqa: E402


class GroupDupAlbumWaitTest(env.GroupDupBase):
    async def test_g0_identical_photos_and_text_is_one_same_post_question(self):
        # all 3 hashes in: the one-word edit is the SAME post ("không có gì mới để cập nhật"), asked once
        uid = self.broker(phone="0905123456")
        await self.two_posts(uid, POST_1WORD)
        asked = [m["text"] or "" for m in self.sends_to(uid) if "giống hệt tin" in (m["text"] or "")]
        self.assertEqual(len(asked), 1, asked)
        self.assertEqual(self.holds_of(uid), [("open", "duplicate")])   # the notice then words it as same post
        self.assertNotIn("ảnh mới", asked[0])

    async def test_g_identical_album_asks_once_with_zero_new_photos(self):
        uid = self.broker(phone="0905123456")
        await self.two_posts(uid, POST_PRICE)
        asked = self.dup_questions(uid)
        self.assertEqual(len(asked), 1, asked)
        self.assertEqual(self.holds_of(uid), [("open", "duplicate")])
        self.assertNotIn("+1 ảnh mới", asked[0])
        self.assertNotIn("+2 ảnh mới", asked[0])
        self.assertNotIn("ảnh mới", asked[0], asked[0])      # 3 copies: nothing new to add
        self.assertIn("3 ảnh đã có, bỏ qua", asked[0], asked[0])
