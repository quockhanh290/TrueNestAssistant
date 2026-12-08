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


if __name__ == "__main__":
    unittest.main()
