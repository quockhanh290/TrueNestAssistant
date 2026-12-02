"""Cổng vòng 2 của PHOTOLATEST (Khanh 01/12): các ca còn hở sau cổng 1.

Đặc tả: docs/design/photo-latest-post-2026-12-01.md mục 1b và mục 6.
1. Thẻ A đang chờ là bài mới nhất, ảnh vào A, 30 giây sau chữ căn C: ảnh chuyển sang C, có câu chuyển + nút Trả ảnh.
2. Thẻ A chờ + nháp B mới nhất, ảnh vào B, rồi chữ căn C: ảnh chuyển (phủ ghi nhớ ảnh trong _attach_recent_photos).
3. Nút «Trả ảnh về bài cũ» vẫn chạy sau khi bot khởi động lại (bộ nhớ phiên mất, chỉ còn KEPT_KEYS).
4. Nút ảnh lẻ «của căn đang chờ» bấm MUỘN khi căn đã lưu: hỏi Có/Không, có hay không có câu hỏi trong phiên, có hay
   không khởi động lại đều như nhau.  Có -> ảnh vào căn đã lưu; Không -> không ảnh nào vào căn, báo một câu.

Run: python -m pytest tests/acceptance/intake2/test_photo_latest_gate2.py -q --timeout=120
"""
import _layout  # noqa: F401
import copy
import sys
from pathlib import Path

_HERE = Path(__file__).resolve().parent
if str(_HERE) not in sys.path:
    sys.path.insert(0, str(_HERE))

import test_photo_latest_post as base  # noqa: E402
import test_intake2 as t2  # noqa: E402
from test_intake2 import TEXT_C  # noqa: E402
from core import state_persistence  # noqa: E402

db = base.db
feat_intake = base.feat_intake


class Gate2Case(base.TestPhotoMovesToNewText):
    def restart(self, uid):
        """A bot restart: user_data keeps only the persisted intake keys; the in-process holds are gone."""
        ud = self.ud(uid)
        kept = copy.deepcopy(state_persistence.kept_part(ud))
        dict.clear(ud)
        dict.update(ud, kept)
        for store in (feat_intake._buffers, feat_intake._quiet_photos):
            store.pop(uid, None)

    def yes_no(self, mark):
        """The Có / Không buttons of the last question after mark (labels as in the spec, mục 6)."""
        for m in reversed(self.outbox[mark:]):
            rows = getattr(m.get("markup"), "inline_keyboard", None) or []
            btns = [b for row in rows for b in row if b.callback_data]
            yes = [b.callback_data for b in btns if b.text.strip().startswith("Có")]
            no = [b.callback_data for b in btns if b.text.strip().startswith("Không")]
            if yes and no:
                return yes[0], no[0]
        self.fail(f"no Có/Không question: {[(m.get('text') or '')[:60] for m in self.outbox[mark:]]}")


class TestMoveFromTheCard(Gate2Case):
    async def test_1_card_is_latest_photo_then_new_home_text_moves_the_photo(self):
        uid = self.broker()
        lid = await self.summary_waiting(uid)
        self.clock.advance(6)
        await self.photo(uid, "late")
        await self.fire_flush(uid)
        self.assertEqual(db.get_listing(lid)["photo_file_ids"], ["pa", "late"], self.shape(uid))
        self.clock.advance(30)
        mark = len(self.outbox)
        await self.hand_text(uid, TEXT_C)
        await self.drain()
        self.assertEqual(self.record_with(uid, "studio")[1], ["late"], f"photo did not move to C: {self.shape(uid)}")
        self.assertEqual(db.get_listing(lid)["photo_file_ids"], ["pa"], "photo still on card A")
        self.assertEqual(len(self.move_notice(mark)), 1, f"broker not told once: {self.said_since(mark)}")
        self.button("paste:photoback:", mark=mark)

    async def test_2_card_and_latest_kept_b_photo_then_new_home_text_moves_the_photo(self):
        uid = self.broker()
        lid, _b = await self.card_then_kept_b(uid)
        self.clock.advance(6)
        await self.photo(uid, "late")
        await self.fire_flush(uid)
        self.assertEqual(self.b_photos(uid), ["late"], self.shape(uid))
        self.clock.advance(30)
        mark = len(self.outbox)
        await self.hand_text(uid, TEXT_C)
        await self.drain()
        self.assertEqual(self.record_with(uid, "studio")[1], ["late"], f"photo did not move to C: {self.shape(uid)}")
        self.assertEqual(self.b_photos(uid), [], self.shape(uid))
        self.assertEqual(db.get_listing(lid)["photo_file_ids"], ["pa"])
        self.assertEqual(len(self.move_notice(mark)), 1, self.said_since(mark))


class TestBackAfterRestart(Gate2Case):
    async def test_3_back_button_works_after_a_restart(self):
        uid = self.broker()
        await self.photo_on_b(uid)
        self.clock.advance(30)
        mark = len(self.outbox)
        await self.hand_text(uid, TEXT_C)
        self.assertEqual(self.record_with(uid, "studio")[1], ["late"], self.shape(uid))
        data = self.button("paste:photoback:", mark=mark)
        self.restart(uid)
        mark = len(self.outbox)
        await self.cb(uid, data)
        await self.drain()
        self.assertEqual(self.b_photos(uid), ["late"], f"{self.said_since(mark)} {self.shape(uid)}")
        self.assertEqual(self.record_with(uid, "studio")[1], [], self.shape(uid))

    async def moved_back_button(self, uid):
        await self.photo_on_b(uid)
        self.clock.advance(30)
        mark = len(self.outbox)
        await self.hand_text(uid, TEXT_C)
        self.assertEqual(self.record_with(uid, "studio")[1], ["late"], self.shape(uid))
        return self.button("paste:photoback:", mark=mark)

    async def test_3b_restart_within_5_seconds_of_the_tap_then_second_tap_no_duplicate(self):
        """Cổng 3: persistence writes every 5 s; a restart before it restores the button state from BEFORE the tap."""
        uid = self.broker()
        data = await self.moved_back_button(uid)
        stale = copy.deepcopy(state_persistence.kept_part(self.ud(uid)))
        await self.cb(uid, data)
        await self.drain()
        self.restart(uid)
        dict.clear(self.ud(uid))
        dict.update(self.ud(uid), stale)
        mark = len(self.outbox)
        await self.cb(uid, data)
        await self.drain()
        self.assertEqual(self.b_photos(uid), ["late"], f"photo doubled on the old post: {self.shape(uid)}")
        self.assertEqual(self.record_with(uid, "studio")[1], [], self.shape(uid))
        self.assertTrue(self.said_since(mark), "second tap got no reply")

    async def test_3c_back_button_entry_expires_after_24_hours_and_the_tap_is_answered(self):
        """Cổng 3 (đặc tả 1b): a photo_back entry lives 24 h; past it the persisted state no longer holds it (KEPT_KEYS
        does not grow forever) and a tap gets one reply, the photo stays where it is."""
        uid = self.broker()
        data = await self.moved_back_button(uid)
        self.clock.advance(24 * 3600 + 1)
        self.restart(uid)
        self.assertFalse(self.ud(uid).get("photo_back"), f"expired entry still kept: {self.ud(uid).get('photo_back')}")
        mark = len(self.outbox)
        await self.cb(uid, data)
        await self.drain()
        self.assertEqual(len(self.said_since(mark)), 1, f"want one reply: {self.said_since(mark)}")
        self.assertEqual(self.record_with(uid, "studio")[1], ["late"], self.shape(uid))
        self.assertEqual(self.b_photos(uid), [], self.shape(uid))


class TestLateCurOnSavedListing(Gate2Case, t2.TestG_LatePhoto):
    """Khanh 01/12 (popup): late «của căn đang chờ» on a SAVED listing asks Có/Không, the same with or without the
    question in the session and with or without a restart."""

    async def asked_in_session(self, uid, restart=False):
        lid, _b, mark = await self.late_photo_question(uid)
        data = self.button("paste:cur:", mark=mark)
        await self.cb(uid, f"cfm:save:{lid}")
        await self.drain()
        if restart:
            self.restart(uid)
        return lid, data, "late"

    async def hold_in_db_only(self, uid):
        """PHOTOBTN shape: the held photo exists only in the DB, no question in the session (e.g. after a restart)."""
        lid = await self.summary_waiting(uid)
        await self.cb(uid, f"cfm:save:{lid}")
        await self.drain()
        hold = db.hold_photos_for_choice(uid, ["L9"])
        self.restart(uid)
        return lid, f"paste:cur:{lid}:{hold}", "L9"

    async def tap_and_answer(self, uid, lid, data, fid, answer):
        before = db.get_listing(lid)["photo_file_ids"]
        mark = len(self.outbox)
        await self.cb(uid, data)
        await self.drain()
        self.assertEqual(db.get_listing(lid)["photo_file_ids"], before, "photo added before the broker said Có")
        yes, no = self.yes_no(mark)
        mark = len(self.outbox)
        await self.cb(uid, yes if answer else no)
        await self.drain()
        self.assertTrue(self.said_since(mark), "no reply after the answer")
        want = before + [fid] if answer else before
        self.assertEqual(db.get_listing(lid)["photo_file_ids"], want, self.said_since(mark))
        if not answer:
            # Cổng 3 (Khanh 01/12 mục 6 "Không -> bỏ ảnh"): the photo leaves the hold; a later Có adds nothing.
            hold_id = "ph:" + data.partition(":ph:")[2]
            self.assertFalse(db.peek_held_photos(uid, hold_id), "photo still held after Không")
            await self.cb(uid, yes)
            await self.drain()
            self.assertEqual(db.get_listing(lid)["photo_file_ids"], before, "Có after Không added the photo")

    async def test_4a_question_in_session_yes_adds_the_photo(self):
        uid = self.broker()
        lid, data, fid = await self.asked_in_session(uid)
        await self.tap_and_answer(uid, lid, data, fid, True)

    async def test_4b_question_in_session_no_adds_nothing(self):
        uid = self.broker()
        lid, data, fid = await self.asked_in_session(uid)
        await self.tap_and_answer(uid, lid, data, fid, False)

    async def test_4c_question_in_session_then_restart_still_asks(self):
        uid = self.broker()
        lid, data, fid = await self.asked_in_session(uid, restart=True)
        await self.tap_and_answer(uid, lid, data, fid, True)

    async def test_4d_hold_only_in_db_yes_adds_the_photo(self):
        uid = self.broker()
        lid, data, fid = await self.hold_in_db_only(uid)
        await self.tap_and_answer(uid, lid, data, fid, True)

    async def test_4e_hold_only_in_db_no_adds_nothing(self):
        uid = self.broker()
        lid, data, fid = await self.hold_in_db_only(uid)
        await self.tap_and_answer(uid, lid, data, fid, False)


for _cls in (TestMoveFromTheCard, TestBackAfterRestart, TestLateCurOnSavedListing):
    for _name in list(vars(base.TestPhotoMovesToNewText)) + [n for n in dir(t2.TestG_LatePhoto) if n.startswith("test_")]:
        if _name.startswith("test_") and _name not in _cls.__dict__:
            setattr(_cls, _name, None)
del _cls, _name
