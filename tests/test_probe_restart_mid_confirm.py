"""Probe (read-only investigation, 07/11): the bot dies in the middle of the
"Đúng rồi" button while the draft is still intact. After the restart the
persisted "confirming" state points at a live draft. Does it block new posts,
and how does the broker get out?

Run: PYTHONUTF8=1 python -m pytest tests/test_probe_restart_mid_confirm.py -q -p no:cacheprovider
"""
import asyncio
import json

import bot
import db
from intake import feat_intake
from listings import feat_listings
from core import state_persistence
from test_flows import LinhFlowTest, MockChat, MockContext, MockUpdate

POST1 = "Cho thuê 2PN 12tr/tháng An Thượng"
POST2 = "Cho thuê 3PN 18tr/tháng Sơn Trà"


class RestartMidConfirm(LinhFlowTest):
    def _fwd(self):
        return MockChat(-100123, title="Kênh BĐS")

    async def _first_card(self):
        uid = self.broker()
        await self.photo(uid, "p1", caption=POST1, forward_from_chat=self._fwd())
        first = self.ctx(uid).user_data["confirming"]["listing_id"]
        return uid, first

    def _restart(self, uid):
        """Real persistence round trip: write the kept part, read it back into
        a fresh context (what a new process gets)."""
        p = state_persistence.IntakeStatePersistence()
        asyncio.get_event_loop()

        async def go():
            await p.update_user_data(uid, self.ctx(uid).user_data)
            fresh = state_persistence.IntakeStatePersistence()
            return (await fresh.get_user_data()).get(uid)
        return go()

    async def _reborn(self, uid):
        loaded = await self._restart(uid)
        self.assertIsNotNone(loaded, "confirming was not persisted")
        new = MockContext(self.outbox)
        new.user_data.update(loaded)
        self._ctxs[uid] = new
        _ = json  # state is plain JSON
        return new

    async def test_point_a_died_before_any_db_write_new_post_is_queued(self):
        uid, first = await self._first_card()
        await self._reborn(uid)
        self.assertEqual(self.ctx(uid).user_data["confirming"]["listing_id"], first)
        self.assertEqual(db.get_listing(first)["status"], "draft")
        self.outbox.clear()
        await self.photo(uid, "p2", caption=POST2, forward_from_chat=self._fwd())
        q = self.ctx(uid).user_data.get("confirming_queue") or []
        print("A queue len:", len(q), "| msg:", self.last_text("send")[:90])
        self.assertEqual(len(q), 1)                       # blocked behind old card
        self.assertTrue(any("xác nhận tin trước xong" in t for t in self.texts("send")))

    async def test_exit_1_press_button_on_old_card_after_restart(self):
        uid, first = await self._first_card()
        await self._reborn(uid)
        await self.photo(uid, "p2", caption=POST2, forward_from_chat=self._fwd())
        q = await self.cb(uid, f"cfm:save:{first}")
        ud = self.ctx(uid).user_data
        print("exit1 draft status:", db.get_listing(first)["status"],
              "| confirming now:", (ud.get("confirming") or {}).get("listing_id"),
              "| queue:", len(ud.get("confirming_queue") or []))
        # the old card was confirmed and the queued post was promoted
        self.assertNotEqual((ud.get("confirming") or {}).get("listing_id"), first)
        self.assertFalse(ud.get("confirming_queue"))

    async def test_exit_2_huy_command_releases(self):
        uid, first = await self._first_card()
        await self._reborn(uid)
        await self.photo(uid, "p2", caption=POST2, forward_from_chat=self._fwd())
        upd = MockUpdate(message=self._msg(uid, text="/huy"))
        await feat_listings.cmd_cancel_addphoto(upd, self.ctx(uid))
        ud = self.ctx(uid).user_data
        print("exit2 /huy -> confirming:", ud.get("confirming"),
              "queue:", ud.get("confirming_queue"), "| reply:", self.last_text("reply")[:60],
              "| send:", self.last_text("send")[:80])
        self.assertIsNone(ud.get("confirming"))
        await self.photo(uid, "p3", caption="Cho thuê 1PN 7tr/tháng Mỹ An",
                         forward_from_chat=self._fwd())
        cfm = self.ctx(uid).user_data.get("confirming")
        self.assertIsNotNone(cfm)
        self.assertFalse(self.ctx(uid).user_data.get("confirming_queue"))

    async def test_point_c_died_after_final_save_state_stale_gate_releases(self):
        """Process died after the DB save but before the persisted state was
        rewritten: confirming (stale) points at a saved home."""
        uid, first = await self._first_card()
        await self._reborn(uid)
        db.update_listing(first, status="active")
        await self.photo(uid, "p2", caption=POST2, forward_from_chat=self._fwd())
        cfm = self.ctx(uid).user_data.get("confirming")
        self.assertIn("3PN", db.get_listing(cfm["listing_id"])["raw_text"])
        self.assertFalse(self.ctx(uid).user_data.get("confirming_queue"))

    async def test_point_c2_stale_card_on_saved_home_typed_short_text(self):
        """Same stale state, but the broker types a short reply instead of a
        forward: does it get merged into the saved home?"""
        uid, first = await self._first_card()
        await self._reborn(uid)
        db.update_listing(first, status="active")
        before = dict(db.get_listing(first).get("parsed") or {})
        await self.text(uid, "giá 20tr")
        after = dict(db.get_listing(first).get("parsed") or {})
        print("c2 price before/after:", before.get("price_vnd"), after.get("price_vnd"),
              "| confirming:", bool(self.ctx(uid).user_data.get("confirming")))

    async def test_typed_new_post_after_restart_is_queued_too(self):
        uid, first = await self._first_card()
        await self._reborn(uid)
        self.outbox.clear()
        await self.text(uid, "Cho thuê căn hộ 3PN 18tr/tháng Sơn Trà full nội thất 2 WC "
                             "thuê tối thiểu 6 tháng cọc 1 tháng liên hệ 0905123456")
        for _ in range(3):
            await self.fire_flush(uid)
        ud = self.ctx(uid).user_data
        print("typed: queue", len(ud.get("confirming_queue") or []),
              "| texts:", [t[:70] for t in self.texts()][-3:])
