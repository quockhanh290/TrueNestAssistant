"""DUPPREVIEW 16/12 (GROUPDUP2): a group post edited a little, same photos, sent to another group.

Locks the behaviour measured with real photos: a second draft, a held `duplicate` question and the
bot's "Tin vừa lưu có vẻ giống ..." message.  Run: python -m pytest tests/test_groupdup_16_12.py -q
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import groupdup_env_16_12 as env  # noqa: E402
from groupdup_env_16_12 import POST, POST_1WORD, POST_PRICE  # noqa: E402


class GroupDupQuestionTest(env.GroupDupBase):
    async def test_a_one_word_edit_same_photos_other_group_asks(self):
        # DUPWAIT 16/12: asked only once all 3 photo hashes are in, so the identical album + a
        # one-emoji edit is the same post (before: asked on 2 of 3 hashes as a plain duplicate).
        uid = self.broker(phone="0905123456")
        await self.two_posts(uid, POST_1WORD)
        rows = self.listings_of(uid)
        self.assertEqual([r[1] for r in rows], ["submitted", "draft"], rows)
        self.assertEqual(self.holds_of(uid), [("open", "duplicate")])   # the notice then words it as same post
        asked = [m["text"] or "" for m in self.sends_to(uid) if "giống hệt tin" in (m["text"] or "")]
        self.assertEqual(len(asked), 1, asked)

    async def test_b_price_edit_question_shows_the_price_line(self):
        uid = self.broker(phone="0905123456")
        await self.two_posts(uid, POST_PRICE)
        self.assertEqual([r[1] for r in self.listings_of(uid)], ["submitted", "draft"])
        self.assertEqual(self.holds_of(uid), [("open", "duplicate")])
        asked = self.dup_questions(uid)
        self.assertEqual(len(asked), 1, asked)
        self.assertIn("Giá thuê: 12tr → 11tr", asked[0])

    async def test_c_first_post_still_a_draft_holds_duplicate(self):
        uid = self.broker(phone="0905123456")
        await self.two_posts(uid, POST_1WORD, save_first=False)
        self.assertEqual([r[1] for r in self.listings_of(uid)], ["draft", "draft"])
        self.assertEqual(self.holds_of(uid), [("open", "duplicate")])
        asked = self.dup_questions(uid)
        self.assertEqual(len(asked), 1, asked)
        self.assertIn("tin nháp", asked[0])
