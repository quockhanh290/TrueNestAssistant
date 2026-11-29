"""PHOTOFIX6 review 29/11 (Opus): sửa 7 chỗ sau vòng review.
1 album sau Sửa vào thẻ ngay; 2 mỗi tin "đã thêm" có nút bỏ riêng ảnh của nó; 3 thẻ đủ ảnh thì báo;
4 câu giữ bài nói đúng việc sẽ xảy ra và giữ tên căn; 5 "Không phải bài này" không cho bài đó thắng lần nữa;
6 ảnh vào khay giữ sửa lại tin báo trước; 7 luật A xét bài CHỜ ẢNH mới nhất.

Run: python -m pytest tests/test_photofix6_review_29_11.py -q
"""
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
import test_fix5_photo_then_text_29_11 as fix5  # noqa: E402
import test_photofix6_29_11 as p6  # noqa: E402

HOUR = 3600
VNG = p6.VNG


class PhotoFix6ReviewTest(p6.PhotoFix6Test):
    async def _edit_card(self, uid):
        await self.open_card(uid)
        self.keep(uid, [b.KEPT_1, b.KEPT_3])
        lid = self.ctx(uid).user_data["confirming"]["listing_id"]
        await self.cb(uid, "cfm:edit:" + lid)
        return lid

    # ---- 1
    async def test_r1_album_after_edit_goes_into_card_at_once(self):
        uid = self.broker(phone="0905123456")
        await self._edit_card(uid)
        m = self.mark()
        for fid in ("a1", "a2"):            # both album messages arrive before the flush window ends
            msg = fix5._real_private_msg(uid, photo_ids=[fid], media_group_id="mgR1")
            msg.set_bot(self.ctx(uid).bot)
            await feat_intake.on_photo(fix5.tf.MockUpdate(message=msg), self.ctx(uid))
        await self.drain(30)
        self.assertNotIn(uid, feat_intake._quiet_photos, "album held instead of going into the card")
        self.assertEqual(self.listing_with(uid, VNG)["photo_file_ids"], ["card0", "a1", "a2"])
        self.assertIn("đã thêm 2 ảnh", " | ".join(self.said_since(uid, m)).lower())

    # ---- 2
    async def test_r2_three_photos_after_edit_each_notice_drops_its_own_photo(self):
        uid = self.broker(phone="0905123456")
        await self._edit_card(uid)
        m = self.mark()
        for fid in ("s1", "s2", "s3"):
            await self.private_photo(uid, fid)
        data = [d for d in self.buttons_since(m) if d.startswith("paste:unphoto:")]
        self.assertEqual(len(data), 3, data)
        self.assertEqual(len(set(data)), 3, "ba nút giống nhau: nút cuối đè hai nút trước")
        self.assertEqual(self.listing_with(uid, VNG)["photo_file_ids"], ["card0", "s1", "s2", "s3"])
        await self.cb(uid, data[1])
        await self.drain(30)
        self.assertEqual(self.listing_with(uid, VNG)["photo_file_ids"], ["card0", "s1", "s3"])
        await self.cb(uid, data[0])
        await self.drain(30)
        self.assertEqual(self.listing_with(uid, VNG)["photo_file_ids"], ["card0", "s3"])

    # ---- 3
    async def test_r3_card_at_photo_cap_says_so(self):
        from intake import review_queue
        uid = self.broker(phone="0905123456")
        await self._edit_card(uid)
        real = review_queue.attach
        review_queue.attach = lambda *a, **k: {"ok": False, "reason": "photo_cap"}
        try:
            m = self.mark()
            await self.private_photo(uid, "x1")
        finally:
            review_queue.attach = real
        said = " | ".join(self.said_since(uid, m))
        self.assertIn("đủ số ảnh tối đa", said)
        self.assertEqual(self.listing_with(uid, VNG)["photo_file_ids"], ["card0"])

    # ---- 4
    def test_r4_notice_names_the_post_when_photo_will_not_go_straight_to_it(self):
        uid = self.broker(phone="0905123456")
        self.keep(uid, [p6.KEPT_3PN], age=HOUR)
        self.keep(uid, [b.KEPT_1], age=HOUR - 5)
        row = paste_drafts.list_paste_drafts(uid)[-1]
        text = feat_intake._kept_notice(row, broker_id=uid)
        label = paste_drafts.photo_target_label(row)
        self.assertTrue(label)
        self.assertIn("2 bài chờ ảnh", text)
        self.assertIn(label, text)

    def test_r4_notice_keeps_old_sentence_when_rule_a_sends_photo_to_this_post(self):
        uid = self.broker(phone="0905123456")
        self.keep(uid, [p6.KEPT_3PN], age=8 * HOUR)
        self.keep(uid, [b.POST_PVD], age=30)
        row = paste_drafts.list_paste_drafts(uid)[-1]
        self.assertIn("Phạm Văn Đồng", row["raw_text"])
        self.assertEqual(len(paste_drafts.waiting_photo_posts(uid)), 2)
        text = feat_intake._kept_notice(row, broker_id=uid)
        self.assertIn("em sẽ ghép vào và lưu tin ngay", text)
        self.assertNotIn("bài chờ ảnh", text)

    # ---- 5
    async def test_r5_not_this_post_then_next_photo_does_not_pick_it_again(self):
        uid = self.broker(phone="0905123456")
        self.keep(uid, [p6.KEPT_3PN], age=8 * HOUR)
        self.keep(uid, [b.POST_PVD], age=60)
        m = self.mark()
        await self.private_photo(uid, "n1")
        await self.finish(uid)
        data =[d for d in self.buttons_since(m) if d.startswith("paste:notthis:")]
        self.assertTrue(data, (self.buttons_since(m), self.said_since(uid, m), feat_intake._quiet_photos.get(uid)))
        await self.cb(uid, data[-1])
        await self.drain(30)
        buttons = self.buttons_since(m)
        # the question that follows has the drop-photos button (review #5)
        self.assertTrue(any(d.startswith("paste:dropph:") for d in buttons), buttons)
        restored = [r for r in db.list_paste_drafts(uid) if "Phạm Văn Đồng" in (r.get("raw_text") or "")]
        self.assertEqual(len(restored), 1)
        self.assertTrue(restored[0].get("photo_declined"))
        route = db.route_photo(uid, ["n2"], "")
        self.assertNotEqual(route["kind"], "attach_recent", route)
        m2 = self.mark()
        await self.private_photo(uid, "n2")
        self.assertFalse(any(d.startswith("paste:notthis:") for d in self.buttons_since(m2)))

    # ---- 6
    async def test_r6_second_loose_photo_edits_the_first_notice(self):
        uid = self.broker(phone="0905123456")
        await self.open_card(uid)
        self.keep(uid, [b.KEPT_1, b.KEPT_3])
        m = self.mark()
        await self.private_photo(uid, "h1")
        await self.private_photo(uid, "h2")
        await self.private_photo(uid, "h3")
        sends = [x for x in self.outbox[m:] if x["kind"] == "send" and x.get("chat_id") in (uid, None)]
        edits = self.ctx(uid).bot.edits
        self.assertEqual(len(sends), 1, [x.get("text") for x in sends])
        self.assertEqual(len(edits), 2, edits)
        self.assertIn("3 ảnh", edits[-1][0])

    # ---- 7
    def test_r7_rule_a_looks_at_newest_waiting_post_not_newest_post(self):
        uid = self.broker(phone="0905123456")
        self.keep(uid, [p6.KEPT_3PN], age=8 * HOUR)
        self.keep(uid, [b.POST_PVD], age=120)
        # the newest post of any kind already has its photo: it is not the target
        newest_waiting = [r for r in paste_drafts.waiting_photo_posts(uid) if "Phạm Văn Đồng" in r["raw_text"]]
        self.assertEqual(len(newest_waiting), 1)
        self.keep(uid, [b.POST_NVT], age=30)
        newest = [r for r in paste_drafts.list_paste_drafts(uid) if "Nguyễn Văn Thoại" in r["raw_text"]][0]
        db.add_photos_to_draft(uid, newest["id"], ["has1"])
        route = db.route_photo(uid, ["z"], "")
        self.assertEqual(route["kind"], "attach_recent", route)
        self.assertIn("Phạm Văn Đồng", route["row"]["raw_text"])


for _name in [n for n in dir(p6.PhotoFix6Test) if n.startswith("test_")]:
    if _name not in PhotoFix6ReviewTest.__dict__:
        setattr(PhotoFix6ReviewTest, _name, None)
