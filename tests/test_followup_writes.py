"""Regression coverage for retryable money validation in bot write flows."""
import asyncio
from unittest.mock import patch

import test_flows as tf
import db
from broker_clients import feat_clients
from broker_clients import feat_deals


class TestFollowupWrites(tf.LinhFlowTest):
    async def test_client_money_errors_retry_all_four_write_flows(self):
        uid = self.broker()
        ctx = self.ctx(uid)
        msg = self._msg(uid)
        update = tf.MockUpdate(message=msg)

        # Final guided add: the failed save leaves the requirement step open.
        add = {"step": "req", "name": "A", "requirements": {"max_price": 250_000_000}}
        await feat_clients._finish_add_client(msg, ctx, uid, add, "normal", "anh")
        self.assertIn("ngoài khoảng", self.last_text())
        self.assertEqual(add["step"], "req")
        add["requirements"] = {"min_price": 15_000_000, "max_price": 10_000_000}
        await feat_clients._finish_add_client(msg, ctx, uid, add, "normal", "anh")
        self.assertIn("tối thiểu", self.last_text())
        self.assertEqual(add["step"], "req")
        add["requirements"] = {"max_price": 15_000_000}
        await feat_clients._finish_add_client(msg, ctx, uid, add, "normal", "anh")
        self.assertNotIn("adding_client", ctx.user_data)

        # Paste confirm keeps its confirmation state on min > max, then saves.
        ctx.user_data["adding_client"] = {"step": "paste_confirm", "parsed": {
            "name": "B", "requirements": {"min_price": 15_000_000, "max_price": 10_000_000}}}
        q = tf.MockCallbackQuery(self.outbox, "clients:pasteok", tf.MockUser(uid), self._msg(uid))
        await feat_clients.client_paste_confirm_cb(tf.MockUpdate(callback_query=q), ctx)
        self.assertIn("tối thiểu", self.last_text())
        self.assertEqual(ctx.user_data["adding_client"]["step"], "paste_confirm")
        ctx.user_data["adding_client"]["parsed"]["requirements"] = {"max_price": 250_000_000}
        await feat_clients.client_paste_confirm_cb(tf.MockUpdate(callback_query=q), ctx)
        self.assertIn("ngoài khoảng", self.last_text())
        self.assertEqual(ctx.user_data["adding_client"]["step"], "paste_confirm")
        ctx.user_data["adding_client"]["parsed"]["requirements"] = {"min_price": 10_000_000, "max_price": 15_000_000}
        await feat_clients.client_paste_confirm_cb(tf.MockUpdate(callback_query=q), ctx)
        self.assertIn("client_extra_req", ctx.user_data)

        # Extra requirements keep the step until a valid range is supplied.
        cid = db.create_client(uid, name="C")
        er = {"client_id": cid}
        ctx.user_data["client_extra_req"] = er
        await feat_clients._handle_extra_req(update, ctx, er, "trên 250tr")
        self.assertIn("ngoài khoảng", self.last_text())
        self.assertIn("client_extra_req", ctx.user_data)
        await feat_clients._handle_extra_req(update, ctx, er, "15-10tr")
        self.assertIn("tối thiểu", self.last_text())
        self.assertIn("client_extra_req", ctx.user_data)
        await feat_clients._handle_extra_req(update, ctx, er, "trên 15tr")
        self.assertNotIn("client_extra_req", ctx.user_data)

        # Edit requirements likewise does not discard the active edit on error.
        cid = db.create_client(uid, name="D")
        edit = {"client_id": cid, "field": "requirements"}
        ctx.user_data["editing_client"] = edit
        await feat_clients._handle_edit_client(update, ctx, edit, "15-10tr")
        self.assertIn("tối thiểu", self.last_text())
        self.assertIn("editing_client", ctx.user_data)
        await feat_clients._handle_edit_client(update, ctx, edit, "trên 250tr")
        self.assertIn("ngoài khoảng", self.last_text())
        self.assertIn("editing_client", ctx.user_data)
        await feat_clients._handle_edit_client(update, ctx, edit, "10-15tr")
        self.assertNotIn("editing_client", ctx.user_data)

    async def test_deal_money_errors_retry_then_valid_value_completes(self):
        uid = self.broker()
        ctx = self.ctx(uid)
        client = db.create_client(uid, name="Deal client")
        ad = {"client_id": client, "client_name": "Deal client", "listing_id": None}
        update = tf.MockUpdate(message=self._msg(uid))
        for value, expected in (("50k", "100 nghìn"), ("6 tỷ", "5 tỷ"), ("0", "lớn hơn 0")):
            with self.subTest(value=value):
                self.outbox.clear()
                self.assertTrue(await feat_deals._handle_add_deal(update, ctx, ad, value))
                self.assertIn(expected, self.last_text())
                self.assertNotIn("adding_deal", ctx.user_data)
        self.assertTrue(await feat_deals._handle_add_deal(update, ctx, ad, "2tr"))
        self.assertTrue(any("Đã lưu giao dịch" in text for text in self.texts()))

    async def test_red_before_mutation_of_deal_except_branch(self):
        """The old uncaught write proves the retry assertion would be red."""
        uid = self.broker()
        update = tf.MockUpdate(message=self._msg(uid))
        ad = {"client_name": "x"}
        with patch.object(feat_deals.write_core, "record_deal",
                          side_effect=db.FieldError("commission_vnd", "out_of_range")):
            self.assertTrue(await feat_deals._handle_add_deal(update, self.ctx(uid), ad, "50k"))
        # Replacing the except branch with the old direct call propagates this
        # FieldError; this is the exact in-process mutation used before commit.
