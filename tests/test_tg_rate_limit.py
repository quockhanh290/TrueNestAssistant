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

import tg_rate_limit  # noqa: E402


class Pacing(unittest.IsolatedAsyncioTestCase):
    async def _call(self, rl, endpoint, fn, chat_id=1):
        return await rl.process_request(fn, (), {}, endpoint, {"chat_id": chat_id}, None)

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
