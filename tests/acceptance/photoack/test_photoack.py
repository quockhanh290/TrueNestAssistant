"""PHOTOACK acceptance tests (owner decision 5/11).

ACCEPTANCE FILE: Codex must not edit, rename, skip or xfail these tests; make
them pass by changing product code only. If a test looks wrong, stop and
report file:line and the reason.

Measured 5/11 on real Telegram: broker pastes text ("Em nhận text rồi! Đang
đợi ảnh..."), sends 1 photo, bot is silent 12-14 s before the summary card.
Owner decisions 5/11:
  1. First photo of a batch (single photo, first photo of an album, also a
     photo that follows a paste waiting for photos): within 2 s the bot sends
     ONE acknowledgement that mentions the photo and that it is being read.
     One per batch (an 8-photo album is not 8 messages).
  2. The 5 s collection window and the grouping of photos stay.
  3. The deliberate 1.0-1.5 s pause before reading is removed.
  4. The late "Sắp xong rồi ạ" / "Để em xem nào" messages are optional, but
     must not become a second acknowledgement of the same meaning.
  5. The late-photo / merge-question path is unchanged (control test).

Clock: virtual (photoack_harness.AckHarness). Times below are virtual seconds.
The AI reader is off (rule parser), so reading itself costs 0 virtual seconds.
"""
import asyncio

import pytest

import db
from intake import feat_intake
from intake.feat_intake import on_photo
from photoack_harness import AckHarness, P, fake_post

STRAY_QUESTION = "phải không anh"


@pytest.fixture
def h(monkeypatch, tmp_path):
    harness = AckHarness(monkeypatch, tmp_path)
    yield harness
    harness.close()


def run(coro):
    asyncio.run(coro)


async def forwarded_album(h, uid, photo_ids, marker, mg_id="ack-album"):
    chan = P.FakeChat(-100777, title="Kenh")
    for i, fid in enumerate(photo_ids):
        m = P.FakeMessage(h, P.FakeChat(uid), P.FakeUser(uid),
                          caption=fake_post(marker) if i == 0 else None,
                          photo_ids=[fid], media_group_id=mg_id,
                          forward_from_chat=chan)
        await on_photo(P.FakeUpdate(message=m), h.ctx(uid))
    await h.drain()


def test_paste_then_one_photo_is_acknowledged_within_2s(h):
    # Decision 1. Today nothing is sent between "Đang đợi ảnh" (t=0) and the
    # card (t=7.6 after a photo at t=1).
    async def go():
        uid = h.broker(7401)
        await h.text(uid, fake_post("ACKONE"))
        await h.advance(1.0)
        t_photo = h.t
        await h.photo(uid, "ack-p1")
        await h.run_quiet(40)
        acks = h.acks(uid, t_photo)
        assert acks, "no acknowledgement of the photo was sent"
        assert acks[0]["t"] - t_photo < 2.0, \
            f"first acknowledgement came after {acks[0]['t'] - t_photo:.1f}s"
        assert h.reader_calls, "the listing was never read"
        assert acks[0]["t"] <= h.reader_calls[0], \
            "acknowledgement came only after reading had started"
        cards = h.cards(uid, t_photo)
        assert len(cards) == 1, "summary card must still appear exactly once"
        assert cards[0]["t"] > acks[0]["t"]
    run(go())


def test_forwarded_album_of_three_gets_exactly_one_acknowledgement(h):
    # Decision 1: one acknowledgement per batch, not per photo.
    async def go():
        uid = h.broker(7402)
        await forwarded_album(h, uid, ["al-1", "al-2", "al-3"], "ACKALB")
        await h.run_quiet(40)
        acks = h.acks(uid)
        assert len(acks) == 1, f"expected 1 acknowledgement, got {len(acks)}"
        assert acks[0]["t"] < 2.0
        assert len(h.cards(uid)) == 1
        rows = h.listings_with(uid, "ACKALB")
        assert len(rows) == 1
        assert sorted(rows[0]["photo_file_ids"]) == ["al-1", "al-2", "al-3"]
    run(go())


def test_two_single_photos_3s_apart_one_acknowledgement_one_card(h):
    # Decisions 1 and 2: the second photo is inside the 5 s window, so it
    # joins the same batch: one acknowledgement, one card with 2 photos.
    async def go():
        uid = h.broker(7403)
        await h.text(uid, fake_post("ACKTWO"))
        await h.advance(1.0)
        t_first = h.t
        await h.photo(uid, "two-1")
        await h.advance(3.0)
        await h.photo(uid, "two-2")
        await h.run_quiet(40)
        acks = h.acks(uid, t_first)
        assert len(acks) == 1, f"expected 1 acknowledgement, got {len(acks)}"
        assert acks[0]["t"] - t_first < 2.0
        assert len(h.cards(uid, t_first)) == 1
        rows = h.listings_with(uid, "ACKTWO")
        assert len(rows) == 1
        assert sorted(rows[0]["photo_file_ids"]) == ["two-1", "two-2"]
    run(go())


def test_second_photo_is_stored_before_ack_can_wake_the_open_basket(h):
    # đổi theo PHOTOACK 5/11: the acknowledgement text is defined by
    # feat_intake._ack_photo_batch; waking at that await must keep both photos.
    async def go():
        uid = h.broker(7407)
        await h.text(uid, fake_post("ACKRACE"))
        basket = feat_intake._buffers[uid]
        basket["photos"].append("race-1")
        real_send = P.FakeBot.send_message
        fired = False

        async def send(bot, chat_id, text, *args, **kwargs):
            nonlocal fired
            if text.startswith("Đã nhận ảnh") and not fired:
                fired = True
                basket["deadline"] = h.clock.now - 1
                await P._REAL_FLUSH(uid, h.ctx(uid), basket)
            return await real_send(bot, chat_id, text, *args, **kwargs)

        h.mp.setattr(P.FakeBot, "send_message", send)
        await h.photo(uid, "race-2")
        await h.run_quiet(40)
        assert fired, "PHOTOACK send hook did not run"
        rows = h.listings_with(uid, "ACKRACE")
        assert len(rows) == 1
        assert sorted(rows[0]["photo_file_ids"]) == ["race-1", "race-2"]
    run(go())


def test_no_extra_pause_between_last_photo_and_card(h):
    # Decisions 2 and 3. The window still ends 5 s (+0.5 s poll slack) after
    # the last photo; reading starts then and the card follows at once.
    # Today the reader runs at +5.5 s and the card at +6.6 s (nap 1.0-1.5 s).
    async def go():
        uid = h.broker(7404)
        await h.text(uid, fake_post("ACKNAP"))
        await h.advance(1.0)
        t_photo = h.t
        await h.photo(uid, "nap-1")
        await h.run_quiet(40)
        assert h.reader_calls
        assert 4.9 <= h.reader_calls[0] - t_photo <= 5.6, \
            "the 5 s collection window must stay"
        cards = h.cards(uid, t_photo)
        assert len(cards) == 1
        gap = cards[0]["t"] - h.reader_calls[0]
        assert gap < 0.5, f"{gap:.2f}s pause between read and card"
        assert cards[0]["t"] - t_photo <= 5.8
    run(go())


def test_forwarded_album_card_follows_reading_without_pause(h):
    # Decision 3 on the album path (2 s album window, then read, then card).
    async def go():
        uid = h.broker(7405)
        await forwarded_album(h, uid, ["np-1", "np-2"], "ACKALBNAP")
        await h.run_quiet(40)
        assert h.reader_calls
        cards = h.cards(uid)
        assert len(cards) == 1
        gap = cards[0]["t"] - h.reader_calls[0]
        assert gap < 0.5, f"{gap:.2f}s pause between read and card"
    run(go())


def test_control_late_photo_after_saved_listing_still_asks_which_home(h):
    # Decision 5 (GREEN on main): a lone photo with no waiting paste, sent
    # after a listing was saved, gets the merge question within 2 s and no
    # acknowledgement; "yes" attaches it to that listing.
    async def go():
        uid = h.broker(7406)
        listing = h.saved_listing(uid)
        listing_id = listing["id"] if isinstance(listing, dict) else listing
        await h.advance(60.0)
        t_photo = h.t
        await h.photo(uid, "late-1")
        await h.advance(2.0)
        seen = h.msgs(uid, t_photo)
        questions = [m for m in seen if STRAY_QUESTION in (m["text"] or "")]
        assert len(questions) == 1
        assert questions[0]["t"] - t_photo < 2.0
        others = [m for m in seen
                  if m is not questions[0] and h.is_ack(m["text"])]
        assert not others, "no acknowledgement belongs on the late-photo path"
        yes = [d for _t, d in h.buttons(questions[0])
               if d.startswith("stray:yes")]
        assert yes
        await h.tap(uid, yes[0])
        await h.run_quiet(40)
        assert "late-1" in (db.get_listing(listing_id).get("photo_file_ids") or [])
    run(go())
