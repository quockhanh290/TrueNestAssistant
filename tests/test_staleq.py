"""STALEQ 07/11: a late button press must not drop the action.

CallbackQuery.answer raising "Query is too old" is swallowed (one WARNING),
every other BadRequest still raises, and the real debrief handler still
records the rating when answer() fails that way.
Run:  BOT_DB_PATH=<tmp> python -m pytest tests/test_staleq.py -q
"""
import asyncio
import inspect
import logging
import os
import sys
import unittest
from unittest.mock import AsyncMock, MagicMock, patch

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from telegram import CallbackQuery  # noqa: E402
from telegram.error import BadRequest  # noqa: E402

from tgkit import tg_safe  # noqa: E402

OLD = "Query is too old and response timeout expired or query id is invalid"


def _run(coro):
    return asyncio.new_event_loop().run_until_complete(coro)


def _query(message):
    q = CallbackQuery(id="1", from_user=MagicMock(), chat_instance="c", data="rb:dv:1:h:l")
    return q


class SafeAnswerTests(unittest.TestCase):
    def setUp(self):
        self._orig = CallbackQuery.answer
        # start from the unpatched method whatever earlier tests installed
        while getattr(CallbackQuery.answer, "__wrapped__", None):
            CallbackQuery.answer = CallbackQuery.answer.__wrapped__
        self._base = CallbackQuery.answer

    def tearDown(self):
        CallbackQuery.answer = self._orig

    def _install_with(self, exc):
        CallbackQuery.answer = AsyncMock(side_effect=exc)
        tg_safe.install()

    def test_a_old_query_swallowed_with_warning(self):
        self._install_with(BadRequest(OLD))
        with self.assertLogs("tgkit.tg_safe", level="WARNING") as logs:
            self.assertIsNone(_run(_query(None).answer()))
        self.assertIn("rb:dv:1:h:l", logs.output[0])

    def test_a_invalid_id_case_insensitive(self):
        self._install_with(BadRequest("QUERY ID IS INVALID"))
        self.assertIsNone(_run(_query(None).answer()))

    def test_network_blip_on_the_ack_does_not_abort_the_action(self):
        """Staging 17/11: ConnectError on answerCallbackQuery made 'Bo qua, tim luon' fail with
        'Em gap truc trac'. The ack is only a spinner stop; a network blip must not drop the action."""
        from telegram.error import NetworkError, TimedOut
        for exc in (NetworkError("httpx.ConnectError: "), TimedOut("t")):
            self._install_with(exc)
            with self.assertLogs("tgkit.tg_safe", level="WARNING"):
                self.assertIsNone(_run(_query(None).answer()))
            CallbackQuery.answer = CallbackQuery.answer.__wrapped__

    def test_b_other_bad_request_raises(self):
        self._install_with(BadRequest("Message is not modified"))
        with self.assertRaises(BadRequest):
            _run(_query(None).answer())

    def test_b_other_error_raises(self):
        self._install_with(RuntimeError("boom"))
        with self.assertRaises(RuntimeError):
            _run(_query(None).answer())

    def test_idempotent(self):
        self._install_with(BadRequest(OLD))
        first = CallbackQuery.answer
        self.assertFalse(tg_safe.install())
        self.assertIs(CallbackQuery.answer, first)


class DebriefPathTests(unittest.TestCase):
    def test_c_rating_recorded_when_answer_is_too_old(self):
        from renter import feat_renter
        orig = CallbackQuery.answer
        try:
            while getattr(CallbackQuery.answer, "__wrapped__", None):
                CallbackQuery.answer = CallbackQuery.answer.__wrapped__
            CallbackQuery.answer = AsyncMock(side_effect=BadRequest(OLD))
            tg_safe.install()
            query = _query(None)
            update = MagicMock()
            update.callback_query = query
            update.effective_user.id = 7
            request = {"renter_telegram_id": 7}
            with patch.object(feat_renter.renter, "get_request", return_value=request), \
                 patch.object(feat_renter, "_lang", return_value="en"), \
                 patch.object(feat_renter.renter_debrief, "record",
                              return_value=({}, 200)) as record, \
                 patch.object(feat_renter, "_debrief_optional", return_value=("x", None)), \
                 patch.object(feat_renter, "_edit", new=AsyncMock()):
                _run(feat_renter.on_callback(update, MagicMock()))
            record.assert_called_once()
            self.assertEqual(record.call_args.args[3], "liked")
        finally:
            CallbackQuery.answer = orig


class InstalledAtStartupTests(unittest.TestCase):
    def test_d_both_startup_paths_install(self):
        import bot
        import renter_bot
        self.assertIn("tg_safe.install()", inspect.getsource(bot.main))
        self.assertIn("tg_safe.install()", inspect.getsource(renter_bot.main))
        # bot.main installs right before the Application is built
        src = inspect.getsource(bot.main)
        self.assertLess(src.index("tg_safe.install()"), src.index("builder.build()"))

    def test_d_renter_main_installs(self):
        from renter import feat_renter
        import renter_bot
        orig = CallbackQuery.answer
        try:
            while getattr(CallbackQuery.answer, "__wrapped__", None):
                CallbackQuery.answer = CallbackQuery.answer.__wrapped__
            fake = MagicMock()
            with patch.object(renter_bot, "load_token", return_value="1:abc"),                  patch.object(renter_bot, "_configure_logging"),                  patch.object(renter_bot, "_single_instance_lock", return_value=MagicMock()),                  patch.object(feat_renter, "build_application", return_value=fake):
                renter_bot.main({}, ROOT)
            self.assertTrue(getattr(CallbackQuery.answer, "_tg_safe_patched", False) is True)
        finally:
            CallbackQuery.answer = orig


if __name__ == "__main__":
    unittest.main()
