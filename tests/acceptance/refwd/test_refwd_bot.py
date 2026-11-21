"""REFWD bot acceptance tests (Opus, 21/11/2026, round 2 after Khanh's answers). Spec: .coord/refwd/spec.md.
Harness: refwd_common.py.

Owner decisions 21/11:
  - the broker forwards THE SAME post again -> ONE question: "this post is already the home N1, is it still
    free?" with Còn trống (refresh, as 20/11) / Đã thuê / Bỏ, plus "Căn khác cùng toà"; no new home, no chain,
    no second question after saving (Q1, Q3);
  - every bot message that names a home has a button opening that home in the mini app (link rule);
  - a second copy while the question is still open -> one line "waiting for your answer above" (Q7);
  - N1 = the newest such home (Q2); hand-pasted posts too, when the summary is saved (Q6).

Tests named test_control_* are green on main 35bac9ec and must stay green.
Every other test is red on main for the reason in its docstring.

    LISTING_AI=0 BOT_DB_PATH=C:/tmp/refwd.sqlite python -m pytest tests/acceptance/refwd -q
Never import this file outside pytest.
"""
import pathlib
import sys

_HERE = pathlib.Path(__file__).resolve().parent
if str(_HERE) not in sys.path:
    sys.path.insert(0, str(_HERE))

from refwd_common import (DAYS, POST_P, POST_P_PRICE, POST_P_SPACED, RefwdCase, db,  # noqa: E402
                          photos)

RED_MAIN = "red on main: the bot asks 'Tin này có vẻ giống tin ...' about N1 with 'Vẫn tạo mới' (the chain)"


class SameCase(RefwdCase):
    def kept_copies(self, uid):
        return [r for r in db.list_paste_drafts(uid) if "PHAN TRỌNG TUỆ" in (r.get("raw_text") or "").upper()]

    async def answer(self, uid, msg, word):
        await self.cb(uid, self.button_data(msg, word))
        await self.drain(12)


class TestSamePostAgain(SameCase):
    async def test_r1_second_forward_asks_one_question_about_n1_and_makes_nothing(self):
        """Red on main (measured 21/11): RED_MAIN; tapping 'Vẫn tạo mới' makes N2, then N3 ..."""
        uid = self.broker(phone="0905123456")
        x_id, n1 = await self.x_and_n1(uid)
        before = self.live_ids(uid)
        mark = await self.forward(uid, tag="b")
        self.assert_same_post_notice(mark, n1, "second forward")
        self.assertEqual(self.live_ids(uid), before, f"a home was made: {self.shape(uid)}")
        self.assertNotIn(x_id, " ".join(self.dup_buttons(mark)), "X asked about again")

    async def test_r2_third_forward_is_still_n1_not_a_chain(self):
        """Red on main: RED_MAIN. The second question answered Bỏ, third forward -> still N1, no new home."""
        uid = self.broker(phone="0905123456")
        _x, n1 = await self.x_and_n1(uid)
        before = self.live_ids(uid)
        mark = await self.forward(uid, tag="b")
        await self.answer(uid, self.assert_same_post_notice(mark, n1, "second"), "Bỏ")
        self.clock.advance(DAYS)
        mark = await self.forward(uid, tag="c")
        self.assert_same_post_notice(mark, n1, "third forward")
        self.assertEqual(self.live_ids(uid), before, f"a home was made: {self.shape(uid)}")

    async def test_r3_drop_keeps_n1_as_it_is_and_leaves_nothing_behind(self):
        """Red on main: RED_MAIN (no 'Bỏ'). Bỏ = the post is thrown away; N1 keeps data, photos, status and
        confirmation time; no new home; no kept post waiting; no second question afterwards."""
        uid = self.broker(phone="0905123456")
        _x, n1 = await self.x_and_n1(uid)
        old = db.get_listing(n1)
        before = self.live_ids(uid)
        mark = await self.forward(uid, tag="b")
        await self.answer(uid, self.assert_same_post_notice(mark, n1, "drop"), "Bỏ")
        now = db.get_listing(n1)
        self.assertEqual(self.live_ids(uid), before, f"a home was made: {self.shape(uid)}")
        self.assertEqual((now["status"], now["parsed"], now["photo_file_ids"], now.get("confirmed_at")),
                         (old["status"], old["parsed"], old["photo_file_ids"], old.get("confirmed_at")),
                         "N1 changed by Bỏ")
        self.assertEqual(self.kept_copies(uid), [], "the dropped post still waits as a kept post")

    async def test_r4_still_free_refreshes_n1_once_and_asks_nothing_more(self):
        """Red on main: RED_MAIN. 'Còn trống' = the 20/11 'still free' answer: N1 confirmed now (confirmed_at
        moves), stays published with its 3 pictures, the post is dropped, no new home, and no second question
        (no 'Căn này vẫn còn trống' notice after it)."""
        uid = self.broker(phone="0905123456")
        _x, n1 = await self.x_and_n1(uid)
        self.complete(n1, uid)
        self.clock.advance(DAYS)
        old = db.get_listing(n1)
        before = self.live_ids(uid)
        mark = await self.forward(uid, tag="b")
        await self.answer(uid, self.assert_same_post_notice(mark, n1, "still free"), "Còn trống")
        await self.drain(12)
        now = db.get_listing(n1)
        self.assertEqual(self.live_ids(uid), before, f"a home was made: {self.shape(uid)}")
        self.assertEqual(now["status"], "submitted")
        self.assertGreater(now.get("confirmed_at") or 0, old.get("confirmed_at") or 0, "N1 not confirmed")
        self.assertEqual(self.photo_count(n1), 3, f"photos changed: {now['photo_file_ids']}")
        self.assertEqual(self.kept_copies(uid), [], "the post still waits")
        self.assertEqual(len(self.message_with_button_for(mark, n1)), 1, "asked a second time about N1")

    async def test_r5_rented_answer_marks_n1_rented(self):
        """Red on main: RED_MAIN. 'Đã thuê' -> N1 rented, the post dropped, no new home."""
        uid = self.broker(phone="0905123456")
        _x, n1 = await self.x_and_n1(uid)
        self.complete(n1, uid)
        before = self.live_ids(uid)
        mark = await self.forward(uid, tag="b")
        await self.answer(uid, self.assert_same_post_notice(mark, n1, "rented answer"), "Đã thuê")
        self.assertEqual(db.get_listing(n1)["status"], "rented")
        self.assertEqual(self.live_ids(uid), before, f"a home was made: {self.shape(uid)}")
        self.assertEqual(self.kept_copies(uid), [], "the post still waits")

    async def test_r6_rented_n1_still_free_makes_it_available_again(self):
        """Red on main: RED_MAIN. N1 rented, POST_P again -> named; 'Còn trống' puts N1 back to available."""
        uid = self.broker(phone="0905123456")
        _x, n1 = await self.x_and_n1(uid)
        self.complete(n1, uid)
        db.set_listing_status(n1, "rented")
        before = self.live_ids(uid)
        mark = await self.forward(uid, tag="b")
        await self.answer(uid, self.assert_same_post_notice(mark, n1, "rented N1"), "Còn trống")
        self.assertEqual(self.live_ids(uid), before, f"a home was made: {self.shape(uid)}")
        self.assertEqual(db.get_listing(n1)["status"], "submitted", "rented N1 not available again")

    async def test_r7_case_and_spaces_do_not_make_it_another_post(self):
        """Red on main: RED_MAIN; only letter case / blank lines differ (the canonical text rule)."""
        uid = self.broker(phone="0905123456")
        _x, n1 = await self.x_and_n1(uid)
        before = self.live_ids(uid)
        mark = await self.forward(uid, text=POST_P_SPACED, tag="b")
        self.assert_same_post_notice(mark, n1, "spaced copy")
        self.assertEqual(self.live_ids(uid), before, f"a home was made: {self.shape(uid)}")

    async def test_r8_text_only_forward_of_the_same_post(self):
        """Red on main: RED_MAIN for a text-only forward (no photos: nothing new)."""
        uid = self.broker(phone="0905123456")
        _x, n1 = await self.x_and_n1(uid)
        before = self.live_ids(uid)
        mark = await self.forward(uid, door="text")
        self.assert_same_post_notice(mark, n1, "text only")
        self.assertEqual(self.live_ids(uid), before, f"a home was made: {self.shape(uid)}")

    async def test_r9_text_first_then_its_album_is_one_question(self):
        """Red on main: RED_MAIN. Text forward then its album one second later (TEXTFIRST join) -> one
        question about N1, no new home."""
        uid = self.broker(phone="0905123456")
        _x, n1 = await self.x_and_n1(uid)
        before = self.live_ids(uid)
        mark = len(self.outbox)
        await self.fwd_text(uid, POST_P)
        await self.fwd_album(uid, list(photos("b")), caption=None, mg_id="late")
        await self.fire_media(uid)
        await self.drain(12)
        self.assert_same_post_notice(mark, n1, "text then album")
        self.assertEqual(len(self.message_with_button_for(mark, n1)), 1, "more than one question for one post")
        self.assertEqual(self.live_ids(uid), before, f"a home was made: {self.shape(uid)}")

    async def test_r10_second_copy_while_the_question_is_open_is_one_line(self):
        """Red on main: RED_MAIN for the first copy; the second copy (15 min later, question unanswered) asks
        again. Expected (Q7): one line 'đang chờ ... trả lời ở câu hỏi phía trên' with a button opening N1,
        no answer buttons, no new question, nothing made or kept."""
        uid = self.broker(phone="0905123456")
        _x, n1 = await self.x_and_n1(uid)
        before = self.live_ids(uid)
        first = await self.forward(uid, tag="b")
        self.assert_same_post_notice(first, n1, "first copy")
        self.clock.advance(15 * 60)
        mark = await self.forward(uid, tag="c")
        self.assertEqual(self.dup_buttons(mark), [], f"asked again: {self.dup_buttons(mark)}")
        waiting = [m for m in self.messages(mark) if "đang chờ" in (m.get("text") or "")
                   and "phía trên" in (m.get("text") or "")]
        self.assertEqual(len(waiting), 1, [(m.get("text") or "")[:120] for m in self.messages(mark)])
        self.assert_links(waiting[0], n1, "waiting line")
        self.assertFalse([b for b in self._rows(waiting[0]) if b.callback_data], "waiting line has answers")
        self.assertEqual(self.live_ids(uid), before, f"a home was made: {self.shape(uid)}")
        self.assertLessEqual(len(self.kept_copies(uid)), 1, "second copy kept as another waiting post")

    async def test_r11_other_home_in_the_same_building_is_made_once_and_never_chains(self):
        """Red on main: RED_MAIN (no 'Căn khác cùng toà'). Q3: tap it -> the bot asks the unit number or floor
        (that message names N1 and opens it); the answer 'A1502' makes ONE new home with unit_number A1502 and
        no duplicate question about N1; the next forward of POST_P (no unit in it) is N1 again, never the
        A1502 home, and makes nothing."""
        uid = self.broker(phone="0905123456")
        _x, n1 = await self.x_and_n1(uid)
        before = set(self.live_ids(uid))
        mark = await self.forward(uid, tag="b")
        msg = self.assert_same_post_notice(mark, n1, "same building")
        ask = len(self.outbox)
        await self.cb(uid, [b.callback_data for b in self._rows(msg)
                            if "cùng to" in (b.text or "").lower() and b.callback_data][0])
        await self.drain(12)
        asked = self.message_with_button_for(ask, n1)
        self.assertTrue(asked, f"unit question does not open N1: {[(m.get('text') or '')[:120] for m in self.messages(ask)]}")
        reply = len(self.outbox)
        await self.text(uid, "A1502")
        await self.drain(12)
        made = [i for i in self.live_ids(uid) if i not in before]
        self.assertEqual(len(made), 1, f"want one new home: {self.shape(uid)}")
        unit = str((db.get_listing(made[0])["parsed"] or {}).get("unit_number") or "").upper()
        self.assertEqual(unit, "A1502", db.get_listing(made[0])["parsed"])
        self.assertEqual([d for d in self.data_since(reply) if d.startswith("dup:")], [],
                         "the new home was asked about as a duplicate")
        self.clock.advance(DAYS)
        after = self.live_ids(uid)
        mark = await self.forward(uid, tag="c")
        self.assert_same_post_notice(mark, n1, "after the sibling")
        self.assertFalse(self.message_with_button_for(mark, made[0]), "the A1502 home taken as the same post")
        self.assertEqual(self.live_ids(uid), after, f"a home was made: {self.shape(uid)}")

    async def test_r12_hand_pasted_copy_is_asked_when_the_summary_is_saved(self):
        """Red on main (measured): saving the summary of a hand-pasted copy of POST_P asks nothing and keeps a
        second draft ('em lưu nháp rồi'). Expected (Q6): the same one question about N1; Bỏ leaves no new home."""
        uid = self.broker(phone="0905123456")
        _x, n1 = await self.x_and_n1(uid)
        before = self.live_ids(uid)
        mark = await self.forward(uid, tag="b", door="hand_album")
        await self.answer(uid, self.assert_same_post_notice(mark, n1, "hand pasted"), "Bỏ")
        self.assertEqual(self.live_ids(uid), before, f"a home was made: {self.shape(uid)}")

    async def test_r13_the_usual_duplicate_question_opens_the_old_home(self):
        """Red on main: the usual question (price edited) has '👀 Xem tin cũ' as a callback (dup:view), not a
        button opening the old home. Link rule 21/11: it must open the home it names in the mini app."""
        uid = self.broker(phone="0905123456")
        _x, n1 = await self.x_and_n1(uid)
        mark = await self.forward(uid, text=POST_P_PRICE, tag="b")
        named = [m for m in self.messages(mark) if any((b.callback_data or "").startswith("dup:")
                                                      for b in self._rows(m))]
        self.assertTrue(named, "no duplicate question")
        old_ids = {d.split(":", 3)[3] for d in self.dup_buttons(mark) if d.startswith("dup:update:")}
        self.assertTrue(old_ids, self.dup_buttons(mark))
        for oid in old_ids:
            self.assert_links(named[-1], oid, "usual duplicate question")


class TestControls(SameCase):
    """What does NOT change. Green on main 35bac9ec."""

    async def test_control_price_edit_is_not_the_same_post(self):
        """Same pictures, price edited in the text -> the usual duplicate question (Vẫn tạo mới + Cập nhật)."""
        uid = self.broker(phone="0905123456")
        await self.x_and_n1(uid)
        mark = await self.forward(uid, text=POST_P_PRICE, tag="b")
        data = self.dup_buttons(mark)
        self.assertTrue([d for d in data if d.startswith("dup:save")], f"usual question gone: {data}")
        self.assertTrue([d for d in data if d.startswith("dup:update")], f"no update offered: {data}")

    async def test_control_new_picture_is_not_the_same_post(self):
        """Same text plus one picture N1 does not have -> the usual duplicate question (the update adds it)."""
        uid = self.broker(phone="0905123456")
        await self.x_and_n1(uid)
        mark = await self.forward(uid, files=list(photos("b")) + ["bnew"], tag="b")
        data = self.dup_buttons(mark)
        self.assertTrue([d for d in data if d.startswith("dup:save")], f"usual question gone: {data}")
        self.assertTrue([d for d in data if d.startswith("dup:update")], f"no update offered: {data}")

    async def test_control_deleted_n1_is_never_named(self):
        """N1 deleted -> it is not the post's home; the forward goes the usual way (asks about X)."""
        uid = self.broker(phone="0905123456")
        x_id, n1 = await self.x_and_n1(uid)
        db.set_listing_status(n1, "deleted")
        mark = await self.forward(uid, tag="b")
        self.assertFalse(self.message_with_button_for(mark, n1), "deleted N1 offered")
        data = self.dup_buttons(mark)
        self.assertTrue([d for d in data if d.startswith("dup:save")], f"usual question gone: {data}")
        self.assertTrue([d for d in data if x_id in d], f"X not asked: {data}")

    async def test_control_other_brokers_post_is_not_applied(self):
        """Another broker sent POST_P before: this broker's first forward makes his own home, no question."""
        other = self.broker(phone="0905999888")
        await self.forward(other, tag="d")
        other_ids = [r["id"] for r in self.live(other)]
        self.assertEqual(len(other_ids), 1, "fixture: other broker has no home")
        self.clock.advance(DAYS)
        uid = self.broker(phone="0905123456")
        mark = await self.forward(uid, tag="e")
        self.assertEqual(self.dup_buttons(mark), [], "asked about another broker's home")
        self.assertEqual(len(self.live(uid)), 1, self.shape(uid))
        self.assertFalse(self.message_with_button_for(mark, other_ids[0]), "other broker's home named")

    async def test_control_repeat_within_ten_minutes_is_still_received(self):
        """The same forward again inside ten minutes, same file ids -> 'đã gửi nội dung này rồi' (repeat),
        nothing made, no question (paste_drafts.recent_same_intake, unchanged)."""
        uid = self.broker(phone="0905123456")
        await self.forward(uid, tag="f")
        before = self.live_ids(uid)
        self.clock.advance(60)
        mark = await self.forward(uid, files=photos("f"), tag="f2")
        self.assertEqual(self.dup_buttons(mark), [], "repeat asked a duplicate question")
        self.assertTrue(any("đã gửi nội dung này rồi" in (m.get("text") or "") for m in self.messages(mark)),
                        [(m.get("text") or "")[:120] for m in self.messages(mark)])
        self.assertEqual(self.live_ids(uid), before, self.shape(uid))
