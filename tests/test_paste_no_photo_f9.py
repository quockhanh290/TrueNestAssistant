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
def test_cleanup_path_keeps_and_reports_the_dropped_oldest_post(h, path):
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
        # Owner popup 06/11: the kept notice names the post ("ảnh của căn <tên>").
        import re
        expected = re.compile(
            r"Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhất 1 "
            r"ảnh của căn [^,\n]+, em sẽ ghép vào và lưu tin ngay\. Bài được "
            r"giữ trong 3 ngày\. Nếu không đăng nữa anh bấm Huỷ bài này nhé\.\n"
            r"Em đã bỏ bài cũ nhất vì anh đang có quá 5 bài chờ ảnh\.")
        assert any(expected.match(m["text"] or "") for m in messages), messages
        assert any(m["chat_id"] == uid and expected.match(m["text"] or "")
                   for m in messages)

    asyncio.run(go())
