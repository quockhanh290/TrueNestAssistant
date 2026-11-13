"""Batch contract for mini-app listing photos (all Telegram I/O is fake)."""
from unittest.mock import AsyncMock, patch

from core import config
import db
from intake import feat_intake
from listings import write_core
import bot
from test_flows import LinhFlowTest, MockUpdate


class _SameHashPhotos:
    async def upload_listing_photos(self, listing_id, file_ids, token, store):
        done = []
        for index, _file_id in enumerate(file_ids):
            url = "https://example/%s.jpg" % index
            store(listing_id, url, "0123456789abcdef", "0123456789abcdef")
            done.append((url, "0123456789abcdef", "0123456789abcdef"))
        return done


class TestWebPhotoBatch(LinhFlowTest):
    def pending(self, uid):
        return write_core.submit_listing(uid, parsed={
            "price_vnd": 12_000_000, "district": "Sơn Trà",
            "primary_phone": "0905123456", "bedrooms": 2, "bathrooms": 1,
            "property_type": "apartment", "furnishing": "full",
            "available_from": "2026-10-20", "min_lease_months": 1,
            "deposit_months": 1, "pet_policy": "ask"}, changed_by="webapp")["listing_id"]

    async def arm(self, uid, listing_id):
        await feat_intake.start_photos_for_listing(
            MockUpdate(message=self._msg(uid, text="/start")), self.ctx(uid), uid, listing_id)

    async def test_album_of_three_is_one_target_batch_not_newest_listing(self):
        """Mutation red: restoring pop-after-first-photo leaves only one target photo."""
        uid = self.broker(phone="0905123456")
        target, newest = self.pending(uid), self.pending(uid)
        await self.arm(uid, target)
        await self.album(uid, ["a1", "a2", "a3"], mg_id="album-1")
        await self.fire_flush(uid)
        self.assertEqual(db.get_listing(target)["photo_file_ids"], ["a1", "a2", "a3"])
        self.assertEqual(db.get_listing(newest)["photo_file_ids"], [])

    async def test_two_separate_photos_in_window_flush_once_and_submit(self):
        """Mutation red: old pop behaviour routes the second photo away from W1."""
        uid = self.broker(phone="0905123456")
        target = self.pending(uid)
        await self.arm(uid, target)
        with patch.object(feat_intake, "_upload_photos_and_check_dups", new=AsyncMock()) as upload:
            with patch.object(feat_intake.config, "BOT_TOKEN", "fake"):
                await self.photo(uid, "s1")
                await self.photo(uid, "s2")
                await self.fire_flush(uid)
        self.assertEqual(db.get_listing(target)["photo_file_ids"], ["s1", "s2"])
        self.assertEqual(db.get_listing(target)["status"], "submitted")
        upload.assert_awaited_once()
        self.assertEqual(upload.await_args.args[2], ["s1", "s2"])

    async def test_one_image_duplicate_question_for_a_whole_batch(self):
        """Mutation red: per-photo upload would call the duplicate prompt more than once."""
        uid = self.broker(phone="0905123456")
        old = self.listing(uid, status="submitted")
        db.add_photo_hash(old["id"], "https://example/old.jpg", "0123456789abcdef", "0123456789abcdef")
        target = self.pending(uid)
        await feat_intake._upload_photos_and_check_dups(
            _SameHashPhotos(), target, ["d1", "d2", "d3"], "fake", uid, uid,
            self.ctx(uid), "anh")
        # CXDRAFT 08/11: durable hold row + a dup:save:<token> button (was imgdup:keep).
        hold = db.get_duplicate_hold(uid)
        self.assertEqual(hold["draft_id"], target)
        prompts = [m for m in self.outbox if m.get("markup") and any(
            button.callback_data == "dup:save:" + hold["token"]
            for row in m["markup"].inline_keyboard for button in row)]
        # The pending_info draft built by self.pending() already got its question row at save
        # (write_core.submit_listing -> duplicate_notice, sent by the bot caller, which this
        # fixture does not run), so the upload task asks nothing more: at most ONE prompt,
        # and exactly one hold row for the whole 3-photo batch.
        self.assertLessEqual(len(prompts), 1)
        import sqlite3
        from contextlib import closing
        with closing(sqlite3.connect(config.DB_PATH)) as conn:
            self.assertEqual(conn.execute(
                "SELECT COUNT(*) FROM listing_duplicate_holds WHERE draft_id=?", (target,)
            ).fetchone()[0], 1)

    async def test_text_disarms_target_and_next_photo_is_not_attached(self):
        """Mutation red: omitting text disarm keeps swallowing the next photo."""
        uid = self.broker(phone="0905123456")
        target = self.pending(uid)
        await self.arm(uid, target)
        await self.text(uid, "không gửi ảnh nữa")
        self.assertNotIn("web_photo_target", self.ctx(uid).user_data)
        await self.photo(uid, "after-text")
        self.assertNotIn("after-text", db.get_listing(target)["photo_file_ids"])

    async def test_forward_while_armed_remains_a_new_listing_import(self):
        """Mutation red: target-first routing would swallow a forwarded import."""
        uid = self.broker(phone="0905123456")
        target = self.pending(uid)
        await self.arm(uid, target)
        await self.photo(uid, "forwarded",
                         caption="Cho thuê 2PN 12tr/tháng An Thượng",
                         forward_from_chat=object())
        self.assertEqual(db.get_listing(target)["photo_file_ids"], [])
        self.assertIn("web_photo_target", self.ctx(uid).user_data)
        self.assertTrue(any("forwarded" in x["photo_file_ids"]
                            for x in db.list_broker_listings(uid, limit=10)))

    async def test_deleted_target_attaches_nothing(self):
        """Mutation red: removing target ownership/status guard writes a deleted listing."""
        uid = self.broker(phone="0905123456")
        target = self.pending(uid)
        await self.arm(uid, target)
        db.set_listing_status(target, "deleted")
        await self.photo(uid, "gone")
        self.assertEqual(db.get_listing(target)["photo_file_ids"], [])
        self.assertNotIn("web_photo_target", self.ctx(uid).user_data)
