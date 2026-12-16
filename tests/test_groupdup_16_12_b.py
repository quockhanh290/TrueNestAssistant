"""DUPPREVIEW 16/12: the 10-minute same-post window (INTAKE2, unchanged) and whose stock a group post lands in.

Run: python -m pytest tests/test_groupdup_16_12_b.py -q
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import groupdup_env_16_12 as env  # noqa: E402
from groupdup_env_16_12 import POST, POST_1WORD  # noqa: E402


class GroupDupWindowTest(env.GroupDupBase):
    async def test_d_same_post_same_group_599s_is_blocked(self):
        uid = self.broker(phone="0905123456")
        await self.two_posts(uid, POST, save_first=False, same_group=True, seconds_apart=599)
        self.assertEqual(len(self.listings_of(uid)), 1)

    async def test_d_same_post_same_group_601s_makes_a_second_draft_and_same_post_hold(self):
        uid = self.broker(phone="0905123456")
        await self.two_posts(uid, POST, save_first=False, same_group=True, seconds_apart=601)
        self.assertEqual([r[1] for r in self.listings_of(uid)], ["draft", "draft"])
        self.assertEqual(self.holds_of(uid), [("open", "same_post")])
