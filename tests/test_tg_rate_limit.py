"""Telegram pacing (owner popup 07/11): real messages queue and retry after
RetryAfter; hearts and typing are dropped when there is no room, never retried.

Run: PYTHONUTF8=1 python -m pytest tests/test_tg_rate_limit.py -q -p no:cacheprovider
"""
import asyncio
import os
import sys
import time
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from telegram.error import RetryAfter  # noqa: E402

from tgkit import tg_rate_limit  # noqa: E402


class Pacing(unittest.IsolatedAsyncioTestCase):
    async def _call(self, rl, endpoint, fn, chat_id=1):
        return await rl.process_request(fn, (), {}, endpoint, {"chat_id": chat_id}, None)

    async def test_reaction_through_limiter_does_not_raise_on_ptb_22_8(self):
        """PTB 22.8 made allow_paid_broadcast a required argument of AIORateLimiter._run_request."""
        rl = tg_rate_limit.IntakeRateLimiter()

        async def heart():
            return True

        for data in ({"chat_id": 1}, {"chat_id": 1, "allow_paid_broadcast": True}):
            self.assertTrue(await rl.process_request(heart, (), {}, "setMessageReaction", data, None))

    async def test_real_message_retried_after_retry_after(self):
        rl = tg_rate_limit.IntakeRateLimiter()
        calls = []

        async def send():
            calls.append(time.monotonic())
            if len(calls) == 1:
                raise RetryAfter(0)
            return {"ok": True}

        self.assertEqual(await self._call(rl, "sendMessage", send), {"ok": True})
        self.assertEqual(len(calls), 2)

    async def test_real_message_gives_up_after_max_retries(self):
        rl = tg_rate_limit.IntakeRateLimiter()
        calls = []

        async def send():
            calls.append(1)
            raise RetryAfter(0)

        with self.assertRaises(RetryAfter):
            await self._call(rl, "sendMessage", send)
        self.assertEqual(len(calls), tg_rate_limit.MAX_RETRIES + 1)

    async def test_heart_dropped_when_no_room(self):
        rl = tg_rate_limit.IntakeRateLimiter(overall_max_rate=2, overall_time_period=60)
        sent = []

        async def real():
            sent.append("msg")
            return True

        async def heart():
            sent.append("heart")
            return True

        await self._call(rl, "sendMessage", real)
        await self._call(rl, "sendMessage", real)
        self.assertTrue(await self._call(rl, "setMessageReaction", heart))
        self.assertTrue(await self._call(rl, "sendChatAction", heart))
        self.assertEqual(sent, ["msg", "msg"])
        self.assertEqual(rl.dropped, 2)

    async def test_heart_sent_when_room_and_not_retried(self):
        rl = tg_rate_limit.IntakeRateLimiter()
        calls = []

        async def heart():
            calls.append(1)
            raise RetryAfter(0)

        self.assertTrue(await self._call(rl, "setMessageReaction", heart))
        self.assertEqual(len(calls), 1)

    async def test_real_messages_wait_instead_of_failing(self):
        rl = tg_rate_limit.IntakeRateLimiter(overall_max_rate=5, overall_time_period=0.5)
        done = []

        async def real():
            done.append(time.monotonic())
            return True

        t0 = time.monotonic()
        await asyncio.gather(*(self._call(rl, "sendMessage", real) for _ in range(10)))
        self.assertEqual(len(done), 10)
        self.assertGreater(max(done) - t0, 0.3)   # the second five waited


class Wiring(unittest.TestCase):
    def test_bot_builder_uses_the_limiter(self):
        src = open(os.path.join(ROOT, "bot.py"), encoding="utf-8").read()
        self.assertIn("tg_rate_limit.IntakeRateLimiter()", src)


if __name__ == "__main__":
    unittest.main()


class SoftSignalReserve(unittest.IsolatedAsyncioTestCase):
    """CONCFIX (e): hearts/typing need >= SOFT_MIN_FREE free slots; real calls never dropped."""

    async def _call(self, rl, endpoint, fn):
        return await rl.process_request(fn, (), {}, endpoint, {"chat_id": 1}, None)

    async def _fill(self, rl, n):
        async def ok():
            return 1
        for i in range(n):   # distinct chats: fills the overall window without per-chat pacing
            await rl.process_request(ok, (), {}, "sendMessage", {"chat_id": 1000 + i}, None)

    async def test_soft_dropped_when_fewer_than_10_free(self):
        rl = tg_rate_limit.IntakeRateLimiter(overall_time_period=60)
        await self._fill(rl, 21)  # 9 free
        calls = []

        async def heart():
            calls.append(1)
        await self._call(rl, "setMessageReaction", heart)
        await self._call(rl, "sendChatAction", heart)
        self.assertEqual(calls, [])
        self.assertEqual(rl.dropped, 2)

    async def test_soft_sent_when_10_or_more_free(self):
        rl = tg_rate_limit.IntakeRateLimiter(overall_time_period=60)
        await self._fill(rl, 15)
        calls = []

        async def heart():
            calls.append(1)
        await self._call(rl, "setMessageReaction", heart)
        self.assertEqual(calls, [1])

    async def test_real_message_still_sent_when_full(self):
        rl = tg_rate_limit.IntakeRateLimiter(overall_time_period=60)
        await self._fill(rl, 29)
        got = []

        async def real():
            got.append(1)
            return "x"
        self.assertEqual(await self._call(rl, "sendMessage", real), "x")

    async def test_mutation_without_threshold_goes_red(self):
        old = tg_rate_limit.SOFT_MIN_FREE
        tg_rate_limit.SOFT_MIN_FREE = 1
        try:
            rl = tg_rate_limit.IntakeRateLimiter(overall_time_period=60)
            await self._fill(rl, 21)
            calls = []

            async def heart():
                calls.append(1)
            await self._call(rl, "setMessageReaction", heart)
            self.assertEqual(calls, [1])  # threshold removed -> sent: the test above would fail
        finally:
            tg_rate_limit.SOFT_MIN_FREE = old

    def test_no_soft_call_bypasses_common_function(self):
        import re
        pat = re.compile(r"\.set_reaction\(|\.send_action\(|send_chat_action\(|set_message_reaction\(")
        allowed = {"core/utils.py"}
        bad = []
        import _layout
        for fn in [os.path.relpath(str(p), ROOT).replace(os.sep, "/") for p in _layout.root_py(ROOT)]:
            if fn.endswith(".py") and fn not in allowed:
                for i, line in enumerate(open(os.path.join(ROOT, fn), encoding="utf-8"), 1):
                    if pat.search(line) and not line.lstrip().startswith("#"):
                        bad.append(f"{fn}:{i}")
        # ChatRef.send_action wrapper lives in utils.py; webapp/ has none
        self.assertEqual(bad, [])
