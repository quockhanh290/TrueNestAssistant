"""ADD PHOTO uses the same persisted-image path as the mini-app handoff."""
import asyncio
from unittest.mock import patch

import bot
import db
from intake import feat_intake
from listings import feat_listings
from listings import write_core
from test_flows import LinhFlowTest, MockUpdate


HASH = "0123456789abcdef"


class TestAddPhotoUpload(LinhFlowTest):
    async def asyncSetUp(self):
        await super().asyncSetUp()
        self.upload_calls = []

        async def fake_upload(listing_id, file_ids, token, store):
            self.upload_calls.append((listing_id, list(file_ids), token))
            done = []
            for file_id in file_ids:
                url = f"https://images.example/{file_id}.jpg"
                store(listing_id, url, HASH, HASH)
                done.append((url, HASH, HASH))
            return done

        self._upload_patch = patch("media.photos.upload_listing_photos", fake_upload)
        self._token_patch = patch.object(feat_listings.config, "BOT_TOKEN", "fake-token")
        self._upload_patch.start()
        self._token_patch.start()

    async def asyncTearDown(self):
        self._token_patch.stop()
        self._upload_patch.stop()
        await super().asyncTearDown()

    def pending_listing(self, uid):
        return write_core.submit_listing(uid, parsed={
            "price_vnd": 12_000_000, "district": "Sơn Trà",
            "primary_phone": "0905123456", "bedrooms": 2, "bathrooms": 1,
            "property_type": "apartment", "furnishing": "full",
            "available_from": "2026-10-20", "min_lease_months": 1,
            "deposit_months": 1, "pet_policy": "ask",
        }, source="webapp")["listing_id"]

    async def add_photos(self, uid, listing_id, file_ids):
        await self.cb(uid, f"addphoto:{listing_id}:0:s:a")
        for file_id in file_ids:
            await feat_listings._handle_add_photo(
                MockUpdate(message=self._msg(uid, photo_ids=[file_id])),
                self.ctx(uid), self.ctx(uid).user_data["adding_photos"],
                file_id, None)
        await feat_listings._commit_addphotos(uid, uid, self.ctx(uid))
        await self.drain()
        # CXDRAFT (3cf6812) put the duplicate check behind asyncio.to_thread, which a fixed
        # number of loop yields cannot wait for: await the background upload task itself.
        pending = [t for t in asyncio.all_tasks() if t is not asyncio.current_task()
                   and "_upload_photos_and_check_dups" in repr(t.get_coro())]
        if pending:
            await asyncio.wait(pending, timeout=10)

    async def test_existing_listing_uploads_only_new_files_and_checks_duplicates(self):
        """Red before: _commit_addphotos only persisted Telegram file ids, so no upload starts."""
        uid = self.broker(phone="0905123456")
        older = self.listing(uid, status="submitted")
        db.add_photo_hash(older["id"], "https://images.example/old.jpg", HASH, HASH)
        listing = self.listing(uid, status="submitted")
        old_file_ids = list(listing["photo_file_ids"])

        await self.add_photos(uid, listing["id"], ["new-1", "new-2"])

        self.assertEqual(self.upload_calls, [
            (listing["id"], ["new-1", "new-2"], "fake-token")])
        # The progress message is edited (not re-sent) with the final count.
        edits = self.ctx(uid).bot.edits
        self.assertEqual([e[0] for e in edits], ["✅ Đã up xong 2 ảnh."])
        self.assertEqual(edits[0][1], uid)
        stored = db.get_listing(listing["id"])
        self.assertEqual(stored["photo_file_ids"], old_file_ids + ["new-1", "new-2"])
        self.assertEqual(stored["photo_urls"], [
            "https://images.example/new-1.jpg", "https://images.example/new-2.jpg"])
        self.assertEqual(len(stored["photo_hashes"]), 2)
        # CXDRAFT 08/11: the question is a durable listing_duplicate_holds row, not ctx.user_data.
        hold = db.get_duplicate_hold(uid)
        self.assertEqual(hold["draft_id"], listing["id"])
        self.assertEqual(hold["old_ids"][0], older["id"])

    async def test_deeplink_and_addphoto_persist_the_same_urls_and_hashes(self):
        """Red before: the add-photo route never reached intake's upload/hash primitive."""
        uid = self.broker(phone="0905123456")
        deeplink_id = self.pending_listing(uid)
        addphoto = self.listing(uid, status="submitted")
        file_ids = ["shared-1", "shared-2"]

        ctx = self.ctx(uid)
        ctx.args = ["photos_" + deeplink_id.replace(":", "_")]
        await bot.cmd_start(MockUpdate(message=self._msg(uid, text="/start")), ctx)
        for file_id in file_ids:
            await self.photo(uid, file_id)
        await self.fire_flush(uid)
        await self.drain()

        await self.add_photos(uid, addphoto["id"], file_ids)

        deeplink = db.get_listing(deeplink_id)
        appended = db.get_listing(addphoto["id"])
        self.assertEqual(deeplink["photo_urls"], appended["photo_urls"])
        self.assertEqual(deeplink["photo_hashes"], appended["photo_hashes"])
