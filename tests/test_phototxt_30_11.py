"""PHOTOTXT (Khanh 30/11): a loose-photo hold already taken by another button answers one sentence on every button.
"Căn mới" (paste:new) and "Hủy ảnh này" (paste:dropph) used to say two other sentences.

Run: python -m pytest tests/test_phototxt_30_11.py -q --timeout=120
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for p in (os.path.join(ROOT, "tests"), ROOT):
    if p not in sys.path:
        sys.path.insert(0, p)

import test_smallfix2_p4_late_photo_buttons as late  # noqa: E402

HANDLED = "Ảnh này em đã xử lý rồi ạ."


class PhotoTxt(late.LateTap):
    async def _tap_after_taken(self, kind):
        uid = self.broker(phone="0905123456")
        data = await self.ask_and_time_out(uid)
        picks = [d for d in data if d.startswith("paste:pick:")]
        tap = [d for d in data if d.startswith(kind)][-1]
        with self.later():
            await self.cb(uid, picks[0])                # another button takes the hold
            await self.drain(30)
            mark = len(self.outbox)
            await self.cb(uid, tap)
            await self.drain(30)
        return self.texts(mark)

    async def test_new_button_on_taken_hold_says_handled(self):
        texts = await self._tap_after_taken("paste:new:")
        self.assertIn(HANDLED, texts, texts)
        self.assertNotIn(late.GONE, texts, texts)

    async def test_drop_button_on_taken_hold_says_handled(self):
        texts = await self._tap_after_taken("paste:dropph:")
        self.assertIn(HANDLED, texts, texts)
        self.assertNotIn("Ảnh này đã được xử lý rồi ạ.", texts, texts)


for _name in dir(late.LateTap):
    if _name.startswith("test_") and _name not in PhotoTxt.__dict__:
        setattr(PhotoTxt, _name, None)