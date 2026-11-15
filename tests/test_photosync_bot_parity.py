"""Telegram upload callbacks retain the entry identity created for the file."""
import unittest

import db
from intake import feat_intake
from media import listing_photos
from test_flows import LinhFlowTest


class TestPhotoSyncUploadCallback(LinhFlowTest):
    async def test_upload_callback_fills_url_on_the_same_entry_id(self):
        uid = self.broker(phone="0905123456")
        listing = self.listing(uid)
        entries = listing_photos.add_entry([], telegram_file_id="tg-upload")
        entry_id = entries[0]["id"]
        db.update_listing(listing["id"], photos=entries)

        class _Uploads:
            R2_ENABLED = False

            async def upload_listing_photos(self, listing_id, file_ids, token, store):
                store(listing_id, "https://images.example/upload.jpg", "d" * 16, "p" * 16)
                return [("https://images.example/upload.jpg", "d" * 16, "p" * 16)]

        await feat_intake._upload_photos_and_check_dups(
            _Uploads(), listing["id"], ["tg-upload"], "token", uid, uid,
            self.ctx(uid), "anh", entry_ids=[entry_id])

        saved = db.get_listing(listing["id"])["photos"]
        self.assertEqual(saved, [{"id": entry_id, "telegram_file_id": "tg-upload",
                                  "web_url": "https://images.example/upload.jpg"}])
