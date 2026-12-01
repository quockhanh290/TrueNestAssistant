"""DEBTPHOTO (Khanh 30/11): a broker who owes fees and has a draft waiting for its photo.

The photo joins the draft as for a broker who owes nothing; its receipt carries a small
"this is a bill" button. With no draft waiting, the old question "is this photo a bill?" stays.
Every test enters through the real handlers (feat_intake.on_photo, bot.on_callback); only Telegram is faked.
"""
import _layout  # reorg: topic dirs on sys.path
import sys
from pathlib import Path
from unittest.mock import AsyncMock, patch

_HERE = Path(__file__).resolve().parent
if str(_HERE) not in sys.path:
    sys.path.insert(0, str(_HERE))

import test_intake2 as t2  # noqa: E402
from test_intake2 import IntakeCase, TEXT_A  # noqa: E402

db = t2.db
feat_intake = t2.feat_intake
_buffers = feat_intake._buffers

DEBT = [{"id": 1, "fee_vnd": 100000}]
BILL = "pay:isbill:"


def owes():
    return patch.object(db, "unpaid_deals", lambda *a, **k: list(DEBT))


class TestDebtPhoto(IntakeCase):

    async def kept_draft_waiting(self, uid):
        await self.hand_text(uid, TEXT_A)
        self.assertEqual(len(self.kept(uid)), 1, self.shape(uid))
        self.clock.advance(6)

    async def test_owing_broker_photo_joins_the_waiting_draft_and_gets_a_bill_button(self):
        uid = self.broker()
        await self.kept_draft_waiting(uid)
        mark = len(self.outbox)
        with owes():
            await self.photo(uid, "pic1")
            await self.fire_flush(uid)
        self.assertNotIn("pay:receipt_yes", self.data_since(mark), "asked for a bill although a draft waits")
        self.assertTrue(self.button(BILL, mark=mark))
        self.assertEqual(self.record_with(uid, "2PN")[1], ["pic1"], self.shape(uid))

    async def test_text_just_pasted_in_the_basket_takes_the_photo_too(self):
        uid = self.broker()
        await self.text(uid, TEXT_A)
        self.clock.advance(1)
        mark = len(self.outbox)
        with owes():
            await self.photo(uid, "pic1")
        self.assertNotIn("pay:receipt_yes", self.data_since(mark))
        self.assertEqual(_buffers[uid]["photos"], ["pic1"])

    async def test_bill_button_sends_the_photo_down_the_bill_way_and_takes_it_off_the_draft(self):
        uid = self.broker()
        await self.kept_draft_waiting(uid)
        mark = len(self.outbox)
        sent = AsyncMock()
        with owes(), patch("account.feat_payment._billable_deals", lambda _uid: list(DEBT)), \
                patch("account.feat_payment.forward_receipt_to_admin", sent):
            await self.photo(uid, "pic1")
            data = self.button(BILL, mark=mark)
            await self.cb(uid, data)
            await self.drain()
            await self.fire_flush(uid)
            self.assertEqual(sent.await_count, 1)
            self.assertEqual(sent.await_args.args[3], "pic1")
            self.assertEqual(self.record_with(uid, "2PN")[1], [], "the bill stayed on the draft")
            # the same button twice, and later: nothing more goes out and nothing fails
            await self.cb(uid, data)
            await self.drain()
            self.assertEqual(sent.await_count, 1)

    async def test_owing_broker_without_a_waiting_draft_is_still_asked(self):
        uid = self.broker()
        mark = len(self.outbox)
        with owes():
            await self.photo(uid, "loose")
        self.assertIn("pay:receipt_yes", self.data_since(mark))
        self.assertNotIn(BILL, "".join(self.data_since(mark)))

    async def test_broker_who_owes_nothing_gets_no_bill_button(self):
        uid = self.broker()
        await self.kept_draft_waiting(uid)
        mark = len(self.outbox)
        await self.photo(uid, "pic1")
        await self.fire_flush(uid)
        self.assertNotIn(BILL, "".join(self.data_since(mark)))


class TestDebtPhoto2(IntakeCase):
    """DEBTPHOTO2 (Khanh 30/11, san thu r30): bill takes itself off a draft card; later photos join the card;
    the button survives a restart."""

    async def card_with_first_photo(self, uid):
        await self.hand_text(uid, TEXT_A)
        self.clock.advance(6)
        await self.photo(uid, "pic1")
        await self.fire_flush(uid)
        self.assertIsNotNone(self.ud(uid).get("confirming"), self.shape(uid))

    async def test_bill_button_takes_the_photo_off_the_draft_card(self):
        uid = self.broker()
        sent = AsyncMock()
        mark = len(self.outbox)
        with owes(), patch("account.feat_payment._billable_deals", lambda _uid: list(DEBT)), \
                patch("account.feat_payment.forward_receipt_to_admin", sent):
            await self.card_with_first_photo(uid)
            lid = self.confirming_id(uid)
            self.assertEqual(db.get_listing(lid)["photo_file_ids"], ["pic1"])
            await self.cb(uid, self.button(BILL, mark=mark))
            await self.drain()
        self.assertEqual(sent.await_count, 1)
        self.assertEqual(db.get_listing(lid)["photo_file_ids"], [], "the bill stayed on the draft card")

    async def test_bill_button_never_pulls_a_photo_off_a_posted_listing(self):
        uid = self.broker()
        with owes():
            await self.card_with_first_photo(uid)
            lid = self.confirming_id(uid)
            db.update_listing(lid, status="submitted")
            feat_intake.withdraw_photo(uid, "pic1")
        self.assertEqual(db.get_listing(lid)["photo_file_ids"], ["pic1"])

    async def test_second_photo_joins_the_card_with_a_bill_button_and_no_question(self):
        uid = self.broker()
        with owes():
            await self.card_with_first_photo(uid)
            lid = self.confirming_id(uid)
            mark = len(self.outbox)
            await self.photo(uid, "pic2")
            await self.fire_flush(uid)
        self.assertNotIn("pay:receipt_yes", self.data_since(mark), "asked for a bill for the second photo")
        self.assertEqual(db.get_listing(lid)["photo_file_ids"], ["pic1", "pic2"])
        self.assertTrue(self.button(BILL, mark=mark), "no bill button under the second photo")

    async def test_bill_button_still_works_after_a_restart(self):
        import json
        from core import state_persistence as sp
        uid = self.broker()
        sent = AsyncMock()
        mark = len(self.outbox)
        with owes(), patch("account.feat_payment._billable_deals", lambda _uid: list(DEBT)), \
                patch("account.feat_payment.forward_receipt_to_admin", sent):
            await self.card_with_first_photo(uid)
            data = self.button(BILL, mark=mark)
            kept = json.loads(json.dumps(sp.kept_part(self.ud(uid))))
            self.ud(uid).clear()                 # the restart: only the kept keys come back
            self.ud(uid).update(kept)
            await self.cb(uid, data)
            await self.drain()
        self.assertEqual(sent.await_count, 1, "bill button dead after a restart")


class TestPhotoHoldGoneText(IntakeCase):
    def test_expired_row_says_expired_and_missing_row_says_handled(self):
        uid = self.broker()
        old = db.hold_photos_for_choice(uid, ["x"], now=1.0)     # expires long ago, not swept yet
        self.assertIn("hết hạn", feat_intake._photo_hold_gone_text(uid, old))
        self.assertEqual(feat_intake._photo_hold_gone_text(uid, "ph:nope"), "Ảnh này em đã xử lý rồi ạ.")
