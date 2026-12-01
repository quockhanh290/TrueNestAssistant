"""PHOTOFIX7 (sân thử 29/11 trên lo2 eaa7f16e, điều phối quyết theo uỷ quyền đêm 29/11 của Khanh): ba lỗi luồng ảnh.
A. Không giỏ, môi giới có căn tạo < 2 giờ: ảnh hỏi "Ảnh này cho tin X phải không?".  (1) ảnh thứ hai không còn bị
   nuốt im: câu hỏi sửa thành "2 ảnh này ...".  (2) chữ bài của căn khác (giá + đường/toà khác, hoặc bài đầy đủ)
   trong 5 phút: ảnh đang chờ vào bài mới, câu hỏi cũ sửa thành đã xử lý; chữ sửa giá thì câu hỏi giữ nguyên.
B. Thẻ chờ + ảnh vào thẻ không qua Sửa: có "Bỏ ảnh vừa thêm" (paste:unphoto), kể cả ảnh vào thẻ từ câu hỏi ghép.
C. Thẻ chờ + bài vừa dán chờ ảnh (0 ảnh) + một ảnh lẻ: ảnh vào bài vừa dán (PHOTOFIX6 A) kèm "Không phải bài này",
   không bị giữ im 5 phút rồi để bài 0 ảnh.

Run: python -m pytest tests/test_photofix7_29_11.py -q
"""
import os
import sys
import time
from contextlib import closing

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for p in (os.path.join(ROOT, "tests"), ROOT):
    if p not in sys.path:
        sys.path.insert(0, p)

import db  # noqa: E402
from db import paste_drafts  # noqa: E402
from intake import feat_intake  # noqa: E402
import test_fix5b_real_state_29_11 as b  # noqa: E402

VNG = "Võ Nguyên Giáp, Sơn Trà, 70m2"
# feat_intake._stray_question_text: "Ảnh này" / "{n} ảnh này" + " cho tin <b>label</b> phải không {pn}? 🤔"
STRAY_Q = "cho tin <b>"
# feat_intake.join_stray_photos: closed question text
CLOSED = "Em đã ghép 2 ảnh vào tin mới"


class PhotoFix7Test(b.Fix5bRealStateTest):
    def all_photos(self, uid):
        out = {}
        for row in db.list_broker_listings(uid, limit=50):
            full = db.get_listing(row["id"])
            out[(full.get("raw_text") or "")[:60]] = full.get("photo_file_ids") or []
        return out

    def photos_of(self, uid, needle):
        for raw, photos in self.all_photos(uid).items():
            if needle in raw:
                return photos
        return None

    async def saved_listing(self, uid):
        """A listing created minutes ago, no summary card on screen, no basket (sân thử A)."""
        await self.open_card(uid)
        lid = self.ctx(uid).user_data["confirming"]["listing_id"]
        await self.cb(uid, "cfm:save:" + lid)
        await self.drain(30)
        self.assertIsNone(self.ctx(uid).user_data.get("confirming"))
        self.assertNotIn(uid, feat_intake._buffers)
        return lid

    async def two_stray_photos(self, uid):
        lid = await self.saved_listing(uid)
        m = self.mark()
        await self.private_photo(uid, "x1")
        await self.finish(uid)
        await self.private_photo(uid, "x2")
        await self.finish(uid)
        return lid, m

    # ---------------- A(1)
    async def test_a1_second_photo_updates_the_question(self):
        uid = self.broker(phone="0905123456")
        lid, m = await self.two_stray_photos(uid)
        sends = [o for o in self.outbox[m:] if o["kind"] == "send" and STRAY_Q in (o.get("text") or "")]
        self.assertEqual(len(sends), 1, self.outbox[m:])
        self.assertTrue(sends[0]["text"].startswith("Ảnh này cho tin"), sends[0]["text"])
        edits = self.ctx(uid).bot.edits             # MockBot.edits: (text, chat_id, message_id)
        self.assertEqual(len(edits), 1, edits)
        self.assertTrue(edits[0][0].startswith("2 ảnh này là của tin <b>"), edits)
        self.assertEqual(edits[0][1], uid)
        self.assertEqual([d for d in self.buttons_since(m) if d.startswith("stray:yes:")][-1], "stray:yes:" + lid)
        hold = paste_drafts.stray_hold_for_listing(uid, lid)
        self.assertEqual(hold["photo_file_ids"], ["x1", "x2"])

    # ---------------- A(2)
    async def test_a2_new_post_text_takes_the_waiting_photos(self):
        uid = self.broker(phone="0905123456")
        lid, _ = await self.two_stray_photos(uid)
        m = self.mark()
        await self.private_text(uid, b.POST_PVD)
        self.assertEqual(self.photos_of(uid, "Phạm Văn Đồng"), ["x1", "x2"], self.all_photos(uid))
        self.assertEqual(self.photos_of(uid, "Võ Nguyên Giáp"), ["card0"])
        said = self.said_since(uid, m)
        self.assertTrue(any(e[0].startswith(CLOSED) for e in self.ctx(uid).bot.edits), self.ctx(uid).bot.edits)
        self.assertFalse(any("gửi giúp em ít nhất 1 ảnh" in t for t in said), said)
        self.assertIsNone(paste_drafts.stray_hold_for_listing(uid, lid))
        self.assertFalse(self.ctx(uid).user_data.get("stray_photos"))
        # R11: the old "Đúng rồi" afterwards does not move the photos onto the old listing
        await self.cb(uid, "stray:yes:" + lid)
        await self.drain(30)
        self.assertEqual(self.photos_of(uid, "Võ Nguyên Giáp"), ["card0"])
        self.assertEqual(self.photos_of(uid, "Phạm Văn Đồng"), ["x1", "x2"])

    async def test_a2_short_post_other_street_takes_the_photos(self):
        uid = self.broker(phone="0905123456")
        await self.two_stray_photos(uid)
        await self.private_text(uid, b.POST_NVT)          # "Studio Nguyễn Văn Thoại 6,5tr": price + other street
        self.assertEqual(self.photos_of(uid, "Nguyễn Văn Thoại"), ["x1", "x2"], self.all_photos(uid))

    async def test_a2_price_fix_keeps_the_question(self):
        uid = self.broker(phone="0905123456")
        lid, _ = await self.two_stray_photos(uid)
        m = self.mark()
        await self.private_text(uid, "giá 15tr")
        self.assertEqual(paste_drafts.stray_hold_for_listing(uid, lid)["photo_file_ids"], ["x1", "x2"])
        self.assertFalse(any(e[0].startswith("Em đã ghép") for e in self.ctx(uid).bot.edits))
        self.assertEqual(self.photos_of(uid, "Võ Nguyên Giáp"), ["card0"])
        # the question still works afterwards
        await self.cb(uid, "stray:yes:" + lid)
        await self.drain(30)
        self.assertEqual(self.photos_of(uid, "Võ Nguyên Giáp"), ["card0", "x1", "x2"])

    async def test_a2_same_street_short_text_keeps_the_question(self):
        uid = self.broker(phone="0905123456")
        lid, _ = await self.two_stray_photos(uid)
        await self.private_text(uid, "Võ Nguyên Giáp 15tr")
        self.assertEqual(paste_drafts.stray_hold_for_listing(uid, lid)["photo_file_ids"], ["x1", "x2"])

    async def test_a2_stale_question_does_not_take_the_text(self):
        uid = self.broker(phone="0905123456")
        lid, _ = await self.two_stray_photos(uid)
        hold = paste_drafts.stray_hold_for_listing(uid, lid)
        with closing(db.connect()) as conn:
            conn.execute("UPDATE paste_photo_holds SET created_at = ? WHERE id = ?",
                         (time.time() - feat_intake.QUIET_PHOTO_WINDOW - 5, hold["id"]))
            conn.commit()
        await self.private_text(uid, b.POST_PVD)
        self.assertEqual(paste_drafts.stray_hold_for_listing(uid, lid)["photo_file_ids"], ["x1", "x2"])
        self.assertNotEqual(self.photos_of(uid, "Phạm Văn Đồng"), ["x1", "x2"])

    async def test_a2_other_broker_text_does_not_take_the_photos(self):
        uid = self.broker(phone="0905123456")
        other = self.broker(phone="0905123999")
        lid, _ = await self.two_stray_photos(uid)
        await self.private_text(other, b.POST_PVD)
        self.assertEqual(paste_drafts.stray_hold_for_listing(uid, lid)["photo_file_ids"], ["x1", "x2"])

    # ---------------- B
    async def test_b_photo_onto_card_without_edit_has_undo(self):
        uid = self.broker(phone="0905123456")
        await self.open_card(uid)
        m = self.mark()
        await self.private_photo(uid, "s6")
        self.assertEqual(self.listing_with(uid, VNG)["photo_file_ids"], ["card0", "s6"])
        said = self.said_since(uid, m)
        self.assertTrue(any(t.startswith("Đã thêm ảnh ✓ (tổng 2 ảnh)") for t in said), said)
        data = [d for d in self.buttons_since(m) if d.startswith("paste:unphoto:")]
        self.assertEqual(len(data), 1, self.buttons_since(m))
        await self.cb(uid, data[0])
        await self.drain(30)
        self.assertEqual(self.listing_with(uid, VNG)["photo_file_ids"], ["card0"])
        # R11: tapped twice -> nothing more is removed
        await self.cb(uid, data[0])
        await self.drain(30)
        self.assertEqual(self.listing_with(uid, VNG)["photo_file_ids"], ["card0"])

    async def test_b_two_photos_two_buttons_each_drops_its_own(self):
        uid = self.broker(phone="0905123456")
        await self.open_card(uid)
        m = self.mark()
        await self.private_photo(uid, "t1")
        await self.private_photo(uid, "t2")
        data = [d for d in self.buttons_since(m) if d.startswith("paste:unphoto:")]
        self.assertEqual(len(data), 2, self.buttons_since(m))
        await self.cb(uid, data[0])
        await self.drain(30)
        self.assertEqual(self.listing_with(uid, VNG)["photo_file_ids"], ["card0", "t2"])

    async def test_b_other_broker_cannot_undo(self):
        uid = self.broker(phone="0905123456")
        other = self.broker(phone="0905123999")
        await self.open_card(uid)
        m = self.mark()
        await self.private_photo(uid, "o1")
        data = [d for d in self.buttons_since(m) if d.startswith("paste:unphoto:")]
        await self.cb(other, data[0])
        await self.drain(30)
        self.assertEqual(self.listing_with(uid, VNG)["photo_file_ids"], ["card0", "o1"])

    async def test_b_card_choice_from_question_has_undo(self):
        uid = self.broker(phone="0905123456")
        await self.open_card(uid)
        self.keep(uid, [b.KEPT_1, b.KEPT_3])
        await self.private_photo(uid, "q1")
        held = feat_intake._quiet_photos[uid]
        await feat_intake._quiet_photos_expired(uid, self.ctx(uid), held)
        await self.drain(30)
        m0 = self.mark() - 1
        cur = [d for d in self.buttons_since(m0) if d.startswith("paste:cur:")]
        self.assertTrue(cur, self.buttons_since(m0))
        m = self.mark()
        await self.cb(uid, cur[0])
        await self.drain(30)
        self.assertEqual(self.listing_with(uid, VNG)["photo_file_ids"], ["card0", "q1"])
        # feat_intake paste:cur edit "Đã thêm {accepted} ảnh vào tin đang xác nhận ✓"
        self.assertTrue(any(t.startswith("Đã thêm 1 ảnh vào tin đang xác nhận") for t in self.said_since(uid, m)))
        data = [d for d in self.buttons_since(m) if d.startswith("paste:unphoto:")]
        self.assertEqual(len(data), 1, self.buttons_since(m))
        await self.cb(uid, data[0])
        await self.drain(30)
        self.assertEqual(self.listing_with(uid, VNG)["photo_file_ids"], ["card0"])

    # ---------------- C
    async def test_c_card_and_post_without_photo_loose_photo_is_answered_and_asked(self):
        """Ca C keeps the owner rules (Khanh 20/11 "hỏi A hay B" + FIX5b hold 5 phút, test_r20_tgweb_fixes ca 6b):
        the photo is acknowledged at once, never silent, and the question with the 0-photo post comes at 5 min."""
        uid = self.broker(phone="0905123456")
        await self.open_card(uid)
        await self.private_text(uid, b.POST_PVD)       # kept, 0 photos: "gửi giúp em ít nhất 1 ảnh"
        kept = [r for r in db.list_paste_drafts(uid) if "Phạm Văn Đồng" in (r.get("raw_text") or "")]
        self.assertEqual([r.get("photo_file_ids") or [] for r in kept], [[]])
        # Khanh 01/12 (photo-latest-post): within 10 min the photo would join PVD at once; age PVD past 10 min to keep this FIX5b case.
        with db.connect() as conn:
            conn.execute("UPDATE paste_drafts SET created_at = ? WHERE id = ?", (time.time() - 700, kept[0]["id"]))
            conn.commit()
        m = self.mark()
        await self.private_photo(uid, "c9")
        # feat_intake.PHOTO_HOLD_TEXT "first": "Đã nhận ảnh của {pn} rồi ... 5 phút ..."
        self.assertTrue(any(t.startswith("Đã nhận ảnh") and "5 phút" in t for t in self.said_since(uid, m)),
                        self.said_since(uid, m))
        held = feat_intake._quiet_photos[uid]
        m = self.mark()
        await feat_intake._quiet_photos_expired(uid, self.ctx(uid), held)
        await self.drain(30)
        self.assertTrue(any(b.ASK in t for t in self.said_since(uid, m)), self.said_since(uid, m))
        pick = [d for d in self.buttons_since(m) if d.startswith("paste:pick:")]
        self.assertEqual(len(pick), 1, self.buttons_since(m))
        await self.cb(uid, pick[0])
        await self.finish(uid)
        self.assertEqual(self.photos_of(uid, "Phạm Văn Đồng"), ["c9"], self.all_photos(uid))
        self.assertEqual(self.listing_with(uid, VNG)["photo_file_ids"], ["card0"])

    async def test_c_root_chain_a_fixed_post_gets_the_stray_photos(self):
        """Root of ca C on the sân thử: bug A left the next post at 0 photos.  With A fixed the post takes them."""
        uid = self.broker(phone="0905123456")
        await self.two_stray_photos(uid)
        await self.private_text(uid, b.POST_PVD)
        kept = [r for r in db.list_paste_drafts(uid) if "Phạm Văn Đồng" in (r.get("raw_text") or "")]
        self.assertEqual([r.get("photo_file_ids") or [] for r in kept if not r.get("photo_file_ids")], [])
        self.assertEqual(self.photos_of(uid, "Phạm Văn Đồng"), ["x1", "x2"])
    async def test_c_post_older_than_card_keeps_fix5b_hold(self):
        uid = self.broker(phone="0905123456")
        # Khanh 01/12: open_card now ages the card 1 h, so "before the card" means older than 1 h (past 10 min too).
        self.keep(uid, [b.KEPT_3], age=4000)           # pasted BEFORE the card
        await self.open_card(uid)
        await self.private_photo(uid, "c8")
        self.assertEqual(feat_intake._quiet_photos[uid]["photos"], ["c8"])


for _name in [n for n in dir(b.Fix5bRealStateTest) if n.startswith("test_")]:
    if _name not in PhotoFix7Test.__dict__:
        setattr(PhotoFix7Test, _name, None)
