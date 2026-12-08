"""GROUPGATE follow-ups (Khanh 08/12): the refusal is always Vietnamese; greeting when a broker joins the test group.

Telegram is always faked. Run: python -m pytest tests/test_groupjoin_08_12.py -q --timeout=120
"""
import asyncio
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock

import test_groupgate_05_12 as GG   # noqa: E402  (module import: its own test classes are not collected twice)
from telegram.ext import ApplicationHandlerStop  # noqa: E402

from account import groupgate_text as gt  # noqa: E402
from core import group_gate  # noqa: E402


class RefusalIsVietnamese(GG.Base):
    def test_english_telegram_user_gets_the_vietnamese_refusal(self):
        for code in ("en", "de", None):
            with self.subTest(code=code):
                update, ctx = GG.fake_update(GG.A, lang=code), GG.fake_context("left")
                with self.assertRaises(ApplicationHandlerStop):
                    asyncio.run(group_gate.bot_gate(update, ctx))
                sent = ctx.bot.send_message.call_args.kwargs
                self.assertEqual(sent["text"], gt.TEXTS["BOT_REFUSE"]["vi"])
                group_gate.reset_state()

    def test_english_button_press_gets_the_vietnamese_popup(self):
        q = SimpleNamespace(answer=AsyncMock())
        user = SimpleNamespace(id=GG.A, language_code="en", is_bot=False)
        update = SimpleNamespace(message=None, edited_message=None, callback_query=q, inline_query=None,
                                 chosen_inline_result=None, effective_user=user, api_kwargs={})
        with self.assertRaises(ApplicationHandlerStop):
            asyncio.run(group_gate.bot_gate(update, GG.fake_context("left")))
        self.assertEqual(q.answer.call_args.args[0], gt.TEXTS["CALLBACK_REFUSE"]["vi"])


WELCOME_BANG = ("TrueNest đã mở cho bạn rồi ạ. Bạn bấm «Bắt đầu» để em hướng dẫn đăng căn đầu tiên nhé.")


def member_change(uid, old, new, chat=GG.GROUP, is_bot=False, new_is_member=None):
    return SimpleNamespace(chat_member=SimpleNamespace(
        chat=SimpleNamespace(id=chat, type="supergroup"),
        old_chat_member=SimpleNamespace(status=old, is_member=None, user=SimpleNamespace(id=uid, is_bot=is_bot)),
        new_chat_member=SimpleNamespace(status=new, is_member=new_is_member,
                                        user=SimpleNamespace(id=uid, is_bot=is_bot)),
        from_user=SimpleNamespace(id=uid)))


class JoinGreeting(GG.Base):
    def setUp(self):
        super().setUp()
        from core import config
        from unittest.mock import patch
        self._bu = patch.object(config, "BOT_USERNAME", "TrueNestTestBot")
        self._bu.start()

    def tearDown(self):
        self._bu.stop()
        super().tearDown()

    def test_chat_member_is_in_the_allowed_updates_the_bot_asks_for(self):
        from broker_clients import feat_guest_wire, feat_tg_business
        allowed = list(dict.fromkeys([str(t) for t in feat_guest_wire.ALLOWED_UPDATES]
                                     + feat_tg_business.allowed_updates()))   # the union bot.main() passes
        self.assertIn("chat_member", allowed)
        self.assertNotIn("message_reaction", allowed)

    def test_handler_is_registered_before_the_consent_gate_without_shadowing_anything(self):
        import bot
        from telegram.ext import Application, ChatMemberHandler
        app = Application.builder().token("123:abc").build()
        bot.install_group_gate(app)
        bot.install_flood_gate(app)
        bot.install_early_handlers(app)
        bot.install_consent_gate(app)
        found = [(g, h) for g, hs in app.handlers.items() for h in hs
                 if isinstance(h, ChatMemberHandler) and h.callback is group_gate.on_member_update]
        self.assertEqual(len(found), 1)
        group = found[0][0]
        self.assertLess(group, -3)                                  # the consent gate (-3) would stop a joiner
        self.assertEqual(len(app.handlers[group]), 2)               # guest mode + this one: different update types

    def test_joining_the_test_group_sends_one_message_with_the_start_button_and_clears_the_cache(self):
        with group_gate._lock:
            group_gate._cache[GG.A] = (False, self.now[0])           # «blocked» answer remembered a moment ago
        ctx = GG.fake_context()
        asyncio.run(group_gate.on_member_update(member_change(GG.A, "left", "member"), ctx))
        self.assertEqual(ctx.bot.send_message.call_count, 1)
        sent = ctx.bot.send_message.call_args.kwargs
        self.assertEqual(sent["chat_id"], GG.A)
        self.assertEqual(sent["text"], WELCOME_BANG)
        buttons = [b for row in sent["reply_markup"].inline_keyboard for b in row]
        self.assertEqual([b.text for b in buttons], ["Bắt đầu"])
        self.assertEqual(buttons[0].url, "https://t.me/TrueNestTestBot?start=moi")
        self.assertNotIn(GG.A, group_gate._cache)
        from db import group_status
        self.assertEqual(group_status.status_of(GG.A), "in")

    def test_pronoun_of_the_broker_is_used(self):
        db = GG.db
        db.get_or_create_broker(GG.A, "a", "A")
        db.update_broker(GG.A, pronoun="chị")
        ctx = GG.fake_context()
        asyncio.run(group_gate.on_member_update(member_change(GG.A, "kicked", "member"), ctx))
        self.assertEqual(ctx.bot.send_message.call_args.kwargs["text"],
                         "TrueNest đã mở cho chị rồi ạ. Chị bấm «Bắt đầu» để em hướng dẫn đăng căn đầu tiên nhé.")

    def test_restricted_member_counts_as_joined_only_when_still_a_member(self):
        ctx = GG.fake_context()
        asyncio.run(group_gate.on_member_update(member_change(GG.A, "left", "restricted", new_is_member=True), ctx))
        self.assertEqual(ctx.bot.send_message.call_count, 1)
        ctx = GG.fake_context()
        asyncio.run(group_gate.on_member_update(member_change(GG.A, "left", "restricted", new_is_member=False), ctx))
        ctx.bot.send_message.assert_not_called()

    def test_no_message_for_other_group_leaving_exempt_bots_and_staying_members(self):
        cases = {
            "other group": member_change(GG.A, "left", "member", chat=-100999),
            "leaving": member_change(GG.A, "member", "left"),
            "kicked": member_change(GG.A, "member", "kicked"),
            "already a member (promoted)": member_change(GG.A, "member", "administrator"),
            "admin account": member_change(GG.ADMIN, "left", "member"),
            "test account": member_change(GG.TESTER, "left", "member"),
            "a bot": member_change(GG.A, "left", "member", is_bot=True),
            "still outside": member_change(GG.A, "left", "kicked"),
        }
        for name, update in cases.items():
            with self.subTest(name):
                ctx = GG.fake_context()
                asyncio.run(group_gate.on_member_update(update, ctx))
                ctx.bot.send_message.assert_not_called()

    def test_no_group_id_set_sends_nothing(self):
        from unittest.mock import patch
        import os
        with patch.dict(os.environ, {"GROUPGATE_CHAT_ID": ""}):
            ctx = GG.fake_context()
            asyncio.run(group_gate.on_member_update(member_change(GG.A, "left", "member"), ctx))
            ctx.bot.send_message.assert_not_called()

    def test_a_send_error_is_only_logged(self):
        from telegram.error import Forbidden
        ctx = GG.fake_context()
        ctx.bot.send_message = AsyncMock(side_effect=Forbidden("bot can't initiate conversation with a user"))
        with self.assertLogs("groupgate", level="INFO") as logs:
            asyncio.run(group_gate.on_member_update(member_change(GG.A, "left", "member"), ctx))
        self.assertTrue(any("not delivered" in line for line in logs.output))
        from db import group_status
        self.assertEqual(group_status.status_of(GG.A), "in")        # the status was written before the send


if __name__ == "__main__":
    unittest.main()
