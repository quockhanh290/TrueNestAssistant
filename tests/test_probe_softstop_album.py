"""Probe (read-only, 07/11): SOFTSTOP (f101005) with an album half received.

Calls the real graceful_stop.stop_gracefully(app) with a stand-in Application
(only .updater and .stop_running are faked: PTB's polling loop cannot run in a
test).  asyncio.sleep is real here and MEDIA_GROUP_WINDOW is 0.6 s so the 'wait
for the collect window' is really waited.  Then RAM state is dropped (new
process) and the remaining photos reach the 'new bot'.

Run: PYTHONUTF8=1 python -m pytest tests/test_probe_softstop_album.py -q -s -p no:cacheprovider
"""
import asyncio
import datetime
import time
from types import SimpleNamespace
from unittest.mock import patch

import db
from intake import feat_intake
import graceful_stop
from core import state_persistence
from test_flows import LinhFlowTest, MockContext, MockUpdate, _buffers, _media_groups


class FakeUpdater:
    running = True

    def __init__(self, log):
        self.log = log

    async def stop(self):
        self.running = False
        self.log.append(("updater.stop", time.monotonic()))


class FakeApp:
    def __init__(self, log):
        self.log = log
        self.updater = FakeUpdater(log)

    def stop_running(self):
        self.log.append(("stop_running", time.monotonic()))


class SoftStopAlbum(LinhFlowTest):
    def fwd(self, uid, **kw):
        msg = self._msg(uid, **kw)
        msg.forward_origin = SimpleNamespace(
            type="channel", chat=SimpleNamespace(title="Kenh Test"),
            date=datetime.datetime.fromtimestamp(time.time() - 3600, tz=datetime.timezone.utc),
            message_id=77)
        return MockUpdate(message=msg)

    def state(self, uid):
        ud = self.ctx(uid).user_data
        rows = [r for r in db.list_broker_listings(uid, limit=50) if r.get("status") != "deleted"]
        return {
            "listings": sorted(len(db.get_listing(r["id"])["photo_file_ids"] or []) for r in rows),
            "drafts": sorted(len(k.get("photo_file_ids") or []) for k in db.list_paste_drafts(uid)),
            "confirming": bool(ud.get("confirming")),
            "forward_join": (ud.get("forward_join") or {}).get("kind"),
            "strays": sum(len(s.get("file_ids") or [s.get("file_id")])
                          for s in (ud.get("stray_photos") or {}).values()),
        }

    async def restart_ram(self, uid):
        p = state_persistence.IntakeStatePersistence()
        await p.update_user_data(uid, self.ctx(uid).user_data)
        for e in list(_media_groups.values()):
            h = e.get("link_handle")
            if h:
                h.cancel()
        _media_groups.clear()
        _buffers.clear()
        loaded = (await state_persistence.IntakeStatePersistence().get_user_data()).get(uid) or {}
        new = MockContext(self.outbox)
        new.user_data.update(loaded)
        self._ctxs[uid] = new

    async def test_softstop_waits_for_forward_album_flush(self):
        uid = self.broker()
        log = []
        with patch("asyncio.sleep", self._real_sleep), \
                patch.object(feat_intake, "MEDIA_GROUP_WINDOW", 0.6):
            for fid in ("a1", "a2"):
                await feat_intake.on_photo(self.fwd(uid, photo_ids=[fid], media_group_id="mgS"),
                                           self.ctx(uid))
            entry = _media_groups[f"{uid}:mgS"]
            self.assertIsNotNone(entry["task"], "setup: flush task should be pending")
            self.assertEqual(self.state(uid)["listings"] + self.state(uid)["drafts"], [])
            t0 = time.monotonic()
            await graceful_stop.stop_gracefully(FakeApp(log))
            t1 = time.monotonic()
        names = [n for n, _ in log]
        print("\n  stop sequence:", names, "elapsed %.2fs" % (t1 - t0))
        after_stop = self.state(uid)
        print("  state at stop_running:", after_stop, "entry.processed_at:", entry.get("processed_at"))
        self.assertEqual(names, ["updater.stop", "stop_running"])
        self.assertGreaterEqual(t1 - t0, 0.5, "stop did not wait for the collect window")
        self.assertIsNotNone(entry.get("processed_at"), "album flush did not finish before stop_running")
        self.assertEqual(after_stop["drafts"] + after_stop["listings"], [2])
        # New process: persistence round trip + RAM lost, then photos 3 and 4 arrive.
        await self.restart_ram(uid)
        mark = len(self.outbox)
        with patch("asyncio.sleep", self._real_sleep), \
                patch.object(feat_intake, "MEDIA_GROUP_WINDOW", 0.3):
            for fid in ("a3", "a4"):
                await feat_intake.on_photo(self.fwd(uid, photo_ids=[fid], media_group_id="mgS"),
                                           self.ctx(uid))
            await graceful_stop.wait_own_tasks(10)
        late = self.state(uid)
        print("  after photos 3+4 at new bot:", late)
        print("  replies:", [m.get("text", "")[:70].replace("\n", " ")
                             for m in self.outbox[mark:] if m.get("text")])
        # Documented outcome, not asserted as good/bad: a 2+2 split is a second item.
        print("  VERDICT INPUT: items =", late["drafts"] + late["listings"])

    async def test_softstop_waits_for_manual_album_and_collect_buffer(self):
        uid = self.broker()
        log = []
        real_after = self._real_flush
        with patch("asyncio.sleep", self._real_sleep), \
                patch.object(feat_intake, "MEDIA_GROUP_WINDOW", 0.6), \
                patch.object(feat_intake, "_flush_after", real_after), \
                patch.object(feat_intake, "COLLECT_WINDOW", 0.6):
            for i, fid in enumerate(("m1", "m2")):
                await feat_intake.on_photo(MockUpdate(message=self._msg(
                    uid, photo_ids=[fid], media_group_id="mgM",
                    caption="Cho thue can ho 2PN 12tr/thang Son Tra 0905123456" if i == 0 else None)),
                    self.ctx(uid))
            t0 = time.monotonic()
            await graceful_stop.stop_gracefully(FakeApp(log))
            t1 = time.monotonic()
        print("\n  manual: stop sequence", [n for n, _ in log], "elapsed %.2fs" % (t1 - t0))
        print("  manual: state at stop_running:", self.state(uid), "buffer left:", uid in _buffers)
        self.assertEqual([n for n, _ in log], ["updater.stop", "stop_running"])
