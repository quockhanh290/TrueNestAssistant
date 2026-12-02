"""Nút «Trả ảnh về bài cũ» (Khanh 01/12): ảnh đã chuyển sang bài mới quay lại bài cũ, báo một câu ngắn.

Run: python -m pytest tests/acceptance/intake2/test_photo_back_button.py -q --timeout=120
"""
import _layout  # noqa: F401
import sys
from pathlib import Path

_HERE = Path(__file__).resolve().parent
if str(_HERE) not in sys.path:
    sys.path.insert(0, str(_HERE))

import test_photo_latest_post as base  # noqa: E402
from test_intake2 import TEXT_C  # noqa: E402


class TestPhotoBackButton(base.TestPhotoMovesToNewText):
    async def test_back_button_returns_the_photo_to_the_old_post(self):
        uid = self.broker()
        await self.photo_on_b(uid)
        self.clock.advance(30)
        mark = len(self.outbox)
        await self.hand_text(uid, TEXT_C)
        self.assertEqual(self.record_with(uid, "studio")[1], ["late"], self.shape(uid))
        data = self.button("paste:photoback:", mark=mark)
        mark = len(self.outbox)
        await self.cb(uid, data)
        await self.drain()
        self.assertEqual(self.b_photos(uid), ["late"], self.shape(uid))
        self.assertEqual(self.record_with(uid, "studio")[1], [], self.shape(uid))


for _name in list(vars(base.TestPhotoMovesToNewText)):
    if _name.startswith("test_m"):
        setattr(TestPhotoBackButton, _name, None)
