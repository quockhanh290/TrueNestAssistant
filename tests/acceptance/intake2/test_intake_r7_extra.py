"""INTAKE2 round 7: held-album ownership and question-local callbacks."""
import sys
from pathlib import Path

_HERE = Path(__file__).resolve().parent
if str(_HERE) not in sys.path:
    sys.path.insert(0, str(_HERE))

import test_intake2 as t2  # noqa: E402
from test_intake_matrix_taps import POST, TapCase  # noqa: E402

tf = t2.tf
db = t2.db


class TestRound7DuplicateOwnership(TapCase):
    async def _tap_question(self, uid, question_id, data):
        message = self._msg(uid)
        message.message_id = int(question_id)
        query = tf.MockCallbackQuery(
            self.outbox, data, tf.MockUser(uid), message)
        await tf.bot.on_callback(
            tf.MockUpdate(callback_query=query), self.ctx(uid))
        await self.drain()
        return query

    async def test_b4_late_album_photo_follows_each_duplicate_choice(self):
        for action in ("dup:save", "dup:skip"):
            with self.subTest(action=action):
                uid = self.broker(phone="0905123456")
                old_id = await self.saved_original(uid)
                await self.album(uid, ["n1", "n2"], caption=POST, mg_id="held")
                await self.fire_media(uid)
                self.clock.advance(3)
                await self.album(uid, ["n3"], mg_id="held")
                await self.fire_media(uid)
                await self.cb(uid, action)

                rows = self.rows_with(uid, photo="n1", exclude=old_id)
                self.assertEqual(len(rows), 1)
                self.assertEqual(rows[0]["photo_file_ids"], ["n1", "n2", "n3"])
                self.assertEqual(
                    rows[0].get("duplicate_of"),
                    old_id if action == "dup:skip" else None)

    async def test_b1_image_duplicate_view_keeps_a_working_back_button(self):
        uid = self.broker(phone="0905123456")
        old_id = await self.saved_original(uid)
        new_id = db.create_listing(
            uid, raw_text=POST, photo_file_ids=["new-image"],
            parsed=dict(db.get_listing(old_id)["parsed"]), missing_fields=[],
            status="submitted")
        self.ctx(uid).user_data["imgdup_check"] = {
            "new_id": new_id, "old_id": old_id}
        mark = len(self.outbox)
        await self.cb(uid, "imgdup:view")
        # feat_intake.py:2341-2343: image-duplicate detail keeps this back action.
        self.assertIn("imgdup:back", self.data_since(mark))
        await self.cb(uid, "imgdup:back")
        self.assertEqual(db.get_listing(new_id).get("duplicate_of"), None)

    async def test_b5_two_questions_keep_their_own_drafts_and_first_is_one_shot(self):
        uid = self.broker(phone="0905123456")
        old1 = await self.saved_original(uid)
        post2 = POST.replace("12tr", "15tr").replace("2PN", "3PN")
        parsed2 = dict(db.get_listing(old1)["parsed"])
        parsed2.update(price_vnd=15_000_000, bedrooms=3)
        old2 = db.create_listing(
            uid, raw_text=post2, photo_file_ids=["o2"], parsed=parsed2,
            missing_fields=[], status="submitted")

        await self.album(uid, ["n1"], caption=POST, mg_id="question-one")
        await self.fire_media(uid)
        await self.album(uid, ["m1"], caption=post2, mg_id="question-two")
        await self.fire_media(uid)
        questions = self.ctx(uid).user_data.get("dup_questions") or {}
        self.assertEqual(len(questions), 2)
        qids = list(questions)
        first_draft = questions[qids[0]]["draft_id"]
        second_draft = questions[qids[1]]["draft_id"]

        await self._tap_question(uid, qids[0], "dup:save")
        first_rows = self.rows_with(uid, photo="n1", exclude=old1)
        self.assertEqual(len(first_rows), 1)
        self.assertIsNone(db.get_paste_draft(first_draft, broker_id=uid))
        self.assertEqual(db.get_paste_draft(second_draft, broker_id=uid)["photo_file_ids"],
                         ["m1"])

        before = [(row["id"], row.get("duplicate_of")) for row in self.live_rows(uid)]
        answered = await self._tap_question(uid, qids[0], "dup:skip")
        # feat_intake.py:2054-2056: an answered question reports this exact alert.
        self.assertEqual(answered.answered,
                         ["Câu hỏi này đã được trả lời rồi ạ ✓"])
        self.assertEqual(
            [(row["id"], row.get("duplicate_of")) for row in self.live_rows(uid)], before)

        await self._tap_question(uid, qids[1], "dup:skip")
        second_rows = self.rows_with(uid, photo="m1", exclude=old2)
        self.assertEqual(len(second_rows), 1)
        self.assertEqual(second_rows[0].get("duplicate_of"), old2)

    async def test_text_merge_link_survives_until_the_waiting_post_gets_a_photo(self):
        uid = self.broker(phone="0905123456")
        old_id = await self.saved_original(uid)
        await self.fwd_text(uid, POST)
        mark = len(self.outbox)
        await self.cb(uid, "dup:skip")
        visible = [m["text"] for m in self.outbox[mark:]
                   if m.get("kind") in ("send", "reply", "edit")]
        # feat_intake.py:2136-2138: the kept-text decision is one sentence.
        self.assertEqual(
            visible,
            ["Em đã giữ bài của bạn để chờ ít nhất 1 ảnh; khi ảnh tới em sẽ lưu tin ngay."])
        await self.photo(uid, "text-late-photo")
        rows = self.rows_with(uid, photo="text-late-photo", exclude=old_id)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0].get("duplicate_of"), old_id)
