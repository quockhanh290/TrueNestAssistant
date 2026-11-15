"""PHOTOINV: a photo is downloaded, hashed and stored when the bot receives it.

Owner decision 4/11 (memory project-photoinv-decision-04-11): download + dhash/phash
+ own store + web_url run AS SOON AS the photo arrives, also for a draft the broker
has not saved; each photo is downloaded and hashed exactly once (no second download
at save). A failed download keeps the Telegram file_id; no photo is ever lost.

Red on main 0750939 because feat_intake only starts the upload inside
_try_final_submit (after "Lưu"). Tests marked CONTROL are green on main and must
stay green.
"""
import os

from pi_harness import TEXT_A, TEXT_B, PhotoInvCase, db  # first: sets sys.path
from media import photos  # noqa: E402
from renter import renter_offers  # noqa: E402


class TestStoredOnReceipt(PhotoInvCase):
    async def _album_draft(self, uid, fids):
        await self.fwd_album(uid, fids, TEXT_A)
        lid = self.confirming_id(uid)
        self.assertEqual(db.get_listing(lid)["status"], "draft",
                         "the album must still be an unsaved draft here")
        return lid

    def _assert_stored(self, lid, fids):
        es = self.entries(lid)
        self.assertEqual([e["telegram_file_id"] for e in es], fids,
                         "order and file ids of the photos must not change")
        for e in es:
            url = e.get("web_url")
            self.assertTrue(photos.is_public_photo_url(url), f"not a stored photo URL: {e}")
            if url.startswith("/media/"):
                self.assertTrue(os.path.isfile(os.path.join(self.photo_dir, url[len("/media/"):])),
                                f"stored file missing for {url}")
        keys = self.hash_keys(lid)
        self.assertEqual(sorted(keys), sorted(e["web_url"] for e in es),
                         f"one hash per photo, under its stored URL: {keys}")

    async def test_forwarded_album_draft_gets_web_url_without_save(self):
        """Red on main: nothing is downloaded until the broker taps Lưu."""
        uid = self.broker(phone="0905123456")
        fids = ["fa1", "fa2", "fa3"]
        lid = await self._album_draft(uid, fids)
        ok = await self.wait_until(lambda: self.all_have_web_url(lid))
        self.assertTrue(ok, f"draft photos never got a web_url: {self.entries(lid)}; "
                            f"Telegram calls {self.tg_calls}")
        self.assertEqual(db.get_listing(lid)["status"], "draft", "nothing may save the draft")
        self._assert_stored(lid, fids)
        for fid in fids:
            self.assertEqual(self.downloads(fid), 1, f"{fid}: {self.tg_calls}")
        # A3 SALEFIX (renter side): the renter's photo list reads the same entries.
        self.assertEqual(len(renter_offers._photo_urls(db.get_listing(lid))), 3)

    async def test_typed_post_draft_gets_web_url_without_save(self):
        """Red on main: typed text + photos -> confirming draft, still no web_url."""
        uid = self.broker(phone="0905123456")
        fids = ["ty1", "ty2"]
        await self.typed_post(uid, TEXT_B, fids)
        lid = self.confirming_id(uid)
        ok = await self.wait_until(lambda: self.all_have_web_url(lid))
        self.assertTrue(ok, f"typed draft photos never got a web_url: {self.entries(lid)}")
        self._assert_stored(lid, fids)

    async def test_save_after_receipt_does_not_download_again(self):
        """Red on main (first wait). With the fix: Lưu reuses what is stored."""
        uid = self.broker(phone="0905123456")
        fids = ["sv1", "sv2", "sv3"]
        lid = await self._album_draft(uid, fids)
        self.assertTrue(await self.wait_until(lambda: self.all_have_web_url(lid)),
                        f"draft photos never got a web_url: {self.entries(lid)}")
        before = self.stored_urls(lid)
        await self.save(uid, lid)
        self.assertEqual(db.get_listing(lid)["status"], "submitted", self.texts()[-3:])
        await self.wait_until(lambda: False, 0.6)       # let any save-time task run
        self.assertEqual(self.stored_urls(lid), before, "save must not replace stored photos")
        for fid in fids:
            self.assertEqual(self.downloads(fid), 1, f"{fid} downloaded again: {self.tg_calls}")
        self._assert_stored(lid, fids)
        self.assertEqual(len([n for n in os.listdir(self.photo_dir)
                              if not n.endswith(".thumb.jpg")]), 3,
                         f"one stored file per photo: {os.listdir(self.photo_dir)}")

    async def test_failed_download_keeps_file_id_and_nothing_is_lost(self):
        """Red on main (no download before save). Fix: the good photos are stored,
        the failed one keeps its Telegram file_id, the count stays 3, Lưu works."""
        uid = self.broker(phone="0905123456")
        fids = ["ok1", "gone2", "ok3"]
        # Owner popup 07/11 (parallel store): photos of one home are stored
        # several at a time, so Telegram stops serving "gone2" before the album
        # arrives instead of right after it.
        class _NotServed(dict):
            def setdefault(self, key, default=None):
                return default if key == "gone2" else super().setdefault(key, default)

        self.tg_files = _NotServed(self.tg_files)        # Telegram cannot serve it
        await self.fwd_album(uid, fids, TEXT_A)
        lid = self.confirming_id(uid)

        def good_ones_stored():
            es = {e["telegram_file_id"]: e for e in self.entries(lid)}
            return all(es.get(f, {}).get("web_url") for f in ("ok1", "ok3"))
        self.assertTrue(await self.wait_until(good_ones_stored),
                        f"good photos never stored: {self.entries(lid)}")
        es = self.entries(lid)
        self.assertEqual([e["telegram_file_id"] for e in es], fids)
        self.assertIsNone(es[1]["web_url"], es[1])
        await self.save(uid, lid)
        row = db.get_listing(lid)
        self.assertEqual(row["status"], "submitted", self.texts()[-3:])
        self.assertEqual([e["telegram_file_id"] for e in self.entries(lid)], fids,
                         "a failed download must never drop the photo")

    async def test_photo_added_to_waiting_draft_is_stored_at_once(self):
        """Red on main. A photo sent while the summary waits for Lưu joins the draft
        (feat_intake._handle_confirm_photo) and is stored at once as well."""
        uid = self.broker(phone="0905123456")
        lid = await self._album_draft(uid, ["cf1", "cf2"])
        self.tg_photo("cf3")
        await self.photo(uid, "cf3")
        fids = [e["telegram_file_id"] for e in self.entries(lid)]
        self.assertEqual(fids, ["cf1", "cf2", "cf3"],
                         f"fixture: the extra photo must join the draft: {self.texts()[-2:]}")
        ok = await self.wait_until(lambda: self.all_have_web_url(lid))
        self.assertTrue(ok, f"extra photo never stored: {self.entries(lid)}")
        self._assert_stored(lid, fids)
        for fid in fids:
            self.assertEqual(self.downloads(fid), 1, f"{fid}: {self.tg_calls}")

    async def test_CONTROL_save_at_once_downloads_each_photo_once(self):
        """CONTROL (green on main): Lưu tapped before any background download ends.
        Guards the race between the receipt download and the save-time path."""
        uid = self.broker(phone="0905123456")
        fids = ["rc1", "rc2", "rc3"]
        await self.fwd_album(uid, fids, TEXT_A)
        lid = self.confirming_id(uid)
        await self.save(uid, lid)
        self.assertTrue(await self.wait_until(lambda: self.all_have_web_url(lid)),
                        f"photos never stored: {self.entries(lid)}")
        await self.wait_until(lambda: False, 0.6)
        for fid in fids:
            self.assertEqual(self.downloads(fid), 1, f"{fid}: {self.tg_calls}")
        self._assert_stored(lid, fids)
