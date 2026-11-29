"""GROUPPACK (Khanh 29/11 tối, "làm cả gói"): bot trong nhóm môi giới.
1. thẻ của bài đến từ nhóm có dòng "Từ nhóm ..."
2. cùng một bài (cùng MG) ở nhóm thứ hai trong 24 giờ: bỏ qua im lặng
3. thêm bot vào nhóm thứ hai: một câu khuyên, không lặp

Run: python -m pytest tests/test_grouppack_29_11.py -q
"""
import asyncio
import os
import sys
from types import SimpleNamespace

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for p in (os.path.join(ROOT, "tests"), ROOT):
    if p not in sys.path:
        sys.path.insert(0, p)

import test_flows as tf  # noqa: E402  (sets BOT_DB_PATH to its own temp DB)
import test_groupintake_29_11 as gi  # noqa: E402
import bot  # noqa: E402
import db  # noqa: E402
from core import group_intake  # noqa: E402

G1, G2 = -100_777_101, -100_777_102
POST_A, POST_B = gi.POST_A, gi.POST_B


class GroupPackTest(tf.LinhFlowTest):
    ctx = gi.GroupIntakeTest.ctx
    group_album = gi.GroupIntakeTest.group_album
    sends_to = gi.GroupIntakeTest.sends_to
    _card_listing = gi.GroupIntakeTest._card_listing

    async def asyncSetUp(self):
        await super().asyncSetUp()
        self._clear_group_state()
        self.addCleanup(self._clear_group_state)      # module-level memory must not leak into other test files
        bot._broker_flood.clear()

    @staticmethod
    def _clear_group_state():
        for d in (group_intake._albums, group_intake._recent_post,
                  group_intake._dup_skip, group_intake._origin):
            d.clear()
        from contextlib import closing
        from db.core import connect
        with closing(connect()) as conn:
            conn.execute("DELETE FROM group_post_seen")
            conn.commit()

    async def group(self, uid, *, chat_id=G1, title=None, **kw):
        upd = gi._group_msg(self.outbox, uid, chat_id=chat_id, **kw)
        if title:
            upd.message.chat.title = title
        taken = await bot._group_intake(upd, self.ctx(uid))
        await self.drain()
        return taken

    def texts(self, uid):
        return "\n".join(m["text"] or "" for m in self.sends_to(uid))

    # --- 1: "Từ nhóm" on the card
    async def test_card_of_group_post_says_which_group(self):
        uid = self.broker(phone="0905123456")
        await self.group(uid, photo_ids=["t1"], caption=POST_A, media_group_id="mgT",
                         title="Nhóm Căn Hộ Đà Nẵng")
        await self.drain(30)
        if uid in gi._buffers:
            await self.fire_flush(uid)
        self.assertIn("Từ nhóm “Nhóm Căn Hộ Đà Nẵng”", self.texts(uid))

    async def test_private_post_card_has_no_group_line(self):
        uid = self.broker(phone="0905123456")
        await self.group(uid, text=POST_A, title="Nhóm X")
        group_intake.note_private_input(uid)            # he then types in the private chat
        self.assertEqual(group_intake.origin_line(uid), "")
        # a message that is handled while relayed does not clear it
        await self.group(uid, text=POST_B, title="Nhóm X", chat_id=G2)
        self.assertEqual(group_intake.origin_line(uid), "Từ nhóm “Nhóm X”")

    # --- 2: the same post in a second group
    async def test_same_post_second_group_skipped_silently(self):
        uid = self.broker(phone="0905123456")
        self.assertTrue(await self.group(uid, text=POST_A, chat_id=G1))
        before = len(self.outbox)
        with self.assertLogs("core.group_intake", "INFO") as lg:
            self.assertFalse(await self.group(uid, text=POST_A, chat_id=G2))
        self.assertEqual(len(self.outbox), before)
        self.assertTrue(any("same_post_other_group" in r for r in lg.output), lg.output)

    async def test_photos_following_a_skipped_post_are_skipped(self):
        uid = self.broker(phone="0905123456")
        self.assertTrue(await self.group(uid, text=POST_A, chat_id=G1))
        self.assertFalse(await self.group(uid, text=POST_A, chat_id=G2))
        before = len(self.outbox)
        self.assertFalse(await self.group(uid, photo_ids=["p-dup"], chat_id=G2))
        self.assertEqual(len(self.outbox), before)

    async def test_different_post_in_second_group_still_asked(self):
        uid = self.broker(phone="0905123456")
        self.assertTrue(await self.group(uid, text=POST_A, chat_id=G1))
        self.assertTrue(await self.group(uid, text=POST_B, chat_id=G2))

    async def test_after_24_hours_same_post_goes_in_again(self):
        uid = self.broker(phone="0905123456")
        self.assertTrue(await self.group(uid, text=POST_A, chat_id=G1))
        from contextlib import closing
        from db.core import connect
        with closing(connect()) as conn:
            conn.execute("UPDATE group_post_seen SET seen_at = seen_at - ?", (24 * 3600 + 60,))
            conn.commit()
        self.assertTrue(await self.group(uid, text=POST_A, chat_id=G2))

    async def test_repeat_is_skipped_after_a_restart(self):
        uid = self.broker(phone="0905123456")
        self.assertTrue(await self.group(uid, text=POST_A, chat_id=G1))
        for d in (group_intake._albums, group_intake._recent_post, group_intake._dup_skip, group_intake._origin):
            d.clear()                                   # "restart": every RAM variable is gone
        self.assertFalse(await self.group(uid, text=POST_A, chat_id=G2))

    async def test_old_rows_are_cleaned_on_write(self):
        from contextlib import closing
        from db.core import connect
        uid = self.broker(phone="0905123456")
        self.assertTrue(await self.group(uid, text=POST_A, chat_id=G1))
        with closing(connect()) as conn:
            conn.execute("UPDATE group_post_seen SET seen_at = seen_at - ?", (25 * 3600,))
            conn.commit()
        self.assertTrue(await self.group(uid, text=POST_B, chat_id=G1))
        with closing(connect()) as conn:
            n = conn.execute("SELECT COUNT(*) FROM group_post_seen").fetchone()[0]
        self.assertEqual(n, 1)

    async def test_other_broker_same_post_still_asked(self):
        a = self.broker(phone="0905123456")
        b = self.broker(phone="0935111222")
        self.assertTrue(await self.group(a, text=POST_A, chat_id=G1))
        self.assertTrue(await self.group(b, text=POST_A, chat_id=G2))


# --- 3: advice when the bot joins a second group
def _join(uid, chat_id, title, bot_):
    upd = SimpleNamespace(my_chat_member=SimpleNamespace(
        chat=SimpleNamespace(id=chat_id, type="supergroup", title=title),
        from_user=SimpleNamespace(id=uid, is_bot=False),
        old_chat_member=SimpleNamespace(status="left"),
        new_chat_member=SimpleNamespace(status="member")))
    asyncio.run(group_intake.on_my_chat_member(upd, SimpleNamespace(bot=bot_)))


def test_second_group_gets_one_advice_not_repeated():
    uid = 4_242_031
    db.init_db()
    db.get_or_create_broker(uid, "gp", "GP")
    out = []
    b = gi.GroupBot(out)
    _join(uid, -100_555_001, "Nhóm 1", b)
    assert len(out) == 1                                   # first group: only the joined line
    _join(uid, -100_555_002, "Nhóm 2", b)
    assert len(out) == 3, [m["text"] for m in out]
    advice = out[2]["text"]
    assert "chỉ cần thêm em vào một nhóm" in advice and "24 giờ" in advice
    assert advice.index("Dạ") < advice.index("One group is enough")   # Vietnamese first, English after
    assert db.get_broker(uid) is not None
    _join(uid, -100_555_003, "Nhóm 3", b)
    assert len(out) == 4                                   # third group: joined line only, no repeat
    _join(uid, -100_555_002, "Nhóm 2", b)                  # re-adding a known group: no repeat either
    assert len(out) == 5


def test_advice_text_uses_pronoun():
    from core.utils import get_pronoun
    uid = 4_242_032
    db.init_db()
    db.get_or_create_broker(uid, "gp2", "GP2")
    assert get_pronoun(uid) in group_intake.one_group_advice_text(uid)
