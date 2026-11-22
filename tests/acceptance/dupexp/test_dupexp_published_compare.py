"""DUPEXP (owner 21/11): a PUBLISHED home that carries "Có thể trùng căn ..." compares with the old home on
the existing compare screen. 'Khác căn' drops the label and the home stays published; 'Cùng căn' merges.
Cần xem never lists the published home. [shortcut] L1 is set to 'submitted' in the DB before the question runs out
(the hold then parks as parked_pub, intake/review_queue.py _park_expired_hold)."""
import pathlib
import sys
from contextlib import closing

_HERE = pathlib.Path(__file__).resolve().parent
for _p in (str(_HERE), str(_HERE.parent / "refwd")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from test_dupexp import DupExpCase, db, web_call, _items  # noqa: E402


class TestPublishedCompare(DupExpCase):
    async def published_labelled(self, uid):
        x_id, l1, _ = await self.held_draft_listing(uid)
        with closing(db.connect()) as c:
            c.execute("UPDATE tg_listings SET status='submitted' WHERE id=?", (l1,))
            c.commit()
        await self.run_expiry(uid)
        self.assertEqual(self.homes(uid).get(l1), "submitted", f"fixture: {self.homes(uid)}")
        st, d = web_call("GET", f"/api/listing/{l1}", None, uid)
        dd = (d.get("listing") if isinstance(d, dict) and "listing" in d else d) or {}
        self.assertEqual((dd.get("possible_duplicate") or {}).get("old_id"), x_id, f"fixture: no label: {dd.get('possible_duplicate')}")
        return x_id, l1

    def not_in_canxem(self, uid, l1):
        st, cx = web_call("GET", "/api/canxem", None, uid)
        self.assertEqual(st, 200)
        self.assertEqual([i for i in _items(cx) if i.get("id") == l1], [], "Cần xem lists a published home")

    async def test_compare_opens_and_khac_can_drops_label(self):
        uid = self.broker(phone="0905123456")
        x_id, l1 = await self.published_labelled(uid)
        self.not_in_canxem(uid, l1)
        st, body = web_call("GET", f"/api/canxem/draft/{l1}", None, uid)
        self.assertEqual(st, 200, f"compare screen does not open for a published home: {st} {body}")
        self.assertEqual((body.get("old") or {}).get("id"), x_id, f"compare names another home: {body.get('old')}")
        # the server checks the owner
        other = self.broker(phone="0905999888")
        st, _ = web_call("GET", f"/api/canxem/draft/{l1}", None, other)
        self.assertIn(st, (404, 409), "another broker can open the compare screen")
        st, _ = web_call("POST", f"/api/canxem/draft/{l1}/keep", {}, other)
        self.assertIn(st, (404, 409), "another broker can answer the question")
        st, body = web_call("POST", f"/api/canxem/draft/{l1}/keep", {}, uid)
        self.assertEqual(st, 200, f"Khác căn failed: {st} {body}")
        st, d = web_call("GET", f"/api/listing/{l1}", None, uid)
        dd = (d.get("listing") if isinstance(d, dict) and "listing" in d else d) or {}
        self.assertFalse(dd.get("possible_duplicate"), f"label still there: {dd.get('possible_duplicate')}")
        self.assertEqual(self.homes(uid).get(l1), "submitted", "the home is no longer published")
        self.not_in_canxem(uid, l1)

    async def test_cung_can_merges(self):
        uid = self.broker(phone="0905123456")
        x_id, l1 = await self.published_labelled(uid)
        st, body = web_call("POST", f"/api/canxem/draft/{l1}/update", {"old_id": x_id}, uid)
        self.assertEqual(st, 200, f"Cùng căn failed: {st} {body}")
        homes = self.homes(uid)
        self.assertIn(x_id, homes, f"the old home is gone: {homes}")
        self.assertNotIn(l1, homes, f"the duplicate is still a home after merging: {homes}")
