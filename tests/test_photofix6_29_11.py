"""PHOTOFIX6 (Khanh 29/11, thử staging 19f572b5): ba lỗi luồng ảnh của bot môi giới.
A. Bài vừa dán thắng: bài chờ ảnh mới nhất giữ <= 10 phút và mọi bài chờ khác cũ hơn 10 phút -> ảnh vào bài mới nhất
   (kèm "Không phải bài này"), không bị giữ im để bài gõ kế tiếp cướp.
B. Bấm Sửa trên thẻ = ảnh gửi sau vào thẻ đó ngay (+ "Em đã thêm N ảnh" + Bỏ ảnh vừa thêm).
C. Ảnh thứ hai trong lượt giữ im được báo nhận + ghi log; câu giữ im nói thật.

Run: python -m pytest tests/test_photofix6_29_11.py -q
"""
import logging
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for p in (os.path.join(ROOT, "tests"), ROOT):
    if p not in sys.path:
        sys.path.insert(0, p)

import db  # noqa: E402
from db import paste_drafts  # noqa: E402
from intake import feat_intake  # noqa: E402
import test_fix5b_real_state_29_11 as b  # noqa: E402

HOUR = 3600
VNG = "Võ Nguyên Giáp, Sơn Trà, 70m2"
KEPT_3PN = "Cho thuê căn hộ 3PN Hoàng Sa, Sơn Trà, 18tr/tháng, full nội thất, view biển"
STUDIO = b.POST_NVT


class PhotoFix6Test(b.Fix5bRealStateTest):
    def draft_with(self, uid, needle):
        return [r for r in db.list_paste_drafts(uid) if needle in (r.get("raw_text") or "")]

    def photos_of_post(self, uid, needle):
        """Photos of a post whether it is still a kept draft or already a listing."""
        out = []
        for r in self.draft_with(uid, needle):
            out += r.get("photo_file_ids") or []
        for row in db.list_broker_listings(uid, limit=50):
            full = db.get_listing(row["id"])
            if needle in (full.get("raw_text") or "") or needle in str(full.get("parsed") or {}):
                out += full.get("photo_file_ids") or []
        return out

    # ---------------- A
    async def test_a_ca1_fresh_post_wins_over_8h_old_waiting_post(self):
        uid = self.broker(phone="0905123456")
        self.keep(uid, [KEPT_3PN], age=8 * HOUR)
        # the old "which post?" question from 7 hours ago, as it is after a restart (memory only, old stamp)
        await feat_intake.restore_quiet_photos(self.ctx(uid).bot, lambda u: self.ctx(u))
        self.ctx(uid).user_data["photo_ask"] = {"hold_id": "gone", "chat_id": uid, "body": "", "markup": None,
                                                "message_id": 1, "at": time.time() - 7 * HOUR}
        await self.private_text(uid, b.POST_PVD)                     # the post just pasted, waiting for photos
        self.assertEqual(len(db.list_paste_drafts(uid)), 2)
        m = self.mark()
        await self.private_photo(uid, "h1")                          # "24 s later"
        await self.finish(uid)
        self.assertNotIn(uid, feat_intake._quiet_photos, "ảnh bị giữ im")
        self.assertFalse(any(b.ASK in t for t in self.said_since(uid, m)), self.said_since(uid, m))
        self.assertEqual(self.photos_of_post(uid, "Phạm Văn Đồng"), ["h1"])
        self.assertEqual(self.photos_of_post(uid, "Hoàng Sa"), [])
        # feat_intake.py NOT_THIS_POST callback "paste:notthis:<id>" (_attach_recent_photos)
        self.assertTrue(any(d.startswith("paste:notthis:") for d in self.buttons_since(m)), self.buttons_since(m))
        # two minutes later the studio post is typed: it does not get the photo
        await self.private_text(uid, STUDIO)
        # the studio text meets the open Phạm Văn Đồng card (a price conflict, rule c2); the photo stays on that
        # one listing, and no other listing or kept draft owns it
        all_photos = [f for r in db.list_broker_listings(uid, limit=50)
                      for f in (db.get_listing(r["id"]).get("photo_file_ids") or [])]
        self.assertEqual(all_photos, ["h1"])
        self.assertEqual([r for r in db.list_paste_drafts(uid) if r.get("photo_file_ids")], [])

    async def test_a_reverse_two_waiting_posts_inside_10_minutes_still_hold(self):
        uid = self.broker(phone="0905123456")
        self.keep(uid, [KEPT_3PN], age=300)
        await self.private_text(uid, b.POST_PVD)
        m = self.mark()
        await self.private_photo(uid, "h2")
        held = feat_intake._quiet_photos.get(uid)
        self.assertIsNotNone(held, "hai bài cùng trong 10 phút phải giữ im như cũ")
        self.assertEqual(held["photos"], ["h2"])
        self.assertFalse(any(d.startswith("paste:notthis:") for d in self.buttons_since(m)))
        await feat_intake._quiet_photos_expired(uid, self.ctx(uid), held)
        await self.drain(30)
        self.assertTrue(any(b.ASK in t for t in self.said_since(uid, m)), self.said_since(uid, m))

    def test_a_route_photo_rule(self):
        uid = self.broker(phone="0905123456")
        self.keep(uid, [KEPT_3PN], age=8 * HOUR)
        self.keep(uid, [b.POST_PVD], age=60)
        route = db.route_photo(uid, ["z"], "")
        self.assertEqual(route["kind"], "attach_recent")
        self.assertIn("Phạm Văn Đồng", route["row"]["raw_text"])

    # ---------------- B
    async def _card_with_two_posts(self, uid):
        await self.open_card(uid)
        self.keep(uid, [b.KEPT_1, b.KEPT_3])

    async def test_b_edit_then_photo_goes_to_card_with_undo(self):
        uid = self.broker(phone="0905123456")
        await self._card_with_two_posts(uid)
        lid = self.ctx(uid).user_data["confirming"]["listing_id"]
        await self.cb(uid, "cfm:edit:" + lid)
        m = self.mark()
        await self.private_photo(uid, "s1")
        self.assertNotIn(uid, feat_intake._quiet_photos)
        self.assertEqual(self.listing_with(uid, VNG)["photo_file_ids"], ["card0", "s1"])
        said = " | ".join(self.said_since(uid, m))
        self.assertIn("đã thêm 1 ảnh", said.lower())          # feat_intake._notify_adopted_photos
        self.assertFalse(any(b.ASK in t for t in self.said_since(uid, m)))
        data = [d for d in self.buttons_since(m) if d.startswith("paste:unphoto:")]
        self.assertTrue(data, self.buttons_since(m))
        await self.cb(uid, data[-1])
        await self.drain(30)
        self.assertEqual(self.listing_with(uid, VNG)["photo_file_ids"], ["card0"])

    async def test_b_without_edit_the_photo_is_held_not_added(self):
        uid = self.broker(phone="0905123456")
        await self._card_with_two_posts(uid)
        await self.private_photo(uid, "s2")
        self.assertEqual(feat_intake._quiet_photos[uid]["photos"], ["s2"])
        self.assertEqual(self.listing_with(uid, VNG)["photo_file_ids"], ["card0"])

    async def test_b_edit_for_another_card_does_not_take_photo(self):
        from listings import edit_pick
        uid = self.broker(phone="0905123456")
        await self._card_with_two_posts(uid)
        edit_pick.arm(self.ctx(uid), "some-other-listing")
        await self.private_photo(uid, "s3")
        self.assertEqual(feat_intake._quiet_photos[uid]["photos"], ["s3"])

    async def test_b_held_photo_then_edit_then_photo_takes_all(self):
        uid = self.broker(phone="0905123456")
        await self._card_with_two_posts(uid)
        await self.private_photo(uid, "s4")
        lid = self.ctx(uid).user_data["confirming"]["listing_id"]
        await self.cb(uid, "cfm:edit:" + lid)
        m = self.mark()
        await self.private_photo(uid, "s5")
        self.assertNotIn(uid, feat_intake._quiet_photos)
        self.assertEqual(self.listing_with(uid, VNG)["photo_file_ids"], ["card0", "s4", "s5"])
        self.assertIn("đã thêm 2 ảnh", " | ".join(self.said_since(uid, m)).lower())

    async def test_b_no_waiting_post_photo_goes_to_card_at_once(self):
        uid = self.broker(phone="0905123456")
        await self.open_card(uid)
        await self.private_photo(uid, "s6")
        self.assertNotIn(uid, feat_intake._quiet_photos)
        self.assertEqual(self.listing_with(uid, VNG)["photo_file_ids"], ["card0", "s6"])

    # ---------------- C
    async def test_c_two_photos_two_acks_then_question_at_5_minutes(self):
        uid = self.broker(phone="0905123456")
        await self._card_with_two_posts(uid)
        m = self.mark()
        await self.private_photo(uid, "c1")
        await self.private_photo(uid, "c2")
        acks = self.said_since(uid, m)
        # review #6: the second photo EDITS the first notice (bot.edits), no new message
        self.assertEqual(len(acks), 1, acks)
        edits = self.ctx(uid).bot.edits
        self.assertEqual(len(edits), 1, edits)
        acks = acks + [edits[0][0]]
        # feat_intake.PHOTO_HOLD_TEXT: first / more; never the "em đang đọc tin" promise
        self.assertTrue(all("em đang đọc tin" not in t for t in acks), acks)
        self.assertIn("5 phút", acks[0])
        self.assertIn("2 ảnh", acks[1])
        held = feat_intake._quiet_photos[uid]
        self.assertEqual(held["photos"], ["c1", "c2"])
        m = self.mark()
        await feat_intake._quiet_photos_expired(uid, self.ctx(uid), held)
        await self.drain(30)
        said = self.said_since(uid, m)
        self.assertTrue(any(b.ASK in t for t in said), said)
        buttons = self.buttons_since(m)
        self.assertTrue(any(d.startswith("paste:new:") for d in buttons), buttons)
        self.assertTrue(any(d.startswith("paste:") for d in buttons if not d.startswith("paste:new:")), buttons)
        hold_id = self.ctx(uid).user_data["photo_ask"]["hold_id"]
        self.assertEqual(db.add_photos_to_hold(uid, hold_id, []), ["c1", "c2"])

    async def test_c_second_photo_is_logged(self):
        uid = self.broker(phone="0905123456")
        await self._card_with_two_posts(uid)
        await self.private_photo(uid, "l1")
        with self.assertLogs(feat_intake.log, level=logging.INFO) as cap:
            await self.private_photo(uid, "l2")
        self.assertTrue(any("quiet photo hold joined uid=%s photos=2" % uid in line for line in cap.output),
                        cap.output)

    async def test_c_price_text_in_5_minutes_takes_both_photos_with_undo(self):
        uid = self.broker(phone="0905123456")
        await self._card_with_two_posts(uid)
        await self.private_photo(uid, "p1")
        await self.private_photo(uid, "p2")
        m = self.mark()
        await self.private_text(uid, "giá 6tr")
        self.assertNotIn(uid, feat_intake._quiet_photos)
        self.assertEqual(self.listing_with(uid, VNG)["photo_file_ids"], ["card0", "p1", "p2"])
        self.assertTrue(any(d.startswith("paste:unphoto:") for d in self.buttons_since(m)))

    async def test_c_kept_notice_tells_the_truth_with_two_waiting_posts(self):
        uid = self.broker(phone="0905123456")
        self.keep(uid, [KEPT_3PN], age=HOUR)
        self.keep(uid, [b.KEPT_1], age=HOUR - 5)
        row = paste_drafts.list_paste_drafts(uid)[-1]
        text = feat_intake._kept_notice(row, broker_id=uid)
        self.assertEqual(len(paste_drafts.waiting_photo_posts(uid)), 2)
        self.assertIn("2 bài chờ ảnh", text)
        self.assertNotIn("em sẽ ghép vào và lưu tin ngay", text)
        pn = feat_intake.get_pronoun(uid)
        self.assertNotIn("anh/chị", text)
        self.assertIn(pn, text)
        # one waiting post: the old sentence stays
        uid2 = self.broker(phone="0905123457")
        self.keep(uid2, [KEPT_3PN], age=HOUR)
        row2 = paste_drafts.list_paste_drafts(uid2)[-1]
        self.assertIn("em sẽ ghép vào và lưu tin ngay", feat_intake._kept_notice(row2, broker_id=uid2))

    def test_c_texts_have_vi_and_en_with_same_keys(self):
        T = feat_intake.PHOTO_HOLD_TEXT
        self.assertEqual(set(T["vi"]), set(T["en"]))
        self.assertTrue(T["vi"] and T["en"])
        texts = [val for lang in T for val in T[lang].values()]
        self.assertTrue(texts)
        self.assertEqual([val for val in texts if "anh/chị" in val], [])
        for val in texts:                      # every text formats with the keys the sender gives
            val.format(pn="anh", Pn="Anh", n=2, waiting=3, target="căn 3PN")


for _name in [n for n in dir(b.Fix5bRealStateTest) if n.startswith("test_")]:
    if _name not in PhotoFix6Test.__dict__:
        setattr(PhotoFix6Test, _name, None)
