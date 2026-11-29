"""PHOTOFIX6 D + E (Khanh 29/11 popup, thêm sau A-C).
D. Câu hỏi ghép ảnh (kể cả câu hỏi sau 5 phút giữ im) có nút "Bỏ ảnh này": bỏ các ảnh đang giữ, không tạo bài.
E. Thẻ nháp mở lại từ "Mở lại tin nháp" có "Bỏ nháp này": hỏi lại trước khi bỏ; bỏ xong số tin nháp giảm đúng.

Run: python -m pytest tests/test_photofix6_de_29_11.py -q
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for p in (os.path.join(ROOT, "tests"), ROOT):
    if p not in sys.path:
        sys.path.insert(0, p)

import db  # noqa: E402
from db import paste_drafts  # noqa: E402
from intake import feat_intake  # noqa: E402
import test_fix5b_real_state_29_11 as b  # noqa: E402
import test_photofix6_29_11 as p6  # noqa: E402


class PhotoFix6DETest(p6.PhotoFix6Test):
    # ---------------- D
    async def _question(self, uid, fids):
        await self.open_card(uid)
        self.keep(uid, [b.KEPT_1, b.KEPT_3])
        for f in fids:
            await self.private_photo(uid, f)
        held = feat_intake._quiet_photos[uid]
        m = self.mark()
        await feat_intake._quiet_photos_expired(uid, self.ctx(uid), held)
        await self.drain(30)
        return m

    async def test_d_expiry_question_has_drop_button_and_drop_removes_photos(self):
        uid = self.broker(phone="0905123456")
        m = await self._question(uid, ["d1", "d2"])
        drop = [d for d in self.buttons_since(m) if d.startswith("paste:dropph:")]
        self.assertEqual(len(drop), 1, self.buttons_since(m))
        labels = [btn.text for msg in self.outbox[m:] for row in getattr(msg.get("markup"), "inline_keyboard", [])
                  for btn in row]
        self.assertIn("Hủy ảnh này", labels)       # feat_intake.PHOTO_HOLD_TEXT["vi"]["drop_btn"]
        self.assertTrue(all(len(t) <= 24 for t in labels if t.startswith("Hủy")), labels)
        hold_id = drop[0].split(":", 2)[2]
        before = {r["id"]: r.get("photo_file_ids") for r in db.list_paste_drafts(uid)}
        m2 = self.mark()
        await self.cb(uid, drop[0])
        said = " | ".join(self.said_since(uid, m2))
        self.assertIn("Em đã bỏ 2 ảnh rồi ạ, không tạo bài nào.", said)
        self.assertIsNone(db.add_photos_to_hold(uid, hold_id, []))
        self.assertIsNone(self.ctx(uid).user_data.get("photo_ask"))
        self.assertEqual({r["id"]: r.get("photo_file_ids") for r in db.list_paste_drafts(uid)}, before)
        self.assertEqual(self.listing_with(uid, p6.VNG)["photo_file_ids"], ["card0"])
        # tapping again: already handled
        m3 = self.mark()
        await self.cb(uid, drop[0])
        self.assertIn("Ảnh này đã được xử lý rồi ạ.", " | ".join(self.said_since(uid, m3)))

    async def test_d_other_brokers_tap_does_not_drop(self):
        uid = self.broker(phone="0905123456")
        other = self.broker(phone="0905123499")
        m = await self._question(uid, ["o1"])
        drop = [d for d in self.buttons_since(m) if d.startswith("paste:dropph:")][0]
        await self.cb(other, drop)
        hold_id = drop.split(":", 2)[2]
        self.assertEqual(db.add_photos_to_hold(uid, hold_id, []), ["o1"])

    def test_d_every_choice_keyboard_has_the_drop_button(self):
        targets = [{"id": "x1", "label": "căn A"}, {"id": "x2", "label": "căn B"}]
        for new_button in (False, True):
            buttons, _ = feat_intake._photo_choice_rows(targets, "ph:abc", new_button=new_button, drop_button=True)
            data = [btn.callback_data for row in buttons for btn in row]
            self.assertIn("paste:dropph:ph:abc", data)
            self.assertEqual(("paste:new:ph:abc" in data), new_button)
        # the plain kept-post / BTNFIT question stays as it was (no extra button)
        plain, _ = feat_intake._photo_choice_rows(targets, "ph:abc")
        self.assertNotIn("paste:dropph:ph:abc", [btn.callback_data for row in plain for btn in row])

    # ---------------- E
    async def _resumed_card(self, uid):
        await self.open_card(uid)
        lid = self.ctx(uid).user_data["confirming"]["listing_id"]
        self.ctx(uid).user_data.pop("confirming", None)       # the step was cleared; the draft is still in the DB
        m = self.mark()
        await self.cb(uid, "drafts:resume")
        await self.drain(30)
        return lid, m

    async def test_e_resumed_card_asks_before_dropping_and_count_goes_down(self):
        uid = self.broker(phone="0905123456")
        lid, m = await self._resumed_card(uid)
        self.assertIn("cfm:drop:" + lid, self.buttons_since(m))     # feat_intake._promote_next_confirming
        n0 = len(feat_intake._unsaved_drafts(uid))
        self.assertGreaterEqual(n0, 1)
        m2 = self.mark()
        await self.cb(uid, "cfm:drop:" + lid)
        asked = " | ".join(self.said_since(uid, m2))
        self.assertIn("không lấy lại được", asked)                  # DRAFT_DROP_TEXT["vi"]["ask"]
        self.assertEqual(len(feat_intake._unsaved_drafts(uid)), n0, "bỏ ngay ở lần chạm đầu")
        self.assertEqual({"cfm:dropyes:" + lid, "cfm:dropno:" + lid} & set(self.buttons_since(m2)),
                         {"cfm:dropyes:" + lid, "cfm:dropno:" + lid})
        m3 = self.mark()
        await self.cb(uid, "cfm:dropno:" + lid)
        self.assertEqual(len(feat_intake._unsaved_drafts(uid)), n0)
        self.assertIn("cfm:drop:" + lid, self.buttons_since(m3))   # the card is back
        m4 = self.mark()
        await self.cb(uid, "cfm:dropyes:" + lid)
        self.assertEqual(len(feat_intake._unsaved_drafts(uid)), n0 - 1)
        self.assertEqual(db.get_listing(lid)["status"], "deleted")
        self.assertIn("Còn %d tin nháp chưa lưu" % (n0 - 1), " | ".join(self.said_since(uid, m4)))
        await self.cb(uid, "cfm:dropyes:" + lid)       # tap twice: the stale-card guard answers, nothing else changes
        self.assertEqual(len(feat_intake._unsaved_drafts(uid)), n0 - 1)

    async def test_e_button_stays_when_the_card_is_redrawn_after_a_typed_edit(self):
        uid = self.broker(phone="0905123456")
        lid, _m = await self._resumed_card(uid)
        m = self.mark()
        await self.private_text(uid, "2PN")      # a typed edit redraws the card
        self.assertIn("cfm:drop:" + lid, self.buttons_since(m), self.said_since(uid, m))
        self.assertEqual(db.get_listing(lid)["status"], "draft")

    async def test_e_another_broker_cannot_drop_the_draft(self):
        uid = self.broker(phone="0905123456")
        other = self.broker(phone="0905123488")
        lid, _m = await self._resumed_card(uid)
        await self.cb(other, "cfm:dropyes:" + lid)
        self.assertEqual(db.get_listing(lid)["status"], "draft")

    async def test_e_fresh_card_has_no_drop_button(self):
        uid = self.broker(phone="0905123456")
        m = self.mark()
        await self.open_card(uid)
        self.assertFalse(any(d.startswith("cfm:drop") for d in self.buttons_since(m)))

    def test_e_texts_vi_en_and_button_fits(self):
        T = feat_intake.DRAFT_DROP_TEXT
        self.assertEqual(set(T["vi"]), set(T["en"]))
        self.assertTrue(T["vi"] and T["en"])
        self.assertEqual([lang for lang in T if len(T[lang]["btn"]) > 24 or len(T[lang]["yes"]) > 24], [])
        self.assertEqual([lang for lang in T if "anh/chị" in " ".join(T[lang].values())], [])
        for lang in T:
            T[lang]["done"].format(n=2)


for _name in [n for n in dir(p6.PhotoFix6Test) if n.startswith("test_")]:
    if _name not in PhotoFix6DETest.__dict__:
        setattr(PhotoFix6DETest, _name, None)
