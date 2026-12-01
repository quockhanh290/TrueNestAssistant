"""BILLBTN2 (30/11): the "this is a bill" button (DEBTPHOTO2) on two more photo paths.
A. A photo sent while the card is in Sua (edit) mode: the "Em da them N anh" notice carries the button.
B. The "which post does this photo go with?" question for a loose photo carries the button.
Only a broker who owes gets it; a tap takes the photo off a draft card / out of the question (never off a posted
listing) and sends it down the bill way.

Run: python -m pytest tests/test_billbtn2_30_11.py -q --timeout=120
"""
import os
import sys
from unittest.mock import AsyncMock, patch

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for p in (os.path.join(ROOT, "tests"), ROOT):
    if p not in sys.path:
        sys.path.insert(0, p)

import db  # noqa: E402
from intake import feat_intake  # noqa: E402
import test_fix5b_real_state_29_11 as b  # noqa: E402

DEBT = [{"id": 1, "fee_vnd": 100000}]
BILL = "pay:isbill:"
VNG = "Võ Nguyên Giáp, Sơn Trà, 70m2"


def owes():
    return patch.object(db, "unpaid_deals", lambda *a, **k: list(DEBT))


def pay_patches(sent):
    return (patch("account.feat_payment._billable_deals", lambda _uid: list(DEBT)),
            patch("account.feat_payment.forward_receipt_to_admin", sent))


class BillBtn2Test(b.Fix5bRealStateTest):
    async def _editing_card(self, uid):
        await self.open_card(uid)
        self.keep(uid, [b.KEPT_1, b.KEPT_3])
        lid = self.ctx(uid).user_data["confirming"]["listing_id"]
        await self.cb(uid, "cfm:edit:" + lid)
        return lid

    def bill_buttons(self, m):
        return [d for d in self.buttons_since(m) if d.startswith(BILL)]

    # ---------------- A: photo into the card being edited
    async def test_a_owing_broker_gets_the_button_under_the_adopted_photo_notice(self):
        uid = self.broker(phone="0905123456")
        await self._editing_card(uid)
        m = self.mark()
        with owes():
            await self.private_photo(uid, "s1")
        self.assertEqual(self.listing_with(uid, VNG)["photo_file_ids"], ["card0", "s1"])
        self.assertTrue(self.bill_buttons(m), self.buttons_since(m))
        self.assertTrue([d for d in self.buttons_since(m) if d.startswith("paste:unphoto:")])

    async def test_a_broker_who_owes_nothing_gets_no_button(self):
        uid = self.broker(phone="0905123456")
        await self._editing_card(uid)
        m = self.mark()
        await self.private_photo(uid, "s1")
        self.assertFalse(self.bill_buttons(m), self.buttons_since(m))
        self.assertTrue([d for d in self.buttons_since(m) if d.startswith("paste:unphoto:")])

    async def test_a_tap_takes_the_photo_off_the_draft_card_and_goes_the_bill_way(self):
        uid = self.broker(phone="0905123456")
        await self._editing_card(uid)
        sent = AsyncMock()
        m = self.mark()
        p1, p2 = pay_patches(sent)
        with owes(), p1, p2:
            await self.private_photo(uid, "s1")
            await self.cb(uid, self.bill_buttons(m)[-1])
            await self.drain(30)
        self.assertEqual(sent.await_count, 1)
        self.assertEqual(sent.await_args.args[3], "s1")
        self.assertEqual(self.listing_with(uid, VNG)["photo_file_ids"], ["card0"])

    async def test_a_tap_never_pulls_the_photo_off_a_posted_listing(self):
        uid = self.broker(phone="0905123456")
        lid = await self._editing_card(uid)
        sent = AsyncMock()
        m = self.mark()
        p1, p2 = pay_patches(sent)
        with owes(), p1, p2:
            await self.private_photo(uid, "s1")
            db.update_listing(lid, status="submitted")
            await self.cb(uid, self.bill_buttons(m)[-1])
            await self.drain(30)
        self.assertEqual(sent.await_count, 1)
        self.assertEqual(db.get_listing(lid)["photo_file_ids"], ["card0", "s1"])

    # ---------------- B: "which post?" question for a loose photo
    async def _loose_photo_question(self, uid, fid="c1", debt=False):
        await self.open_card(uid)
        self.keep(uid, [b.KEPT_1, b.KEPT_3])
        with (owes() if debt else patch.object(db, "unpaid_deals", lambda *a, **k: [])):
            await self.private_photo(uid, fid)
            held = feat_intake._quiet_photos[uid]
            m = self.mark()
            await feat_intake._quiet_photos_expired(uid, self.ctx(uid), held)
            await self.drain(30)
        self.assertTrue(any(d.startswith("paste:new:") for d in self.buttons_since(m)), self.buttons_since(m))
        return m

    async def test_b_owing_broker_gets_the_button_on_the_question(self):
        uid = self.broker(phone="0905123456")
        m = await self._loose_photo_question(uid, debt=True)
        self.assertTrue(self.bill_buttons(m), self.buttons_since(m))

    async def test_b_broker_who_owes_nothing_gets_no_button_on_the_question(self):
        uid = self.broker(phone="0905123456")
        m = await self._loose_photo_question(uid)
        self.assertFalse(self.bill_buttons(m), self.buttons_since(m))

    async def test_b_tap_sends_the_photo_down_the_bill_way_and_closes_the_question(self):
        uid = self.broker(phone="0905123456")
        sent = AsyncMock()
        p1, p2 = pay_patches(sent)
        m = await self._loose_photo_question(uid, debt=True)
        with owes(), p1, p2:
            hold_id = self.ctx(uid).user_data["photo_ask"]["hold_id"]
            await self.cb(uid, self.bill_buttons(m)[-1])
            await self.drain(30)
        self.assertEqual(sent.await_count, 1)
        self.assertEqual(sent.await_args.args[3], "c1")
        self.assertIsNone(db.paste_drafts.get_photo_hold(uid, hold_id), "the bill stayed in the question's hold")
        self.assertNotIn("photo_ask", self.ctx(uid).user_data)


    # ---------------- paging / BTN6 (BILLBTN2 round 2)
    async def _many_posts_question(self, uid, n=9):
        from tgkit import keyboard_policy
        await self.open_card(uid)
        self.keep(uid, [f"Cho thuê căn hộ {i}PN đường số {i}0 Sơn Trà, {10 + i}tr/tháng, full nội thất"
                        for i in range(1, n + 1)])
        with owes():
            await self.private_photo(uid, "c1")
            held = feat_intake._quiet_photos[uid]
            m = self.mark()
            await feat_intake._quiet_photos_expired(uid, self.ctx(uid), held)
            await self.drain(30)
        return keyboard_policy.MAX_BUTTONS, m

    def _datas_of_last_markup(self, uid):
        rows = self.ctx(uid).user_data["photo_ask"]["markup"].inline_keyboard
        return [btn.callback_data for row in rows for btn in row]

    async def test_c_paged_question_keeps_bill_button_and_stays_within_max_buttons(self):
        uid = self.broker(phone="0905123456")
        max_buttons, m = await self._many_posts_question(uid)
        page1 = self._datas_of_last_markup(uid)
        self.assertLessEqual(len(page1), max_buttons, page1)
        self.assertTrue([d for d in page1 if d.startswith(BILL)], page1)
        pg = [d for d in page1 if d.startswith("paste:pg:")]
        self.assertTrue(pg, "9 posts must page")
        before = dict(self.ctx(uid).user_data.get("bill_offers") or {})
        import test_flows as tf

        async def edit_markup(q, reply_markup=None, **_k):
            q._outbox.append({"kind": "edit", "text": None, "markup": reply_markup, "data": q.data})

        with patch.object(tf.MockCallbackQuery, "edit_message_reply_markup", edit_markup, create=True):
            await self.cb(uid, pg[0])
            await self.drain(30)
        self.assertEqual(dict(self.ctx(uid).user_data.get("bill_offers") or {}), before, "a new offer per page")
        last = self.outbox[-1]
        self.assertEqual(last.get("data"), pg[0], "page 2 was not drawn")
        datas2 = [btn.callback_data for row in last["markup"].inline_keyboard for btn in row]
        self.assertLessEqual(len(datas2), max_buttons, datas2)
        self.assertTrue([d for d in datas2 if d.startswith(BILL)], datas2)
        self.assertNotEqual(datas2, page1)

    async def _page(self, uid, data):
        import test_flows as tf

        async def edit_markup(q, reply_markup=None, **_k):
            q._outbox.append({"kind": "edit", "text": None, "markup": reply_markup, "data": q.data})

        with patch.object(tf.MockCallbackQuery, "edit_message_reply_markup", edit_markup, create=True):
            await self.cb(uid, data)
            await self.drain(30)
        last = self.outbox[-1]
        self.assertEqual(last.get("data"), data, "page was not drawn")
        return [btn.callback_data for row in last["markup"].inline_keyboard for btn in row]

    async def test_d_second_photo_joining_the_question_takes_the_bill_button_off_every_page(self):
        import json
        uid = self.broker(phone="0905123456")
        max_buttons, m = await self._many_posts_question(uid)
        hold_id = self.ctx(uid).user_data["photo_ask"]["hold_id"]
        with owes():
            await self.private_photo(uid, "c2")
            await self.drain(30)
        self.assertEqual(db.paste_drafts.get_photo_hold(uid, hold_id)["photo_file_ids"], ["c1", "c2"])
        page1 = self._datas_of_last_markup(uid)
        self.assertFalse([d for d in page1 if d.startswith(BILL)], page1)
        self.assertEqual(len(page1), max_buttons, "posts per page must be back to the no-debt count")
        pg = [d for d in page1 if d.startswith("paste:pg:")]
        self.assertTrue(pg, page1)
        page2 = await self._page(uid, pg[0])
        self.assertFalse([d for d in page2 if d.startswith(BILL)], page2)
        saved = json.dumps(db.paste_drafts.hold_choice(uid, hold_id))
        self.assertNotIn("bill", saved)

    async def test_e_bill_from_page_two_sends_the_right_photo_and_closes_the_hold(self):
        uid = self.broker(phone="0905123456")
        sent = AsyncMock()
        p1, p2 = pay_patches(sent)
        max_buttons, m = await self._many_posts_question(uid)
        hold_id = self.ctx(uid).user_data["photo_ask"]["hold_id"]
        pg = [d for d in self._datas_of_last_markup(uid) if d.startswith("paste:pg:")]
        page2 = await self._page(uid, pg[0])
        bill = [d for d in page2 if d.startswith(BILL)]
        self.assertTrue(bill, page2)
        with owes(), p1, p2:
            await self.cb(uid, bill[0])
            await self.drain(30)
        self.assertEqual(sent.await_count, 1)
        self.assertEqual(sent.await_args.args[3], "c1")
        self.assertIsNone(db.paste_drafts.get_photo_hold(uid, hold_id))

    async def test_f_after_a_restart_page_two_still_has_the_same_bill_button(self):
        uid = self.broker(phone="0905123456")
        max_buttons, m = await self._many_posts_question(uid)
        page1 = self._datas_of_last_markup(uid)
        bill1 = [d for d in page1 if d.startswith(BILL)]
        pg = [d for d in page1 if d.startswith("paste:pg:")]
        feat_intake._CHOICE_PAGES.clear()          # the restart: the page entry comes back from the DB
        page2 = await self._page(uid, pg[0])
        self.assertEqual([d for d in page2 if d.startswith(BILL)], bill1)
        self.assertLessEqual(len(page2), max_buttons)
