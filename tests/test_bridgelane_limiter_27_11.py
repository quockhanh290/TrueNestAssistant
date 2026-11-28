"""BRIDGELANE (c) 27/11 — bộ giới hạn 30/s: trả lời/thẻ đi trước, bài gốc cầu đăng lại đi sau,
nhưng bài đăng lại không bị giữ quá LOW_MAX_WAIT (không đói mãi)."""
import asyncio
import time

import pytest

from intake.bridge_relay import suppress_relay
from tgkit import tg_rate_limit


def _limiter(rate=5, period=1.0):
    return tg_rate_limit.IntakeRateLimiter(overall_max_rate=rate, overall_time_period=period)


_chat_ids = iter(range(9_000_000, 9_999_999))


async def _send(rl, log, tag, low):
    """Each call goes to its own chat (re-posts and replies of different brokers): priority is
    between chats; inside one chat CHATPACE keeps first-come order."""
    async def fn(*a, **k):
        log.append((tag, time.monotonic()))
        return True
    data = {"chat_id": next(_chat_ids)}
    if low:
        with suppress_relay():
            return await rl.process_request(fn, (), {}, "sendMessage", data, None)
    return await rl.process_request(fn, (), {}, "sendMessage", data, None)


def test_reposts_are_marked_low_only_inside_suppress_relay():
    assert tg_rate_limit.is_low_priority() is False
    with suppress_relay():
        assert tg_rate_limit.is_low_priority() is True
    assert tg_rate_limit.is_low_priority() is False


def test_replies_go_before_queued_reposts():
    """10 bài đăng lại xếp trước, 3 câu trả lời tới sau 0,05 s: cả 3 câu trả lời chạy trước
    bài đăng lại thứ 6 (trần 5/s, nên không có ưu tiên thì chúng chờ sau cả 10)."""
    async def main():
        rl = _limiter(rate=5, period=1.0)
        await rl.initialize()
        log = []
        lows = [asyncio.ensure_future(_send(rl, log, f"L{i}", True)) for i in range(10)]
        await asyncio.sleep(0.05)
        highs = [asyncio.ensure_future(_send(rl, log, f"H{i}", False)) for i in range(3)]
        await asyncio.gather(*lows, *highs)
        await rl.shutdown()
        return [t for t, _ in log], rl

    order, rl = asyncio.run(main())
    pos = {t: i for i, t in enumerate(order)}
    assert max(pos[f"H{i}"] for i in range(3)) < 6, order
    assert sorted(order) == sorted([f"L{i}" for i in range(10)] + ["H0", "H1", "H2"])


def test_reposts_never_starve(monkeypatch):
    """Câu trả lời đến liên tục còn lâu hơn LOW_MAX_WAIT: bài đăng lại vẫn đi sau ≤ hạn + 1 lượt bộ đếm."""
    monkeypatch.setattr(tg_rate_limit, "LOW_MAX_WAIT", 0.5)

    async def main():
        rl = _limiter(rate=5, period=0.5)
        await rl.initialize()
        log, stop = [], []

        async def flood():
            i = 0
            while not stop:
                asyncio.ensure_future(_send(rl, log, f"H{i}", False))
                i += 1
                await asyncio.sleep(0.05)

        f = asyncio.ensure_future(flood())
        await asyncio.sleep(0.1)
        t0 = time.monotonic()
        await _send(rl, log, "LOW", True)
        waited = time.monotonic() - t0
        stop.append(1)
        await f
        await asyncio.sleep(0.3)
        await rl.shutdown()
        return waited

    waited = asyncio.run(main())
    assert waited < 3.0, waited          # bounded: 0.5 s hold + its turn in the 10/s queue


def test_normal_call_does_not_wait_for_reposts_when_idle():
    async def main():
        rl = _limiter(rate=30, period=1.0)
        await rl.initialize()
        log = []
        t0 = time.monotonic()
        await _send(rl, log, "H", False)
        await _send(rl, log, "L", True)
        await rl.shutdown()
        return time.monotonic() - t0, rl.high_waiting

    took, waiting = asyncio.run(main())
    assert took < 0.3, took
    assert waiting == 0
