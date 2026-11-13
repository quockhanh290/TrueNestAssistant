"""PHOTOINV: hashes are computed on receipt, the duplicate-photo notice stays at save.

Coordinator proposal 5/11, PENDING OWNER APPROVAL (spec section 4): the broker is
not messaged about a duplicate photo while the post is still a draft; the existing
notice ("Ảnh trong tin mới giống với ảnh trong tin ...") comes when the listing is
saved, as on main. Because drafts now carry hashes, an unsaved draft must not be
offered as "the old listing" of a duplicate. If the owner decides otherwise, these
tests change with the spec, not the product.
"""
import os
import tempfile

from pi_harness import TEXT_A, PhotoInvCase, db, jpeg_bytes  # first: sets sys.path
import listing_photos  # noqa: E402
import photos  # noqa: E402

DUP_WORDS = "Ảnh trong tin mới giống"


def _hashes(data):
    fd, path = tempfile.mkstemp(suffix=".jpg")
    with os.fdopen(fd, "wb") as f:
        f.write(data)
    try:
        return photos.compute_dhash(path), photos.compute_phash(path)
    finally:
        os.unlink(path)


class TestDuplicateNoticeTiming(PhotoInvCase):
    def old_listing(self, uid, seed, status="submitted"):
        entries = listing_photos.add_entry([], telegram_file_id="old-" + seed,
                                           web_url=f"https://images.example/{seed}.jpg")
        lid = db.create_listing(uid, raw_text="Cho thuê nhà nguyên căn " + "y" * 60,
                                photos=entries, missing_fields=[], status=status,
                                parsed={"price_vnd": 25_000_000.0, "bedrooms": 3.0,
                                        "bathrooms": 2.0, "property_type": "house",
                                        "furnishing": "basic", "district": "Hải Châu",
                                        "available_from": "2026-11-01",
                                        "min_lease_months": 12, "deposit_months": 2,
                                        "pet_policy": "ask",
                                        "primary_phone": "0905123456"})
        dh, ph = _hashes(jpeg_bytes(seed))
        db.add_photo_hash(lid, f"https://images.example/{seed}.jpg", dh, ph)
        return lid

    def dup_notices(self):
        return [t for t in self.texts() if DUP_WORDS in (t or "")]

    async def test_no_notice_while_draft_notice_after_save(self):
        """Red on main (draft never hashed). Fix: hashed early, silent until Lưu."""
        uid = self.broker(phone="0905123456")
        old = self.old_listing(uid, "same-room")
        self.tg_photo("dn1", seed="same-room")
        self.tg_photo("dn2", seed="other-room")
        await self.fwd_album(uid, ["dn1", "dn2"], TEXT_A)
        lid = self.confirming_id(uid)
        self.assertTrue(await self.wait_until(lambda: len(self.hash_keys(lid)) == 2),
                        f"draft photos never hashed: {self.hash_keys(lid)}")
        await self.wait_until(lambda: False, 0.3)
        self.assertEqual(self.dup_notices(), [], "no duplicate message while still a draft")
        self.assertNotIn("imgdup_check", self.ctx(uid).user_data)
        await self.save(uid, lid)
        self.assertTrue(await self.wait_until(
            lambda: "imgdup_check" in self.ctx(uid).user_data),
            f"no duplicate notice after Lưu: {self.texts()[-3:]}")
        self.assertEqual(self.ctx(uid).user_data["imgdup_check"],
                         {"new_id": lid, "old_id": old})
        self.assertEqual(len(self.dup_notices()), 1)
        self.assertEqual(self.downloads("dn1"), 1, self.tg_calls)

    async def test_CONTROL_notice_at_save_still_works(self):
        """CONTROL (green on main): the duplicate notice after Lưu is kept."""
        uid = self.broker(phone="0905123456")
        old = self.old_listing(uid, "same-room")
        self.tg_photo("dc1", seed="same-room")
        await self.fwd_album(uid, ["dc1", "dc2"], TEXT_A)
        lid = self.confirming_id(uid)
        await self.save(uid, lid)
        self.assertTrue(await self.wait_until(
            lambda: "imgdup_check" in self.ctx(uid).user_data),
            f"no duplicate notice after Lưu: {self.texts()[-3:]}")
        self.assertEqual(self.ctx(uid).user_data["imgdup_check"]["old_id"], old)
        self.assertEqual(len(self.dup_notices()), 1)

    async def test_unsaved_draft_is_never_the_old_listing(self):
        """Red on main: the save-time scan offers ANY listing whose hashes match,
        drafts included (feat_intake._upload_photos_and_check_dups only checks
        the broker). Harmless while drafts had no hashes; with hashes on receipt
        an abandoned draft would be offered as "the old listing". The rule sits
        in the duplicate check of the bot, not in db.find_photos_by_hash (its
        own test tests/test_listing_create_parity.py uses a draft fixture)."""
        uid = self.broker(phone="0905123456")
        self.old_listing(uid, "draft-room", status="draft")
        self.tg_photo("ud1", seed="draft-room")
        await self.fwd_album(uid, ["ud1", "ud2"], TEXT_A)
        lid = self.confirming_id(uid)
        await self.save(uid, lid)
        self.assertTrue(await self.wait_until(lambda: self.all_have_web_url(lid)),
                        f"photos never stored: {self.entries(lid)}")
        await self.wait_until(lambda: False, 0.6)
        self.assertNotIn("imgdup_check", self.ctx(uid).user_data,
                         "an unsaved draft is not a duplicate source")
        self.assertEqual(self.dup_notices(), [])
