"""NOPHOTODUP 16/12: a text-only post with another number of bedrooms is another home: no question."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_groupnophoto_16_12 import NoPhotoBase, BLD  # noqa: E402
import groupdup_env_16_12 as env  # noqa: E402


class GroupNoPhotoOtherBedroomsTest(NoPhotoBase):
    async def test_g_other_bedrooms_is_not_asked(self):
        uid = self.broker(phone="0905123456")
        await self.first_album(uid, BLD, True)
        n0 = len(self.outbox)
        await self.post_text(uid, BLD.replace("2PN", "3PN"), env.G2, "Nhom 2")
        self.assertEqual(self.holds_of(uid), [])
        self.assertEqual([m for m in self.outbox[n0:] if "có vẻ giống" in (m["text"] or "")], [])
