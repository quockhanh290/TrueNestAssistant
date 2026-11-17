"""Regression coverage for the cap notice during pending-step cleanup."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent / "acceptance" / "paste_no_photo"))
from pnp_harness import FakeUpdate, Harness, fake_post  # noqa: E402
import bot  # noqa: E402


@pytest.fixture
def h(monkeypatch, tmp_path):
    harness = Harness(monkeypatch, tmp_path)
    yield harness
    harness.close()


@pytest.mark.parametrize("path", ["start", "menu", "huy"])
def test_cleanup_path_asks_before_dropping_the_oldest_post(h, path):
    """F9: /start, menu and /huy must render the shared cap notice.

    Source: feat_intake.py:59-64, the broker-facing dropped-oldest template.
    """
    import asyncio

    async def go():
        uid = h.broker(7600 + (0 if path == "start" else 1 if path == "menu" else 2))
        for index in range(5):
            await h.text(uid, fake_post(f"PNPF9OLD{index}"))
            await h.settle(uid)
        await h.text(uid, fake_post("PNPF9NEW"))
        before = len(h.outbox)
        await h.command(uid, path)
        messages = [m for m in h.outbox[before:] if m["chat_id"] == uid]
        # V5c (Khanh 17/11): at the cap the cleanup path ASKS (it no longer drops the oldest silently).
        import re
        expected = re.compile(
            r"Anh đang có 5 bài chờ ảnh rồi nên em chưa giữ thêm được bài này: [^\n]+\n"
            r"Em bỏ bài cũ nhất \([^\n]+\) để giữ bài mới nhé\?")
        assert any(expected.match(m["text"] or "") for m in messages), messages
        assert any(m["chat_id"] == uid and expected.match(m["text"] or "")
                   for m in messages)

    asyncio.run(go())
