"""Bot contract for round 2a deal editing (all writes use a temp DB)."""
import os
import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import patch

import bot
from core import config
import db
from broker_clients import feat_deals
from account import feat_payment
from core import utils
from listings import write_core


class User:
    def __init__(self, uid): self.id = uid


class Message:
    def __init__(self, out, uid): self.out, self.chat_id, self.from_user = out, uid, User(uid)
    async def reply_text(self, text, reply_markup=None, parse_mode=None, **kwargs):
        self.out.append(("reply", self.chat_id, text, reply_markup)); return self


class Query:
    def __init__(self, out, uid, data):
        self.out, self.from_user, self.data = out, User(uid), data
        self.message = Message(out, uid)
    async def answer(self, *args, **kwargs): pass
    async def edit_message_text(self, text, reply_markup=None, parse_mode=None, **kwargs):
        self.out.append(("edit", self.from_user.id, text, reply_markup))
    async def edit_message_caption(self, caption, **kwargs):
        self.out.append(("caption", self.from_user.id, caption, None))


class Bot:
    def __init__(self, out): self.out = out
    async def send_message(self, chat_id, text, **kwargs): self.out.append(("send", chat_id, text, None))


class Ctx:
    def __init__(self, out): self.user_data, self.bot = {}, Bot(out)


class Update:
    def __init__(self, uid, out, data=None, text=None):
        self.callback_query = Query(out, uid, data) if data else None
        self.message = Message(out, uid) if text is not None else None
        if self.message: self.message.text = text
    @property
    def effective_user(self): return (self.callback_query or self.message).from_user
    @property
    def effective_chat(self):  # STALECARD 20d6395: bot reads update.effective_chat.id
        m = self.callback_query.message if self.callback_query else self.message
        return SimpleNamespace(id=m.chat_id)


class DealEditBotTests(unittest.IsolatedAsyncioTestCase):
    A, B, ADMIN = 91001, 91002, 91999

    async def asyncSetUp(self):
        self.path = os.path.join(tempfile.mkdtemp(), "bot.sqlite")
        self.now = feat_deals.vntime.now()
        self.old_path, self.old_admin = config.DB_PATH, config.ADMIN_TELEGRAM_ID
        self.old_env = os.environ.get("BOT_DB_PATH")
        # config is what the bot/database reads after imports.  Deliberately do
        # not replace BOT_DB_PATH: test_flows uses that variable in its setup.
        config.DB_PATH, config.ADMIN_TELEGRAM_ID = self.path, self.ADMIN
        db.init_db(self.path)
        for uid in (self.A, self.B): db.get_or_create_broker(uid, str(uid), f"Broker {uid}", path=self.path)
        self.out, self.ctxs = [], {}

    async def asyncTearDown(self):
        config.DB_PATH, config.ADMIN_TELEGRAM_ID = self.old_path, self.old_admin
        if self.old_env is None:
            os.environ.pop("BOT_DB_PATH", None)
        else:
            os.environ["BOT_DB_PATH"] = self.old_env

    def ctx(self, uid):
        return self.ctxs.setdefault(uid, Ctx(self.out))

    def deal(self, broker=None, client=None):
        broker = broker or self.A
        return db.create_deal(broker, client_id=client, client_name="Khách A", listing_id="tg:deal",
                              commission_vnd=2_000_000,
                              closed_at=feat_deals.vntime.to_ts(self.now), path=self.path)

    async def dispatch(self, uid, data):
        """Use the same callback router that production registers in bot.py."""
        await bot.on_callback(Update(uid, self.out, data=data), self.ctx(uid))

    async def text(self, uid, text):
        await bot.on_text(Update(uid, self.out, text=text), self.ctx(uid))

    def callback_from_last_keyboard(self, label):
        markup = self.out[-1][3]
        self.assertIsNotNone(markup, f"No keyboard after {self.out[-1][2]!r}")
        for row in markup.inline_keyboard:
            for button in row:
                if button.text == label:
                    return button.callback_data
        self.fail(f"Button {label!r} is absent from the rendered keyboard")

    async def tap_button(self, uid, label):
        data = self.callback_from_last_keyboard(label)
        await self.dispatch(uid, data)

    async def show_deal_card(self, uid, deal):
        # The edit-card callback comes from the commission screen's keyboard;
        # all subsequent callbacks are also taken from rendered keyboards.
        # feat_deals.py:50-51 derives the month from the shared Vietnam clock.
        with patch.object(feat_deals.vntime, "now", return_value=self.now):
            await feat_deals._send_commission(Query(self.out, uid, "cms:cur"), uid,
                                               feat_deals._cur_yyyymm(), edit=True)
        # label changed by BTN6 item 4
        self.assertEqual(self.callback_from_last_keyboard("1. ✏️ Sửa / xóa giao dịch"), f"deal:ed:{deal}")
        await self.tap_button(uid, "1. ✏️ Sửa / xóa giao dịch")

    async def edit_amount_and_save(self, deal, value="3tr"):
        await self.show_deal_card(self.A, deal)
        await self.tap_button(self.A, "💵 Sửa số tiền")
        await self.text(self.A, value)
        await self.tap_button(self.A, "✅ Lưu")

    async def test_each_edit_card_button_routes_without_not_found_for_owner(self):
        deal = self.deal()
        for label in ("💵 Sửa số tiền", "📅 Sửa ngày chốt", "📝 Sửa ghi chú", "🗑 Xóa giao dịch", "⬅️ Quay lại"):
            await self.show_deal_card(self.A, deal)
            await self.tap_button(self.A, label)
            self.assertNotIn(feat_deals._NOT_FOUND, self.out[-1][2], label)

    async def test_preview_is_unsaved_and_cancel_writes_nothing(self):
        deal = self.deal()
        await self.show_deal_card(self.A, deal)
        await self.tap_button(self.A, "💵 Sửa số tiền")
        await self.text(self.A, "3tr")
        self.assertEqual(db.get_deal(deal, path=self.path)["commission_vnd"], 2_000_000)
        self.assertEqual(db.audit_for_admin(0, path=self.path), [])
        await self.tap_button(self.A, "❌ Hủy")
        self.assertEqual(db.audit_for_admin(0, path=self.path), [])

    async def test_editing_deal_is_cleared_by_shared_reset_helper(self):
        self.ctx(self.A).user_data["editing_deal"] = {"deal_id": "deal:x"}
        self.assertIn("editing_deal", utils.clear_pending_steps(self.ctx(self.A), self.A))
        self.assertNotIn("editing_deal", self.ctx(self.A).user_data)

    async def test_foreign_edit_and_delete_callbacks_are_not_found_in_both_orders(self):
        deal = self.deal()
        checked = []
        for first, second in ((self.A, self.B), (self.B, self.A)):
            for uid, label in ((first, "💵 Sửa số tiền"), (second, "🗑 Xóa giao dịch")):
                await self.show_deal_card(self.A, deal)
                data = self.callback_from_last_keyboard(label)
                before = (db.get_deal(deal, path=self.path), db.audit_for_admin(0, path=self.path))
                await self.dispatch(uid, data)
                if uid == self.B:
                    checked.append(data)
                    self.assertIn(feat_deals._NOT_FOUND, self.out[-1][2])
                    self.assertEqual((db.get_deal(deal, path=self.path), db.audit_for_admin(0, path=self.path)), before)
        self.assertTrue(checked)

    async def test_mutation_ownership_guard_turns_foreign_preview_red(self):
        deal = self.deal()
        with patch.object(db, "owner_of", return_value=self.B):
            with self.assertRaises(AssertionError):
                self.assertFalse(write_core.preview_deal_edit(self.B, deal, "notes", "x")["ok"])

    async def test_mutation_code_mismatch_turns_edit_card_route_red(self):
        deal = self.deal()
        original = feat_deals._edit_field_from_callback
        with patch.object(feat_deals, "_edit_field_from_callback",
                          side_effect=lambda code: original("am" if code == "amt" else code)):
            await self.show_deal_card(self.A, deal)
            await self.tap_button(self.A, "💵 Sửa số tiền")
            with self.assertRaises(AssertionError):
                self.assertNotIn(feat_deals._NOT_FOUND, self.out[-1][2])

    async def test_delete_last_rented_client_asks_status_and_keep_writes_nothing(self):
        client = db.create_client(self.A, "Khách A", path=self.path)
        db.update_client(client, broker_id=self.A, status="rented", path=self.path)
        deal = self.deal(client=client)
        await self.show_deal_card(self.A, deal)
        await self.tap_button(self.A, "🗑 Xóa giao dịch")
        await self.tap_button(self.A, "🗑 Xóa")
        self.assertIn("Đổi lại thành", self.out[-1][2])
        self.assertNotIn("adding_deal", self.ctx(self.A).user_data)
        before = db.get_client(client, path=self.path)
        await self.tap_button(self.A, "Giữ nguyên")
        self.assertEqual(db.get_client(client, path=self.path)["status"], before["status"])

    async def test_admin_gets_exactly_one_message_for_amount_edit_and_delete(self):
        deal = self.deal()
        await self.edit_amount_and_save(deal)
        await self.show_deal_card(self.A, deal)
        await self.tap_button(self.A, "🗑 Xóa giao dịch")
        await self.tap_button(self.A, "🗑 Xóa")
        self.assertEqual([x[1] for x in self.out if x[0] == "send"], [self.ADMIN, self.ADMIN])

    async def test_mutation_duplicate_admin_notification_turns_single_message_test_red(self):
        deal = self.deal()
        original = feat_deals._notify_admin_from_audit

        async def duplicate(ctx, row):
            await original(ctx, row)
            await original(ctx, row)

        with patch.object(feat_deals, "_notify_admin_from_audit", duplicate):
            await self.edit_amount_and_save(deal)
            with self.assertRaises(AssertionError):
                self.assertEqual(len([x for x in self.out if x[0] == "send"]), 1)

    async def test_bill_sent_refuses_edit_then_reject_unlocks_it(self):
        deal = self.deal()
        db.set_deal_bill_sent(deal, 0.035, path=self.path)  # 35 ms = mark "z" (OPSACT 2b)
        await self.show_deal_card(self.A, deal)
        self.assertIn("đang chờ admin", self.out[-1][2])
        q = Query(self.out, self.ADMIN, "pay:reject:" + deal + ".z")
        q.message.caption = "bill"
        await bot.on_callback(type("U", (), {"callback_query": q, "effective_user": q.from_user})(), self.ctx(self.ADMIN))
        await self.show_deal_card(self.A, deal)
        await self.tap_button(self.A, "📝 Sửa ghi chú")
        await self.text(self.A, "x")
        await self.tap_button(self.A, "✅ Lưu")
        self.assertEqual(db.get_deal(deal, path=self.path)["notes"], "x")

    async def test_mutation_bill_pending_guard_turns_preview_red(self):
        deal = self.deal()
        db.set_deal_bill_sent(deal, path=self.path)
        original = db.get_deal

        def unlocked(*args, **kwargs):
            row = original(*args, **kwargs)
            return {**row, "bill_sent_at": None} if row else row

        with patch.object(db, "get_deal", side_effect=unlocked):
            with self.assertRaises(AssertionError):
                self.assertFalse(write_core.preview_deal_edit(self.A, deal, "notes", "x")["ok"])
