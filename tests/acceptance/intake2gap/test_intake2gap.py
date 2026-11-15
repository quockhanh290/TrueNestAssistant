"""ACCEPTANCE FILE (rule R21): Codex must not edit, rename, skip or xfail anything here.

INTAKE2GAP: a late member of a forwarded album must still reach the listing the album became, even after the
bot restarted (the in-memory `_media_groups` dict is empty then). Every case enters through the real
feat_intake.on_photo with the FWDFIX harness and checks STATE (listings, photo ids, replies), never wording.

Run: cd D:/TrueNest/TrueNestIG && PYTHONUTF8=1 python -m pytest tests/acceptance/intake2gap -q -p no:cacheprovider
"""
import json
import os
import sys
import tempfile
from contextlib import closing
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[3]
os.environ["BOT_DB_PATH"] = os.path.join(tempfile.mkdtemp(prefix="intake2gap_"), "scratch.db")
os.environ["LISTING_AI"] = "0"
for _p in (str(_ROOT / "tests" / "acceptance" / "fwdfix"), str(_ROOT / "tests"), str(_ROOT)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import datetime  # noqa: E402
from types import SimpleNamespace  # noqa: E402
from unittest.mock import patch  # noqa: E402

import test_flows as tf  # noqa: E402  (sets a temp BOT_DB_PATH before config is read)
import db  # noqa: E402
from db import paste_drafts as pd  # noqa: E402
from core.utils import _media_groups  # noqa: E402

feat_intake = tf.feat_intake
TA = "Cho thuê 2PN 12tr/tháng An Thượng liên hệ 0905123456"
CH = "Kênh BĐS"
G = "gapG"
LISTING_STATUSES = ["draft", "submitted", "pending_info"]


class FakeClock:
    def __init__(self):
        self.now = 1_900_000_000.0

    def __call__(self):
        return self.now

    def advance(self, seconds):
        self.now += seconds


class FwdCase(tf.LinhFlowTest):
    """Same shape as the FWDFIX harness: forwards carry a forward_origin like production, one fake clock."""

    async def asyncSetUp(self):
        self.clock = FakeClock()
        self._p_clock = patch("time.time", self.clock)
        self._p_clock.start()
        await super().asyncSetUp()
        self._origin_id = 0

    async def asyncTearDown(self):
        await super().asyncTearDown()
        self._p_clock.stop()

    def _forward(self, uid, source, posted_ago, **kw):
        msg = self._msg(uid, **kw)
        self._origin_id += 1
        msg.forward_origin = SimpleNamespace(
            type="channel", chat=SimpleNamespace(title=source),
            date=datetime.datetime.fromtimestamp(self.clock.now - posted_ago, tz=datetime.timezone.utc),
            message_id=self._origin_id)
        return tf.MockUpdate(message=msg)

    async def fwd_album(self, uid, file_ids, caption=None, mg_id="mg1", source=CH, gap=1.0, posted_ago=3600):
        self.clock.advance(gap)
        for i, fid in enumerate(file_ids):
            await tf.feat_intake.on_photo(
                self._forward(uid, source, posted_ago, photo_ids=[fid],
                              caption=caption if i == 0 else None, media_group_id=mg_id),
                self.ctx(uid))
        await self.drain()

    def rows(self, uid):
        return db.list_broker_listings(uid, limit=50, statuses=LISTING_STATUSES)

    def kept(self, uid):
        return db.list_paste_drafts(uid)

    def shape(self, uid):
        return {"listings": [((r.get("raw_text") or "")[:24], r.get("photo_file_ids")) for r in self.rows(uid)],
                "kept": [((r.get("raw_text") or "")[:24], r.get("photo_file_ids")) for r in self.kept(uid)]}


class GapCase(FwdCase):
    async def asyncSetUp(self):
        await super().asyncSetUp()
        _media_groups.clear()

    def all_rows(self, uid):
        return db.list_broker_listings(uid, limit=50, statuses=LISTING_STATUSES + ["deleted"])

    def live(self, uid):
        return [r for r in self.all_rows(uid) if r.get("status") != "deleted"]

    def replies_since(self, mark):
        return [m for m in self.outbox[mark:] if m["kind"] in ("send", "reply") and m.get("text")]

    def photos_elsewhere(self, uid, listing_id):
        """Photo ids parked outside listing X: kept posts, holds, pending question, other listings."""
        out = []
        for r in self.kept(uid):
            out += r.get("photo_file_ids") or []
        with closing(pd.connect()) as conn:
            for r in conn.execute("SELECT photo_file_ids FROM paste_photo_holds WHERE broker_id = ?", (uid,)):
                out += json.loads(r["photo_file_ids"] or "[]")
        ud = self.ctx(uid).user_data
        for s in list((ud.get("stray_photos") or {}).values()) + [ud.get("stray_photo") or {}]:
            out += s.get("file_ids") or ([s["file_id"]] if s.get("file_id") else [])
        for r in self.all_rows(uid):
            if r["id"] != listing_id:
                out += r.get("photo_file_ids") or []
        return out

    async def make_listing_from_album(self, uid):
        """Paste a captioned forwarded album (group G, two photos); returns the listing it became."""
        await self.fwd_album(uid, ["p1", "p2"], caption=TA, mg_id=G)
        await self.drain(20)
        mine = [r for r in self.live(uid) if "2PN" in (r.get("raw_text") or "")]
        self.assertEqual(len(mine), 1, f"setup: want one listing from the album: {self.shape(uid)}")
        self.assertEqual(sorted(db.get_listing(mine[0]["id"])["photo_file_ids"]), ["p1", "p2"],
                         "setup: the album photos are not on the listing")
        return mine[0]

    async def late(self, uid, file_id, mg_id=G, gap=3):
        self.clock.advance(gap)
        await feat_intake.on_photo(
            self._forward(uid, CH, 3600, photo_ids=[file_id], media_group_id=mg_id), self.ctx(uid))
        await self.drain(20)


class TestLateAlbumPhotoAfterRestart(GapCase):

    async def test_1_late_photo_after_restart_joins_the_listing(self):
        """Main: the dict is empty, so the late member is treated as a new post/photo instead of joining X."""
        uid = self.broker()
        x = await self.make_listing_from_album(uid)
        before = len(self.all_rows(uid))
        _media_groups.clear()  # the bot restarted
        await self.late(uid, "late1")
        photos = db.get_listing(x["id"])["photo_file_ids"]
        self.assertIn("late1", photos, f"late photo did not join listing X: {self.shape(uid)}")
        self.assertEqual(len(photos), 3, f"listing X should hold exactly 3 photos, has {photos}")
        self.assertEqual(len(self.all_rows(uid)), before, f"a new listing appeared: {self.shape(uid)}")
        self.assertEqual(self.kept(uid), [], f"a kept post/draft appeared: {self.shape(uid)}")
        self.assertNotIn("late1", self.photos_elsewhere(uid, x["id"]),
                         "the late photo also sits somewhere else (kept/stray)")

    async def test_2_listing_deleted_before_the_late_photo_creates_nothing(self):
        """Main: the late photo of a deleted listing becomes a new draft/kept post/question instead of being refused."""
        uid = self.broker()
        x = await self.make_listing_from_album(uid)
        db.update_listing(x["id"], status="deleted")
        _media_groups.clear()  # the bot restarted
        mark = len(self.outbox)
        await self.late(uid, "late2")
        self.assertEqual(self.live(uid), [], f"a new listing/draft was made from the orphan photo: {self.shape(uid)}")
        self.assertEqual(self.kept(uid), [], f"the orphan photo became a kept post: {self.shape(uid)}")
        self.assertNotIn("late2", db.get_listing(x["id"])["photo_file_ids"], "photo attached to the deleted listing")
        self.assertNotIn("late2", self.photos_elsewhere(uid, x["id"]), "the photo was parked somewhere")
        self.assertGreaterEqual(len(self.replies_since(mark)), 1, "the broker got no answer at all")

    async def test_3a_unknown_group_after_restart_behaves_as_today(self):
        """Green on main: a group id that never belonged to a listing is not claimed by any listing."""
        uid = self.broker()
        x = await self.make_listing_from_album(uid)
        _media_groups.clear()
        await self.late(uid, "other1", mg_id="neverSeen")
        self.assertNotIn("other1", db.get_listing(x["id"])["photo_file_ids"],
                         "a photo of an unknown group was glued to the listing")

    async def test_3b_another_broker_with_same_group_id_does_not_join(self):
        """Green on main: group G belongs to broker 1's listing; broker 2 sending a photo of G must not touch it."""
        uid = self.broker()
        x = await self.make_listing_from_album(uid)
        other = self.broker()
        self.assertNotEqual(uid, other)
        _media_groups.clear()
        await self.late(other, "intruder", mg_id=G)
        self.assertNotIn("intruder", db.get_listing(x["id"])["photo_file_ids"],
                         "another broker's photo joined this broker's listing")
