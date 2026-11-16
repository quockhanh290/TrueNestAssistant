"""RENTGATE (Khanh 16/11): staging round 3 typed "Căn 2PN Tuy Lý Vương của mình cho thuê rồi nhé"
while one photo-only post of the broker was waiting (kept up to 5 days). The bot took the notice
as that photo's description and kept a post. A notice must be answered as a notice; the waiting
photo stays waiting with no text.
"""
import sys
from pathlib import Path

_HERE = Path(__file__).resolve().parent
if str(_HERE) not in sys.path:
    sys.path.insert(0, str(_HERE))

from test_rentedmsg import MAIN, RentedCase, db, tf  # noqa: E402


class TestNoticeWithWaitingPhoto(RentedCase):
    async def _photo_waiting(self, uid, age):
        import time
        row, _ = db.create_paste_draft(uid, uid, raw_text="", photo_file_ids=["lonely1"],
                                       source="photo", now=time.time() - age)
        route = db.photo_first_text_route(uid)
        self.assertEqual(route.get("kind"), "attach" if age < 600 else "ask", route)
        self.assertIsNone(tf._buffers.get(uid))
        return row["id"]

    async def test_notice_is_answered_and_photo_keeps_waiting(self):
        for age in (60, 2 * 3600):  # inside and past the 10 minute auto-attach window
            with self.subTest(age=age):
                uid = self.broker()
                lid = self.home(uid)
                draft_id = await self._photo_waiting(uid, age)
                before = self.snapshot(uid)
                mark = await self.notice(uid, MAIN)
                self.assertEqual(self.ids_offered([lid], mark), {lid}, self.said_since(mark)
                                 if hasattr(self, "said_since") else "")
                self.assertEqual(set(self.snapshot(uid)) - set(before), set(), "a new home was made")
                kept = {k["id"]: k for k in self.kept(uid)}
                self.assertIn(draft_id, kept, "the waiting photo was dropped")
                self.assertEqual((kept[draft_id].get("raw_text") or "").strip(), "",
                                 "the notice became the photo's description")
                self.assertEqual(len(kept), 1, f"the notice was kept as a post: {self.shape(uid)}")
                self.assertEqual(await self.tap_home(uid, lid, mark), 1)
