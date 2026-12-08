"""REMINDGATE2 06/12: two doors for brokers outside the Telegram test group.

Door 1 - the broker bot's one send door (tgkit.tg_rate_limit.IntakeRateLimiter): a new message to the private chat
of a broker outside the group is not sent; the caller gets a stand-in result (message_id 0), never an error.
Door 2 - selection time: renter matching and broker-to-broker recipients read broker_group_status.
getChatMember is always faked (no network). Run: python -m pytest tests/test_remindgate2_06_12.py -q --timeout=120
"""
import asyncio
import inspect
import logging
import os
import pathlib
import shutil
import sys
import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "webapp"))      # webapp.broker_page imports broker_page_copy

import test_flows  # noqa: E402,F401  (sets BOT_DB_PATH, imports bot)

from telegram import Message  # noqa: E402

from core import config, group_gate  # noqa: E402
from tgkit import tg_rate_limit  # noqa: E402
import db  # noqa: E402

A = 731001          # an ordinary broker
B = 731002
ADMIN = 731099
TESTER = 731098
GROUP = -1005734673709


def gate_bot(status_of):
    """status_of: uid -> getChatMember status."""
    bot = MagicMock()
    bot.get_chat_member = AsyncMock(
        side_effect=lambda chat, uid: SimpleNamespace(status=status_of(uid), is_member=None))
    return bot


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="tn_rg2_")
        self.path = os.path.join(self.tmp, "t.db")
        self._patches = [
            patch.object(config, "DB_PATH", self.path),
            patch.dict(os.environ, {"GROUPGATE_ENABLED": "1", "GROUPGATE_CHAT_ID": str(GROUP),
                                    "GROUPGATE_INVITE_LINK": "https://t.me/+examplelink"}),
            patch.object(config, "ADMIN_TELEGRAM_ID", ADMIN),
            patch.object(config, "UNLIMITED_TELEGRAM_IDS", frozenset({ADMIN, TESTER})),
        ]
        for p in self._patches:
            p.start()
        db.init_db()
        group_gate.reset_state()
        self.now = [1_800_000_000.0]
        self._clock = patch.object(group_gate, "_clock", lambda: self.now[0])
        self._clock.start()
        self.members = {B}                 # who Telegram says is in the group
        self.gbot = gate_bot(lambda uid: "member" if uid in self.members else "left")
        self.limiter = tg_rate_limit.IntakeRateLimiter()
        self.limiter.gate_bot = self.gbot
        self.delivered = []

    def tearDown(self):
        self._clock.stop()
        for p in reversed(self._patches):
            p.stop()
        group_gate.reset_state()
        shutil.rmtree(self.tmp, ignore_errors=True)

    def call(self, endpoint, data, rate_limit_args=None):
        async def callback(*a, **k):
            self.delivered.append((endpoint, data.get("chat_id")))
            return {"message_id": 77, "date": 1, "chat": {"id": data.get("chat_id") or 1, "type": "private"}}
        return asyncio.run(self.limiter.process_request(callback, (), {}, endpoint, data, rate_limit_args))

    def fake_bot(self):
        """A bot whose send_message goes through the real send door, like PTB's ExtBot with a rate limiter."""
        bot = MagicMock()
        bot.get_chat_member = self.gbot.get_chat_member

        async def send_message(chat_id=None, text=None, *a, rate_limit_args=None, **kw):
            result = await self.limiter.process_request(
                self._cb(chat_id), (), {}, "sendMessage", {"chat_id": chat_id, "text": text}, rate_limit_args)
            return Message.de_json(result, None)
        bot.send_message = AsyncMock(side_effect=send_message)
        return bot

    def _cb(self, chat_id):
        async def callback(*a, **k):
            self.delivered.append(("sendMessage", chat_id))
            return {"message_id": 77, "date": 1, "chat": {"id": chat_id, "type": "private"}}
        return callback

    def add_brokers(self, *ids):
        from db import brokers
        for uid in ids:
            brokers.get_or_create_broker(uid)


class DoorOneScope(Base):
    """(a) broker bot only, (b) only new messages to private chats."""

    def test_only_the_broker_bot_installs_the_door(self):
        import bot
        app = SimpleNamespace(bot=SimpleNamespace(rate_limiter=tg_rate_limit.IntakeRateLimiter()))
        bot.install_outbound_group_gate(app)
        self.assertIs(app.bot.rate_limiter.gate_bot, app.bot)
        for rel in ("renter/feat_renter.py", "renter_bot.py", "deploy/vps/ops_bot/ops_bot.py",
                    "whatsapp_bridge/bridge.py"):
            f = ROOT / rel
            if f.exists():
                self.assertNotIn("IntakeRateLimiter", f.read_text(encoding="utf-8"), rel)

    def test_no_gate_bot_means_no_check(self):
        self.limiter.gate_bot = None
        self.call("sendMessage", {"chat_id": A})
        self.assertEqual(self.delivered, [("sendMessage", A)])
        self.gbot.get_chat_member.assert_not_called()

    def test_edits_answers_lookups_groups_and_business_chats_pass(self):
        for endpoint, data in (("editMessageText", {"chat_id": A, "message_id": 5}),
                               ("answerCallbackQuery", {"callback_query_id": "x"}),
                               ("getChatMember", {"chat_id": GROUP, "user_id": A}),
                               ("sendMessage", {"chat_id": GROUP}),
                               ("sendMessage", {"chat_id": A, "business_connection_id": "bc1"})):
            self.call(endpoint, data)
        self.assertEqual(len(self.delivered), 5)
        self.gbot.get_chat_member.assert_not_called()


class DoorOneRule(Base):
    """(c) outsider refused once-per-10-min log, member / exempt / switch off pass; (d) PASS; (e) stand-in result."""

    def test_outsider_not_sent_masked_log_once(self):
        with self.assertLogs("groupgate", level="INFO") as logs:
            r1 = self.call("sendMessage", {"chat_id": A})
            self.call("sendPhoto", {"chat_id": A})
        self.assertEqual(self.delivered, [])
        mine = [r for r in logs.records if "not sent" in r.getMessage()]
        self.assertEqual(len(mine), 1)
        self.assertIn("***001", mine[0].getMessage())
        self.assertNotIn(str(A), mine[0].getMessage())
        self.assertEqual(r1["message_id"], 0)
        self.assertEqual(self.limiter.gate_dropped, 2)

    def test_member_exempt_and_switch_off_are_sent(self):
        self.call("sendMessage", {"chat_id": B})
        self.call("sendMessage", {"chat_id": ADMIN})
        self.call("sendMessage", {"chat_id": TESTER})
        with patch.dict(os.environ, {"GROUPGATE_ENABLED": "0"}):
            self.call("sendMessage", {"chat_id": A})
        self.assertEqual([c for _e, c in self.delivered], [B, ADMIN, TESTER, A])
        self.assertEqual(self.gbot.get_chat_member.await_count, 1)          # only B was asked

    def test_cache_one_telegram_call_per_ttl(self):
        for _ in range(5):
            self.call("sendMessage", {"chat_id": B})
        self.assertEqual(self.gbot.get_chat_member.await_count, 1)

    def test_pass_marker_lets_fee_and_refusal_through(self):
        self.call("sendMessage", {"chat_id": A}, rate_limit_args=group_gate.PASS)
        self.assertEqual(self.delivered, [("sendMessage", A)])

    def test_pass_marker_is_not_given_to_ptb_as_retries(self):
        seen = {}

        async def fake_super(self_, callback, args, kwargs, endpoint, data, rate_limit_args):
            seen["rla"] = rate_limit_args
            return True
        with patch.object(tg_rate_limit.AIORateLimiter, "process_request", fake_super):
            self.call("sendMessage", {"chat_id": B}, rate_limit_args=group_gate.PASS)
        self.assertIsNone(seen["rla"])

    def test_stand_in_results_parse_and_never_raise(self):
        msg = Message.de_json(tg_rate_limit.stand_in_result("sendMessage", A), None)
        self.assertEqual((msg.message_id, msg.chat.id), (0, A))
        group = tg_rate_limit.stand_in_result("sendMediaGroup", A)
        self.assertEqual(len(Message.de_list(group, None)), 1)
        self.assertEqual(tg_rate_limit.stand_in_result("copyMessage", A), {"message_id": 0})

    def test_drop_is_not_a_block(self):
        from db import outbox_block
        self.call("sendMessage", {"chat_id": A})
        self.assertFalse(outbox_block.is_blocked(A))

    def test_refusal_and_fee_calls_carry_the_marker(self):
        """(d) marked on the call itself, never by reading the text."""
        from broker_clients import feat_match
        from renter import feat_renter_dispatch
        src = inspect.getsource(group_gate.send_refusal) + inspect.getsource(group_gate.bot_gate)
        self.assertEqual(src.count("**pass_kwargs("), 2)          # REMINDGATE2-FIX: one bot call in bot_gate
        self.assertNotIn("message.reply_text(", inspect.getsource(group_gate.bot_gate))
        self.assertIn("**_group_gate.pass_kwargs(ctx.bot)", inspect.getsource(feat_match._send_admin_action_notice))
        self.assertIn("**_group_gate.pass_kwargs(ctx.bot)", inspect.getsource(feat_match.send_outbox_notifications))
        self.assertIn("**_fee_pass(ctx.bot)", inspect.getsource(feat_renter_dispatch.send_first_block_notices))
        self.assertEqual(feat_renter_dispatch.FEE_PASS, group_gate.PASS)

    def test_refusal_reaches_outsider_through_the_door(self):
        bot = self.fake_bot()
        self.assertTrue(asyncio.run(group_gate.send_refusal(bot, A)))
        self.assertEqual(self.delivered, [("sendMessage", A)])



class RealPTB(Base):
    """REMINDGATE2-FIX (staging 06/12: TypeError from Message.reply_text(rate_limit_args=...)): the real PTB 22.8 ExtBot
    with the real IntakeRateLimiter and a real Update; only the HTTP layer is faked (no network)."""

    def make_bot(self, ext=True):
        import json
        from telegram import Bot
        from telegram.ext import ExtBot
        from telegram.request import BaseRequest
        sent, members = self.delivered, self.members

        class Http(BaseRequest):
            async def initialize(self):
                pass

            async def shutdown(self):
                pass

            @property
            def read_timeout(self):
                return 5

            async def do_request(self, url, method, request_data=None, **kw):
                endpoint = url.rsplit("/", 1)[-1]
                data = request_data.parameters if request_data else {}
                if endpoint == "getMe":
                    result = {"id": 1, "is_bot": True, "first_name": "b", "username": "b_bot"}
                elif endpoint == "getChatMember":
                    uid = int(data["user_id"])
                    result = {"status": "member" if uid in members else "left",
                              "user": {"id": uid, "is_bot": False, "first_name": "u"}}
                else:
                    sent.append((endpoint, int(data.get("chat_id"))))
                    result = {"message_id": 9, "date": 1, "chat": {"id": int(data.get("chat_id")), "type": "private"},
                              "text": str(data.get("text") or "")}
                return 200, json.dumps({"ok": True, "result": result}).encode()

        if ext:
            bot = ExtBot("1:abc", request=Http(), get_updates_request=Http(), rate_limiter=self.limiter)
            self.limiter.gate_bot = bot
        else:
            bot = Bot("1:abc", request=Http(), get_updates_request=Http())
        return bot

    def run_with(self, bot, coro_fn):
        async def go():
            await bot.initialize()
            try:
                return await coro_fn()
            finally:
                await bot.shutdown()
        return asyncio.run(go())

    def test_bot_gate_refusal_reaches_outsider_on_real_message(self):
        from telegram import Update
        from telegram.ext import ApplicationHandlerStop
        bot = self.make_bot()
        update = Update.de_json({"update_id": 1, "message": {
            "message_id": 5, "date": 1, "chat": {"id": A, "type": "private"}, "text": "/start",
            "from": {"id": A, "is_bot": False, "first_name": "a", "language_code": "vi"}}}, bot)

        async def gate():
            with self.assertRaises(ApplicationHandlerStop):
                await group_gate.bot_gate(update, SimpleNamespace(bot=bot))
        with patch.object(group_gate.log, "info") as info:
            self.run_with(bot, gate)
        self.assertEqual(self.delivered, [("sendMessage", A)])
        self.assertFalse([c for c in info.call_args_list if "not delivered" in str(c)])

    def test_send_refusal_real_extbot_and_plain_bot(self):
        bot = self.make_bot()
        self.assertTrue(self.run_with(bot, lambda: group_gate.send_refusal(bot, A)))
        self.assertEqual(self.delivered, [("sendMessage", A)])
        group_gate.reset_state()
        plain = self.make_bot(ext=False)          # no rate limiter: no marker, no TypeError
        self.assertEqual(group_gate.pass_kwargs(plain), {})
        self.assertEqual(group_gate.pass_kwargs(bot), {"rate_limit_args": group_gate.PASS})
        self.assertTrue(self.run_with(plain, lambda: group_gate.send_refusal(plain, A)))
        self.assertEqual(len(self.delivered), 2)

    def test_fee_notice_real_extbot_reaches_outsider(self):
        from renter import feat_renter_dispatch
        from db import broker_terms
        bot = self.make_bot()
        self.assertEqual(feat_renter_dispatch._fee_pass(bot), {"rate_limit_args": group_gate.PASS})
        feat_renter_dispatch.reset_first_block_timer()
        with patch.object(broker_terms, "first_block_due", return_value=[A]), \
                patch.object(broker_terms, "first_block_text", return_value="x"), \
                patch.object(broker_terms, "mark_first_block_sent") as sent, \
                patch.object(broker_terms, "mark_first_block_failed") as failed:
            self.run_with(bot, lambda: feat_renter_dispatch.send_first_block_notices(SimpleNamespace(bot=bot)))
        self.assertEqual(self.delivered, [("sendMessage", A)])
        sent.assert_called_once_with(A)
        failed.assert_not_called()

    def test_ordinary_message_to_outsider_still_dropped_on_real_extbot(self):
        bot = self.make_bot()
        msg = self.run_with(bot, lambda: bot.send_message(chat_id=A, text="lead"))
        self.assertEqual((self.delivered, msg.message_id), ([], 0))


class DoorOneRegression(Base):
    """A path that sent to outsiders before and was NOT edited now stays silent; one rule for the outbox (f)."""

    def test_slot_expiry_notice_unchanged_path_is_stopped(self):
        from broker_clients import feat_match
        slots = [{"broker_id": A, "summary": "2PN", "request_id": "r1"},
                 {"broker_id": B, "summary": "2PN", "request_id": "r1"}]
        ctx = SimpleNamespace(bot=self.fake_bot())
        with patch.object(feat_match.db.match, "release_expired_slots", return_value=slots), \
                patch.object(feat_match.db, "queue_notification"):
            asyncio.run(feat_match.release_expired_slots_tick(ctx))
        self.assertEqual(self.delivered, [("sendMessage", B)])

    def test_outbox_has_no_kind_list_of_its_own(self):
        from broker_clients import feat_match
        from reminders import feat_reminders
        self.assertNotIn("_group_gate.allowed_async", inspect.getsource(feat_match.send_outbox_notifications))
        self.assertNotIn("group_gate", inspect.getsource(feat_reminders.ReminderSender.send))

    def test_outbox_broker_text_through_the_door(self):
        from broker_clients import feat_match
        from db import notify as db_notify
        ctx = SimpleNamespace(bot=self.fake_bot())
        db_notify.queue_notification("broker_text", None, {"broker_id": A, "text": "x"})
        db_notify.queue_notification("broker_text", None, {"broker_id": B, "text": "y"})
        with patch.object(db_notify, "outbox_quiet_due", return_value=None):
            asyncio.run(feat_match.send_outbox_notifications(ctx))
        self.assertEqual(self.delivered, [("sendMessage", B)])


class DoorTwo(Base):
    def test_switch_off_excludes_nobody(self):
        self.add_brokers(A, B)
        with patch.dict(os.environ, {"GROUPGATE_ENABLED": "0"}):
            self.assertEqual(group_gate.excluded_ids(), frozenset())

    def test_unknown_and_outside_excluded_member_and_exempt_not(self):
        self.add_brokers(A, B, ADMIN, 731003)
        from db import group_status
        group_status.record(B, True)
        group_status.record(731003, False)
        self.assertEqual(group_gate.excluded_ids(), frozenset({A, 731003}))

    def test_a_fresh_answer_updates_the_set(self):
        self.add_brokers(A)
        self.assertIn(A, group_gate.excluded_ids())
        self.members.add(A)
        asyncio.run(group_gate.allowed_async(A, self.gbot))
        self.assertNotIn(A, group_gate.excluded_ids())

    def test_refresh_job_is_capped(self):
        import time
        self.now[0] = time.time()          # broker_group_status rows carry the real time
        ids = list(range(732000, 732025))
        self.add_brokers(*ids)
        self.assertEqual(asyncio.run(group_gate.refresh_statuses(self.gbot)), group_gate.REFRESH_CAP)
        self.assertEqual(self.gbot.get_chat_member.await_count, 20)
        self.assertEqual(asyncio.run(group_gate.refresh_statuses(self.gbot)), 5)   # the rest next run

    def test_renter_lead_skips_outsider_without_telegram(self):
        from db import renter_scan, group_status
        self.add_brokers(A, B)
        group_status.record(B, True)
        self.assertFalse(renter_scan._broker_leads_enabled(A))
        self.assertTrue(renter_scan._broker_leads_enabled(B))
        self.gbot.get_chat_member.assert_not_called()

    def test_broker_to_broker_recipients(self):
        from broker_clients import feat_match
        from db import group_status
        self.add_brokers(A, B)
        group_status.record(B, True)
        resps = [{"responder_broker_id": A}, {"responder_broker_id": B}]
        self.assertEqual(feat_match._reachable_responses(resps), [{"responder_broker_id": B}])

    def test_renter_package_still_never_names_the_gate(self):
        for f in [ROOT / "renter_bot.py", *sorted((ROOT / "renter").rglob("*.py"))]:
            self.assertNotIn("group_gate", f.read_text(encoding="utf-8"), f)


class SharePages(Base):
    """REMINDGATE2b (Khanh 06/12): /s/ and /m/ of a broker outside the group answer the existing 404
    «Trang này đã hết hạn», with no exception, not even for a renter who already booked a viewing."""

    def setUp(self):
        super().setUp()
        from db import group_status
        from webapp import share as public_share
        self.public = public_share
        self.add_brokers(A, B)
        group_status.record(B, True)
        self.lid = {uid: db.create_listing(uid, status="submitted", parsed={"district": "Sơn Trà", "bedrooms": 2,
                                                                            "price_vnd": 12_000_000})
                    for uid in (A, B)}
        self.n = 0

    def page(self, uid):
        return db.create_share_page(uid, [self.lid[uid]])

    def book(self, token, uid):
        import datetime as dt
        from db import vntime
        self.n += 1
        day = (vntime.today() + dt.timedelta(days=2)).isoformat()
        return self.public.handle_booking(token, {
            "listing_id": self.lid[uid], "name": "Lan", "phone": "0905123456", "note": "", "preferred_date": day,
            "band": "morning", "contact_channel": "call", "consent": True}, client_ip="rg2b-%d" % self.n)

    def test_outsider_page_and_booking_api_are_the_existing_404(self):
        token = self.page(A)
        html, status = self.public.render_share_page(token)
        self.assertEqual(status, 404)
        self.assertIn("hết hạn", html)
        body, status = self.book(token, A)
        self.assertEqual((status, body.get("error")), (404, "invalid_token"))

    def test_member_page_and_booking_unchanged(self):
        token = self.page(B)
        self.assertEqual(self.public.render_share_page(token)[1], 200)
        body, status = self.book(token, B)
        self.assertEqual(status, 200, body)

    def test_switch_off_closes_nothing(self):
        token = self.page(A)
        with patch.dict(os.environ, {"GROUPGATE_ENABLED": "0"}):
            group_gate.reset_state()
            self.assertEqual(self.public.render_share_page(token)[1], 200)
            self.assertEqual(self.book(token, A)[1], 200)

    def test_renter_already_booked_also_gets_the_404(self):
        token = self.page(A)
        with patch.dict(os.environ, {"GROUPGATE_ENABLED": "0"}):
            group_gate.reset_state()
            self.assertEqual(self.book(token, A)[1], 200)          # booked while the switch was off
        group_gate.reset_state()
        self.assertIn(A, group_gate.excluded_ids())
        self.assertEqual(self.public.render_share_page(token)[1], 404)
        body, status = self.book(token, A)
        self.assertEqual((status, body.get("error")), (404, "invalid_token"))

    def test_no_booking_exception_left_in_code(self):
        import db.share as share_db
        self.assertFalse(hasattr(share_db, "page_has_active_booking"))

    def test_m_page_views_and_book_closed_status_and_cancel_kept(self):
        from webapp import broker_page as m
        owner = [A]
        with patch.object(m.bp, "resolve_public", return_value="ok"), \
                patch.object(m.bp, "broker_id_for_slug", side_effect=lambda s: owner[0]), \
                patch.object(m.bp, "listing_on_page", return_value=True), \
                patch.object(m.bp, "stock_share_token", return_value="tok"), \
                patch.object(m.share, "handle_booking", return_value=({"ok": True}, 200)) as booking, \
                patch.object(m.share, "handle_booking_status", return_value=({"ok": True}, 200)), \
                patch.object(m.kho_public._rate, "hit", return_value=True):
            self.assertEqual(m.page_for("anh-a", "", {}, "rg2b")[0], 404)
            self.assertEqual(m.api_listings("anh-a", {}, "rg2b")[1], 404)
            self.assertEqual(m.api_areas("anh-a", {}, "rg2b")[1], 404)
            self.assertEqual(m.detail_for("anh-a/%s" % self.lid[A], "", {}, "rg2b")[0], 404)
            self.assertEqual(m.compare_for("anh-a", "", {"ids": "x,y"}, "rg2b")[0], 404)
            self.assertEqual(m.stock_action("anh-a", self.lid[A], "book", {}, "rg2b")[1], 404)
            self.assertEqual(m.shortlist_post("anh-a", {"ids": [self.lid[A]]}, "rg2b")[1], 404)
            self.assertEqual(m.stock_action("anh-a", self.lid[A], "booking-status", {}, "rg2b")[1], 200)
            booking.assert_not_called()
            owner[0] = B
            self.assertEqual(m.stock_action("anh-b", self.lid[B], "book", {}, "rg2b")[1], 200)
            booking.assert_called_once()


if __name__ == "__main__":
    unittest.main()
