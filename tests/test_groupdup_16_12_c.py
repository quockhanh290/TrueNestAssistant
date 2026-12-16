"""DUPPREVIEW 16/12: no notifier registered (current behaviour) and whose stock a group post lands in.

Run: python -m pytest tests/test_groupdup_16_12_c.py -q
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import groupdup_env_16_12 as env  # noqa: E402
from groupdup_env_16_12 import POST_1WORD  # noqa: E402
from core import group_intake  # noqa: E402
from intake import review_queue  # noqa: E402


class GroupDupNoNotifierTest(env.GroupDupBase):
    register_notifier = False

    async def test_e_without_a_notifier_nothing_is_asked_and_nothing_breaks(self):
        # CURRENT behaviour, not a wish: review_queue.notice_and_notify returns at once when no
        # notifier is registered ("off: nothing is written"), so no hold and no message
        # (production registers the notifier in bot._post_init).
        self.assertIsNone(review_queue.get_duplicate_notifier())
        uid = self.broker(phone="0905123456")
        await self.two_posts(uid, POST_1WORD)
        self.assertEqual([r[1] for r in self.listings_of(uid)], ["submitted", "draft"])
        self.assertEqual(self.dup_questions(uid), [])
        self.assertEqual(self.holds_of(uid), [])


class GroupDupOwnerTest(env.GroupDupBase):
    async def test_f_group_post_belongs_to_the_poster_not_to_who_added_the_bot(self):
        adder = self.broker(phone="0905000001")
        poster = self.broker(phone="0905123456")
        group_intake._remember_group(adder, env.G1, "Nhom 1")      # the adder put the bot in group 1
        await self.two_posts(poster, env.POST_PRICE)
        self.assertEqual(len(self.listings_of(poster)), 2)
        self.assertEqual(self.listings_of(adder), [])
        self.assertEqual(self.holds_of(adder), [])
        self.assertEqual(self.sends_to(adder), [])
        self.assertEqual(len(self.dup_questions(poster)), 1)
