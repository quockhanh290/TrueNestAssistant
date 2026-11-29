"""FIX5 (thử thật 29/11, Khanh "cho 5' thôi"): a photo WITHOUT text sent first, then the text of the post a few
seconds later, is ONE post.  The photo is held quietly (no question); the text of the SAME sender within 5 minutes
takes it and the card comes out as for photo + caption.  After 5 minutes the old question ("ghép vào căn/bài nào")
comes back; another sender's text never takes the photo.  Group (core/group_intake) and private chat alike.

Run: python -m pytest tests/test_fix5_photo_then_text_29_11.py -q
"""
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for p in (os.path.join(ROOT, "tests"), ROOT):
    if p not in sys.path:
        sys.path.insert(0, p)

import test_flows as tf  # noqa: E402
import bot  # noqa: E402
import db  # noqa: E402
from core.utils import _buffers  # noqa: E402
from intake import feat_intake  # noqa: E402
from test_groupintake_29_11 import GROUP, GroupBot, POST_A, POST_B, _real_group_msg  # noqa: E402

KEPT_1 = "Cho thuê căn hộ 2PN Võ Nguyên Giáp, Sơn Trà, 14tr/tháng, full nội thất, view biển"
KEPT_2 = "Cho thuê căn hộ Võ Nguyên Giáp Sơn Trà 14tr/tháng, cọc 1 tháng, full nội thất"
POST_PVD = ("Cho thuê căn hộ 1PN đường Phạm Văn Đồng, Sơn Trà, 45m2, full nội thất, giá 9tr/tháng, cọc 1 tháng.\n"
            "Liên hệ: 0905123456")
ASK = "muốn ghép"


def _real_private_msg(uid, *, caption=None, photo_ids=(), media_group_id=None, text=None):
    import datetime
    from telegram import Chat, Message, PhotoSize, User
    tf.MockMessage._mid += 1
    photos = tuple(PhotoSize(file_id=f, file_unique_id="u" + f, width=800, height=600) for f in photo_ids)
    return Message(message_id=tf.MockMessage._mid, date=datetime.datetime.now(datetime.timezone.utc),
                   chat=Chat(uid, "private"), from_user=User(uid, "Linh", False), text=text, caption=caption,
                   photo=photos or None, media_group_id=media_group_id)


class Fix5PhotoThenTextTest(tf.LinhFlowTest):
    async def asyncSetUp(self):
        await super().asyncSetUp()
        from core import group_intake
        group_intake._albums.clear()
        group_intake._recent_post.clear()
        getattr(group_intake, "_held_photos", {}).clear()
        getattr(feat_intake, "_quiet_photos", {}).clear()
        bot._broker_flood.clear()

    async def asyncTearDown(self):
        quiet = getattr(feat_intake, "_quiet_photos", {})
        for entry in list(quiet.values()):
            if entry.get("timer"):
                entry["timer"].cancel()
        quiet.clear()
        await super().asyncTearDown()

    def ctx(self, uid):
        if uid not in self._ctxs:
            c = tf.MockContext(self.outbox)
            c.bot = GroupBot(self.outbox)
            self._ctxs[uid] = c
        return self._ctxs[uid]

    def keep_two_posts(self, uid):
        """The real 29/11 state: two text posts kept, waiting for photos, pasted an hour ago."""
        old = time.time() - 3600
        db.keep_buffer(uid, uid, [KEPT_1], [], now=old)
        db.keep_buffer(uid, uid, [KEPT_2], [], now=old + 1)

    async def finish(self, uid):
        await self.drain(30)
        if uid in _buffers:
            await self.fire_flush(uid)

    async def group(self, uid, **kw):
        upd = tf.MockUpdate(message=_real_group_msg(uid, **kw))
        taken = await bot._group_intake(upd, self.ctx(uid))
        await self.finish(uid)
        return taken

    async def private_photo(self, uid, fid, **kw):
        msg = _real_private_msg(uid, photo_ids=[fid], **kw)
        msg.set_bot(self.ctx(uid).bot)
        upd = tf.MockUpdate(message=msg)
        await feat_intake.on_photo(upd, self.ctx(uid))
        await self.drain(30)

    async def private_text(self, uid, text):
        msg = _real_private_msg(uid, text=text)
        msg.set_bot(self.ctx(uid).bot)
        upd = tf.MockUpdate(message=msg)
        await bot.on_text(upd, self.ctx(uid))
        await self.finish(uid)

    def said(self, uid):
        return [m.get("text") or "" for m in self.outbox
                if m["kind"] == "send" and m.get("chat_id") == uid]

    def card(self, uid):
        cfm = self.ctx(uid).user_data.get("confirming")
        self.assertIsNotNone(cfm, "no summary card: %r" % self.said(uid))
        return db.get_listing(cfm["listing_id"])

    def assert_merged(self, uid, photos):
        said = self.said(uid)
        self.assertFalse(any(ASK in t for t in said), "the photo asked a question: %r" % said)
        self.assertFalse(any("gửi ảnh ngay sau tin này" in t for t in said), said)
        self.assertFalse(any("Em đã giữ bài" in t for t in said), said)
        listing = self.card(uid)
        self.assertEqual(listing["photo_file_ids"], photos)
        self.assertIn("Phạm Văn Đồng", listing.get("raw_text") or "")
        self.assertTrue(any("Em tóm tắt lại" in t for t in said), said)

    async def test_group_photo_then_text_one_post(self):
        uid = self.broker(phone="0905123456")
        self.keep_two_posts(uid)
        await self.group(uid, photo_ids=["p1"])
        self.assertFalse(any(ASK in t for t in self.said(uid)), self.said(uid))
        await self.group(uid, text=POST_PVD)
        self.assert_merged(uid, ["p1"])
        self.assertEqual([m for m in self.outbox if m.get("chat_id") == GROUP or m["kind"] == "reply"], [])

    async def test_group_photo_then_text_no_kept_posts(self):
        uid = self.broker(phone="0905123456")
        await self.group(uid, photo_ids=["p1"])
        await self.group(uid, text=POST_PVD)
        self.assert_merged(uid, ["p1"])

    async def test_group_album_then_text_one_post(self):
        uid = self.broker(phone="0905123456")
        self.keep_two_posts(uid)
        for fid in ("a1", "a2", "a3"):
            upd = tf.MockUpdate(message=_real_group_msg(uid, photo_ids=[fid], media_group_id="mgF5"))
            await bot._group_intake(upd, self.ctx(uid))
        await self.finish(uid)
        await self.group(uid, text=POST_PVD)
        self.assert_merged(uid, ["a1", "a2", "a3"])

    async def test_private_photo_then_text_one_post(self):
        uid = self.broker(phone="0905123456")
        self.keep_two_posts(uid)
        await self.private_photo(uid, "q1")
        self.assertFalse(any(ASK in t for t in self.said(uid)), self.said(uid))
        await self.private_text(uid, POST_PVD)
        self.assert_merged(uid, ["q1"])

    async def test_private_album_then_text_one_post(self):
        uid = self.broker(phone="0905123456")
        self.keep_two_posts(uid)
        for fid in ("b1", "b2"):
            await self.private_photo(uid, fid, media_group_id="mgP5")
        key = f"{uid}:mgP5"
        entry = feat_intake._media_groups.get(key)
        if entry is not None and entry.get("processed_at") is None:
            await feat_intake._flush_media_group(key, self.ctx(uid))
            await self.drain(30)
        self.assertFalse(any(ASK in t for t in self.said(uid)), self.said(uid))
        await self.private_text(uid, POST_PVD)
        self.assert_merged(uid, ["b1", "b2"])

    async def test_private_text_after_five_minutes_not_merged(self):
        uid = self.broker(phone="0905123456")
        self.keep_two_posts(uid)
        await self.private_photo(uid, "late1")
        held = feat_intake._quiet_photos.get(uid)
        self.assertIsNotNone(held, "the photo was not held quietly")
        held["at"] -= feat_intake.QUIET_PHOTO_WINDOW + 1
        await self.private_text(uid, POST_PVD)
        cfm = self.ctx(uid).user_data.get("confirming")
        if cfm:
            self.assertNotIn("late1", db.get_listing(cfm["listing_id"])["photo_file_ids"] or [])
        for row in db.list_paste_drafts(uid):
            self.assertNotIn("late1", row.get("photo_file_ids") or [])
        await feat_intake._quiet_photos_expired(uid, self.ctx(uid), held)
        await self.drain(30)
        self.assertTrue(any(ASK in t for t in self.said(uid)), self.said(uid))

    async def test_group_text_after_five_minutes_not_merged(self):
        from core import group_intake
        uid = self.broker(phone="0905123456")
        await self.group(uid, photo_ids=["g_late"])
        for item in group_intake._held_photos.get((GROUP, uid), []):
            item["at"] -= group_intake.HOLD_WINDOW + 1
        await self.group(uid, text=POST_PVD)
        said = self.said(uid)
        self.assertFalse(any("Em tóm tắt lại" in t and "Ảnh: 1" in t for t in said), said)
        cfm = self.ctx(uid).user_data.get("confirming")
        if cfm:
            self.assertFalse(db.get_listing(cfm["listing_id"])["photo_file_ids"])

    async def test_group_photo_of_a_then_text_of_b_not_merged(self):
        a = self.broker(phone="0905123456")
        b = self.broker(phone="0935111222")
        await self.group(a, photo_ids=["pa"])
        await self.group(b, text=POST_B)
        for row in db.list_paste_drafts(b):
            self.assertNotIn("pa", row.get("photo_file_ids") or [])
        cfm = self.ctx(b).user_data.get("confirming")
        if cfm:
            self.assertNotIn("pa", db.get_listing(cfm["listing_id"])["photo_file_ids"] or [])
        self.assertFalse(any(m.get("chat_id") == a for m in self.outbox if m["kind"] == "send"),
                         "A got a message from B's post")

    async def test_private_photo_of_a_then_text_of_b_not_merged(self):
        a = self.broker(phone="0905123456")
        b = self.broker(phone="0935111222")
        self.keep_two_posts(a)
        await self.private_photo(a, "pa2")
        await self.private_text(b, POST_B)
        cfm = self.ctx(b).user_data.get("confirming")
        if cfm:
            self.assertNotIn("pa2", db.get_listing(cfm["listing_id"])["photo_file_ids"] or [])
        self.assertIn(a, feat_intake._quiet_photos)

    async def test_photo_caption_in_group_unchanged(self):
        uid = self.broker(phone="0905123456")
        await self.group(uid, photo_ids=["c1"], caption=POST_A)
        self.assertEqual(self.card(uid)["photo_file_ids"], ["c1"])
