"""PHOTOACKN: the photo-first wait line must not state a wrong photo count.

Bug (17/11): broker sends a 3-photo album with no text; the first member
triggers the wait line, which said "Em nhận 1 ảnh rồi!" - wrong count, and it
cannot know the album size at 2 s. Fix: the line carries no count at all, so
it is true for 1 or N photos (keeps the <=2 s ack; no edit needed).
"""
import asyncio
import re

import pytest

import db
from intake import feat_intake
from intake.feat_intake import on_photo
from photoack_harness import AckHarness, P

COUNT = re.compile(r"(\d+)\s*ảnh")


@pytest.fixture
def h(monkeypatch, tmp_path):
    harness = AckHarness(monkeypatch, tmp_path)
    yield harness
    harness.close()


def _wait_lines(h, uid):
    return [m for m in h.msgs(uid) if "Đang đợi text" in (m["text"] or "")]


def _check_counts(h, uid, n_photos):
    lines = _wait_lines(h, uid)
    assert len(lines) == 1, "expected exactly one wait line"
    assert lines[0]["t"] < 2.0, "wait line must stay within 2 s"
    for m in h.msgs(uid):
        for c in COUNT.findall(m["text"] or ""):
            assert int(c) == n_photos, f"wrong photo count {c!r}: {m['text']!r}"


def test_album_of_three_without_text_wait_line_has_no_wrong_count(h):
    async def go():
        uid = h.broker(7501)
        for i in range(3):
            m = P.FakeMessage(h, P.FakeChat(uid), P.FakeUser(uid),
                              caption=None, photo_ids=[f"cnt-{i}"],
                              media_group_id="cnt-album")
            await on_photo(P.FakeUpdate(message=m), h.ctx(uid))
        await h.run_quiet(40)
        _check_counts(h, uid, 3)
    asyncio.run(go())


def test_single_photo_without_text_wait_line_count_is_right(h):
    async def go():
        uid = h.broker(7502)
        await h.photo(uid, "cnt-single")
        await h.run_quiet(40)
        _check_counts(h, uid, 1)
    asyncio.run(go())
