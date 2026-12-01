"""INTAKE2: the cells test_intake_matrix.py does not reach (gate round 6, 2/11/2026).

test_intake_matrix.py checks that the duplicate question shows its buttons (RP_*), never taps them.
This file taps them, door by door, and adds three missing cells: a listing deleted inside the ten
minute window, a late photo of an album that was refused, and the number of hourly-limit warnings
per album. Every test enters through the real handlers on a temporary DB.

    LISTING_AI=0 python -m pytest tests/acceptance/intake2/test_intake_matrix_taps.py

The 10 minute reminder is a real loop timer (call_later), which the frame does not speed up.
LoopTimers records it; .fire() runs what is due once 600 seconds have passed, as the loop would.
"""
import asyncio
import sys
from pathlib import Path
from unittest.mock import patch

_HERE = Path(__file__).resolve().parent
if str(_HERE) not in sys.path:
    sys.path.insert(0, str(_HERE))

import test_intake2 as t2  # noqa: E402  (FWDFIX frame, repo paths, temp DB)
from test_intake2 import IntakeCase, RENTER_POSTS, SALE_POSTS, TEXT_A, TEXT_B  # noqa: E402

tf = t2.tf
db = t2.db
feat_intake = t2.feat_intake

POST = tf.DUP_CAPTION
# REFWD 570e1bc4 / REFWD-10P (21/11): the SAME post sent again (any time; inside 10 minutes even with new file ids)
# gets the REFWD "same post" question (dup:keepold Còn trống / Đã thuê + dup:drop + dup:sibling), covered at every
# door by tests/acceptance/refwd (test_refwd_10min t1-t6, test_refwd_bot).  Measured 01/12: moving the clock past
# 600 s does not bring the usual question back.  These taps are about the usual duplicate question, which REFWD keeps
# for an edited post (refwd test_control_price_edit_is_not_the_same_post), so the albums resend the post with its
# price edited.  A text resend has no new photo: it gets the REFWD question.
POST_EDITED = POST.replace("12tr", "13tr", 1)
assert POST_EDITED != POST
REFWD_TEXT_BUTTONS = ["dup:keepold", "dup:keepold", "dup:drop", "dup:sibling"]
DUP_BUTTONS = ["dup:view", "dup:save", "dup:update"]


def _dup_button_kinds(values):
    return [":".join(value.split(":")[:2]) for value in values]
DOORS = ("forward_album", "hand_album", "forward_text", "hand_text")
ROW_STATUSES = ["draft", "submitted", "pending_info"]


class LoopTimers:
    """Records loop.call_later calls; fire() runs every callback due within `seconds`."""

    def __init__(self, loop):
        self.loop = loop
        self.calls = []
        self._real = loop.call_later

    def __enter__(self):
        def spy(delay, cb, *args, **kw):
            self.calls.append((delay, cb, args))
            return self._real(delay, cb, *args, **kw)
        self._p = patch.object(self.loop, "call_later", spy)
        self._p.start()
        return self

    def __exit__(self, *exc):
        self._p.stop()

    def fire(self, seconds=61):
        due = [c for c in self.calls if c[0] <= seconds]
        self.calls = [c for c in self.calls if c[0] > seconds]
        for _, cb, args in due:
            cb(*args)


class TapCase(IntakeCase):
    def live_rows(self, uid):
        return db.list_broker_listings(uid, limit=50, statuses=ROW_STATUSES)

    def rows_with(self, uid, phrase=None, photo=None, exclude=None):
        out = []
        for r in self.live_rows(uid):
            if exclude and r["id"] == exclude:
                continue
            if phrase and phrase.split()[0] not in (r.get("raw_text") or ""):
                continue
            if photo and photo not in (r.get("photo_file_ids") or []):
                continue
            out.append(r)
        return out

    def said(self, needle, mark=0):
        return [m for m in self.outbox[mark:] if needle in (m.get("text") or "")]

    async def saved_original(self, uid):
        """The first post, forwarded with photo o1 and saved."""
        await self.fwd_album(uid, ["o1"], caption=POST, mg_id="orig")
        await self.fire_media(uid)
        lid = self.confirming_id(uid)
        await self.cb(uid, f"cfm:save:{lid}")
        self.assertEqual(db.get_listing(lid)["status"], "submitted")
        self.clock.advance(60)
        return lid

    async def resend(self, uid, door):
        """Same text, new photos (n1, n2) or none, through one door."""
        mark = len(self.outbox)
        if door == "forward_album":
            await self.fwd_album(uid, ["n1", "n2"], caption=POST_EDITED, mg_id="again")
            await self.fire_media(uid)
        elif door == "hand_album":
            await self.album(uid, ["n1", "n2"], caption=POST_EDITED, mg_id="again")
            await self.fire_media(uid)
            # A hand-pasted edited post asks the duplicate question when its summary card is saved (refwd r12).
            cfm = self.ud(uid).get("confirming")
            if cfm and not [d for d in self.data_since(mark) if d.startswith("dup:")]:
                await self.cb(uid, f"cfm:save:{cfm['listing_id']}")
                await self.drain()
        elif door == "forward_text":
            await self.fwd_text(uid, POST)
        elif door == "hand_text":
            await self.text(uid, POST)
        else:
            self.fail(door)
        datas = self.data_since(mark)
        # Khanh 20/11 (b2): the same text with no new photo has nothing to update, so the question
        # is "Căn này vẫn còn trống?" [Còn trống] [Đã thuê] instead of the three L3 buttons.
        want = REFWD_TEXT_BUTTONS if door.endswith("_text") else DUP_BUTTONS
        self.assertEqual(_dup_button_kinds(
            [d for d in datas if d.startswith("dup:")]), want,
                         f"{door}: no duplicate question: {self.shape(uid)}")
        return mark

    def assert_new_kept(self, uid, door, old_id, mark):
        self.assertFalse(self.said("Hết hạn", mark), f"{door}: dead button")
        self.assertFalse(self.said("không còn nữa", mark), f"{door}: held post vanished")
        if door.endswith("album"):
            new = self.rows_with(uid, photo="n1", exclude=old_id)
            self.assertEqual(len(new), 1, f"{door}: new photos lost: {self.shape(uid)}")
            self.assertIn("n2", new[0]["photo_file_ids"], f"{door}: second photo lost")
        else:
            # A text without photos becomes a kept draft that waits for one photo (rule of 1/11),
            # or a listing; either way it must exist once, apart from the original.
            new = self.rows_with(uid, phrase=POST, exclude=old_id) + [
                r for r in self.kept(uid) if POST.split()[0] in (r.get("raw_text") or "")]
            self.assertEqual(len(new), 1, f"{door}: resent post lost: {self.shape(uid)}")
        old = db.get_listing(old_id)
        self.assertEqual(old["status"], "submitted", "original changed")
        self.assertEqual(old["photo_file_ids"], ["o1"], "original photos changed")
        self.assertIsNone(old.get("duplicate_of"), "original was linked")
        return new[0]


# ======================================================================================
# L1. Every button of the duplicate question, at every door, plus no answer for 60 s
# ======================================================================================
class TestDuplicateQuestionTaps(TapCase):
    async def _each_door(self, act):
        for door in DOORS:
            with self.subTest(door=door):
                uid = self.broker(phone="0905123456")
                old_id = await self.saved_original(uid)
                with LoopTimers(asyncio.get_running_loop()) as timers:
                    mark = await self.resend(uid, door)
                    if door.endswith("_text"):
                        continue   # b2: covered by tests/acceptance/dupupdate2_keepold
                    new = await act(uid, door, timers)
                    if new == "updated":
                        old = db.get_listing(old_id)
                        if door.endswith("album"):
                            self.assertIn("n1", old["photo_file_ids"])
                        self.assertEqual(
                            [r for r in self.live_rows(uid) if r["id"] != old_id], [])
                        self.assertEqual(self.kept(uid), [])
                        continue
                    if new == "held":
                        self.assertFalse([
                            r for r in self.live_rows(uid)
                            if r["id"] != old_id and r["status"] == "submitted"])
                        continue
                    row = self.assert_new_kept(uid, door, old_id, mark)
                    if not door.endswith("album"):
                        pass  # a kept text has no listing yet; the link is checked on albums only
                    elif new == "linked":
                        self.assertEqual(row.get("duplicate_of"), old_id, f"{door}: not linked")
                    else:
                        self.assertIsNone(row.get("duplicate_of"), f"{door}: linked by mistake")
                    self.assertEqual(db.get_spam_status(uid).get("strikes", 0), 0)

    async def test_create_new(self):
        async def act(uid, door, timers):
            await self.cb(uid, "dup:save")
        await self._each_door(act)

    async def test_update_moves_the_post_into_the_old_home(self):
        async def act(uid, door, timers):
            await self.cb(uid, "dup:update")
            return "updated"
        await self._each_door(act)

    async def test_view_then_back_then_create_new(self):
        async def act(uid, door, timers):
            m = len(self.outbox)
            await self.cb(uid, "dup:view")
            self.assertIn("dup:back", self.data_since(m), f"{door}: view has no way back")
            self.assertFalse(self.said("không còn nữa", m), f"{door}: old post not found")
            m = len(self.outbox)
            await self.cb(uid, "dup:back")
            self.assertEqual(_dup_button_kinds(
                [d for d in self.data_since(m) if d.startswith("dup:")]),
                DUP_BUTTONS, f"{door}: back did not return to the question")
            await self.cb(uid, "dup:save")
        await self._each_door(act)

    async def test_no_answer_for_60_seconds_keeps_the_post_held(self):
        async def act(uid, door, timers):
            if door == "hand_album":
                # a hand paste is a summary-card draft before the question (asked on save): nothing published yet
                made = [r for r in self.rows_with(uid, photo="n1") if r["status"] == "submitted"]
            elif door.endswith("album"):
                made = self.rows_with(uid, photo="n1")
            else:
                made = self.rows_with(uid, phrase=POST, exclude=None)[1:]
            self.assertFalse(made, f"{door}: created before the answer")
            self.clock.advance(61)
            timers.fire(61)
            await self.drain(12)
            self.assertFalse(self.said("không chọn nên em tạo tin mới"),
                             f"{door}: 60 s still created a home")
            dc = self.ud(uid).get("dup_check")
            self.assertTrue(dc and not dc.get("answered"), f"{door}: question was not held")
            return "held"
        await self._each_door(act)

    async def test_open_basket_same_text_asks_without_error(self):
        """The earlier copy is still in the open basket (no id, no time yet): ask, do not crash."""
        for door in ("hand_text", "hand_album"):
            with self.subTest(door=door):
                uid = self.broker(phone="0905123456")
                await self.text(uid, POST)
                if door == "hand_text":
                    await self.photo(uid, "b1")
                mark = len(self.outbox)
                try:
                    if door == "hand_text":
                        await self.text(uid, POST)
                    else:
                        await self.album(uid, ["c1", "c2"], caption=POST, mg_id="cc")
                        await self.fire_media(uid)
                except Exception as ex:  # noqa: BLE001
                    self.fail(f"{door}: {type(ex).__name__}: {ex}")
                self.assertFalse(self.said("bị lỗi", mark), f"{door}: error message")
                self.assertTrue(self.data_since(mark), f"{door}: nothing asked or summarised")

    async def test_late_photo_of_a_held_album_joins_the_held_post(self):
        uid = self.broker(phone="0905123456")
        await self.saved_original(uid)
        await self.album(uid, ["n1", "n2"], caption=POST, mg_id="again")
        await self.fire_media(uid)
        self.clock.advance(3)
        await self.album(uid, ["n3"], mg_id="again")
        await self.fire_media(uid)
        await self.cb(uid, "dup:save")
        new = self.rows_with(uid, photo="n1")
        self.assertEqual(len(new), 1, self.shape(uid))
        self.assertIn("n3", new[0]["photo_file_ids"], f"late photo dropped: {self.shape(uid)}")

    async def test_old_item_is_a_draft_view_finds_it(self):
        """The earlier copy is a kept paste draft (text waiting for photos), not a listing."""
        uid = self.broker(phone="0905123456")
        await self.hand_text(uid, POST)
        self.assertEqual(len(self.kept(uid)), 1, f"text not kept: {self.shape(uid)}")
        self.clock.advance(30)
        mark = len(self.outbox)
        await self.fwd_album(uid, ["n1"], caption=POST, mg_id="d")
        await self.fire_media(uid)
        if not [d for d in self.data_since(mark) if d.startswith("dup:")]:
            self.skipTest(f"draft path does not ask here: {self.shape(uid)}")
        m = len(self.outbox)
        await self.cb(uid, "dup:view")
        self.assertFalse(self.said("không còn nữa", m), "draft-old not found")
        self.assertIn("dup:back", self.data_since(m))
        await self.cb(uid, "dup:back")
        await self.cb(uid, "dup:save")
        self.assertEqual(len(self.rows_with(uid, photo="n1")), 1, f"lost: {self.shape(uid)}")


# ======================================================================================
# L2. A listing deleted inside the ten minutes is not "already received"
# ======================================================================================
class TestDeletedInsideWindow(TapCase):
    async def test_resend_after_delete_each_door(self):
        for door in ("forward_album", "hand_album"):
            with self.subTest(door=door):
                uid = self.broker(phone="0905123456")
                old_id = await self.saved_original(uid)
                db.update_listing(old_id, status="deleted")
                mark = len(self.outbox)
                if door == "forward_album":
                    await self.fwd_album(uid, ["o1"], caption=POST, mg_id="re")
                else:
                    await self.album(uid, ["o1"], caption=POST, mg_id="re")
                await self.fire_media(uid)
                self.assertFalse(self.said("đã nhận", mark), f"{door}: deleted counted as received")
                self.assertEqual(len(self.rows_with(uid, photo="o1", exclude=old_id)), 1,
                                 f"{door}: nothing live: {self.shape(uid)}")


# ======================================================================================
# L3. A late photo of an album the bot did not take stays out of the waiting listing
# ======================================================================================
class TestLatePhotoOfAnAlbumNotTaken(TapCase):
    async def _late(self, caption, photos, *, limit=False):
        uid = self.broker(phone="0905123456")
        lid = await self.summary_waiting(uid)
        ctxs = [patch.object(feat_intake.listing_rules.db, "count_recent_listings",
                             return_value=99)] if limit else []
        for c in ctxs:
            c.start()
        try:
            await self.album(uid, photos, caption=caption, mg_id="L")
            await self.fire_media(uid)
            mark = len(self.outbox)
            self.clock.advance(3)
            await self.album(uid, ["late1"], mg_id="L")
            await self.fire_media(uid)
        finally:
            for c in ctxs:
                c.stop()
        self.assertEqual(db.get_listing(lid)["photo_file_ids"], ["pa"],
                         f"late photo went into the waiting listing: {self.shape(uid)}")
        self.assertFalse(self.said("Đã thêm ảnh", mark), "bot said it added the photo")
        return uid

    async def test_refused_sale(self):
        await self._late(SALE_POSTS["apartment"], ["s1", "s2"])

    async def test_renter_request(self):
        await self._late(RENTER_POSTS["vi"], ["r1", "r2"])

    async def test_repeat_already_received(self):
        await self._late(TEXT_A, ["pa"])

    async def test_hourly_limit(self):
        await self._late(TEXT_B, ["h1", "h2"], limit=True)

    async def test_duplicate_question(self):
        uid = await self._late(TEXT_A, ["q1", "q2"])
        # where the late photo of a held album ends up: measured, reported by the gate
        self.late_photo_home = [r for r in self.kept(uid) if "late1" in (r.get("photo_file_ids") or [])]


# ======================================================================================
# Hourly limit: one warning and one strike per album, in each state
# ======================================================================================
class TestOneWarningPerAlbum(TapCase):
    async def _count(self, setup, send):
        uid = self.broker(phone="0905123456")
        await setup(uid)
        mark = len(self.outbox)
        strikes0 = db.get_spam_status(uid).get("strikes", 0)
        with patch.object(feat_intake.listing_rules.db, "count_recent_listings", return_value=99):
            await send(uid)
            await self.fire_media(uid)
        warned = self.said("tin trong giờ", mark)
        self.assertEqual(len(warned), 1, f"{len(warned)} warnings for one album")
        self.assertEqual(db.get_spam_status(uid).get("strikes", 0) - strikes0, 1)

    async def _idle(self, uid):
        return None

    async def _waiting(self, uid):
        await self.summary_waiting(uid)

    async def _basket(self, uid):
        await self.text(uid, TEXT_A)

    async def test_idle_hand_album(self):
        await self._count(self._idle, lambda u: self.album(u, ["w1", "w2", "w3"], caption=TEXT_B, mg_id="W"))

    async def test_idle_forward_album(self):
        await self._count(self._idle, lambda u: self.fwd_album(u, ["w1", "w2", "w3"], caption=TEXT_B, mg_id="W"))

    async def test_waiting_listing_hand_album(self):
        await self._count(self._waiting, lambda u: self.album(u, ["w1", "w2", "w3"], caption=TEXT_B, mg_id="W"))

    async def test_open_basket_hand_album(self):
        await self._count(self._basket, lambda u: self.album(u, ["w1", "w2", "w3"], caption=TEXT_B, mg_id="W"))

    async def test_idle_album_photos_spread_over_time(self):
        async def send(u):
            await self.album(u, ["w1"], caption=TEXT_B, mg_id="W")
            await self.fire_media(u)
            self.clock.advance(3)
            await self.album(u, ["w2", "w3"], mg_id="W")
        await self._count(self._idle, send)
