"""NETFAIL acceptance tests (owner decision 5/11, measured on real Telegram
5/11 09:59: ConnectTimeout in send_chat_action killed _flush_after, the broker's
post vanished silently; the "Đã nhận ảnh" ack was sent twice for one batch).

ACCEPTANCE FILE: do not edit, skip or xfail; change product code only.
Run from the repo root:
  python -m pytest .coord/netfail/tests/test_netfail.py -q
Checks are on meaning; only the prefix "Đã nhận ảnh" is matched literally.
"""
import asyncio
import os
import sys

import pytest
import telegram.error

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tests", "acceptance", "photoack"))

from intake import feat_intake  # noqa: E402
from ai import listing_ai  # noqa: E402
from photoack_harness import AckHarness, P, fake_post  # noqa: E402

ACK = "Đã nhận ảnh"


@pytest.fixture
def h(monkeypatch, tmp_path):
    harness = AckHarness(monkeypatch, tmp_path)
    yield harness
    harness.close()


def run(coro):
    asyncio.run(coro)


def not_ack(h, uid, since_t):
    return [m for m in h.msgs(uid, since_t)
            if not (m["text"] or "").startswith(ACK)]


def is_card(h, m):
    return any((d or "").startswith("cfm:save") for _t, d in h.buttons(m))


def kept_somewhere(h, uid, needle):
    """The needle (post text or photo id) is still held: a listing row or any
    non-listing table (kept post / paste draft)."""
    return bool(h.listings_with(uid, needle)) or h.is_kept(needle)


async def paste_and_photo(h, uid, marker, photo_id):
    await h.text(uid, fake_post(marker))
    await h.advance(1.0)
    t = h.t
    await h.photo(uid, photo_id)
    return t


# ---------------------------------------------------------------- N1
@pytest.mark.parametrize("exc", [
    telegram.error.TimedOut("Timed out"),
    telegram.error.NetworkError("httpx.ConnectTimeout"),
], ids=["TimedOut", "NetworkError"])
def test_n1_failing_typing_indicator_does_not_lose_the_post(h, monkeypatch, exc):
    # RED on main: send_chat_action (feat_intake.py:1658) is un-guarded, the
    # exception escapes _process_buffer and kills _flush_after after the
    # basket was popped: no card, no listing row.
    async def go():
        async def boom(self, *_a, **_k):
            raise exc
        monkeypatch.setattr(P.FakeBot, "send_chat_action", boom)
        uid = h.broker(7601)
        t = await paste_and_photo(h, uid, "NFONE", "n1-photo")
        await h.run_quiet(40)
        cards = [m for m in h.msgs(uid, t) if is_card(h, m)]
        assert len(cards) == 1, "summary card did not arrive"
        rows = h.listings_with(uid, "NFONE")
        assert len(rows) == 1
        assert "n1-photo" in rows[0]["photo_file_ids"]
    run(go())


def test_n1_failing_hint_does_not_break_processing(h, monkeypatch):
    # RED on main: maybe_send_hint_to_chat (feat_intake.py:1657) is un-guarded
    # and runs when the buffer carries no photo_ack_sent flag.
    async def go():
        async def boom(*_a, **_k):
            raise telegram.error.NetworkError("httpx.ConnectTimeout")
        monkeypatch.setattr(feat_intake, "maybe_send_hint_to_chat", boom)
        uid = h.broker(7602)
        buf = {"texts": [fake_post("NFHINT")], "photos": ["n1h-photo"],
               "deadline": h.clock.now, "chat_id": uid}
        await feat_intake._process_buffer(uid, buf, h.ctx(uid))
        await h.run_quiet(40)
        rows = h.listings_with(uid, "NFHINT")
        assert len(rows) == 1
        assert "n1h-photo" in rows[0]["photo_file_ids"]
        assert [m for m in h.msgs(uid) if is_card(h, m)], "no summary card"
    run(go())


# ---------------------------------------------------------------- N2
def test_n2_card_send_times_out_once_then_card_arrives_once(h, monkeypatch):
    # RED on main: the first send of the card raises TimedOut, nothing
    # retries, the card never reaches the broker.
    async def go():
        real = P.FakeBot.send_message
        state = {"failed": 0}

        async def flaky(bot, chat_id, text, reply_markup=None, **kw):
            has_card_button = any(
                (b.callback_data or "").startswith("cfm:save")
                for row in getattr(reply_markup, "inline_keyboard", []) or []
                for b in row)
            if has_card_button and not state["failed"]:
                state["failed"] = 1
                raise telegram.error.TimedOut("Timed out")
            return await real(bot, chat_id, text, reply_markup=reply_markup, **kw)

        monkeypatch.setattr(P.FakeBot, "send_message", flaky)
        uid = h.broker(7603)
        t = await paste_and_photo(h, uid, "NFTWO", "n2-photo")
        await h.run_quiet(60)
        assert state["failed"] == 1, "the failure was never injected"
        cards = [m for m in h.msgs(uid, t) if is_card(h, m)]
        assert len(cards) == 1, f"expected exactly one card, got {len(cards)}"
        rows = h.listings_with(uid, "NFTWO")
        assert len(rows) == 1, "retry must not create a second listing"
        assert "n2-photo" in rows[0]["photo_file_ids"]
    run(go())


# ---------------------------------------------------------------- N3
def test_n3_unexpected_error_keeps_the_post_and_tells_broker_once(h, monkeypatch):
    # RED on main: RuntimeError in the reader escapes _process_buffer, the
    # _flush_after task dies ("Task exception was never retrieved"), the basket
    # was already popped: text and photo gone, broker told nothing.
    async def go():
        tasks = []
        real_create = asyncio.create_task

        def spy(coro, *a, **k):
            task = real_create(coro, *a, **k)
            if getattr(coro, "__name__", "") == "_flush_after":
                tasks.append(task)
            return task

        monkeypatch.setattr(asyncio, "create_task", spy)

        def broken(*_a, **_k):
            raise RuntimeError("reader exploded")
        monkeypatch.setattr(listing_ai, "read_listing", broken)

        uid = h.broker(7604)
        t = await paste_and_photo(h, uid, "NFTHREE", "n3-photo")
        await h.run_quiet(60)

        assert tasks, "no _flush_after task was observed"
        for task in tasks:
            assert task.done()
            assert task.cancelled() or task.exception() is None, \
                f"flush task died with {task.exception()!r}"
        assert kept_somewhere(h, uid, "NFTHREE"), "post text was lost"
        assert kept_somewhere(h, uid, "n3-photo"), "photo was lost"
        told = not_ack(h, uid, t)
        assert len(told) == 1, f"expected one error notice, got {len(told)}"
        assert not is_card(h, told[0])
        assert feat_intake._buffers.get(uid) is None, "basket left in RAM"
    run(go())


# ---------------------------------------------------------------- N4
def test_n4_single_photo_then_album_in_one_window_one_ack(h):
    # RED on main: the single photo acks on the basket, then the album entry
    # has its own flag and acks again (feat_intake.py:4034-4049).
    async def go():
        uid = h.broker(7605)
        await h.text(uid, fake_post("NFFOUR"))
        await h.advance(1.0)
        t = h.t
        await h.photo(uid, "n4-single")
        await h.advance(1.0)
        await h.album(uid, ["n4-a1", "n4-a2"], mg_id="n4-album")
        await h.run_quiet(60)
        acks = [m for m in h.msgs(uid, t) if (m["text"] or "").startswith(ACK)]
        assert len(acks) == 1, f"expected 1 ack for the batch, got {len(acks)}"
        rows = h.listings_with(uid, "NFFOUR")
        assert len(rows) == 1
        assert {"n4-single", "n4-a1", "n4-a2"} <= set(rows[0]["photo_file_ids"])
    run(go())


def test_n4_control_two_batches_beyond_the_window_one_ack_each(h):
    # Expected GREEN on main: separate batches keep their own ack.
    async def go():
        uid = h.broker(7606)
        t = await paste_and_photo(h, uid, "NFFIVEA", "n4c-1")
        await h.run_quiet(60)
        await h.advance(30.0)
        await paste_and_photo(h, uid, "NFFIVEB", "n4c-2")
        await h.run_quiet(60)
        acks = [m for m in h.msgs(uid, t) if (m["text"] or "").startswith(ACK)]
        assert len(acks) == 2, f"expected 1 ack per batch (2), got {len(acks)}"
    run(go())
