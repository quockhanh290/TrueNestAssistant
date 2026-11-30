"""L5-E (Khanh quyet 30/11): hai luat moi cho cau hoi ghep anh.
1. Anh le het 5 phut, khong co the tom tat dang cho, co cac bai cu cho anh: cau hoi co them nut "Can moi"
   (paste:new, cung duong xu ly nut co san), nhu ca co the cho.
2. Cau hoi ghep anh (anh le hoac anh lac) khong ai bam trong 30 phut: nut tren cau hoi cu duoc go, anh nam o man
   "Can xem" (paste_photo_holds -> review_queue), khong nhan them tin nao.  Dong ho gia: call_later cua vong lap bi
   thay bang bo ghi, "30 phut troi qua" = chay lai ham da hen.

Run: python -m pytest tests/test_photofix8_l5e_30_11.py -q
"""
import asyncio
import os
import sys
import time
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for p in (os.path.join(ROOT, "tests"), ROOT):
    if p not in sys.path:
        sys.path.insert(0, p)

import test_flows as tf  # noqa: E402
import db  # noqa: E402
from db import paste_drafts  # noqa: E402
from core.utils import _buffers  # noqa: E402
from intake import feat_intake, review_queue  # noqa: E402
import test_fix5_photo_then_text_29_11 as fix5  # noqa: E402
from test_groupintake_29_11 import GroupBot  # noqa: E402

KEPT_1, KEPT_2, POST_VNG_UID = fix5.KEPT_1, fix5.KEPT_2, None


class MarkupBot(GroupBot):
    """GroupBot + the real Bot.edit_message_reply_markup signature, recorded."""

    def __init__(self, outbox):
        super().__init__(outbox)
        self.markup_edits = []

    async def edit_message_reply_markup(self, chat_id=None, message_id=None, reply_markup=None, **k):
        self.markup_edits.append((chat_id, message_id, reply_markup))


class FakeClock:
    """call_later of the running loop, recorded: no real waiting; fire() = the delay has passed."""

    def __init__(self):
        self.timers = []     # [delay, callback, cancelled]

    def call_later(self, delay, callback, *args):
        entry = [delay, lambda: callback(*args), False]
        self.timers.append(entry)
        handle = mock.Mock()
        handle.cancel.side_effect = lambda: entry.__setitem__(2, True)
        return handle

    def live(self):
        return [t for t in self.timers if not t[2]]


class PhotoQuestionTest(tf.LinhFlowTest):
    async def asyncSetUp(self):
        await super().asyncSetUp()
        feat_intake._quiet_photos.clear()
        feat_intake._question_timers.clear()
        self.clock = FakeClock()
        loop = asyncio.get_running_loop()
        self._real_call_later = loop.call_later
        self._patch = mock.patch.object(loop, "call_later", side_effect=self._call_later)
        self._patch.start()

    def _call_later(self, delay, callback, *args, **kw):
        # only the intake's long timers (5-minute quiet hold, 30-minute question) are virtual; asyncio's own stay real
        if delay >= 60:
            return self.clock.call_later(delay, callback, *args)
        return self._real_call_later(delay, callback, *args, **kw)

    async def asyncTearDown(self):
        self._patch.stop()
        feat_intake._quiet_photos.clear()
        feat_intake._question_timers.clear()
        await super().asyncTearDown()

    def ctx(self, uid):
        if uid not in self._ctxs:
            c = tf.MockContext(self.outbox)
            c.bot = MarkupBot(self.outbox)
            self._ctxs[uid] = c
        return self._ctxs[uid]

    async def finish(self, uid):
        await self.drain(30)
        if uid in _buffers:
            await self.fire_flush(uid)

    async def private_photo(self, uid, fid, **kw):
        msg = fix5._real_private_msg(uid, photo_ids=[fid], **kw)
        msg.set_bot(self.ctx(uid).bot)
        await feat_intake.on_photo(tf.MockUpdate(message=msg), self.ctx(uid))
        await self.drain(30)

    def keep(self, uid, texts, age=3600):
        old = time.time() - age
        for i, t in enumerate(texts):
            db.keep_buffer(uid, uid, [t], [], now=old + i)

    def buttons_since(self, mark):
        out = []
        for m in self.outbox[mark:]:
            for row in getattr(m.get("markup"), "inline_keyboard", None) or []:
                out.extend(b.callback_data or "" for b in row)
        return out

    async def ask_kept_question(self, uid):
        """Two kept posts + a loose photo that waited its 5 quiet minutes: the 'which post?' question."""
        self.keep(uid, [KEPT_1, KEPT_2])
        await self.private_photo(uid, "L1")
        held = feat_intake._quiet_photos.get(uid)
        self.assertIsNotNone(held)
        await feat_intake._quiet_photos_expired(uid, self.ctx(uid), held)
        await self.drain(30)

    def question_timers(self):
        return [t for t in self.clock.live() if t[0] == feat_intake.PHOTO_QUESTION_WAIT]

    # ---------------- 1. "Can moi" on the kept-post question
    async def test_kept_post_question_has_new_button_and_it_opens_a_new_post(self):
        uid = self.broker(phone="0905123456")
        m = len(self.outbox)
        await self.ask_kept_question(uid)
        data = self.buttons_since(m)
        new = [d for d in data if d.startswith("paste:new:")]
        self.assertEqual(len(new), 1, data)
        self.assertEqual(len([d for d in data if d.startswith("paste:dropph:")]), 1, data)
        self.assertEqual(len([d for d in data if d.startswith("paste:pick:")]), 2, data)
        before = {r["id"] for r in db.list_paste_drafts(uid)}
        await self.cb(uid, new[0])
        after = [r for r in db.list_paste_drafts(uid) if r["id"] not in before]
        self.assertEqual(len(after), 1, "Can moi phai mo bai moi tu anh do")
        self.assertEqual(after[0]["photo_file_ids"], ["L1"])
        self.assertFalse((after[0].get("raw_text") or "").strip())

    # ---------------- 2. thirty minutes without a tap
    async def test_unanswered_question_loses_its_buttons_after_30_minutes(self):
        uid = self.broker(phone="0905123456")
        await self.ask_kept_question(uid)
        timers = self.question_timers()
        self.assertEqual(len(timers), 1, self.clock.timers)
        self.assertEqual(feat_intake.PHOTO_QUESTION_WAIT, 1800)
        asked = self.ctx(uid).user_data["photo_ask"]
        sent_before = len(self.outbox)
        timers[0][1]()                      # 30 minutes pass
        await self.drain(30)
        bot = self.ctx(uid).bot
        self.assertEqual(bot.markup_edits, [(asked["chat_id"], asked["message_id"], None)])
        self.assertEqual(len(self.outbox), sent_before, "khong nhan them tin nao")
        self.assertNotIn("photo_ask", self.ctx(uid).user_data)
        held = [i for i in review_queue.list_items(uid) if i["kind"] == "stray"]
        self.assertEqual(len(held), 1, review_queue.list_items(uid))
        self.assertEqual(held[0]["photo_count"], 1)

    async def test_answered_question_is_left_alone_at_30_minutes(self):
        uid = self.broker(phone="0905123456")
        m = len(self.outbox)
        await self.ask_kept_question(uid)
        drop = [d for d in self.buttons_since(m) if d.startswith("paste:dropph:")][0]
        await self.cb(uid, drop)
        self.question_timers()[0][1]()
        await self.drain(30)
        self.assertEqual(self.ctx(uid).bot.markup_edits, [])

    async def test_photo_joining_the_question_restarts_the_30_minutes(self):
        uid = self.broker(phone="0905123456")
        await self.ask_kept_question(uid)
        await self.private_photo(uid, "L2")        # fresh question: the photo joins it, question edited in place
        live = self.question_timers()
        self.assertEqual(len(live), 1, self.clock.timers)
        self.assertEqual(len([t for t in self.clock.timers if t[0] == feat_intake.PHOTO_QUESTION_WAIT]), 2)

    async def test_stray_question_loses_its_buttons_and_stays_in_can_xem(self):
        uid = self.broker(phone="0905123456")
        await self.private_photo(uid, "card0", caption=fix5.POST_PVD)
        await self.finish(uid)
        lid = self.ctx(uid).user_data["confirming"]["listing_id"]
        await self.cb(uid, "cfm:save:" + lid)
        await self.drain(30)
        m = len(self.outbox)
        await self.private_photo(uid, "x1")
        await self.finish(uid)
        self.assertTrue([d for d in self.buttons_since(m) if d.startswith("stray:yes:")], self.outbox[m:])
        timers = self.question_timers()
        self.assertEqual(len(timers), 1, self.clock.timers)
        sent_before = len(self.outbox)
        edits_before = len(self.ctx(uid).bot.markup_edits)   # the card's own buttons were taken off on save
        timers[0][1]()
        await self.drain(30)
        new_edits = self.ctx(uid).bot.markup_edits[edits_before:]
        self.assertEqual(len(new_edits), 1, new_edits)
        self.assertIsNone(new_edits[0][2])
        self.assertEqual(len(self.outbox), sent_before)
        self.assertFalse(self.ctx(uid).user_data.get("stray_photos"))
        held = [i for i in review_queue.list_items(uid) if i["kind"] == "stray"]
        self.assertEqual([i["photo_count"] for i in held], [1], review_queue.list_items(uid))
