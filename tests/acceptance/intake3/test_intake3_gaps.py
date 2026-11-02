"""INTAKE3 round 0: four gaps left by INTAKE2 gate r7 (B3 note, B4 notes).

G1 the Gop choice survives a bot restart; G2 a late album photo after the broker answered;
G3 a photo that arrives while the album is being processed; G4 two open questions.
Behaviour only (DB rows, messages sent); no exact wording.

    LISTING_AI=0 python -m pytest tests/acceptance/intake3/test_intake3_gaps.py
"""
import sys
from pathlib import Path
from unittest.mock import patch

_IN2 = Path(__file__).resolve().parent.parent / "intake2"
if str(_IN2) not in sys.path:
    sys.path.insert(0, str(_IN2))

import test_intake2 as t2  # noqa: E402
from test_intake_matrix_taps import POST, TapCase  # noqa: E402

tf = t2.tf
db = t2.db
feat_intake = t2.feat_intake


class Gaps(TapCase):
    def visible_since(self, mark):
        return [m for m in self.outbox[mark:]
                if m.get("kind") in ("send", "reply", "edit")]

    async def tap_question(self, uid, question_id, data):
        message = self._msg(uid)
        message.message_id = int(question_id)
        query = tf.MockCallbackQuery(
            self.outbox, data, tf.MockUser(uid), message)
        await tf.bot.on_callback(
            tf.MockUpdate(callback_query=query), self.ctx(uid))
        await self.drain()
        return query

    async def held_album(self, uid, mg_id, photos, caption=POST):
        await self.album(uid, photos, caption=caption, mg_id=mg_id)
        await self.fire_media(uid)

    def extra_during_processing(self, uid, extra_id, mg_id):
        """While the album entry is 'processing', one more member of it arrives."""
        real = feat_intake.route_photo_intake

        async def wrapper(*a, **kw):
            await self.album(uid, [extra_id], mg_id=mg_id)
            return await real(*a, **kw)
        return patch.object(feat_intake, "route_photo_intake", wrapper)

    async def second_old_listing(self, uid, old1):
        post2 = POST.replace("12tr", "15tr").replace("2PN", "3PN")
        parsed2 = dict(db.get_listing(old1)["parsed"])
        parsed2.update(price_vnd=15_000_000, bedrooms=3)
        old2 = db.create_listing(
            uid, raw_text=post2, photo_file_ids=["o2"], parsed=parsed2,
            missing_fields=[], status="submitted")
        return post2, old2


class TestG1MergeChoiceSurvivesRestart(Gaps):
    async def test_text_merge_then_restart_then_photo_keeps_the_link(self):
        uid = self.broker(phone="0905123456")
        old_id = await self.saved_original(uid)
        await self.fwd_text(uid, POST)
        await self.cb(uid, "dup:skip")
        self.ud(uid).clear()  # bot restart: all in-memory per-user state is gone
        await self.photo(uid, "after-restart")
        rows = self.rows_with(uid, photo="after-restart", exclude=old_id)
        self.assertEqual(len(rows), 1, self.shape(uid))
        self.assertEqual(rows[0].get("duplicate_of"), old_id,
                         "Gop choice lost on restart (link lives only in user_data)")

    async def test_create_new_choice_after_restart_stays_unlinked(self):
        uid = self.broker(phone="0905123456")
        old_id = await self.saved_original(uid)
        await self.fwd_text(uid, POST)
        await self.cb(uid, "dup:save")
        self.ud(uid).clear()
        await self.photo(uid, "after-restart")
        rows = self.rows_with(uid, photo="after-restart", exclude=old_id)
        self.assertEqual(len(rows), 1, self.shape(uid))
        self.assertIsNone(rows[0].get("duplicate_of"))


class TestG2LatePhotoAfterAnswer(Gaps):
    async def test_late_album_photo_after_the_tap_joins_the_listing(self):
        for action in ("dup:save", "dup:skip"):
            with self.subTest(action=action):
                uid = self.broker(phone="0905123456")
                old_id = await self.saved_original(uid)
                await self.held_album(uid, "held", ["n1", "n2"])
                await self.cb(uid, action)
                rows = self.rows_with(uid, photo="n1", exclude=old_id)
                self.assertEqual(len(rows), 1, self.shape(uid))
                before = len(rows[0]["photo_file_ids"])
                self.clock.advance(3)
                await self.album(uid, ["n3"], mg_id="held")
                await self.fire_media(uid)
                rows = self.rows_with(uid, photo="n1", exclude=old_id)
                self.assertEqual(len(rows), 1, self.shape(uid))
                self.assertEqual(len(rows[0]["photo_file_ids"]), before + 1,
                                 f"late photo dropped: {self.shape(uid)}")
                self.assertIn("n3", rows[0]["photo_file_ids"])
                self.assertEqual(rows[0].get("duplicate_of"),
                                 old_id if action == "dup:skip" else None)

    async def test_late_album_photo_after_the_listing_was_deleted_is_not_silent(self):
        uid = self.broker(phone="0905123456")
        old_id = await self.saved_original(uid)
        await self.held_album(uid, "held", ["n1", "n2"])
        await self.cb(uid, "dup:skip")
        new = self.rows_with(uid, photo="n1", exclude=old_id)[0]
        db.update_listing(new["id"], status="deleted")
        mark = len(self.outbox)
        self.clock.advance(3)
        await self.album(uid, ["n3"], mg_id="held")
        await self.fire_media(uid)
        said = self.visible_since(mark)
        revived = [r for r in self.live_rows(uid)
                   if "n3" in (r.get("photo_file_ids") or [])]
        kept = [r for r in self.kept(uid) if "n3" in (r.get("photo_file_ids") or [])]
        self.assertFalse([r for r in revived if r["id"] == new["id"]],
                         "a deleted listing came back")
        self.assertTrue(len(said) == 1 or revived or kept,
                        f"late photo vanished without a word: {self.shape(uid)}")
        self.assertLessEqual(len(said), 1)


class TestG3PhotoWhileAlbumIsProcessed(Gaps):
    async def test_extra_photo_joins_the_new_listing(self):
        uid = self.broker(phone="0905123456")
        with self.extra_during_processing(uid, "x3", "busy"):
            await self.album(uid, ["x1", "x2"], caption=POST, mg_id="busy")
            await self.fire_media(uid)
        await self.drain()
        lid = self.confirming_id(uid)
        self.assertEqual(sorted(db.get_listing(lid)["photo_file_ids"]),
                         ["x1", "x2", "x3"], self.shape(uid))

    async def test_extra_photo_joins_the_held_duplicate_post(self):
        for action in ("dup:save", "dup:skip"):
            with self.subTest(action=action):
                uid = self.broker(phone="0905123456")
                old_id = await self.saved_original(uid)
                with self.extra_during_processing(uid, "x3", "busy"):
                    await self.album(uid, ["x1", "x2"], caption=POST, mg_id="busy")
                    await self.fire_media(uid)
                await self.drain()
                await self.cb(uid, action)
                rows = self.rows_with(uid, photo="x1", exclude=old_id)
                self.assertEqual(len(rows), 1, self.shape(uid))
                self.assertEqual(sorted(rows[0]["photo_file_ids"]), ["x1", "x2", "x3"])
                self.assertEqual(rows[0].get("duplicate_of"),
                                 old_id if action == "dup:skip" else None)


class TestG4TwoOpenQuestions(Gaps):
    async def test_late_photo_of_the_first_album_goes_to_the_first_draft(self):
        uid = self.broker(phone="0905123456")
        old1 = await self.saved_original(uid)
        post2, old2 = await self.second_old_listing(uid, old1)
        await self.held_album(uid, "one", ["n1"])
        await self.held_album(uid, "two", ["m1"], caption=post2)
        qs = self.ud(uid).get("dup_questions") or {}
        self.assertEqual(len(qs), 2, self.shape(uid))
        qids = list(qs)
        d1, d2 = qs[qids[0]]["draft_id"], qs[qids[1]]["draft_id"]
        self.clock.advance(3)
        await self.album(uid, ["n9"], mg_id="one")
        await self.fire_media(uid)
        self.assertIn("n9", db.get_paste_draft(d1, broker_id=uid)["photo_file_ids"],
                      self.shape(uid))
        self.assertNotIn("n9", db.get_paste_draft(d2, broker_id=uid)["photo_file_ids"])
        for lid in (old1, old2):  # a draft id must not be read as a listing id
            self.assertNotIn("n9", db.get_listing(lid)["photo_file_ids"])
        await self.tap_question(uid, qids[0], "dup:skip")
        first = self.rows_with(uid, photo="n1", exclude=old1)
        self.assertEqual(len(first), 1, self.shape(uid))
        self.assertEqual(sorted(first[0]["photo_file_ids"]), ["n1", "n9"])
        self.assertEqual(first[0].get("duplicate_of"), old1)
        await self.tap_question(uid, qids[1], "dup:save")
        second = self.rows_with(uid, photo="m1", exclude=old2)
        self.assertEqual(len(second), 1, self.shape(uid))
        self.assertEqual(second[0]["photo_file_ids"], ["m1"])

    async def test_extra_photo_during_processing_of_second_album_stays_with_it(self):
        uid = self.broker(phone="0905123456")
        old1 = await self.saved_original(uid)
        post2, old2 = await self.second_old_listing(uid, old1)
        await self.held_album(uid, "one", ["n1"])
        with self.extra_during_processing(uid, "m9", "two"):
            await self.album(uid, ["m1"], caption=post2, mg_id="two")
            await self.fire_media(uid)
        await self.drain()
        qids = list(self.ud(uid).get("dup_questions") or {})
        self.assertEqual(len(qids), 2, self.shape(uid))
        await self.tap_question(uid, qids[0], "dup:save")
        await self.tap_question(uid, qids[1], "dup:skip")
        one = self.rows_with(uid, photo="n1", exclude=old1)
        two = self.rows_with(uid, photo="m1", exclude=old2)
        self.assertEqual((len(one), len(two)), (1, 1), self.shape(uid))
        self.assertEqual(one[0]["photo_file_ids"], ["n1"])
        self.assertEqual(sorted(two[0]["photo_file_ids"]), ["m1", "m9"])
        self.assertEqual(two[0].get("duplicate_of"), old2)
