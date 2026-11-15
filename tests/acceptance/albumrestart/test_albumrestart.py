"""ACCEPTANCE FILE (rule R21): do not edit, rename, skip or xfail anything here.

ALBUMRESTART: an album that is still being collected (flush not run yet) when the bot restarts must not lose
its photos. Every case enters through the real feat_intake.on_photo (FWDFIX harness) and checks STATE
(drafts / listings / photo ids / replies), never wording. "Restart" = tasks die, `_media_groups` is cleared,
then the real startup function `feat_intake.restore_pending_albums` runs.

Run: PYTHONUTF8=1 python -m pytest tests/acceptance/albumrestart -q -p no:cacheprovider
"""
import json
import os
import sys
import tempfile
from contextlib import closing
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[3]
os.environ["BOT_DB_PATH"] = os.path.join(tempfile.mkdtemp(prefix="albumrestart_"), "scratch.db")
os.environ["LISTING_AI"] = "0"
for _p in (str(_ROOT / "tests" / "acceptance" / "intake2gap"), str(_ROOT / "tests" / "acceptance" / "fwdfix"),
           str(_ROOT / "tests"), str(_ROOT)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import test_intake2gap as t2  # noqa: E402
import test_flows as tf  # noqa: E402
import db  # noqa: E402
from db import paste_drafts as pd  # noqa: E402
from core.utils import _media_groups  # noqa: E402

feat_intake = tf.feat_intake
TA = t2.TA
G = "restartG"


class RestartCase(t2.GapCase):

    async def send(self, uid, file_ids, caption=None, mg_id=G, forward=True, gap=1.0):
        """Send album members through on_photo WITHOUT letting the debounce flush run."""
        self.clock.advance(gap)
        for i, fid in enumerate(file_ids):
            cap = caption if i == 0 else None
            if forward:
                upd = self._forward(uid, t2.CH, 3600, photo_ids=[fid], caption=cap, media_group_id=mg_id)
            else:
                upd = tf.MockUpdate(message=self._msg(uid, photo_ids=[fid], caption=cap, media_group_id=mg_id))
            await feat_intake.on_photo(upd, self.ctx(uid))

    async def crash(self):
        """The process dies: every pending flush task is gone, RAM is empty."""
        for entry in list(_media_groups.values()):
            task = entry.get("task")
            if task:
                task.cancel()
        _media_groups.clear()
        await self.drain()

    async def restart(self):
        self.clock.advance(5)
        await feat_intake.restore_pending_albums(self.ctx(0).bot, self.ctx)
        await self.drain(30)

    def all_photos(self, uid):
        """Every photo id the broker has anywhere: listings + kept posts + holds + strays."""
        out = []
        for r in self.all_rows(uid):
            if r.get("status") != "deleted":
                out += r.get("photo_file_ids") or []
        for r in self.kept(uid):
            out += r.get("photo_file_ids") or []
        return out + self.parked(uid)

    def parked(self, uid):
        out = []
        ud = self.ctx(uid).user_data
        for s in list((ud.get("stray_photos") or {}).values()) + [ud.get("stray_photo") or {}]:
            out += s.get("file_ids") or ([s["file_id"]] if s.get("file_id") else [])
        with closing(pd.connect()) as conn:
            for r in conn.execute("SELECT photo_file_ids FROM paste_photo_holds WHERE broker_id = ?", (uid,)):
                out += json.loads(r["photo_file_ids"] or "[]")
        return out

    def pending_rows(self, uid):
        with closing(pd.connect()) as conn:
            return conn.execute("SELECT file_id FROM pending_album_photos WHERE broker_id = ?", (uid,)).fetchall()

    def units(self, uid):
        """Number of separate posts the broker has (live listings + kept drafts)."""
        return len(self.live(uid)) + len(self.kept(uid))


class TestAlbumRestart(RestartCase):

    async def test_A_three_photos_then_restart_gives_one_draft_with_all_three(self):
        uid = self.broker()
        await self.send(uid, ["a1", "a2", "a3"], caption=TA)
        await self.crash()
        self.assertEqual(self.units(uid), 0, "setup: something was already created before the crash")
        mark = len(self.outbox)
        await self.restart()
        self.assertEqual(self.units(uid), 1, f"want exactly one post after restart: {self.shape(uid)}")
        self.assertEqual(sorted(self.all_photos(uid)), ["a1", "a2", "a3"], f"photos lost/duplicated: {self.shape(uid)}")
        self.assertGreaterEqual(len(self.replies_since(mark)), 1, "the broker was told nothing")

    async def test_A2_captionless_forward_album_also_survives(self):
        uid = self.broker()
        await self.send(uid, ["n1", "n2", "n3"], caption=None)
        await self.crash()
        await self.restart()
        self.assertEqual(sorted(self.all_photos(uid)), ["n1", "n2", "n3"],
                         f"photos of a captionless album vanished: {self.shape(uid)}")

    async def test_B_two_before_three_after_restart_is_one_post_with_five(self):
        uid = self.broker()
        await self.send(uid, ["b1", "b2"], caption=TA)
        await self.crash()
        await self.restart()
        await self.send(uid, ["b3", "b4", "b5"], caption=None, gap=1.0)
        await self.drain(30)
        self.assertEqual(self.units(uid), 1, f"the album became more than one post: {self.shape(uid)}")
        self.assertEqual(sorted(self.all_photos(uid)), ["b1", "b2", "b3", "b4", "b5"],
                         f"want exactly the 5 photos on the one post: {self.shape(uid)}")

    async def test_C_caption_survives_the_interruption(self):
        uid = self.broker()
        await self.send(uid, ["c1", "c2", "c3"], caption=TA)
        await self.crash()
        await self.restart()
        rows = self.live(uid) + self.kept(uid)
        self.assertEqual(len(rows), 1, f"want one post: {self.shape(uid)}")
        self.assertIn("2PN", rows[0].get("raw_text") or "", f"the caption text was lost: {self.shape(uid)}")

    async def test_C2_manual_album_with_caption_survives(self):
        uid = self.broker()
        await self.send(uid, ["m1", "m2", "m3"], caption=TA, forward=False)
        await self.crash()
        await self.restart()
        await self.fire_flush(uid)
        await self.drain(30)
        self.assertEqual(sorted(self.all_photos(uid)), ["m1", "m2", "m3"], f"photos lost: {self.shape(uid)}")
        self.assertEqual(self.units(uid), 1, f"want one post: {self.shape(uid)}")
        rows = self.live(uid) + self.kept(uid)
        self.assertIn("2PN", rows[0].get("raw_text") or "", f"caption lost: {self.shape(uid)}")

    async def test_D_other_broker_with_same_group_id_is_not_merged(self):
        a = self.broker()
        b = self.broker()
        await self.send(a, ["x1", "x2"], caption=TA)
        await self.crash()
        await self.restart()
        await self.send(b, ["y1"], caption=None, gap=1.0)
        await self.drain(30)
        self.assertNotIn("y1", self.all_photos(a), "broker B's photo joined broker A's album")
        for p in ("x1", "x2"):
            self.assertNotIn(p, self.all_photos(b), "broker A's photo went to broker B")
        self.assertEqual(sorted(self.all_photos(a)), ["x1", "x2"], f"A lost photos: {self.shape(a)}")

    async def test_D2_two_brokers_both_interrupted_each_get_their_own(self):
        a = self.broker()
        b = self.broker()
        await self.send(a, ["p1", "p2"], caption=TA)
        await self.send(b, ["q1", "q2", "q3"], caption=TA)
        await self.crash()
        await self.restart()
        self.assertEqual(sorted(self.all_photos(a)), ["p1", "p2"], f"A: {self.shape(a)}")
        self.assertEqual(sorted(self.all_photos(b)), ["q1", "q2", "q3"], f"B: {self.shape(b)}")

    async def test_E_stale_album_record_makes_no_ghost_draft_and_is_cleaned(self):
        uid = self.broker()
        await self.send(uid, ["s1", "s2"], caption=TA)
        await self.crash()
        self.clock.advance(25 * 3600)
        await feat_intake.restore_pending_albums(self.ctx(0).bot, self.ctx)
        await self.drain(30)
        self.assertEqual(self.units(uid), 0, f"a ghost post was made from a 25-hour-old album: {self.shape(uid)}")
        self.assertEqual(self.parked(uid), [], "stale photos were parked as strays")
        # the record is gone: a second restart still creates nothing
        await feat_intake.restore_pending_albums(self.ctx(0).bot, self.ctx)
        await self.drain(30)
        self.assertEqual(self.units(uid), 0)


class TestNormalPath(RestartCase):

    async def test_F_normal_album_no_restart_is_unchanged(self):
        """Green on main and must stay green: no restart, the album becomes one post with its photos."""
        uid = self.broker()
        await self.fwd_album(uid, ["f1", "f2", "f3"], caption=TA, mg_id="normalG")
        await self.drain(20)
        self.assertEqual(self.units(uid), 1, f"{self.shape(uid)}")
        self.assertEqual(sorted(self.all_photos(uid)), ["f1", "f2", "f3"], f"{self.shape(uid)}")
        self.assertEqual(len(self.pending_rows(uid)), 0, "a flushed album left pending rows behind")

    async def test_F2_processed_album_is_not_recreated_by_a_later_restart(self):
        """A flushed album leaves nothing behind to restore."""
        uid = self.broker()
        await self.fwd_album(uid, ["g1", "g2", "g3"], caption=TA, mg_id="normalG2")
        await self.drain(20)
        n = self.units(uid)
        _media_groups.clear()
        mark = len(self.outbox)
        await self.restart()
        self.assertEqual(self.replies_since(mark), [], "restart sent messages for an album already processed")
        self.assertEqual(self.units(uid), n, "restart re-created an album that had already been processed")
        self.assertEqual(sorted(self.all_photos(uid)), ["g1", "g2", "g3"], f"{self.shape(uid)}")
        self.assertEqual(len(self.pending_rows(uid)), 0, "a flushed album left pending rows behind")
