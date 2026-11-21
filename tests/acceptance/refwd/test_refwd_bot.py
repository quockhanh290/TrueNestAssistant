"""REFWD bot acceptance tests (Opus, 21/11/2026). Spec: .coord/refwd/spec.md. Harness: refwd_common.py.

Owner decision 21/11: the broker forwards THE SAME post again (same content as a post he sent before) ->
the bot says this post is already the home N1 (name), with "Cập nhật căn đó" / "Bỏ"; it makes no new
home and never asks the "có phải căn ... không" chain again.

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


class TestSamePostAgain(RefwdCase):
    async def test_r1_second_forward_names_n1_and_makes_nothing(self):
        """Red on main (measured 21/11): the second forward of POST_P asks 'Tin này có vẻ giống tin ...'
        about N1 with 'Vẫn tạo mới' again; tapping it makes N2, then N3 ... (the chain)."""
        uid = self.broker(phone="0905123456")
        x_id, n1 = await self.x_and_n1(uid)
        before = self.live_ids(uid)
        mark = await self.forward(uid, tag="b")
        self.assert_same_post_notice(mark, n1, "second forward")
        self.assertEqual(self.live_ids(uid), before, f"a home was made: {self.shape(uid)}")
        self.assertNotIn(x_id, " ".join(self.dup_buttons(mark)), "X asked about again")

    async def test_r2_third_forward_is_still_n1_not_a_chain(self):
        """Red on main: unanswered second notice, third forward -> still N1, still no new home
        (main asks 'Vẫn tạo mới' each time)."""
        uid = self.broker(phone="0905123456")
        _x, n1 = await self.x_and_n1(uid)
        before = self.live_ids(uid)
        await self.forward(uid, tag="b")
        self.clock.advance(DAYS)
        mark = await self.forward(uid, tag="c")
        self.assert_same_post_notice(mark, n1, "third forward")
        self.assertEqual(self.live_ids(uid), before, f"a home was made: {self.shape(uid)}")

    async def test_r3_drop_keeps_n1_as_it_is_and_leaves_nothing_behind(self):
        """Red on main: there is no 'Bỏ' on the question. Bỏ = the forwarded post is thrown away, N1 keeps
        its data, photos and status, no new home, no kept post left waiting."""
        uid = self.broker(phone="0905123456")
        _x, n1 = await self.x_and_n1(uid)
        old = db.get_listing(n1)
        before = self.live_ids(uid)
        mark = await self.forward(uid, tag="b")
        msg = self.assert_same_post_notice(mark, n1, "drop")
        drop = [b.callback_data for row in msg["markup"].inline_keyboard for b in row if "Bỏ" in (b.text or "")]
        await self.cb(uid, drop[0])
        await self.drain(12)
        now = db.get_listing(n1)
        self.assertEqual(self.live_ids(uid), before, f"a home was made: {self.shape(uid)}")
        self.assertEqual((now["status"], now["parsed"], now["photo_file_ids"]),
                         (old["status"], old["parsed"], old["photo_file_ids"]), "N1 changed by Bỏ")
        self.assertEqual([r for r in db.list_paste_drafts(uid) if "PHAN TRỌNG TUỆ" in (r.get("raw_text") or "")],
                         [], "the dropped post still waits as a kept post")

    async def test_r4_update_keeps_one_home_and_does_not_double_the_photos(self):
        """Red on main: the notice does not exist (assert_same_post_notice). Cập nhật căn đó: the post goes
        into N1, no new home, N1 keeps its 3 pictures (the same pictures are not added a second time)."""
        uid = self.broker(phone="0905123456")
        _x, n1 = await self.x_and_n1(uid)
        before = self.live_ids(uid)
        mark = await self.forward(uid, tag="b")
        msg = self.assert_same_post_notice(mark, n1, "update")
        upd = [b.callback_data for row in msg["markup"].inline_keyboard for b in row
               if (b.callback_data or "").startswith("dup:update") and n1 in b.callback_data]
        await self.cb(uid, upd[0])
        await self.drain(12)
        await self.tap_conflicts(uid, mark)
        self.assertEqual(self.live_ids(uid), before, f"a home was made: {self.shape(uid)}")
        self.assertEqual(self.photo_count(n1), 3, f"photos doubled: {db.get_listing(n1)['photo_file_ids']}")

    async def test_r5_case_and_spaces_do_not_make_it_another_post(self):
        """Red on main: same as r1; only letter case / blank lines differ (the canonical text rule)."""
        uid = self.broker(phone="0905123456")
        _x, n1 = await self.x_and_n1(uid)
        before = self.live_ids(uid)
        mark = await self.forward(uid, text=POST_P_SPACED, tag="b")
        self.assert_same_post_notice(mark, n1, "spaced copy")
        self.assertEqual(self.live_ids(uid), before, f"a home was made: {self.shape(uid)}")

    async def test_r6_text_only_forward_of_the_same_post(self):
        """Red on main: a text-only forward of POST_P (no photos: nothing new) asks with 'Vẫn tạo mới'."""
        uid = self.broker(phone="0905123456")
        _x, n1 = await self.x_and_n1(uid)
        before = self.live_ids(uid)
        mark = await self.forward(uid, door="text")
        self.assert_same_post_notice(mark, n1, "text only")
        self.assertEqual(self.live_ids(uid), before, f"a home was made: {self.shape(uid)}")

    async def test_r7_text_first_then_its_album_is_one_notice(self):
        """Red on main: text forward then its album one second later (TEXTFIRST join) -> one same-post notice
        for N1 and no new home."""
        uid = self.broker(phone="0905123456")
        _x, n1 = await self.x_and_n1(uid)
        before = self.live_ids(uid)
        mark = len(self.outbox)
        await self.fwd_text(uid, POST_P)
        await self.fwd_album(uid, list(photos("b")), caption=None, mg_id="late")
        await self.fire_media(uid)
        await self.drain(12)
        self.assert_same_post_notice(mark, n1, "text then album")
        self.assertEqual(len(self.message_with_button_for(mark, n1)), 1, "more than one notice for one post")
        self.assertEqual(self.live_ids(uid), before, f"a home was made: {self.shape(uid)}")

    async def test_r8_rented_n1_is_named_and_update_makes_it_free_again(self):
        """Red on main: N1 rented, POST_P forwarded again -> main asks with 'Vẫn tạo mới'. Expected: the notice
        names N1; Cập nhật puts it back to available (DUPUPDATE r1 meaning)."""
        uid = self.broker(phone="0905123456")
        _x, n1 = await self.x_and_n1(uid)
        self.complete(n1, uid)
        db.set_listing_status(n1, "rented")
        before = self.live_ids(uid)
        mark = await self.forward(uid, tag="b")
        msg = self.assert_same_post_notice(mark, n1, "rented N1")
        upd = [b.callback_data for row in msg["markup"].inline_keyboard for b in row
               if (b.callback_data or "").startswith("dup:update") and n1 in b.callback_data]
        await self.cb(uid, upd[0])
        await self.drain(12)
        await self.tap_conflicts(uid, mark)
        self.assertEqual(self.live_ids(uid), before, f"a home was made: {self.shape(uid)}")
        self.assertEqual(db.get_listing(n1)["status"], "submitted", "rented N1 not available again")


class TestControls(RefwdCase):
    """What does NOT change. Green on main 35bac9ec."""

    async def test_control_price_edit_is_not_the_same_post(self):
        """Same pictures, price edited in the text -> the usual duplicate question (Vẫn tạo mới + Cập nhật)."""
        uid = self.broker(phone="0905123456")
        _x, n1 = await self.x_and_n1(uid)
        mark = await self.forward(uid, text=POST_P_PRICE, tag="b")
        data = self.dup_buttons(mark)
        self.assertTrue([d for d in data if d.startswith("dup:save")], f"usual question gone: {data}")
        self.assertTrue([d for d in data if d.startswith("dup:update")], f"no update offered: {data}")

    async def test_control_new_picture_is_not_the_same_post(self):
        """Same text plus one picture N1 does not have -> the usual duplicate question (the update adds it)."""
        uid = self.broker(phone="0905123456")
        _x, n1 = await self.x_and_n1(uid)
        files = list(photos("b")) + ["bnew"]
        mark = await self.forward(uid, files=files, tag="b")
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
