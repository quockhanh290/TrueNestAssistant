"""NOPHOTODUP 16/12: the broker answers "Vẫn tạo mới" (another home) to the text-only repost question: it is not asked again."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_groupnophoto_16_12 import NoPhotoBase, BLD, BLD_PRICE  # noqa: E402
import groupdup_env_16_12 as env  # noqa: E402


class GroupNoPhotoAnotherHomeTest(NoPhotoBase):
    def asks(self, uid):
        return [m for m in self.sends_to(uid) if "có vẻ giống tin" in (m["text"] or "")]

    async def test_f_another_home_answer_is_not_asked_again(self):
        uid = self.broker(phone="0905123456")
        await self.first_album(uid, BLD, True)
        await self.post_text(uid, BLD_PRICE, env.G2, "Nhom 2")
        self.assertEqual(len(self.asks(uid)), 1)
        token = env.sql("SELECT token FROM listing_duplicate_holds WHERE broker_id=?", (uid,))[0][0]
        await self.cb(uid, f"dup:save:{token}")
        await self.settle()
        await self.photo(uid, "f-4-a")           # a different picture finishes the kept post
        await self.settle()
        if uid in env.gi._buffers:
            await self.fire_flush(uid)
        await self.settle()
        cfm = self.ctx(uid).user_data.get("confirming")
        if cfm:
            await self.cb(uid, f"cfm:save:{cfm['listing_id']}")
            await self.settle()
        self.assertEqual(len(self.listings_of(uid)), 2)                      # the new home was made
        self.assertEqual(len(self.asks(uid)), 1, [m["text"][:50] for m in self.asks(uid)])   # still the one question
        self.assertEqual(self.dup_questions(uid), [])
        self.assertNotIn(("open", "duplicate"), self.holds_of(uid))
