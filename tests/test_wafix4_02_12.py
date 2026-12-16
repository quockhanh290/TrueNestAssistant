"""WAFIX4 (02/12, sân thử cầu WA đợt 2): the same messages through the WhatsApp bridge give what
typing them on Telegram gives.  The bridge posts each WA message into the chat as a forward
(hidden_user "WhatsApp"); these pin the cases where that made the bot treat a broker's own post
like a Telegram forward.

(1) near-duplicate post text -> new post, not the duplicate question (R14.1, R15.2, R20.1);
    photos after a duplicate question join the held post, not "Cần xem" (r38:4d, r25:S3)
(4) loose photo -> the Telegram question / quiet hold, not "Cần xem" (r24:P1, r30:D3, R14.2/6/7)
(5) photo went into post A, text of another home right after -> photos move, "Trả ảnh về bài cũ" (r44:44e/44h)
(6) post-viewing feedback typed over the bridge is the feedback (r54:54b2)

Run: python -m pytest tests/test_wafix4_02_12.py -q --timeout=120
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

OLD_VNG = ("Cho thuê căn hộ 2PN Võ Nguyên Giáp, Ngũ Hành Sơn, 70m2, full nội thất, view biển, "
           "giá 25.5tr/tháng, cọc 1 tháng. Liên hệ 0905123456")
NEW_VNG = ("Cho thuê căn hộ 2PN Võ Nguyên Giáp, Ngũ Hành Sơn, 70m2, full nội thất, có máy giặt, view biển, "
           "giá 25.9tr/tháng, cọc 1 tháng. Liên hệ 0905123456")
POST_PVD = ("Cho thuê căn hộ 1PN đường Phạm Văn Đồng, Sơn Trà, 45m2, full nội thất, giá 9tr/tháng, cọc 1 tháng.\n"
            "Liên hệ 0905123456")
POST_LHT = ("Cho thuê căn hộ 1PN đường Lê Hữu Trác, Sơn Trà, 50m2, hồ bơi, giá 12tr/tháng, cọc 1 tháng.\n"
            "Liên hệ 0905123456")
REVIEW = "Cần xem"
DUP_Q = ("có vẻ giống", "giống hệt")


class _WAOrigin:
    type = "hidden_user"
    sender_user_name = "WhatsApp"
    date = None


class WaFix4Test(tf.LinhFlowTest):
    async def asyncTearDown(self):
        for entry in list(getattr(feat_intake, "_quiet_photos", {}).values()):
            if entry.get("timer"):
                entry["timer"].cancel()
        await super().asyncTearDown()

    def broker(self):
        uid = self._next_uid()
        db.get_or_create_broker(uid, "linh", "Linh")
        db.update_broker(uid, pronoun="chị")
        return uid

    def _wa_msg(self, uid, **kw):
        msg = self._msg(uid, forward_sender_name="WhatsApp", **kw)
        msg.forward_origin = _WAOrigin()
        return msg

    async def wa_text(self, uid, text):
        await bot.on_text(tf.MockUpdate(message=self._wa_msg(uid, text=text)), self.ctx(uid))
        await self.settle(uid)

    async def wa_photo(self, uid, file_id):
        await feat_intake.on_photo(tf.MockUpdate(message=self._wa_msg(uid, photo_ids=[file_id])), self.ctx(uid))
        await self.drain(20)

    async def settle(self, uid):
        await self.drain(20)
        if uid in _buffers:
            await self.fire_flush(uid)

    def since(self, n0):
        return [m.get("text") or "" for m in self.outbox[n0:]]

    def labels(self, n0):
        out = []
        for m in self.outbox[n0:]:
            markup = m.get("markup")
            for row in getattr(markup, "inline_keyboard", None) or []:
                out.extend(getattr(b, "text", "") for b in row)
        return out

    def old_listing(self, uid, raw, age_s, status="submitted", channel=None):
        parsed = feat_intake.listing_parser.parse_listing(raw).get("fields") or {}
        lid = db.create_listing(uid, status=status, raw_text=raw, parsed=parsed)
        import sqlite3
        from contextlib import closing
        from core import config
        with closing(sqlite3.connect(config.DB_PATH)) as conn, conn:
            conn.execute("UPDATE tg_listings SET created_at=?, source_channel=? WHERE id=?",
                         (time.time() - age_s, channel, lid))
        return lid

    # (1) ------------------------------------------------------------------------------------------
    async def test_near_duplicate_text_over_bridge_is_a_new_post_like_typed(self):
        typed = self.broker()
        self.old_listing(typed, OLD_VNG, 3600)
        n0 = len(self.outbox)
        await self.text(typed, NEW_VNG)
        await self.settle(typed)
        typed_out = " ".join(self.since(n0))
        # NOPHOTODUP 16/12 (Khanh): a typed text-only post that matches a home on the field rule IS asked now;
        # the bridge (below) keeps WAFIX4 and is not.
        self.assertTrue(any(k in typed_out for k in DUP_Q), typed_out)

        wa = self.broker()
        self.old_listing(wa, OLD_VNG, 3600)
        n1 = len(self.outbox)
        await self.wa_text(wa, NEW_VNG)
        await self.wa_photo(wa, "wf4-n1")          # R14.1: its photos come right after
        await self.wa_photo(wa, "wf4-n2")
        await self.settle(wa)
        wa_out = " ".join(self.since(n1))
        self.assertFalse(any(k in wa_out for k in DUP_Q), wa_out)
        self.assertNotIn(REVIEW, wa_out)
        new = [lst for lst in db.list_broker_listings(wa, limit=5, statuses=["draft", "pending_info"])
               if "25.9tr" in (lst.get("raw_text") or "")]
        self.assertEqual(len(new), 1, new)                 # Telegram: a new card with its 2 photos
        self.assertEqual(len(new[0].get("photos") or []), 2)

    async def test_photo_after_bridge_duplicate_question_joins_the_held_post(self):
        uid = self.broker()
        self.old_listing(uid, OLD_VNG, 3600)
        await self.wa_text(uid, OLD_VNG)          # same post again: the duplicate / same-post question
        n0 = len(self.outbox)
        await self.wa_photo(uid, "wf4-dup-1")
        out = " ".join(self.since(n0))
        self.assertNotIn(REVIEW, out)
        self.assertIn("Em đã ghép ảnh vào bài này rồi", out)

    # (4) ------------------------------------------------------------------------------------------
    async def test_loose_bridge_photo_with_a_recent_listing_asks_like_typed(self):
        uid = self.broker()
        self.old_listing(uid, POST_PVD, 1800, channel="whatsapp")   # BRIDGEFIX3: same channel only
        n0 = len(self.outbox)
        await self.wa_photo(uid, "wf4-p1")
        out = " ".join(self.since(n0))
        self.assertNotIn(REVIEW, out)
        self.assertIn("phải không", out)

    # NOCROSSJOIN 27/11: the stray question's photos are taken only by post text of the SAME channel.
    def post_photos(self, uid, street):
        photos = []
        for r in db.list_paste_drafts(uid):
            if street in (r.get("raw_text") or ""):
                photos += list(r.get("photo_file_ids") or [])
        for lst in db.list_broker_listings(uid, limit=10, statuses=["draft", "pending_info", "submitted"]):
            if street in (lst.get("raw_text") or ""):
                photos += [e.get("telegram_file_id") for e in (lst.get("photos") or [])]
        return photos

    async def typed_text(self, uid, text):
        await bot.on_text(tf.MockUpdate(message=self._msg(uid, text=text)), self.ctx(uid))
        await self.settle(uid)

    async def test_typed_text_never_takes_the_photo_of_a_bridge_stray_question(self):
        uid = self.broker()
        self.old_listing(uid, POST_PVD, 1800, channel="whatsapp")
        await self.wa_photo(uid, "wf4-x-wa")
        self.assertIn("phải không", " ".join(self.since(0)))
        await self.typed_text(uid, POST_LHT)          # another home, typed on Telegram
        self.assertNotIn("wf4-x-wa", self.post_photos(uid, "Lê Hữu Trác"))
        self.assertIsNotNone(feat_intake._open_stray_question(uid, channel="WhatsApp"), "the WA question stays open")

    async def test_bridge_text_never_takes_the_photo_of_a_telegram_stray_question(self):
        uid = self.broker()
        lid = self.old_listing(uid, POST_PVD, 1800, channel="telegram")
        ctx = self.ctx(uid)
        feat_intake._store_stray(ctx, lid, ["wf4-x-tg"], caption="", chat_id=uid, uid=uid)
        await self.wa_text(uid, POST_LHT)             # another home, over the WA bridge
        self.assertNotIn("wf4-x-tg", self.post_photos(uid, "Lê Hữu Trác"))
        self.assertIsNotNone(feat_intake._open_stray_question(uid), "the Telegram question stays open")

    async def test_two_bridge_photos_then_text_are_one_post(self):
        uid = self.broker()
        await self.wa_photo(uid, "wf4-a")
        await self.wa_photo(uid, "wf4-b")
        n0 = len(self.outbox)
        await self.wa_text(uid, POST_PVD)
        # The photos still get the existing bridge notice (the Telegram hold wording promises 5 minutes, not the
        # bridge 10-minute rule; new wording waits for Khanh). What WAFIX4 pins: one post with both photos, no question.
        self.assertNotIn("Ghép tin này vào", " ".join(self.since(n0)))
        photos = []
        for r in db.list_paste_drafts(uid):
            if "Phạm Văn Đồng" in (r.get("raw_text") or ""):
                photos = list(r.get("photo_file_ids") or [])
        for lst in db.list_broker_listings(uid, limit=5, statuses=["draft", "pending_info", "submitted"]):
            if "Phạm Văn Đồng" in (lst.get("raw_text") or ""):
                photos = [e.get("telegram_file_id") for e in (lst.get("photos") or [])] or photos
        self.assertEqual(sorted(photos), ["wf4-a", "wf4-b"])

    # (5) ------------------------------------------------------------------------------------------
    async def test_text_of_another_home_right_after_a_bridge_photo_moves_it(self):
        uid = self.broker()
        await self.wa_text(uid, POST_PVD)         # kept, waiting for a photo
        await self.wa_photo(uid, "wf4-m1")        # joins it
        n0 = len(self.outbox)
        await self.wa_text(uid, POST_LHT)         # another home, right after
        out = " ".join(self.since(n0))
        self.assertIn("Em đã chuyển 1 ảnh", out)
        self.assertIn("Trả ảnh về bài cũ", self.labels(n0))

    # (6) ------------------------------------------------------------------------------------------
    async def test_viewing_feedback_typed_over_the_bridge_is_the_feedback(self):
        from broker_clients import feat_viewings
        seen = []

        async def fake(update, ctx, vf, text):
            seen.append(text)

        uid = self.broker()
        self.ctx(uid).user_data["viewing_feedback"] = {"viewing_id": "v1"}
        orig = feat_viewings._handle_viewing_feedback
        feat_viewings._handle_viewing_feedback = fake
        try:
            await self.wa_text(uid, "Khách thích căn này, muốn thương lượng giá")
        finally:
            feat_viewings._handle_viewing_feedback = orig
        self.assertEqual(seen, ["Khách thích căn này, muốn thương lượng giá"])
