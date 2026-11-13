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
from media import listing_photos  # noqa: E402
from media import photos  # noqa: E402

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
    def old_listing(self, uid, seed, status="submitted", bedrooms=3.0):
        entries = listing_photos.add_entry([], telegram_file_id="old-" + seed,
                                           web_url=f"https://images.example/{seed}.jpg")
        lid = db.create_listing(uid, raw_text="Cho thuê nhà nguyên căn " + "y" * 60,
                                photos=entries, missing_fields=[], status=status,
                                parsed={"price_vnd": 25_000_000.0, "bedrooms": bedrooms,
                                        "bathrooms": 2.0, "property_type": "house",
                                        "furnishing": "basic",
                                        # CXDRAFT 08/11: Sơn Trà like TEXT_A. Under the one rule
                                        # (06/11) one shared photo + a clashing district is NOT a
                                        # duplicate; price/PN still differ, so the pre-save fields
                                        # check stays silent and only the photo rule asks.
                                        "district": "Sơn Trà",
                                        "available_from": "2026-11-01",
                                        "min_lease_months": 12, "deposit_months": 2,
                                        "pet_policy": "ask",
                                        "primary_phone": "0905123456"})
        dh, ph = _hashes(jpeg_bytes(seed))
        db.add_photo_hash(lid, f"https://images.example/{seed}.jpg", dh, ph)
        return lid

    def dup_notices(self):
        return [t for t in self.texts() if DUP_WORDS in (t or "")]

    def dup_holds(self, uid):
        import sqlite3
        from contextlib import closing
        with closing(sqlite3.connect(os.environ["BOT_DB_PATH"])) as conn:
            conn.row_factory = sqlite3.Row
            rows = conn.execute("SELECT * FROM listing_duplicate_holds WHERE broker_id=?",
                                (uid,)).fetchall()
        import json
        return [{**dict(r), "old_ids": json.loads(r["old_ids"])} for r in rows]

    def dup_questions(self):
        """Messages that carry a durable dup:<action>:<token> decision button (CXDRAFT)."""
        out = []
        for m in self.outbox:
            markup = m.get("markup")
            if markup and any(str(b.callback_data).startswith("dup:")
                              for row in markup.inline_keyboard for b in row):
                out.append(m)
        return out

    def dup_tokens(self):
        """Tokens of every duplicate question shown (dup:save:<token> button), in order."""
        out = []
        for m in self.dup_questions():
            for row in m["markup"].inline_keyboard:
                for b in row:
                    data = str(b.callback_data)
                    if data.startswith("dup:save:") and data[9:] not in out:
                        out.append(data[9:])
        return out

    async def test_l5_other_bedrooms_no_question_on_receipt_nor_after_save(self):
        """DUPFIX2 L5 (Khanh 12/11, .coord/dupfix/spec2.md section 1): one shared photo but the old
        home is 3PN and the new post (TEXT_A) 2PN = same building, another flat. The one rule
        (spec.md section 2) is used on receipt and at save, so neither asks. Replaces the
        PHOTOINV 5/11 test 'silent while draft, asked after Lưu', which CXDRAFT 08/11 superseded."""
        uid = self.broker(phone="0905123456")
        self.old_listing(uid, "same-room", bedrooms=3.0)
        self.tg_photo("dn1", seed="same-room")
        self.tg_photo("dn2", seed="other-room")
        await self.fwd_album(uid, ["dn1", "dn2"], TEXT_A)
        lid = self.confirming_id(uid)
        self.assertTrue(await self.wait_until(lambda: len(self.hash_keys(lid)) == 2),
                        f"draft photos never hashed: {self.hash_keys(lid)}")
        await self.wait_until(lambda: False, 0.3)
        self.assertEqual(self.dup_questions(), [], "L5: no question on receipt")
        await self.save(uid, lid)
        await self.wait_until(lambda: False, 0.6)
        self.assertEqual(self.dup_questions(), [], "L5: no question after Lưu")
        self.assertEqual([h for h in self.dup_holds(uid) if h["status"] == "open"], [])
        self.assertEqual(self.downloads("dn1"), 1, self.tg_calls)

    async def test_shared_photo_same_bedrooms_asked_once_before_card_never_after_save(self):
        """CXDRAFT 08/11 (Khanh: "nhận tin ngay, phát hiện trùng thì báo sau" = asked exactly once,
        whenever the hashes land or the save runs, whichever comes first) + DUPUPDATE 4-5/11
        (a forwarded repost of a saved home is asked on receipt). Old home 2PN like TEXT_A, one
        photo shared (L5 does not apply): exactly one question, before the summary card. The
        broker answers "Vẫn tạo tin mới", then saves; the save must not ask a second time."""
        uid = self.broker(phone="0905123456")
        old = self.old_listing(uid, "same-room", bedrooms=2.0)
        self.tg_photo("dc1", seed="same-room")
        await self.fwd_album(uid, ["dc1", "dc2"], TEXT_A)
        self.assertTrue(await self.wait_until(lambda: self.dup_questions()),
                        f"no duplicate question on receipt: {self.texts()[-3:]}")
        self.assertIsNone(self.ctx(uid).user_data.get("confirming"),
                          "the question comes before the summary card")
        tokens = self.dup_tokens()
        self.assertEqual(len(tokens), 1, tokens)
        held = [h for h in self.dup_holds(uid) if h["token"] == tokens[0]]
        self.assertEqual(held[0]["old_ids"][0], old, held)
        await self.cb(uid, f"dup:save:{tokens[0]}")
        cfm = self.ctx(uid).user_data.get("confirming")
        if cfm:                                   # the card comes after the answer: save it
            await self.save(uid, cfm["listing_id"])
        await self.wait_until(lambda: False, 0.6)
        live = [r for r in db.list_broker_listings(uid, limit=20) if r["id"] != old]
        self.assertTrue(live, f"the new post was not kept: {self.texts()[-3:]}")
        self.assertEqual(self.dup_tokens(), tokens, "asked a second time after the answer / Lưu")
        self.assertEqual([h for h in self.dup_holds(uid) if h["status"] == "open"], [],
                         self.dup_holds(uid))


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
