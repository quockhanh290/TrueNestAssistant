"""FIX5c (thử thật TEST8 29/11): ảnh không chữ đang giữ im, rồi chữ được hiểu là SỬA THẺ ("giá 8tr") thì ảnh phải
GẮN VÀO THẺ ĐANG SỬA (bot báo một dòng "đã thêm N ảnh" + nút bỏ ảnh), không nằm lại trong giữ im để gộp nhầm vào bài kế.
Trạng thái thật: có thẻ tóm tắt đang chờ + nhiều bài chờ ảnh.  Phần 2: giữ im sống qua khởi động lại.

Run: python -m pytest tests/test_fix5c_29_11.py -q
"""
import asyncio
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for p in (os.path.join(ROOT, "tests"), ROOT):
    if p not in sys.path:
        sys.path.insert(0, p)

from db import quiet_photos  # noqa: E402
from intake import feat_intake  # noqa: E402
import test_fix5b_real_state_29_11 as b  # noqa: E402

VNG = "Võ Nguyên Giáp, Sơn Trà, 70m2"


class Fix5cTest(b.Fix5bRealStateTest):
    def vng(self, uid):
        return self.listing_with(uid, VNG)

    async def _photo_then_edit(self, uid, fid, text):
        await self.open_card(uid)
        self.keep(uid, [b.KEPT_1, b.KEPT_3])
        await self.private_photo(uid, fid)
        self.assertEqual(feat_intake._quiet_photos[uid]["photos"], [fid])
        m = self.mark()
        await self.private_text(uid, text)
        return m

    async def _assert_adopted(self, uid, fid, m):
        self.assertNotIn(uid, feat_intake._quiet_photos, "ảnh còn nằm trong giữ im")
        self.assertEqual(self.vng(uid)["photo_file_ids"], ["card0", fid])
        said = " | ".join(self.said_since(uid, m))
        self.assertIn("đã thêm 1 ảnh", said.lower())
        self.assertTrue(any(d.startswith("paste:unphoto:") for d in self.buttons_since(m)), self.buttons_since(m))

    async def test_price_edit_takes_held_photo(self):
        uid = self.broker(phone="0905123456")
        m = await self._photo_then_edit(uid, "x1", "giá 13tr nha")
        await self._assert_adopted(uid, "x1", m)

    async def test_price_conflict_takes_held_photo(self):
        uid = self.broker(phone="0905123456")
        m = await self._photo_then_edit(uid, "x2", "giá 8tr")
        await self._assert_adopted(uid, "x2", m)

    async def test_next_post_does_not_take_adopted_photo(self):
        uid = self.broker(phone="0905123456")
        m = await self._photo_then_edit(uid, "x3", "giá 13tr nha")
        await self._assert_adopted(uid, "x3", m)
        await self.private_text(uid, b.POST_PVD)
        await self.finish(uid)
        pvd = self.listing_with(uid, "Phạm Văn Đồng")
        self.assertNotIn("x3", (pvd or {}).get("photo_file_ids") or [])

    async def test_undo_button_removes_the_photo(self):
        uid = self.broker(phone="0905123456")
        m = await self._photo_then_edit(uid, "x4", "giá 13tr nha")
        data = [d for d in self.buttons_since(m) if d.startswith("paste:unphoto:")][-1]
        await self.cb(uid, data)
        await self.drain(30)
        self.assertEqual(self.vng(uid)["photo_file_ids"], ["card0"])


    # ---- hai nhánh sửa thẻ khác: đang hỏi khu vực / đang ở bước điểm nổi bật
    async def _stage_edit(self, uid, fid, flag, text):
        await self.open_card(uid)
        self.keep(uid, [b.KEPT_1, b.KEPT_3])
        await self.private_photo(uid, fid)
        self.ctx(uid).user_data["confirming"][flag] = True
        m = self.mark()
        await self.private_text(uid, text)
        return m

    async def test_awaiting_area_answer_takes_held_photo(self):
        uid = self.broker(phone="0905123456")
        m = await self._stage_edit(uid, "a1", "awaiting_area", "Sơn Trà")
        await self._assert_adopted(uid, "a1", m)

    async def test_awaiting_highlights_text_takes_held_photo(self):
        uid = self.broker(phone="0905123456")
        m = await self._stage_edit(uid, "h1", "awaiting_highlights", "gần biển, view đẹp")
        await self._assert_adopted(uid, "h1", m)

    # ---- phần 2: giữ im sống qua khởi động lại
    async def _restart(self, uid):
        """Mô phỏng bot chạy lại: bộ nhớ giữ im mất, rồi hàm khởi động nạp lại từ DB."""
        for entry in list(feat_intake._quiet_photos.values()):
            if entry.get("timer"):
                entry["timer"].cancel()
        feat_intake._quiet_photos.clear()
        await feat_intake.restore_quiet_photos(self.ctx(uid).bot, lambda u: self.ctx(u))

    async def test_restart_keeps_hold_then_text_takes_it(self):
        uid = self.broker(phone="0905123456")
        await self.open_card(uid)
        self.keep(uid, [b.KEPT_1, b.KEPT_2])
        await self.private_photo(uid, "r1")
        await self.private_photo(uid, "r2")
        await self._restart(uid)
        self.assertEqual(feat_intake._quiet_photos[uid]["photos"], ["r1", "r2"])
        m = self.mark()
        await self.private_text(uid, b.POST_PVD)
        self.assert_one_post(uid, m, ["r1", "r2"])

    async def test_restart_expired_hold_asks_the_old_question(self):
        uid = self.broker(phone="0905123456")
        self.keep(uid, [b.KEPT_1, b.KEPT_2])
        await self.private_photo(uid, "r3")
        quiet_photos.save_quiet_hold(uid, ["r3"], chat_id=uid, held_at=time.time() - 3600)
        m = self.mark()
        await self._restart(uid)
        await asyncio.sleep(0.2)
        await self.drain(30)
        self.assertTrue(any(b.ASK in t for t in self.said_since(uid, m)), self.said_since(uid, m))
        self.assertNotIn(uid, feat_intake._quiet_photos)
        self.assertEqual(quiet_photos.load_quiet_holds(), [])

    async def test_consumed_hold_is_forgotten(self):
        uid = self.broker(phone="0905123456")
        await self.open_card(uid)
        self.keep(uid, [b.KEPT_1, b.KEPT_2])
        await self.private_photo(uid, "r4")
        self.assertEqual([r["photo_file_ids"] for r in quiet_photos.load_quiet_holds()], [["r4"]])
        await self.private_text(uid, b.POST_PVD)
        self.assertEqual(quiet_photos.load_quiet_holds(), [])


for _name in [n for n in dir(b.Fix5bRealStateTest) if n.startswith("test_")]:
    if _name not in Fix5cTest.__dict__:
        setattr(Fix5cTest, _name, None)
