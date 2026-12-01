"""SMALLFIX2 P4 (Khanh keeps L5-E: the buttons come off the message after 30 minutes).  This file pins what is
NOT changed: an old callback (a stale client, a second device) still works while the photo waits in the hold
(paste_photo_holds, 5 days), and a photo already handled keeps the old "hết hạn / đã xử lý" answer.  It does not
assert that the buttons stay on the message, so it does not contradict L5-E (tests/test_photofix8_l5e_30_11.py).

Run: python -m pytest tests/test_smallfix2_p4_late_photo_buttons.py -q --timeout=120
"""
import os
import sys
import time
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for p in (os.path.join(ROOT, "tests"), ROOT):
    if p not in sys.path:
        sys.path.insert(0, p)

import db  # noqa: E402
from db import paste_drafts  # noqa: E402
import test_photofix8_l5e_30_11 as base  # noqa: E402
import test_fix5_photo_then_text_29_11 as fix5  # noqa: E402

LATE = 30 * 60 + 61          # a bit more than PHOTO_QUESTION_WAIT (feat_intake.py)
GONE = "Bài này đã hết hạn hoặc đã được xử lý."   # feat_intake.kept_paste_callback


class LateTap(base.PhotoQuestionTest):
    def texts(self, mark):
        return [(m.get("text") or "") for m in self.outbox[mark:]]

    def later(self):
        real = time.time
        return mock.patch("time.time", lambda: real() + LATE)

    async def ask_and_time_out(self, uid):
        m = len(self.outbox)
        await self.ask_kept_question(uid)
        data = self.buttons_since(m)
        self.question_timers()[0][1]()           # the 30-minute timer fires: buttons come off the message
        await self.drain(30)
        return data

    async def saved_listing(self, uid):
        await self.private_photo(uid, "card0", caption=fix5.POST_PVD)
        await self.finish(uid)
        return self.ctx(uid).user_data["confirming"]["listing_id"]

    async def test_late_pick_new_and_drop_each_work(self):
        for kind in ("paste:pick:", "paste:new:", "paste:dropph:"):
            with self.subTest(kind=kind):
                uid = self.broker(phone="0905123456")
                self.ctx(uid).user_data.clear()
                data = await self.ask_and_time_out(uid)
                tap = [d for d in data if d.startswith(kind)][-1]
                mark = len(self.outbox)
                with self.later():
                    await self.cb(uid, tap)
                    await self.drain(30)
                self.assertNotIn(GONE, self.texts(mark), self.texts(mark))
                # progress read from the DB: the held photo left the hold
                self.assertEqual(paste_drafts.list_photo_holds(uid), [], kind)
                self.assertTrue(self.texts(mark), "the broker heard nothing")

    async def test_late_current_card_and_saved_listing_buttons_merge_the_photo(self):
        uid = self.broker(phone="0905123456")
        lid = await self.saved_listing(uid)
        before = len(db.get_listing(lid).get("photo_file_ids") or [])
        hold = db.hold_photos_for_choice(uid, ["L9"])
        mark = len(self.outbox)
        with self.later():
            await self.cb(uid, f"paste:cur:{lid}:{hold}")           # button 1: the card waiting for "Đúng hết chưa"
            await self.drain(30)
        self.assertNotIn(GONE, self.texts(mark), self.texts(mark))
        self.assertEqual(len(db.get_listing(lid).get("photo_file_ids") or []), before + 1)
        await self.cb(uid, "cfm:save:" + lid)
        await self.drain(30)
        hold2 = db.hold_photos_for_choice(uid, ["L10"])
        mark = len(self.outbox)
        with self.later():
            await self.cb(uid, f"paste:list:{lid}:{hold2}")         # a saved listing, same photo, late
            await self.drain(30)
        self.assertNotIn(GONE, self.texts(mark), self.texts(mark))
        self.assertEqual(len(db.get_listing(lid).get("photo_file_ids") or []), before + 2)

    async def test_photo_really_handled_says_it_was_handled(self):
        uid = self.broker(phone="0905123456")
        data = await self.ask_and_time_out(uid)
        picks = [d for d in data if d.startswith("paste:pick:")]
        with self.later():
            await self.cb(uid, picks[0])
            await self.drain(30)
            mark = len(self.outbox)
            await self.cb(uid, picks[1])                            # same hold, already merged into post 1
            await self.drain(30)
        self.assertNotIn(GONE, self.texts(mark), self.texts(mark))
        self.assertIn("Ảnh này em đã xử lý rồi ạ.", self.texts(mark), self.texts(mark))


for _name in dir(base.PhotoQuestionTest):
    if _name.startswith("test_") and _name not in LateTap.__dict__:
        setattr(LateTap, _name, None)
