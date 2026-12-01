"""ALBUMBILL (Khanh 01/12): a broker who owes sends an ALBUM (2+ photos in one media group): no "this is a bill"
button on any message; a single loose photo keeps the button (BILLBTN2 / DEBTPHOTO2).

Run: python -m pytest tests/test_albumbill_01_12.py -q --timeout=120
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for p in (os.path.join(ROOT, "tests"), ROOT):
    if p not in sys.path:
        sys.path.insert(0, p)

from intake import feat_intake  # noqa: E402
import test_billbtn2_30_11 as t  # noqa: E402


class AlbumBillTest(t.b.Fix5bRealStateTest):
    _editing_card = t.BillBtn2Test._editing_card
    bill_buttons = t.BillBtn2Test.bill_buttons

    async def _album(self, uid, ids, gid="mgAB"):
        for fid in ids:   # members arrive together: no drain between them, so the flush sees the whole album
            msg = t.b.fix5._real_private_msg(uid, photo_ids=[fid], media_group_id=gid)
            msg.set_bot(self.ctx(uid).bot)
            await feat_intake.on_photo(t.b.fix5.tf.MockUpdate(message=msg), self.ctx(uid))
        key = f"{uid}:{gid}"
        entry = feat_intake._media_groups.get(key)
        if entry is not None and entry.get("processed_at") is None:
            await feat_intake._flush_media_group(key, self.ctx(uid))
            await self.drain(30)

    async def test_owing_broker_album_into_waiting_card_has_no_bill_button(self):
        uid = self.broker(phone="0905123456")
        await self.open_card(uid)
        m = self.mark()
        with t.owes():
            await self._album(uid, ["al1", "al2"])
        self.assertFalse(self.bill_buttons(m), self.buttons_since(m))
        self.assertEqual(self.listing_with(uid, t.VNG)["photo_file_ids"], ["card0", "al1", "al2"])

    async def test_owing_broker_album_with_no_card_has_no_bill_button(self):
        uid = self.broker(phone="0905123456")
        m = self.mark()
        with t.owes():
            await self._album(uid, ["al1", "al2"], gid="mgAB2")
        self.assertFalse(self.bill_buttons(m), self.buttons_since(m))

    async def test_owing_broker_album_into_card_being_edited_has_no_bill_button(self):
        uid = self.broker(phone="0905123456")
        await self._editing_card(uid)
        m = self.mark()
        with t.owes():
            await self._album(uid, ["al1", "al2"], gid="mgAB3")
        self.assertFalse(self.bill_buttons(m), self.buttons_since(m))

    async def test_owing_broker_single_photo_into_waiting_card_keeps_the_button(self):
        uid = self.broker(phone="0905123456")
        await self.open_card(uid)
        m = self.mark()
        with t.owes():
            await self.private_photo(uid, "one1")
        self.assertTrue(self.bill_buttons(m), self.buttons_since(m))
        self.assertEqual(self.listing_with(uid, t.VNG)["photo_file_ids"], ["card0", "one1"])
