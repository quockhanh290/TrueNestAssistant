"""DUPWAIT 16/12 (part 2): update adds no duplicate photo; unhashable photo; the ceiling.

Before: asked after each photo's store, so on 2 of 3 hashes it said "+1 ảnh mới" for three copies.
Run: python -m pytest tests/test_groupdup_16_12_e.py -q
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


class GroupDupAlbumWait2Test(env.GroupDupBase):
    async def test_h_update_old_home_adds_no_duplicate_photo(self):
        from intake import review_queue
        uid = self.broker(phone="0905123456")
        first = await self.two_posts(uid, POST_PRICE)
        token = env.sql("SELECT token FROM listing_duplicate_holds WHERE broker_id=?", (uid,))[0][0]
        before = len(db.get_listing(first)["photos"])
        result = review_queue.dup_update(uid, token, first, source="bot")
        self.assertTrue(result.get("ok"), result)
        self.assertEqual(len(db.get_listing(first)["photos"]), before)

    async def test_i_unhashable_photo_still_asks_once(self):
        # photo 2 of the second album cannot be downloaded: it lands in photo_retry (settled),
        # so the question is asked once, on the photos that could be hashed.
        real = photos_mod._download_file

        def dl(fp, tok, *a, **k):
            if os.path.basename(fp) == "f-2-b.jpg":
                raise RuntimeError("download failed")
            return real(fp, tok, *a, **k)
        uid = self.broker(phone="0905123456")
        with patch.object(photos_mod, "_download_file", dl):
            await self.two_posts(uid, POST_1WORD)
        asked = self.dup_questions(uid)
        self.assertEqual(len(asked), 1, asked)
        self.assertEqual(self.holds_of(uid), [("open", "duplicate")])

    async def test_j_unsettled_photo_blocks_until_the_ceiling(self):
        row = {"id": "x", "created_at": 1000.0, "photos": [], "photo_hashes": {}, "photo_phashes": {}}
        with patch.object(photo_store.listing_photos, "list_entries",
                          lambda r: [{"id": "e1", "telegram_file_id": "f", "web_url": None}]):
            self.assertEqual(photo_store.photos_unsettled(row, now=1000 + 10), ["e1"])
            self.assertEqual(photo_store.photos_unsettled(row, now=1000 + photo_store.DUP_HASH_WAIT_SECONDS + 1), [])
