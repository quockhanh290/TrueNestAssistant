"""FIX5b (thử thật TEST7 29/11 trượt cả 3 ca): FIX5 chỉ chạy khi KHÔNG có thẻ tóm tắt đang chờ và KHÔNG có câu hỏi
ghép cũ còn mở.  Máy thật của môi giới luôn có một trong hai: thẻ tóm tắt đang chờ (nhánh 0b của on_photo hỏi ngay
"ghép vào căn/bài nào", trước _handle_single_photo), câu hỏi ghép cũ (ảnh mới lặng lẽ nhập vào nó), hoặc một bài
chờ ảnh duy nhất (nhánh ảnh muộn 5 giây rồi hỏi).  Các test ở đây đi qua đường thật (on_photo / bot.on_text /
bot._group_intake / bot.on_callback) với đúng trạng thái đó.

Run: python -m pytest tests/test_fix5b_real_state_29_11.py -q
"""
import os
import sys
import time
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for p in (os.path.join(ROOT, "tests"), ROOT):
    if p not in sys.path:
        sys.path.insert(0, p)

import db  # noqa: E402
from intake import feat_intake  # noqa: E402
import test_fix5_photo_then_text_29_11 as fix5  # noqa: E402  (module import: pytest must not collect its class here)

ASK, KEPT_1, KEPT_2, POST_PVD = fix5.ASK, fix5.KEPT_1, fix5.KEPT_2, fix5.POST_PVD

# A full post with photo + caption: the summary card that stays open on the broker's screen (TEST7: 2PN VNG 14tr).
POST_VNG = ("Cho thuê căn hộ 2PN đường Võ Nguyên Giáp, Sơn Trà, 70m2, full nội thất, giá 14tr/tháng, cọc 1 tháng.\n"
            "Liên hệ: 0905123456")
KEPT_3 = "Cho thuê studio đường Hà Bổng, Sơn Trà, 6tr/tháng, full nội thất"
KEPT_4 = "Cho thuê căn hộ 1PN Phạm Văn Đồng, Sơn Trà, 9tr/tháng, cọc 1 tháng"
# TEST7 ca 2: the exact group text that was read as a price edit of the 2PN VNG card.
POST_NVT = "Studio Nguyễn Văn Thoại 6,5tr"


class Fix5bRealStateTest(fix5.Fix5PhotoThenTextTest):
    def mark(self):
        return len(self.outbox)

    def said_since(self, uid, mark):
        return [m.get("text") or "" for m in self.outbox[mark:]
                if m["kind"] in ("send", "edit") and m.get("chat_id") in (uid, None)]

    def buttons_since(self, mark):
        out = []
        for m in self.outbox[mark:]:
            markup = m.get("markup")
            for row in getattr(markup, "inline_keyboard", None) or []:
                out.extend(b.callback_data or "" for b in row)
        return out

    def listing_with(self, uid, needle):
        for row in db.list_broker_listings(uid, limit=50):
            full = db.get_listing(row["id"])
            if needle in (full.get("raw_text") or ""):
                return full
        return None

    def keep(self, uid, texts, age=3600):
        old = time.time() - age
        for i, t in enumerate(texts):
            db.keep_buffer(uid, uid, [t], [], now=old + i)

    async def open_card(self, uid):
        """The broker's screen: a summary card waiting (photo + caption post)."""
        await self.private_photo(uid, "card0", caption=POST_VNG)
        await self.finish(uid)
        self.assertIsNotNone(self.ctx(uid).user_data.get("confirming"), self.said(uid))
        # Khanh 01/12 (docs/design/photo-latest-post-2026-12-01.md): a captionless photo within 10 minutes of the
        # latest post goes to it at once, card or not.  These FIX5b cases are about a photo that waits for its text,
        # which now applies past 10 minutes only, so the card is made an hour old (the kept posts already are).
        lid = self.ctx(uid).user_data["confirming"]["listing_id"]
        with db.connect() as conn:
            conn.execute("UPDATE tg_listings SET created_at = ? WHERE id = ?", (time.time() - 3600, lid))
            conn.commit()

    def assert_one_post(self, uid, mark, photos, needle="Phạm Văn Đồng"):
        said = self.said_since(uid, mark)
        # feat_intake.py "muốn ghép ảnh này vào căn/bài nào ạ?" (_ask_photo_choice_grouped / _quiet_photos_expired)
        self.assertFalse(any(ASK in t for t in said), "hỏi ghép: %r" % said)
        # feat_intake.py photo-first kept notice "Anh gửi ảnh ngay sau tin này"
        self.assertFalse(any("gửi ảnh ngay sau tin này" in t for t in said), said)
        self.assertFalse(any("Đổi hay Giữ" in t for t in said), "hiểu nhầm là sửa thẻ khác: %r" % said)
        listing = self.listing_with(uid, needle)
        self.assertIsNotNone(listing, "không có bài %s: %r" % (needle, said))
        self.assertEqual(listing["photo_file_ids"], photos)

    # (a) no kept post, no card
    async def test_a_private_no_kept_post(self):
        uid = self.broker(phone="0905123456")
        m = self.mark()
        await self.private_photo(uid, "a1")
        await self.private_text(uid, POST_PVD)
        self.assert_one_post(uid, m, ["a1"])

    # (b) 2 and 5 kept posts waiting for photos + the summary card open (Khanh's real screen)
    async def test_b_two_kept_posts_and_card_open(self):
        uid = self.broker(phone="0905123456")
        await self.open_card(uid)
        self.keep(uid, [KEPT_1, KEPT_2])
        m = self.mark()
        await self.private_photo(uid, "b1")
        self.assertFalse(any(ASK in t for t in self.said_since(uid, m)), self.said_since(uid, m))
        await self.private_text(uid, POST_PVD)
        self.assert_one_post(uid, m, ["b1"])
        self.assertEqual(self.listing_with(uid, "Võ Nguyên Giáp, Sơn Trà, 70m2")["photo_file_ids"], ["card0"])

    async def test_b_five_kept_posts_and_card_open(self):
        uid = self.broker(phone="0905123456")
        await self.open_card(uid)
        self.keep(uid, [KEPT_1, KEPT_2, KEPT_3, KEPT_4])
        m = self.mark()
        await self.private_photo(uid, "b5")
        self.assertFalse(any(ASK in t for t in self.said_since(uid, m)), self.said_since(uid, m))
        await self.private_text(uid, POST_PVD)
        self.assert_one_post(uid, m, ["b5"])

    # Kevin's control: ONE kept post waiting (old), no card -> the late-photo path asks when the text comes in 5 s.
    # Not changed in FIX5b: LATEPHOTO/PNP (one kept post takes the photo) conflicts with FIX5 here; Khanh decides.
    @unittest.expectedFailure
    async def test_b_one_old_kept_post(self):
        uid = self.broker(phone="0905123456")
        self.keep(uid, [KEPT_1])
        m = self.mark()
        await self.private_photo(uid, "k1")
        await self.private_text(uid, POST_PVD)
        self.assert_one_post(uid, m, ["k1"])
        kept = [r for r in db.list_paste_drafts(uid) if "Võ Nguyên Giáp" in (r.get("raw_text") or "")]
        self.assertEqual([r.get("photo_file_ids") or [] for r in kept], [[]])

    # (c) an old "which post?" question still open
    async def _old_question(self, uid):
        self.keep(uid, [KEPT_1, KEPT_2])
        await self.private_photo(uid, "old1")
        held = feat_intake._quiet_photos.get(uid)
        self.assertIsNotNone(held)
        await feat_intake._quiet_photos_expired(uid, self.ctx(uid), held)
        await self.drain(30)
        pa = self.ctx(uid).user_data.get("photo_ask")
        self.assertIsNotNone(pa)
        pa["at"] = time.time() - 86400          # asked yesterday, never answered
        return pa

    async def test_c_old_question_open_new_photo_then_text(self):
        uid = self.broker(phone="0905123456")
        pa = await self._old_question(uid)
        m = self.mark()
        await self.private_photo(uid, "c1")
        said = self.said_since(uid, m)
        self.assertFalse(any("ghép 2 ảnh" in t for t in said), "ảnh mới nhập vào câu hỏi cũ: %r" % said)
        await self.private_text(uid, POST_PVD)
        self.assert_one_post(uid, m, ["c1"])
        # the old question keeps only its own photo
        self.assertEqual(db.add_photos_to_hold(uid, pa["hold_id"], []), ["old1"])

    async def test_c_old_question_and_card_open(self):
        uid = self.broker(phone="0905123456")
        await self._old_question(uid)
        await self.open_card(uid)
        m = self.mark()
        await self.private_photo(uid, "c2")
        await self.private_text(uid, POST_PVD)
        self.assert_one_post(uid, m, ["c2"])

    # 4. "Căn mới" on the question closes it: a later photo is held quietly, not joined to it
    async def test_can_moi_closes_the_question(self):
        uid = self.broker(phone="0905123456")
        await self.open_card(uid)          # the card-path question carries "Căn mới"
        await self._old_question(uid)
        m = self.mark()
        hold_buttons = [d for d in self.buttons_since(0) if d.startswith("paste:new:")]
        self.assertTrue(hold_buttons, "câu hỏi không có nút Căn mới")
        await self.cb(uid, hold_buttons[-1])
        await self.drain(30)
        self.assertFalse(feat_intake._photo_ask_open(uid, self.ctx(uid)))
        m = self.mark()
        await self.private_photo(uid, "c3")
        self.assertFalse(any(ASK in t or "ghép 2 ảnh" in t for t in self.said_since(uid, m)), self.said_since(uid, m))
        self.assertEqual(feat_intake._quiet_photos[uid]["photos"], ["c3"])

    # (d) group, card open: the text after the photo is a new post, not a price edit of the card
    async def test_d_group_card_open_text_not_a_price_edit(self):
        uid = self.broker(phone="0905123456")
        await self.open_card(uid)
        self.keep(uid, [KEPT_1, KEPT_3])
        m = self.mark()
        await self.group(uid, photo_ids=["g1"])
        await self.group(uid, text=POST_NVT)
        said = self.said_since(uid, m)
        self.assertFalse(any(d.startswith("paste:conflict-") for d in self.buttons_since(m)), said)
        self.assert_one_post(uid, m, ["g1"], needle="Nguyễn Văn Thoại")
        vng = self.listing_with(uid, "Võ Nguyên Giáp, Sơn Trà, 70m2")
        self.assertEqual(vng["parsed"]["price_vnd"], 14_000_000)   # the card's price was not edited
        self.assertEqual(vng["photo_file_ids"], ["card0"])

    async def test_d_group_old_question_open(self):
        uid = self.broker(phone="0905123456")
        pa = await self._old_question(uid)
        m = self.mark()
        await self.group(uid, photo_ids=["g2"])
        await self.group(uid, text=POST_PVD)
        self.assert_one_post(uid, m, ["g2"])
        self.assertEqual(db.add_photos_to_hold(uid, pa["hold_id"], []), ["old1"])

    # (e) 5 minutes with no text: the question comes, with "Căn mới".  Kept-post question: Khanh decided 30/11 (L5-E)
    # that it gets the button too.
    async def test_e_expiry_asks_with_can_moi(self):
        uid = self.broker(phone="0905123456")
        self.keep(uid, [KEPT_1, KEPT_2])
        await self.private_photo(uid, "e1")
        held = feat_intake._quiet_photos.get(uid)
        self.assertIsNotNone(held)
        m = self.mark()
        await feat_intake._quiet_photos_expired(uid, self.ctx(uid), held)
        await self.drain(30)
        self.assertTrue(any(ASK in t for t in self.said_since(uid, m)), self.said_since(uid, m))
        self.assertTrue(any(d.startswith("paste:new:") for d in self.buttons_since(m)), self.buttons_since(m))

    async def test_e_expiry_with_card_open_asks_with_can_moi(self):
        uid = self.broker(phone="0905123456")
        await self.open_card(uid)
        self.keep(uid, [KEPT_1, KEPT_2])
        m = self.mark()
        await self.private_photo(uid, "e2")
        self.assertFalse(any(ASK in t for t in self.said_since(uid, m)), self.said_since(uid, m))
        held = feat_intake._quiet_photos.get(uid)
        self.assertIsNotNone(held, "ảnh không được giữ im")
        await feat_intake._quiet_photos_expired(uid, self.ctx(uid), held)
        await self.drain(30)
        self.assertTrue(any(ASK in t for t in self.said_since(uid, m)), self.said_since(uid, m))
        self.assertTrue(any(d.startswith("paste:new:") for d in self.buttons_since(m)), self.buttons_since(m))

    async def test_e_expiry_old_question_open_asks_a_new_one(self):
        uid = self.broker(phone="0905123456")
        pa = await self._old_question(uid)
        await self.private_photo(uid, "e3")
        held = feat_intake._quiet_photos.get(uid)
        self.assertIsNotNone(held, "ảnh không được giữ im")
        m = self.mark()
        await feat_intake._quiet_photos_expired(uid, self.ctx(uid), held)
        await self.drain(30)
        self.assertTrue(any(ASK in t for t in self.said_since(uid, m)), self.said_since(uid, m))
        self.assertNotEqual(self.ctx(uid).user_data["photo_ask"]["hold_id"], pa["hold_id"])

    # (d) private chat: the same short text after a photo, card open
    async def test_d_private_card_open_short_post(self):
        uid = self.broker(phone="0905123456")
        await self.open_card(uid)
        self.keep(uid, [KEPT_1, KEPT_3])
        m = self.mark()
        await self.private_photo(uid, "d1")
        await self.private_text(uid, POST_NVT)
        self.assertFalse(any(d.startswith("paste:conflict-") for d in self.buttons_since(m)), self.said_since(uid, m))
        self.assert_one_post(uid, m, ["d1"], needle="Nguyễn Văn Thoại")
        self.assertEqual(self.listing_with(uid, "Võ Nguyên Giáp, Sơn Trà, 70m2")["parsed"]["price_vnd"], 14_000_000)

    # a correction of the card after a held photo stays a correction (SEC-R20 20/11); FIX5c: the held photo joins the card
    async def test_card_correction_after_photo_stays_a_correction(self):
        uid = self.broker(phone="0905123456")
        await self.open_card(uid)
        self.keep(uid, [KEPT_1, KEPT_3])
        await self.private_photo(uid, "x1")
        await self.private_text(uid, "giá 13tr nha")
        self.assertNotIn(uid, feat_intake._quiet_photos)
        self.assertEqual(self.listing_with(uid, "Võ Nguyên Giáp, Sơn Trà, 70m2")["photo_file_ids"], ["card0", "x1"])
        # FIXEDIT 13/12 (Khanh «Đổi luôn»): the card is still waiting to be saved, so the price is written at once
        # (Đổi/Giữ is only for a saved listing); it stays a correction of this card, not a new post
        self.assertEqual(self.listing_with(uid, "Võ Nguyên Giáp, Sơn Trà, 70m2")["parsed"]["price_vnd"], 13_000_000)


# The inherited FIX5 tests already run in their own file; only the FIX5b cases run here.
for _name in [n for n in dir(fix5.Fix5PhotoThenTextTest) if n.startswith("test_")]:
    if _name not in Fix5bRealStateTest.__dict__:
        setattr(Fix5bRealStateTest, _name, None)


def test_photo_first_text_is_post_rule():
    from db import listing_rules
    card = {"parsed": {"street": "Võ Nguyên Giáp", "price_vnd": 14_000_000}, "raw_text": POST_VNG}
    # must read as the photo's post
    assert listing_rules.photo_first_text_is_post(POST_NVT, card) is True
    assert listing_rules.photo_first_text_is_post(POST_NVT, None) is True
    assert listing_rules.photo_first_text_is_post(POST_PVD, card) is True          # full post
    # must stay a correction / not a post
    assert listing_rules.photo_first_text_is_post("giá 8tr nha", card) is False      # no place
    assert listing_rules.photo_first_text_is_post("Studio Võ Nguyên Giáp 6,5tr", card) is False   # card's street
    assert listing_rules.photo_first_text_is_post("đường Nguyễn Văn Thoại", card) is False         # no price
    assert listing_rules.photo_first_text_is_post("Studio Nguyễn Văn Thoại 6,5tr", {"parsed": {}, "raw_text": ""}) is False
    assert listing_rules.photo_first_text_is_post("", card) is False
