"""FIX4-4 (Khanh 30/11): L5-E's 30-minute timer survives a bot restart.
The "which post?" photo question loses its buttons after 30 minutes (tests/test_photofix8_l5e_30_11.py).  The
deadline now lives on the hold row (paste_photo_holds.question_due); at start-up intake.feat_intake
.restore_photo_question_timers takes the buttons off a question whose deadline passed and re-arms one still ahead.
A restart is simulated the way the process loses memory: the in-memory timers are dropped, the database stays."""
import os
import sys
import time
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for p in (os.path.join(ROOT, "tests"), ROOT):
    if p not in sys.path:
        sys.path.insert(0, p)

import test_photofix8_l5e_30_11 as l5e  # noqa: E402
from db import paste_drafts  # noqa: E402
from intake import feat_intake  # noqa: E402


class RestartTest(l5e.PhotoQuestionTest):
    """Same fake loop clock and bot as the L5-E tests; only the tests below run (inherited ones are blanked)."""

    def restart(self):
        """The old process is gone: memory timers and the chat's user_data are lost, the database stays."""
        feat_intake._question_timers.clear()
        self.clock.timers.clear()

    async def restore(self, uid, at):
        with mock.patch("time.time", return_value=at):
            await feat_intake.restore_photo_question_timers(self.ctx(uid).bot, lambda u: self.ctx(u))
        await self.drain(30)

    async def asked(self, uid):
        await self.ask_kept_question(uid)
        asked = self.ctx(uid).user_data["photo_ask"]
        (row,) = [r for r in paste_drafts.list_photo_holds(uid) if r["id"] == asked["hold_id"]]
        return asked, row

    async def test_deadline_is_stored_with_the_question(self):
        uid = self.broker(phone="0905123456")
        asked, row = await self.asked(uid)
        # feat_intake._arm_photo_question_timeout writes question_due = now + PHOTO_QUESTION_WAIT (1800 s)
        self.assertEqual(row["question_message_id"], asked["message_id"])
        self.assertAlmostEqual(row["question_due"] - time.time(), feat_intake.PHOTO_QUESTION_WAIT, delta=30)

    async def test_deadline_passed_while_the_bot_was_down_removes_the_buttons_at_start(self):
        uid = self.broker(phone="0905123456")
        asked, row = await self.asked(uid)
        self.restart()
        sent_before = len(self.outbox)
        await self.restore(uid, row["question_due"] + 5)
        self.assertEqual(self.ctx(uid).bot.markup_edits, [(asked["chat_id"], asked["message_id"], None)])
        self.assertEqual(len(self.outbox), sent_before, "khong nhan them tin nao")
        (after,) = [r for r in paste_drafts.list_photo_holds(uid) if r["id"] == asked["hold_id"]]
        self.assertIsNone(after["question_due"])                  # done once: a second start does nothing
        await self.restore(uid, row["question_due"] + 10)
        self.assertEqual(len(self.ctx(uid).bot.markup_edits), 1)
        held = [i for i in l5e.review_queue.list_items(uid) if i["kind"] == "stray"]
        self.assertEqual(len(held), 1)                            # the photos are still in Can xem

    async def test_deadline_ahead_is_armed_again_for_the_time_left_and_then_fires(self):
        uid = self.broker(phone="0905123456")
        asked, row = await self.asked(uid)
        self.restart()
        await self.restore(uid, row["question_due"] - 600)       # 10 minutes before the deadline
        self.assertEqual(self.ctx(uid).bot.markup_edits, [])
        live = self.clock.live()
        self.assertEqual(len(live), 1, self.clock.timers)
        self.assertAlmostEqual(live[0][0], 600, delta=2)          # the time left, not a fresh 30 minutes
        live[0][1]()
        await self.drain(30)
        self.assertEqual(self.ctx(uid).bot.markup_edits, [(asked["chat_id"], asked["message_id"], None)])

    async def test_answered_question_is_not_touched_after_a_restart(self):
        uid = self.broker(phone="0905123456")
        m = len(self.outbox)
        await self.ask_kept_question(uid)
        asked = self.ctx(uid).user_data["photo_ask"]
        drop = [d for d in self.buttons_since(m) if d.startswith("paste:dropph:")][0]
        await self.cb(uid, drop)                                  # the photo was dropped: the hold row is gone
        self.restart()
        await self.restore(uid, time.time() + 4000)
        self.assertEqual(self.ctx(uid).bot.markup_edits, [])
        self.assertIsNone(paste_drafts.get_photo_hold(uid, asked["hold_id"]))


for _name in dir(l5e.PhotoQuestionTest):
    if _name.startswith("test_") and _name not in RestartTest.__dict__:
        setattr(RestartTest, _name, None)
