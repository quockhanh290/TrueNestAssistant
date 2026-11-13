"""Probe (read-only, 07/11): INTAKE2 leftover gap "restart while a post becomes a
listing and a photo arrives late". Each case runs twice in the same DB: broker A
without restart (control), broker B with a restart done through the real
persistence round trip (state_persistence write -> fresh read) plus the loss of
all RAM-only module state (_media_groups, _buffers, flush tasks).

Run: PYTHONUTF8=1 python -m pytest tests/test_probe_restart_late_photo.py -q -s -p no:cacheprovider
"""
import asyncio
import datetime
from types import SimpleNamespace
from unittest.mock import patch

import db
from intake import feat_intake
from core import state_persistence
from test_flows import LinhFlowTest, MockContext, MockUpdate, _buffers, _media_groups

LIVE = ["draft", "submitted", "pending_info", "active"]


class Clock:
    def __init__(self):
        self.now = 1_900_000_000.0

    def __call__(self):
        return self.now


def txt(tag):
    # complete post (nothing missing) so the save button gives status 'submitted'
    n = sum(ord(c) for c in tag) % 9000 + 1000
    return (f"Cho thuê căn hộ 2PN 2WC 12tr/tháng quận Sơn Trà đường {tag} full nội thất, "
            f"trống từ 01/12/2026, thuê tối thiểu 6 tháng, cọc 1 tháng, cho nuôi thú cưng, "
            f"liên hệ 090{n:04d}{n % 97:03d}")


class Base(LinhFlowTest):
    async def asyncSetUp(self):
        self.clock = Clock()
        self._pc = patch("time.time", self.clock)
        self._pc.start()
        await super().asyncSetUp()

    async def asyncTearDown(self):
        await super().asyncTearDown()
        self._pc.stop()

    def adv(self, s):
        self.clock.now += s

    # ---- restart: persistence round trip + RAM state loss -------------
    async def restart(self, uid):
        p = state_persistence.IntakeStatePersistence()
        await p.update_user_data(uid, self.ctx(uid).user_data)
        # pending flush tasks die with the process
        for e in list(_media_groups.values()):
            t = e.get("task")
            if t and not t.done():
                t.cancel()
            h = e.get("link_handle")
            if h:
                h.cancel()
        _media_groups.clear()
        _buffers.clear()
        loaded = (await state_persistence.IntakeStatePersistence().get_user_data()).get(uid) or {}
        new = MockContext(self.outbox)
        new.user_data.update(loaded)
        self._ctxs[uid] = new
        await self.drain()

    # ---- observation ---------------------------------------------------
    def listings(self, uid):
        return [r for r in db.list_broker_listings(
            uid, limit=50, statuses=LIVE) if r.get("status") != "deleted"]

    def outcome(self, uid, mark):
        ud = self.ctx(uid).user_data
        strays = ud.get("stray_photos") or {}
        stray_n = sum(len(s.get("file_ids") or [s.get("file_id")]) for s in strays.values())
        kept = db.list_paste_drafts(uid)
        rows = self.listings(uid)
        replies = [m.get("text", "")[:70].replace("\n", " ") for m in self.outbox[mark:]
                   if m["kind"] in ("send", "reply") and m.get("text")
                   and m.get("chat_id", uid) in (uid, None) or False]
        return {
            "listings": sorted(len(db.get_listing(r["id"])["photo_file_ids"] or []) for r in rows),
            "kept": sorted(len(k.get("photo_file_ids") or []) for k in kept),
            "stray_pending": stray_n,
            "confirming": bool(ud.get("confirming")),
            "queue": len(ud.get("confirming_queue") or []),
            "replies": replies,
        }

    def show(self, case, a, b):
        print(f"\n== {case}\n  no-restart: {a}\n  restart   : {b}")

    def same_shape(self, a, b):
        ka = {k: v for k, v in a.items() if k != "replies"}
        kb = {k: v for k, v in b.items() if k != "replies"}
        return ka, kb

    def mine(self, uid, mark):
        out = []
        for m in self.outbox[mark:]:
            if m["kind"] in ("send", "reply", "edit") and m.get("text"):
                out.append(m["text"][:80].replace("\n", " "))
        return out

    # ---- forward helper (copied shape from FWDFIX harness) -------------
    def fwd_update(self, uid, source, posted_ago=3600, **kw):
        msg = self._msg(uid, **kw)
        self._oid = getattr(self, "_oid", 0) + 1
        msg.forward_origin = SimpleNamespace(
            type="channel", chat=SimpleNamespace(title=source),
            date=datetime.datetime.fromtimestamp(self.clock.now - posted_ago, tz=datetime.timezone.utc),
            message_id=self._oid)
        return MockUpdate(message=msg)


class Case1AlbumInFlight(Base):
    async def run_one(self, uid, tag, restart):
        mark = len(self.outbox)
        mg = f"mgA{uid}"
        # first two members + caption arrive; flush task is still pending
        flush_started = []
        real_flush = feat_intake._flush_media_group

        async def slow(key, ctx):
            flush_started.append(key)
            await asyncio.get_event_loop().create_future()   # never fires: process dies / not yet

        with patch.object(feat_intake, "_flush_media_group", slow):
            for i, fid in enumerate(["a1", "a2"]):
                await feat_intake.on_photo(MockUpdate(message=self._msg(
                    uid, photo_ids=[fid], caption=txt(tag) if i == 0 else None,
                    media_group_id=mg)), self.ctx(uid))
            await self.drain()
            if restart:
                await self.restart(uid)
            else:
                for e in _media_groups.values():
                    if e.get("task") and e.get("uid") == uid:
                        e["task"].cancel()
                        e["task"] = None
                _media_groups.pop(f"{uid}:{mg}", None)  # control: flush task cannot be left hanging
        # Control must actually deliver the whole album: rebuild it normally.
        if not restart:
            _media_groups.clear()
            for i, fid in enumerate(["a1", "a2", "a3", "a4"]):
                await feat_intake.on_photo(MockUpdate(message=self._msg(
                    uid, photo_ids=[fid], caption=txt(tag) if i == 0 else None,
                    media_group_id=mg + "c")), self.ctx(uid))
            await self.drain(30)
        else:
            self.adv(2)
            for fid in ["a3", "a4"]:       # the rest of the album reaches the new bot
                await feat_intake.on_photo(MockUpdate(message=self._msg(
                    uid, photo_ids=[fid], media_group_id=mg)), self.ctx(uid))
            await self.drain(30)
        await self.fire_flush(uid)
        await self.drain(30)
        return self.outcome(uid, mark), self.mine(uid, mark)

    async def test_1_album_cut_by_restart(self):
        a = self.broker()
        b = self.broker()
        oa, ta = await self.run_one(a, "An Thượng1", restart=False)
        ob, tb = await self.run_one(b, "An Thượng2", restart=True)
        self.show("1 album in flight", (oa, ta[-2:]), (ob, tb[-2:]))
        # Expected (no restart): one listing/card with all 4 photos.
        self.assertTrue(oa["confirming"] or oa["listings"], "control produced nothing")
        # The cut album: the caption and first two photos are gone for good.
        print("  case1 verdict inputs:", oa["listings"], ob["listings"], ob["stray_pending"], ob["kept"])


class Case2LateLoneAfterSave(Base):
    async def one(self, uid, tag, restart, delay):
        mg = f"mgB{uid}"
        for i, fid in enumerate(["b1", "b2"]):
            await feat_intake.on_photo(MockUpdate(message=self._msg(
                uid, photo_ids=[fid], caption=txt(tag) if i == 0 else None,
                media_group_id=mg)), self.ctx(uid))
        await self.drain(30)
        await self.fire_flush(uid)
        await self.drain(30)
        cfm = self.ctx(uid).user_data.get("confirming")
        self.assertIsNotNone(cfm, "setup: no confirm card")
        lid = cfm["listing_id"]
        await self.cb(uid, f"cfm:save:{lid}")
        self.assertIn(db.get_listing(lid)["status"], ("submitted", "active", "pending_info"),
                      db.get_listing(lid)["status"])
        if restart:
            await self.restart(uid)
        self.adv(delay)
        mark = len(self.outbox)
        await self.photo(uid, "late1")
        await self.fire_flush(uid)
        await self.drain(30)
        o = self.outcome(uid, mark)
        o["listing_status"] = db.get_listing(lid)["status"]
        o["listing_photos"] = len(db.get_listing(lid)["photo_file_ids"] or [])
        return o, self.mine(uid, mark)

    async def _run(self, delay):
        a = self.broker()
        b = self.broker()
        oa, ta = await self.one(a, "Mỹ An1", False, delay)
        ob, tb = await self.one(b, "Mỹ An2", True, delay)
        self.show(f"2 late lone photo +{delay}s after save", (oa, ta), (ob, tb))
        ka, kb = self.same_shape(oa, ob)
        self.assertEqual(ka, kb, "outcome differs with a restart")

    async def test_2a_30s(self):
        await self._run(30)

    async def test_2b_5min(self):
        await self._run(300)

    async def test_2c_15min(self):
        await self._run(900)

    async def test_2d_stray_yes_button_after_restart(self):
        """The stray question is persisted; pressing 'Đúng rồi' after a second restart must attach."""
        uid = self.broker()
        mg = "mgD"
        for i, fid in enumerate(["d1", "d2"]):
            await feat_intake.on_photo(MockUpdate(message=self._msg(
                uid, photo_ids=[fid], caption=txt("Sơn Trà7") if i == 0 else None,
                media_group_id=mg)), self.ctx(uid))
        await self.drain(30)
        await self.fire_flush(uid)
        lid = self.ctx(uid).user_data["confirming"]["listing_id"]
        await self.cb(uid, f"cfm:save:{lid}")
        await self.restart(uid)
        self.adv(30)
        await self.photo(uid, "late9")
        self.assertIn("late9", [f for s in (self.ctx(uid).user_data.get("stray_photos") or {}).values()
                                for f in (s.get("file_ids") or [])])
        await self.restart(uid)       # second restart, question still open
        await self.cb(uid, f"stray:yes:{lid}")
        await self.drain(20)
        photos = db.get_listing(lid)["photo_file_ids"] or []
        print("\n== 2d stray yes after 2nd restart: photos", photos)
        self.assertIn("late9", photos)


class Case3FwdAlbumThenText(Base):
    async def one(self, uid, tag, restart):
        src = "Kênh BĐS"
        mark = len(self.outbox)
        mg = f"mgC{uid}"
        for fid in ["c1", "c2"]:
            await feat_intake.on_photo(self.fwd_update(
                uid, src, photo_ids=[fid], media_group_id=mg), self.ctx(uid))
        await self.drain(30)
        if restart:
            await self.restart(uid)
        self.adv(3)
        upd = self.fwd_update(uid, src, text=txt(tag))
        await __import__("bot").on_text(upd, self.ctx(uid))
        await self.drain(30)
        await self.fire_flush(uid)
        await self.drain(30)
        return self.outcome(uid, mark), self.mine(uid, mark)

    async def test_3_fwd_album_then_text_across_restart(self):
        a = self.broker()
        b = self.broker()
        oa, ta = await self.one(a, "Hải Châu1", False)
        ob, tb = await self.one(b, "Hải Châu2", True)
        self.show("3 fwd album then fwd text", (oa, ta[-2:]), (ob, tb[-2:]))
        ka, kb = self.same_shape(oa, ob)
        self.assertEqual(ka, kb)


class Case4LateWhileConfirming(Base):
    async def one(self, uid, tag, restart, delay):
        mg = f"mgE{uid}"
        for i, fid in enumerate(["e1", "e2"]):
            await feat_intake.on_photo(MockUpdate(message=self._msg(
                uid, photo_ids=[fid], caption=txt(tag) if i == 0 else None,
                media_group_id=mg)), self.ctx(uid))
        await self.drain(30)
        await self.fire_flush(uid)
        await self.drain(30)
        lid = self.ctx(uid).user_data["confirming"]["listing_id"]
        if restart:
            await self.restart(uid)
        self.adv(delay)
        mark = len(self.outbox)
        await self.photo(uid, "late4")
        await self.fire_flush(uid)
        await self.drain(30)
        o = self.outcome(uid, mark)
        l = db.get_listing(lid)
        o["draft_status"] = l["status"]
        o["draft_photos"] = len(l["photo_file_ids"] or [])
        return o, self.mine(uid, mark)

    async def _run(self, delay):
        a = self.broker()
        b = self.broker()
        oa, ta = await self.one(a, "Ngũ Hành Sơn1", False, delay)
        ob, tb = await self.one(b, "Ngũ Hành Sơn2", True, delay)
        self.show(f"4 late photo on open confirm card +{delay}s", (oa, ta), (ob, tb))
        ka, kb = self.same_shape(oa, ob)
        self.assertEqual(ka, kb)

    async def test_4a_30s(self):
        await self._run(30)

    async def test_4b_15min(self):
        await self._run(900)
