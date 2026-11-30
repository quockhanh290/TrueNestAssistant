"""PHOTOFIX8 (san thu vong 16, 29/11): album 2 anh + chu trong nhom MG: DB luu 2 anh nhung the tom tat ghi "1 anh",
vi anh thu hai toi sau khi the da gui va the khong duoc cap nhat.  Nhom chi chuyen tiep vao luong chat rieng nen
loi nam o luong chat rieng (feat_intake._append_to_album_target): anh toi muon vao can thi sua the tai cho,
doi dong "Anh: N anh" (giong luong chat rieng: "Da nhan them anh" sua tin cu, khong gui tin moi).

Run: python -m pytest tests/test_photofix8_29_11.py -q
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for p in (os.path.join(ROOT, "tests"), ROOT):
    if p not in sys.path:
        sys.path.insert(0, p)

import db  # noqa: E402
import test_groupintake_29_11 as g  # noqa: E402

PHOTO_LINE = "\U0001F4F8 \u1EA2nh: "


class PhotoFix8Test(g.GroupIntakeTest):
    def card_edits(self, uid):
        return [e for e in self.ctx(uid).bot.edits if PHOTO_LINE in (e[0] or "")]

    async def test_late_album_member_updates_card(self):
        uid = self.broker(phone="0905123456")
        await self.group(uid, photo_ids=["g1"], caption=g.POST_A, media_group_id="mgL")
        await self.drain(30)
        await self.fire_flush(uid)
        card = [m for m in self.sends_to(uid) if "Em t\u00f3m t\u1eaft l\u1ea1i" in (m["text"] or "")]
        self.assertTrue(card, [m["text"] for m in self.outbox])
        self.assertIn(PHOTO_LINE + "1 \u1ea3nh", card[-1]["text"])
        await self.group(uid, photo_ids=["g2"], media_group_id="mgL")   # second member after the card
        await self.drain(30)
        listing = self._card_listing(uid)
        self.assertEqual(len(listing["photo_file_ids"]), 2)
        edits = self.card_edits(uid)
        self.assertTrue(edits, "card not updated: %r" % self.ctx(uid).bot.edits)
        self.assertIn(PHOTO_LINE + "2 \u1ea3nh", edits[-1][0])
        self.assertNotIn(PHOTO_LINE + "1 \u1ea3nh", edits[-1][0])
        self.assertEqual(self.group_traffic(), [])


# the inherited group tests are not repeated here
for _name in [n for n in dir(g.GroupIntakeTest) if n.startswith("test_")]:
    if _name not in PhotoFix8Test.__dict__:
        setattr(PhotoFix8Test, _name, None)
