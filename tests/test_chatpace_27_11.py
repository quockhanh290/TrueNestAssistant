"""CHATPACE 27/11 (Khanh duyệt cổng): bot gửi ~1 tin/giây vào MỘT chat, có cho dồn ngắn.

Telegram (Bot FAQ "My bot is hitting limits"): trong một chat tránh quá 1 tin/giây; dồn ngắn được,
rồi sẽ gặp 429. Tài liệu không nói dồn được bao nhiêu, nên Telegram giả ở đây cho dồn FAKE_BURST=5
tin rồi nạp lại 1 tin/giây; vượt thì trả RetryAfter (429). Bộ giới hạn của bot phải chặt hơn mức đó.
Chỉ lời gọi TẠO TIN mới bị giới hạn theo chat; sửa tin, trả lời nút, tim, "đang gõ" không (tài liệu
không nói chúng bị tính) và nhóm đã có giới hạn 20 tin/phút riêng.
"""
import asyncio
import time

from telegram.error import RetryAfter

from tgkit import tg_rate_limit

FAKE_BURST = 5


class FakeTelegram:
    """Per-chat bucket: capacity FAKE_BURST, refills 1 message/second. Over it -> 429."""

    def __init__(self):
        self.level = {}
        self.last = {}
        self.n429 = 0
        self.sent = []

    def call(self, chat_id, tag, endpoint="sendMessage"):
        async def fn(*a, **k):
            now = time.monotonic()
            if endpoint.startswith("send") or endpoint.startswith("copy"):
                lvl = max(0.0, self.level.get(chat_id, 0.0) - (now - self.last.get(chat_id, now)))
                self.last[chat_id] = now
                if lvl + 1 > FAKE_BURST:
                    self.level[chat_id] = lvl
                    self.n429 += 1
                    raise RetryAfter(1)
                self.level[chat_id] = lvl + 1
            self.sent.append((tag, now))
            return True
        return fn


async def _send(rl, tg, chat_id, tag, endpoint="sendMessage"):
    return await rl.process_request(tg.call(chat_id, tag, endpoint), (), {}, endpoint,
                                    {"chat_id": chat_id}, None)


def _run(coro_factory):
    async def main():
        rl = tg_rate_limit.IntakeRateLimiter()
        await rl.initialize()
        tg = FakeTelegram()
        t0 = time.monotonic()
        await coro_factory(rl, tg)
        took = time.monotonic() - t0
        await rl.shutdown()
        return tg, took
    return asyncio.run(main())


def test_burst_of_10_messages_into_one_chat_gets_no_429_and_keeps_order():
    async def burst(rl, tg):
        await asyncio.gather(*[_send(rl, tg, 7_100_001, f"m{i}") for i in range(10)])

    tg, took = _run(burst)
    assert tg.n429 == 0, f"{tg.n429} lần 429"
    assert [t for t, _ in tg.sent] == [f"m{i}" for i in range(10)]
    gaps = [b - a for (_, a), (_, b) in zip(tg.sent, tg.sent[1:])]
    assert took >= 10 - tg_rate_limit.PER_CHAT_BURST - 0.5, took   # really paced ~1/s after the burst
    assert took < 12, took
    assert max(gaps) < 1.5, gaps


def test_other_chats_are_not_slowed_by_one_busy_chat():
    async def mixed(rl, tg):
        busy = [asyncio.ensure_future(_send(rl, tg, 7_100_002, f"b{i}")) for i in range(10)]
        await asyncio.sleep(0.05)
        t = time.monotonic()
        await asyncio.gather(*[_send(rl, tg, 7_200_000 + i, f"o{i}") for i in range(10)])
        mixed.other_took = time.monotonic() - t
        await asyncio.gather(*busy)

    tg, _ = _run(mixed)
    assert mixed.other_took < 0.5, mixed.other_took
    assert tg.n429 == 0


def test_edits_and_callback_answers_are_not_paced_per_chat():
    async def edits(rl, tg):
        t = time.monotonic()
        await asyncio.gather(*[_send(rl, tg, 7_100_003, f"e{i}", "editMessageText") for i in range(8)],
                             *[_send(rl, tg, 7_100_003, f"c{i}", "answerCallbackQuery") for i in range(4)])
        edits.took = time.monotonic() - t

    _run(edits)
    assert edits.took < 0.5, edits.took


def test_short_burst_up_to_cap_goes_at_once():
    async def few(rl, tg):
        t = time.monotonic()
        await asyncio.gather(*[_send(rl, tg, 7_100_004, f"f{i}")
                               for i in range(tg_rate_limit.PER_CHAT_BURST)])
        few.took = time.monotonic() - t

    _run(few)
    assert few.took < 0.3, few.took
