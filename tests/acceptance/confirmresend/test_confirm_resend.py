"""CONFIRMRESEND acceptance tests (Opus, owner popup 07/11).

ACCEPTANCE FILE: Codex must not edit, rename, skip or xfail anything here.
Spec: .coord/confirmresend/spec.md

Case: the bot restarted while a summary card (button "Dung roi, luu tin") was
open. When the broker then sends a new post, the bot must SEND THE OLD CARD
AGAIN (summary + buttons) with a reminder to press "Dung roi" or type /huy;
the new post still waits in the queue and runs once the card is confirmed or
cancelled.

"Restart" = the real persistence round trip (state_persistence), as in
tests/test_probe_restart_mid_confirm.py. The tests use no internal name of the
fix; they only look at what the bot sends and what the DB holds.
Tests marked GUARD keep today's behaviour and are green on current code.
Run: PYTHONUTF8=1 python -m pytest -q -p no:cacheprovider tests/acceptance/confirmresend
"""
from contextlib import closing

import db
from listings import feat_listings
from db.core import connect
from test_flows import LinhFlowTest, MockUpdate
import test_probe_restart_mid_confirm as _probe

POST2 = _probe.POST2


POST3 = "Cho thuê 1PN 7tr/tháng Mỹ An"


class ConfirmResend(LinhFlowTest):
    _fwd = _probe.RestartMidConfirm._fwd
    _first_card = _probe.RestartMidConfirm._first_card
    _restart = _probe.RestartMidConfirm._restart
    _reborn = _probe.RestartMidConfirm._reborn

    # -- helpers ------------------------------------------------------
    def _card_sends(self, lid):
        """Messages sent with a 'save' button for listing lid."""
        out = []
        for m in self.outbox:
            if m["kind"] != "send" or m.get("markup") is None:
                continue
            data = [b.callback_data for row in m["markup"].inline_keyboard for b in row]
            if f"cfm:save:{lid}" in data:
                out.append(m)
        return out

    def _rows(self, uid):
        with closing(connect()) as c:
            return c.execute("SELECT id, status FROM tg_listings WHERE broker_id=?",
                             (uid,)).fetchall()

    async def _restart_then_post(self, post=POST2, pid="p2"):
        uid, first = await self._first_card()
        await self._reborn(uid)
        self.outbox.clear()
        await self.photo(uid, pid, caption=post, forward_from_chat=self._fwd())
        return uid, first

    # -- tests --------------------------------------------------------
    async def test_old_card_is_sent_again_after_restart_when_new_post_arrives(self):
        uid, first = await self._first_card()
        orig_text = self._card_sends(first)[-1]["text"]
        await self._reborn(uid)
        self.outbox.clear()
        await self.photo(uid, "p2", caption=POST2, forward_from_chat=self._fwd())
        cards = self._card_sends(first)
        self.assertEqual(len(cards), 1, "old card not re-sent")
        low = cards[0]["text"].lower()
        self.assertIn("12", cards[0]["text"])          # price of the old home
        self.assertIn(orig_text.strip()[:30], cards[0]["text"])   # same summary as the original
        self.assertNotIn("3pn", low)                   # not the new post's card
        self.assertTrue(any("/huy" in t for t in self.texts("send")),
                        "no reminder to press the button or type /huy")
        self.assertEqual(len(self.ctx(uid).user_data.get("confirming_queue") or []), 1)

    async def test_resent_card_has_same_buttons_as_original(self):
        uid, first = await self._first_card()
        orig = self._card_sends(first)
        orig_buttons = [b.callback_data for row in orig[-1]["markup"].inline_keyboard
                        for b in row]
        await self._reborn(uid)
        self.outbox.clear()
        await self.photo(uid, "p2", caption=POST2, forward_from_chat=self._fwd())
        cards = self._card_sends(first)
        self.assertEqual(len(cards), 1)
        again = [b.callback_data for row in cards[0]["markup"].inline_keyboard
                 for b in row]
        self.assertEqual(sorted(again), sorted(orig_buttons))

    async def test_card_is_resent_only_once_per_restored_card(self):
        uid, first = await self._restart_then_post()
        await self.photo(uid, "p3", caption=POST3, forward_from_chat=self._fwd())
        self.assertEqual(len(self._card_sends(first)), 1)   # still only one resend
        self.assertEqual(len(self.ctx(uid).user_data.get("confirming_queue") or []), 2)
        self.assertTrue(any("xác nhận tin trước" in t for t in self.texts("send")),
                        "second post lost the queue notice")

    async def test_resend_flag_survives_a_second_restart_no_second_copy_per_restart(self):
        uid, first = await self._restart_then_post()
        await self._reborn(uid)
        self.outbox.clear()
        await self.photo(uid, "p3", caption=POST3, forward_from_chat=self._fwd())
        # a new restart may remind once more, never more than one per restart
        self.assertEqual(len(self._card_sends(first)), 1)

    async def test_pressing_resent_card_saves_one_home_and_runs_queued_post(self):
        uid, first = await self._restart_then_post()
        cards = self._card_sends(first)
        self.assertEqual(len(cards), 1, "old card not re-sent")
        queued = self.ctx(uid).user_data["confirming_queue"][0]["listing_id"]
        data = [b.callback_data for row in cards[0]["markup"].inline_keyboard
                for b in row if (b.callback_data or "").startswith("cfm:save:")]
        self.assertEqual(data, [f"cfm:save:{first}"])
        await self.cb(uid, data[0])
        ud = self.ctx(uid).user_data
        self.assertEqual((ud.get("confirming") or {}).get("listing_id"), queued)
        self.assertFalse(ud.get("confirming_queue"))
        self.assertEqual(len(self._rows(uid)), 2)             # nothing duplicated

    async def test_pressing_the_old_card_after_resend_also_works_and_saves_once(self):
        uid, first = await self._restart_then_post()
        self.assertEqual(len(self._card_sends(first)), 1, "old card not re-sent")
        queued = self.ctx(uid).user_data["confirming_queue"][0]["listing_id"]
        await self.cb(uid, f"cfm:save:{first}")      # old message
        await self.cb(uid, f"cfm:save:{first}")      # then the resent one: already saved
        ud = self.ctx(uid).user_data
        self.assertEqual((ud.get("confirming") or {}).get("listing_id"), queued)
        self.assertEqual(len(self._rows(uid)), 2)

    async def test_huy_after_resend_releases_and_next_post_gets_normal_card(self):
        uid, first = await self._restart_then_post()
        self.assertEqual(len(self._card_sends(first)), 1, "old card not re-sent")
        upd = MockUpdate(message=self._msg(uid, text="/huy"))
        await feat_listings.cmd_cancel_addphoto(upd, self.ctx(uid))
        self.assertIsNone(self.ctx(uid).user_data.get("confirming"))
        self.outbox.clear()
        await self.photo(uid, "p3", caption=POST3, forward_from_chat=self._fwd())
        self.assertIsNotNone(self.ctx(uid).user_data.get("confirming"))
        self.assertEqual(self._card_sends(first), [])        # old card not resent again

    async def test_open_card_without_restart_is_not_resent_GUARD(self):
        uid, first = await self._first_card()
        self.outbox.clear()
        await self.photo(uid, "p2", caption=POST2, forward_from_chat=self._fwd())
        self.assertEqual(self._card_sends(first), [])
        self.assertTrue(any("xác nhận tin trước" in t for t in self.texts("send")))
        self.assertEqual(len(self.ctx(uid).user_data.get("confirming_queue") or []), 1)

    async def test_restart_with_already_saved_draft_resends_nothing_GUARD(self):
        uid, first = await self._first_card()
        await self._reborn(uid)
        db.update_listing(first, status="active")
        self.outbox.clear()
        await self.photo(uid, "p2", caption=POST2, forward_from_chat=self._fwd())
        self.assertEqual(self._card_sends(first), [])
        self.assertFalse(self.ctx(uid).user_data.get("confirming_queue"))
        self.assertIsNotNone(self.ctx(uid).user_data.get("confirming"))

    async def test_restart_with_deleted_draft_resends_nothing_GUARD(self):
        uid, first = await self._first_card()
        await self._reborn(uid)
        with closing(connect()) as c:
            c.execute("DELETE FROM tg_listings WHERE id=?", (first,))
            c.commit()
        self.outbox.clear()
        await self.photo(uid, "p2", caption=POST2, forward_from_chat=self._fwd())
        self.assertEqual(self._card_sends(first), [])
        self.assertIsNotNone(self.ctx(uid).user_data.get("confirming"))

    async def test_typed_chat_text_after_restart_does_not_resend_GUARD(self):
        uid, first = await self._first_card()
        await self._reborn(uid)
        self.outbox.clear()
        await self.text(uid, "xin chào")
        self.assertEqual(self._card_sends(first), [])
