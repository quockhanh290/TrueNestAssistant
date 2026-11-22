"""DUPEXP regression: one question about a post is sent ONCE (no second identical 'Bài này ... đã đăng thành căn')."""
import pathlib
import sys

_HERE = pathlib.Path(__file__).resolve().parent
for _p in (str(_HERE), str(_HERE.parent / "refwd")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from test_dupexp import DupExpCase, db  # noqa: E402


class TestSingleNotice(DupExpCase):
    async def test_notice_not_repeated_when_question_already_sent(self):
        uid = self.broker(phone="0905123456")
        x_id, l1, hold = await self.held_draft_listing(uid)
        from intake import feat_intake
        bot = self.ctx(uid).bot
        mark = len(self.outbox)
        # path 2: the photo-store event fires again for the same open question
        fresh = db.get_duplicate_hold(uid, hold["token"])
        await feat_intake.send_duplicate_notice(bot, uid, fresh)
        self.assertEqual(len(self.sent_to(uid, mark)), 0, "send_duplicate_notice sent a second copy")
        # path 1: the report-after-saving question reuses the same open hold
        sent = []

        async def say(text, kb=None):
            sent.append(text)
            return None
        old = db.get_listing(x_id)
        ctx = self.ctx(uid)
        await feat_intake._ask_duplicate_confirm(
            say, ctx, l1, old, "anh", uid, uid, held_kind="listing", schedule_timeout=False)
        self.assertEqual(len(sent) + len(self.sent_to(uid, mark)), 0,
                         "_ask_duplicate_confirm re-sent the question of an open hold")
