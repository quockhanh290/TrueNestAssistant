"""GROUPPACK (Khanh 29/11 tối, "làm cả gói"): bot trong nhóm môi giới.
1. thẻ của bài đến từ nhóm có dòng "Từ nhóm ..." (gắn theo căn, không theo người)
2. cùng một bài (cùng MG) ở nhóm thứ hai trong 24 giờ: bỏ qua im lặng (bộ nhớ bền, chỉ ghi khi bài đã vào)
3. thêm bot vào nhóm thứ hai: một câu khuyên, không lặp; nhóm lên siêu nhóm không tính là nhóm mới

Run: python -m pytest tests/test_grouppack_29_11.py -q
"""
import asyncio
import os
import sys
from contextlib import closing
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
from db.core import connect  # noqa: E402
from intake import feat_intake  # noqa: E402

group_intake.SUPERGROUP_ADVICE_DELAY = 0      # tests do not wait for the supergroup race guard (one test sets it)
G1, G2 = -100_777_101, -100_777_102
POST_A, POST_B = gi.POST_A, gi.POST_B
POST_A_CHEAPER = POST_A.replace("12tr/tháng", "11tr/tháng")


def _sql(query, args=()):
    with closing(connect()) as conn:
        rows = conn.execute(query, args).fetchall()
        conn.commit()
    return rows


class GroupPackTest(tf.LinhFlowTest):
    ctx = gi.GroupIntakeTest.ctx
    sends_to = gi.GroupIntakeTest.sends_to

    async def asyncSetUp(self):
        await super().asyncSetUp()
        self._clear_group_state()
        self.addCleanup(self._clear_group_state)      # module-level memory must not leak into other test files
        bot._broker_flood.clear()

    @staticmethod
    def _clear_group_state():
        for d in (group_intake._albums, group_intake._recent_post, group_intake._dup_skip):
            d.clear()
        for table in ("group_post_seen", "group_listing_origin"):
            _sql(f"DELETE FROM {table}")

    async def group(self, uid, *, chat_id=G1, title=None, **kw):
        upd = gi._group_msg(self.outbox, uid, chat_id=chat_id, **kw)
        if title:
            upd.message.chat.title = title
        taken = await bot._group_intake(upd, self.ctx(uid))
        await self.drain()
        return taken

    async def galbum(self, uid, ids, caption, mg, *, chat_id=G1, title=None, flush=True):
        taken = []
        for i, fid in enumerate(ids):
            taken.append(await self.group(uid, photo_ids=[fid], caption=caption if i == 0 else None,
                                          media_group_id=mg, chat_id=chat_id, title=title))
        await self.drain(30)
        if flush and uid in gi._buffers:
            await self.fire_flush(uid)
        return taken

    def texts(self, uid):
        return "\n".join(m["text"] or "" for m in self.sends_to(uid))

    def cards(self, uid):
        return [m["text"] or "" for m in self.sends_to(uid) if "Em tóm tắt lại" in (m["text"] or "")]

    def confirming_id(self, uid):
        return self.ctx(uid).user_data["confirming"]["listing_id"]

    # --- 1: "Từ nhóm" on the card, bound to the listing
    async def test_card_of_group_post_says_which_group(self):
        uid = self.broker(phone="0905123456")
        await self.galbum(uid, ["t1"], POST_A, "mgT", title="Nhóm Căn Hộ Đà Nẵng")
        self.assertIn("Từ nhóm “Nhóm Căn Hộ Đà Nẵng”", self.cards(uid)[-1])

    async def test_next_private_card_has_no_group_label(self):
        uid = self.broker(phone="0905123456")
        await self.galbum(uid, ["t1"], POST_A, "mgA", title="Nhóm X")
        await self.cb(uid, f"cfm:save:{self.confirming_id(uid)}")
        before = len(self.cards(uid))
        await self.album(uid, ["pv1"], caption=POST_B, mg_id="mgPriv")     # typed in the private chat
        await self.fire_flush(uid)
        new = self.cards(uid)[before:]
        self.assertTrue(new, "no private card")
        self.assertTrue(all("Từ nhóm" not in c for c in new), new)

    async def test_two_groups_while_album_waits_each_card_names_its_own_group(self):
        uid = self.broker(phone="0905123456")
        await self.galbum(uid, ["a1"], POST_A, "mgA", title="Nhóm A", flush=False)
        await self.galbum(uid, ["b1"], POST_B, "mgB", chat_id=G2, title="Nhóm B", flush=False)
        await self.fire_flush(uid)
        first = self.cards(uid)[0]
        self.assertIn("Nhóm A", first)
        self.assertNotIn("Nhóm B", first)
        await self.cb(uid, f"cfm:save:{self.confirming_id(uid)}")
        await self.fire_flush(uid)
        second = [c for c in self.cards(uid) if "Nhóm B" in c]
        self.assertTrue(second, self.cards(uid))
        self.assertNotIn("Nhóm A", second[-1])

    async def test_label_survives_a_rebuilt_card(self):
        uid = self.broker(phone="0905123456")
        await self.galbum(uid, ["t1"], POST_A, "mgT", title="Nhóm Giữ Nhãn")
        lid = self.confirming_id(uid)
        await self.text(uid, "giá 13tr")                          # a supplement typed in private
        rebuilt = self.cards(uid)[-1]
        self.assertIn("Từ nhóm “Nhóm Giữ Nhãn”", rebuilt)
        # whatever the listing's raw text becomes later, the card built again (edit button, restore) keeps it
        db.update_listing(lid, raw_text="đã sửa hoàn toàn")
        text, _kb = feat_intake._confirm_summary(db.get_listing(lid), "anh")
        self.assertIn("Từ nhóm “Nhóm Giữ Nhãn”", text)

    # --- 2: the same post in a second group
    async def test_same_post_second_group_skipped_silently(self):
        uid = self.broker(phone="0905123456")
        self.assertTrue(await self.group(uid, text=POST_A, chat_id=G1))
        before = len(self.outbox)
        with self.assertLogs("core.group_intake", "INFO") as lg:
            self.assertFalse(await self.group(uid, text=POST_A, chat_id=G2))
        # SILENCE B1 (01/12): not taken, the sender hears it once in PRIVATE, nothing goes to the group
        self.assertEqual(len(self.outbox), before + 1)
        self.assertEqual(self.outbox[-1]["chat_id"], uid)
        self.assertIn("đã đăng đúng bài này ở nhóm khác", self.outbox[-1]["text"])
        self.assertTrue(any("same_post_other_group" in r for r in lg.output), lg.output)

    async def test_photos_following_a_skipped_post_are_skipped(self):
        uid = self.broker(phone="0905123456")
        self.assertTrue(await self.group(uid, text=POST_A, chat_id=G1))
        self.assertFalse(await self.group(uid, text=POST_A, chat_id=G2))
        before = len(self.outbox)
        self.assertFalse(await self.group(uid, photo_ids=["p-dup"], chat_id=G2))
        self.assertEqual(len(self.outbox), before)

    async def test_same_photos_new_text_in_second_group_is_a_new_post_with_every_photo(self):
        """Album A in group 1; the same photos (same file ids) in group 2 with a new price text: photos have no
        key of their own, they follow the decision of the post before them -> a new post with all its photos."""
        uid = self.broker(phone="0905123456")
        ids = ["x1", "x2", "x3"]
        self.assertEqual(await self.galbum(uid, ids, POST_A, "mgA", title="Nhóm A"), [True] * 3)
        await self.cb(uid, f"cfm:save:{self.confirming_id(uid)}")
        self.assertEqual(await self.galbum(uid, ids, POST_A_CHEAPER, "mgB", chat_id=G2, title="Nhóm B"),
                         [True] * 3)
        newest = db.get_listing(self.confirming_id(uid))
        self.assertEqual(sorted(newest["photo_file_ids"]), sorted(ids))

    async def test_different_post_in_second_group_still_asked(self):
        uid = self.broker(phone="0905123456")
        self.assertTrue(await self.group(uid, text=POST_A, chat_id=G1))
        self.assertTrue(await self.group(uid, text=POST_B, chat_id=G2))

    async def test_after_24_hours_same_post_goes_in_again(self):
        uid = self.broker(phone="0905123456")
        self.assertTrue(await self.group(uid, text=POST_A, chat_id=G1))
        _sql("UPDATE group_post_seen SET seen_at = seen_at - ?", (24 * 3600 + 60,))
        self.assertTrue(await self.group(uid, text=POST_A, chat_id=G2))

    async def test_other_broker_same_post_still_asked(self):
        a = self.broker(phone="0905123456")
        b = self.broker(phone="0935111222")
        self.assertTrue(await self.group(a, text=POST_A, chat_id=G1))
        self.assertTrue(await self.group(b, text=POST_A, chat_id=G2))

    async def test_repeat_is_skipped_after_a_restart(self):
        uid = self.broker(phone="0905123456")
        self.assertTrue(await self.group(uid, text=POST_A, chat_id=G1))
        for d in (group_intake._albums, group_intake._recent_post, group_intake._dup_skip):
            d.clear()                                   # "restart": every RAM variable is gone
        self.assertFalse(await self.group(uid, text=POST_A, chat_id=G2))

    async def test_old_rows_are_cleaned_on_write(self):
        uid = self.broker(phone="0905123456")
        self.assertTrue(await self.group(uid, text=POST_A, chat_id=G1))
        _sql("UPDATE group_post_seen SET seen_at = seen_at - ?", (25 * 3600,))
        self.assertTrue(await self.group(uid, text=POST_B, chat_id=G1))
        self.assertEqual(_sql("SELECT COUNT(*) FROM group_post_seen")[0][0], 1)

    # --- 2b: remembered only when the post really went in
    async def test_post_stopped_by_flood_is_not_remembered(self):
        uid = self.broker(phone="0905123456")

        async def flood(_pu):
            return True
        upd = gi._group_msg(self.outbox, uid, text=POST_A, chat_id=G1)
        await group_intake.relay(upd, self.ctx(uid), on_text=bot.on_text, on_photo=feat_intake.on_photo,
                                 flood=flood)
        self.assertEqual(_sql("SELECT COUNT(*) FROM group_post_seen WHERE confirmed = 1")[0][0], 0)
        self.assertTrue(await self.group(uid, text=POST_A, chat_id=G2))      # not a repeat: it never went in

    async def test_cancelled_draft_forgets_the_post(self):
        uid = self.broker(phone="0905123456")
        await self.galbum(uid, ["c1"], POST_A, "mgC", title="Nhóm A")
        lid = self.confirming_id(uid)
        self.assertFalse(await self.group(uid, text=POST_A, chat_id=G2))     # while the draft lives: a repeat
        self.assertTrue(db.discard_unsubmitted_draft(lid, uid))              # the broker cancels it
        self.assertTrue(await self.group(uid, text=POST_A, chat_id=G2))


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
    _join(uid, -100_555_003, "Nhóm 3", b)
    assert len(out) == 4                                   # third group: joined line only, no repeat
    _join(uid, -100_555_002, "Nhóm 2", b)                  # re-adding a known group: no repeat either
    assert len(out) == 5


def test_advice_not_marked_when_the_send_failed():
    uid = 4_242_033
    db.init_db()
    db.get_or_create_broker(uid, "gp3", "GP3")
    out = []
    b = gi.GroupBot(out)
    _join(uid, -100_556_001, "Nhóm 1", b)
    b.forbidden.add(uid)
    _join(uid, -100_556_002, "Nhóm 2", b)                  # 403: neither the line nor the advice got through
    assert _sql("SELECT COUNT(*) FROM group_advice_sent WHERE broker_id = ?", (uid,))[0][0] == 0
    b.forbidden.clear()
    n = len(out)
    _join(uid, -100_556_003, "Nhóm 3", b)
    assert any("One group is enough" in (m["text"] or "") for m in out[n:])
    assert _sql("SELECT COUNT(*) FROM group_advice_sent WHERE broker_id = ?", (uid,))[0][0] == 1


def test_group_becoming_a_supergroup_is_not_a_second_group():
    uid = 4_242_034
    db.init_db()
    db.get_or_create_broker(uid, "gp4", "GP4")
    out = []
    b = gi.GroupBot(out)
    old, new = -555_001, -100_557_001
    _join(uid, old, "Nhóm cũ", b)
    service = SimpleNamespace(message=SimpleNamespace(
        chat=SimpleNamespace(id=old, type="group"), migrate_to_chat_id=new, migrate_from_chat_id=None))
    asyncio.run(group_intake.relay(service, SimpleNamespace(bot=b), on_text=None, on_photo=None))
    assert [r[0] for r in _sql("SELECT chat_id FROM group_memberships WHERE broker_id = ?", (uid,))] == [new]
    n = len(out)
    _join(uid, new, "Nhóm mới", b)                          # the bot shows up in the new supergroup
    assert not any("One group is enough" in (m["text"] or "") for m in out[n:])
    assert _sql("SELECT COUNT(*) FROM group_advice_sent WHERE broker_id = ?", (uid,))[0][0] == 0


def test_join_event_before_migrate_message_gives_no_advice():
    uid = 4_242_035
    db.init_db()
    db.get_or_create_broker(uid, "gp5", "GP5")
    out = []
    b = gi.GroupBot(out)
    old, new = -555_002, -100_558_001
    _join(uid, old, "Nhóm cũ", b)
    old_delay = group_intake.SUPERGROUP_ADVICE_DELAY
    group_intake.SUPERGROUP_ADVICE_DELAY = 0.3
    try:
        async def race():
            join = SimpleNamespace(my_chat_member=SimpleNamespace(
                chat=SimpleNamespace(id=new, type="supergroup", title="Nhóm mới"),
                from_user=SimpleNamespace(id=uid, is_bot=False),
                old_chat_member=SimpleNamespace(status="left"),
                new_chat_member=SimpleNamespace(status="member")))
            service = SimpleNamespace(message=SimpleNamespace(
                chat=SimpleNamespace(id=old, type="group"), migrate_to_chat_id=new, migrate_from_chat_id=None))

            async def late_migrate():
                await asyncio.sleep(0.1)
                await group_intake.relay(service, SimpleNamespace(bot=b), on_text=None, on_photo=None)
            await asyncio.gather(group_intake.on_my_chat_member(join, SimpleNamespace(bot=b)), late_migrate())
        asyncio.run(race())
    finally:
        group_intake.SUPERGROUP_ADVICE_DELAY = old_delay
    assert not any("One group is enough" in (m["text"] or "") for m in out)


def test_advice_text_uses_pronoun():
    from core.utils import get_pronoun
    uid = 4_242_032
    db.init_db()
    db.get_or_create_broker(uid, "gp2", "GP2")
    assert get_pronoun(uid) in group_intake.one_group_advice_text(uid)
