"""AIEARLY 07/11 (owner popup): the AI starts reading a post while the 5 s
collect window runs, the final read reuses that answer, and the window no
longer ends 0.5 s late."""
import asyncio
import threading
import time

import pytest

from intake import feat_intake
from ai import listing_ai

POST = "Cho thuê căn hộ 2PN đường Võ Nguyên Giáp, giá 12tr/tháng, trống từ 15/11. LH 0900000000"


@pytest.fixture
def calls(monkeypatch):
    seen = []

    def fake(text, *, timeout=8):
        seen.append(text)
        time.sleep(0.2)
        return {"price_vnd": 12_000_000}

    listing_ai._CACHE.clear()
    listing_ai._INFLIGHT.clear()
    monkeypatch.setattr(listing_ai, "_call_model", fake)
    yield seen
    listing_ai._CACHE.clear()
    listing_ai._INFLIGHT.clear()


def test_read_after_prefetch_calls_the_model_once(calls):
    listing_ai.prefetch(POST)
    listing_ai.read_listing(POST, photo_count=3)
    assert calls == [POST]


def test_a_longer_text_is_read_again(calls):
    listing_ai.prefetch(POST)
    listing_ai.read_listing(POST + "\nCọc 1 tháng", photo_count=3)
    assert len(calls) == 2


def test_read_waits_for_a_prefetch_in_flight_instead_of_calling_twice(calls):
    t = threading.Thread(target=listing_ai.prefetch, args=(POST,))
    t.start()
    time.sleep(0.05)
    result = listing_ai.read_listing(POST, photo_count=3)
    t.join()
    assert calls == [POST]
    assert result["fields"]["price_vnd"] == 12_000_000
    assert listing_ai._INFLIGHT == {}


def test_prefetch_failure_does_not_raise(monkeypatch):
    listing_ai._CACHE.clear()

    def boom(text, *, timeout=8):
        raise RuntimeError("network")

    monkeypatch.setattr(listing_ai, "_call_model", boom)
    assert listing_ai.prefetch(POST) is None
    assert listing_ai._INFLIGHT == {}
    listing_ai._CACHE.clear()


def _run_prefetch(buf):
    async def go():
        feat_intake._maybe_prefetch_ai(buf)
        feat_intake._maybe_prefetch_ai(buf)   # same text again: no second start
        tasks = buf.get("_ai_prefetch_tasks", [])
        if tasks:
            await asyncio.gather(*tasks)
        return len(tasks)
    return asyncio.run(go())


def test_window_starts_one_early_read_per_text(calls, monkeypatch):
    monkeypatch.setenv("LISTING_AI", "1")
    monkeypatch.setenv("ANTHROPIC_API_KEY", "x")
    buf = {"texts": [POST], "photos": ["p1"]}
    assert _run_prefetch(buf) == 1
    assert calls == [POST]


def test_no_early_read_without_a_key_or_with_ai_off(calls, monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    assert _run_prefetch({"texts": [POST], "photos": []}) == 0
    monkeypatch.setenv("ANTHROPIC_API_KEY", "x")
    monkeypatch.setenv("LISTING_AI", "0")
    assert _run_prefetch({"texts": [POST], "photos": []}) == 0
    assert calls == []


def test_no_early_read_for_a_renter_request_or_photos_only(calls, monkeypatch):
    monkeypatch.setenv("LISTING_AI", "1")
    monkeypatch.setenv("ANTHROPIC_API_KEY", "x")
    monkeypatch.setattr(feat_intake.listing_parser, "intake_verdict",
                        lambda raw, photo_context=False: ("renter_request", ""))
    assert _run_prefetch({"texts": ["Cần thuê căn 2PN dưới 10tr"], "photos": []}) == 0
    assert _run_prefetch({"texts": [], "photos": ["p1"]}) == 0
    assert calls == []


def test_window_ends_right_after_the_deadline(monkeypatch):
    """The last sleep used to overshoot by 0.5 s."""
    uid = 424242
    slept = []
    buf = {"texts": [], "photos": ["p"], "deadline": time.time() + 0.3, "chat_id": 1}
    real_sleep = asyncio.sleep

    async def fake_sleep(secs):
        slept.append((secs, buf["deadline"] - time.time()))
        if buf["deadline"] - time.time() - secs <= 0:
            feat_intake._buffers.pop(uid, None)   # stop before processing
        await real_sleep(0)

    monkeypatch.setattr(feat_intake.asyncio, "sleep", fake_sleep)
    feat_intake._buffers[uid] = buf
    try:
        asyncio.run(feat_intake._flush_after_inner(uid, None, buf))
    finally:
        feat_intake._buffers.pop(uid, None)
    secs, wait = slept[-1]
    assert secs - wait <= 0.06, slept
