"""Deep-link handoff from W1 to the bot photo intake (no Telegram I/O)."""
import db
from intake import feat_intake
from listings import write_core
from test_flows import LinhFlowTest, MockUpdate
import bot


class _Photos:
    async def upload_listing_photos(self, listing_id, file_ids, token, store):
        store(listing_id, "https://example/photo.jpg", "0123456789abcdef", "0123456789abcdef")
        return [("https://example/photo.jpg", "0123456789abcdef", "0123456789abcdef")]


class TestPhotosDeepLink(LinhFlowTest):
    async def test_deeplink_targets_own_pending_listing_not_latest_and_checks_image_hash(self):
        """Mutation red: removing web_photo_target makes the photo miss the selected listing."""
        uid = self.broker(phone="0905123456")
        old = self.listing(uid, status="submitted")
        db.add_photo_hash(old["id"], "https://example/old.jpg", "0123456789abcdef", "0123456789abcdef")
        complete = {"price_vnd": 12_000_000, "district": "Sơn Trà", "primary_phone": "0905123456",
                    "bedrooms": 2, "bathrooms": 1, "property_type": "apartment", "furnishing": "full",
                    "available_from": "2026-10-20", "min_lease_months": 1, "deposit_months": 1, "pet_policy": "ask"}
        target_id = write_core.submit_listing(uid, parsed=complete, changed_by="webapp")["listing_id"]
        newest = write_core.submit_listing(uid, parsed={**complete, "price_vnd": 13_000_000}, changed_by="webapp")["listing_id"]
        ctx = self.ctx(uid)
        ctx.args = ["photos_" + target_id.replace(":", "_")]
        await bot.cmd_start(MockUpdate(message=self._msg(uid, text="/start")), ctx)
        self.assertEqual(ctx.user_data["web_photo_target"]["listing_id"], target_id)
        await self.photo(uid, "selected-photo")
        await self.fire_flush(uid)
        self.assertIn("selected-photo", db.get_listing(target_id)["photo_file_ids"])
        self.assertNotIn("selected-photo", db.get_listing(newest)["photo_file_ids"])
        await feat_intake._upload_photos_and_check_dups(_Photos(), target_id, ["selected-photo"],
                                                         "fake", uid, uid, ctx, "anh")
        # CXDRAFT 08/11: the question is a durable listing_duplicate_holds row.
        self.assertEqual(db.get_duplicate_hold(uid)["draft_id"], target_id)

    async def test_foreign_or_deleted_deeplink_never_arms_photo_target(self):
        """Mutation red: removing owner/status checks arms another broker's listing."""
        owner = self.broker(phone="0905123456")
        other = self.broker(phone="0905123457")
        lid = write_core.submit_listing(owner, parsed={"price_vnd": 12_000_000,
            "district": "Sơn Trà", "primary_phone": "0905123456", "bedrooms": 2, "bathrooms": 1,
            "property_type": "apartment", "furnishing": "full", "available_from": "2026-10-20",
            "min_lease_months": 1, "deposit_months": 1, "pet_policy": "ask"}, changed_by="webapp")["listing_id"]
        await feat_intake.start_photos_for_listing(MockUpdate(message=self._msg(other)), self.ctx(other), other, lid)
        self.assertNotIn("web_photo_target", self.ctx(other).user_data)
        db.set_listing_status(lid, "deleted")
        await feat_intake.start_photos_for_listing(MockUpdate(message=self._msg(owner)), self.ctx(owner), owner, lid)
        self.assertNotIn("web_photo_target", self.ctx(owner).user_data)
