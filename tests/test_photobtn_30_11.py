"""PHOTOBTN (Khanh 30/11: "mọi nút vẫn bấm được"): every button of the loose-photo question still does its own job
when tapped late.  Pick/new/drop/list are pinned in test_smallfix2_p4_late_photo_buttons.py; this file adds the
"paste:cur" button whose waiting card has since been saved or replaced (the photo is still in the hold).

Run: python -m pytest tests/test_photobtn_30_11.py -q --timeout=120
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for p in (os.path.join(ROOT, "tests"), ROOT):
    if p not in sys.path:
        sys.path.insert(0, p)

import db  # noqa: E402
import test_smallfix2_p4_late_photo_buttons as late  # noqa: E402


class LateCur(late.LateTap):
    async def test_cur_button_after_card_was_saved_still_adds_photo(self):
        uid = self.broker(phone="0905123456")
        lid = await self.saved_listing(uid)
        before = len(db.get_listing(lid).get("photo_file_ids") or [])
        hold = db.hold_photos_for_choice(uid, ["L9"])
        await self.cb(uid, "cfm:save:" + lid)          # the waiting card is gone from "confirming"
        await self.drain(30)
        mark = len(self.outbox)
        with self.later():
            await self.cb(uid, f"paste:cur:{lid}:{hold}")
            await self.drain(30)
        self.assertNotIn(late.GONE, self.texts(mark), self.texts(mark))
        # Khanh 01/12 (popup, spec mục 6): the listing is saved, so the late tap asks Có/Không first; Có adds the photo.
        self.assertEqual(len(db.get_listing(lid).get("photo_file_ids") or []), before, "added before Có")
        btns = [b for m in self.outbox[mark:]
                for row in (getattr(m.get("markup"), "inline_keyboard", None) or []) for b in row if b.callback_data]
        yes = [b.callback_data for b in btns if b.text.strip().startswith("Có")]
        self.assertTrue(yes and any(b.text.strip().startswith("Không") for b in btns), self.texts(mark))
        with self.later():
            await self.cb(uid, yes[0])
            await self.drain(30)
        self.assertEqual(len(db.get_listing(lid).get("photo_file_ids") or []), before + 1)


for _name in dir(late.LateTap):
    if _name.startswith("test_") and _name not in LateCur.__dict__:
        setattr(LateCur, _name, None)
