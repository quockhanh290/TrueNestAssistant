"""BRIDGELANE 27/11 — AI đọc câu trả lời thẻ không được đứng vòng lặp.

Đo ở tron 100 (bridge_load): bot.on_text -> feat_intake.handle_summary_card_supplement:494
-> db.understand_reply -> ... -> listing_ai._model_answer gọi model ĐỒNG BỘ trên luồng vòng lặp,
1,15-1,45 s mỗi lượt. Sửa: hai chỗ gọi understand_reply (dòng 494 và 5280) chạy qua
asyncio.to_thread. Vì understand_reply giờ chạy song song ở luồng phụ, chi phí của reply_ai
phải lưu riêng theo luồng (trước là biến toàn cục _LAST_COST_USD).
"""
import asyncio
import threading
import time
from types import SimpleNamespace

import pytest

import db
from core import config


@pytest.fixture
def ai_db(tmp_path, monkeypatch):
    path = str(tmp_path / "bridgelane_ai.sqlite")
    monkeypatch.setattr(config, "DB_PATH", path)
    monkeypatch.setenv("BOT_DB_PATH", path)
    db.init_db()
    yield path


def _slow_understand(seconds, result):
    def fake(*args, **kwargs):
        time.sleep(seconds)          # model call: blocks the thread it runs on
        return dict(result)
    return fake


async def _probe_while(task, other_at=0.2):
    """Max gap between loop ticks while `task` runs + latency of another broker's quick reply."""
    gaps, last = [], time.monotonic()
    other = {}

    async def other_broker():
        await asyncio.sleep(other_at)
        sent = time.monotonic()
        await asyncio.sleep(0)       # a cheap handler: one loop turn
        other["latency"] = time.monotonic() - sent

    o = asyncio.ensure_future(other_broker())
    while not task.done():
        await asyncio.sleep(0.02)
        now = time.monotonic()
        gaps.append(now - last)
        last = now
    await task
    await o
    return max(gaps), other["latency"]


def test_card_supplement_reply_does_not_stall_loop(ai_db, monkeypatch):
    """Dòng 494: AI chậm 2 s, người khác vẫn được trả lời < 0,5 s, vòng lặp không đứng > 0,5 s."""
    from intake import feat_intake
    monkeypatch.setattr(db, "understand_reply", _slow_understand(2.0, {"ok": False}))
    update = SimpleNamespace(effective_user=SimpleNamespace(id=7_271_001))

    async def main():
        t0 = time.monotonic()
        task = asyncio.ensure_future(
            feat_intake.handle_summary_card_supplement(update, SimpleNamespace(), 1, "thêm máy giặt"))
        gap, other = await _probe_while(task)
        return gap, other, time.monotonic() - t0, task.result()

    gap, other, total, res = asyncio.run(main())
    assert res is False
    assert total >= 1.9, total                      # the slow AI really ran
    assert other < 0.5, f"người khác chờ {other:.2f} s"
    assert gap < 0.5, f"vòng lặp đứng {gap:.2f} s"


def test_confirm_correction_reply_does_not_stall_loop(ai_db, monkeypatch):
    """Dòng 5280: cùng điều kiện ở đường sửa thẻ đang xác nhận."""
    from intake import feat_intake
    monkeypatch.setattr(db, "understand_reply",
                        _slow_understand(2.0, {"ok": True, "kind": "negative_price"}))
    monkeypatch.setattr(db, "get_listing", lambda lid: {"id": lid, "parsed": {}})
    monkeypatch.setattr(feat_intake, "get_pronoun", lambda uid: "anh")
    replies = []

    async def reply_text(text, **kw):
        replies.append(text)

    update = SimpleNamespace(effective_user=SimpleNamespace(id=7_271_002),
                             message=SimpleNamespace(reply_text=reply_text))
    ctx = SimpleNamespace(user_data={}, bot=None)

    async def main():
        task = asyncio.ensure_future(feat_intake._continue_confirm_correction(
            update, ctx, {"listing_id": 5}, "giá 12tr", 1))
        return await _probe_while(task)

    gap, other = asyncio.run(main())
    assert replies and "giá âm" in replies[0], replies   # reached the understand_reply branch
    assert other < 0.5, f"người khác chờ {other:.2f} s"
    assert gap < 0.5, f"vòng lặp đứng {gap:.2f} s"


def test_reply_ai_cost_is_per_thread(monkeypatch):
    """Hai môi giới gọi reply_ai chồng nhau ở hai luồng: mỗi luồng đọc đúng chi phí của chính nó."""
    from ai import ai_budget, reply_ai
    monkeypatch.setenv("ANTHROPIC_API_KEY", "fake-not-a-key")
    monkeypatch.setattr(ai_budget, "reserve", lambda kind: object())
    monkeypatch.setattr(ai_budget, "settle", lambda *a, **k: None)
    usage = {"A": (1_000_000, 0), "B": (0, 1_000_000)}       # A: 0.10 USD, B: 0.50 USD

    class Resp:
        def __init__(self, who):
            self.who = who

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

        def read(self):
            i, o = usage[self.who]
            import json
            return json.dumps({"usage": {"input_tokens": i, "output_tokens": o},
                               "content": [{"type": "text",
                                            "text": '{"intent":"supplement","fields":{}}'}]}).encode()

    def fake_urlopen(request, timeout=None):
        return Resp(threading.current_thread().name)

    monkeypatch.setattr(reply_ai.urllib.request, "urlopen", fake_urlopen)
    a_called, b_done = threading.Event(), threading.Event()
    seen = {}

    def run_a():
        reply_ai.call_model({}, "x")
        a_called.set()
        b_done.wait(5)                  # B's whole call lands between A's call and A's read
        seen["A"] = reply_ai.last_cost_usd()

    def run_b():
        a_called.wait(5)
        reply_ai.call_model({}, "y")
        seen["B"] = reply_ai.last_cost_usd()
        b_done.set()

    ta = threading.Thread(target=run_a, name="A")
    tb = threading.Thread(target=run_b, name="B")
    ta.start(); tb.start(); ta.join(10); tb.join(10)
    assert seen["A"] == pytest.approx(0.10), seen
    assert seen["B"] == pytest.approx(0.50), seen
