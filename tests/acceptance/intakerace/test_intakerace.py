"""INTAKERACE acceptance tests (gate round 0, rules G1, G10).

ACCEPTANCE FILE (rule R21): written by the gate. Codex must not edit, rename,
skip or xfail anything in this folder; make the tests pass in product code.
If a test looks wrong, stop and report file:line and the reason.

Sources (rule R8):
  findings = .coord/intakerace/findings.md (5 real bugs from the RID50 trial,
             5/11 22:18-23:15 Calgary; owner decisions 5/11 for bugs 2 and 3)
  spec     = .coord/intakerace/spec.md
Older decisions that still hold (R10): LATEPHOTO 5/11 (a photo within
LATE_PHOTO_AUTO_WINDOW of a paste belongs to it), PASTE-NOPHOTO 21/10 (no photo,
no listing row; a text-only post is kept), PHOTOACK 5/11 (photo ack <= 2 s).

Timing is production timing on one fake clock (race_harness.py): the text
basket closes 5 s after the last text, a manual album is handled 2 s after its
last photo. Tests assert meaning (rows, photos, buttons, keywords), not
sentences (G10).

Run: python -m pytest -q -p no:cacheprovider tests/acceptance/intakerace
"""
import asyncio
import datetime as dt
import math
import re

import pytest

import db
from db import vntime
from db.paste_drafts import LATE_PHOTO_AUTO_WINDOW
from race_harness import (ASK_PICK_WORDS, KEPT_WORDS, PHOTO_ACK_WORDS,
                          WAITING_PHOTO_WORDS, RaceHarness)

HOUR = 3600
# Invented posts, complete enough to reach the summary card without the AI.
POST_A = ("Cho thuê căn 2PN Sơn Trà 12tr/tháng, tòa RACEA, 2WC, cọc 1 tháng, "
          "thuê tối thiểu 6 tháng, nội thất đầy đủ, liên hệ 0905123456")
POST_B = ("Cho thuê căn 3PN Hải Châu 18tr/tháng, tòa RACEB, 2WC, cọc 1 tháng, "
          "thuê tối thiểu 6 tháng, nội thất đầy đủ, liên hệ 0905123457")
# Refused today as "chưa đủ dấu hiệu bất động sản" (bot.on_text step 5).
MOTORBIKE = ("Cho thuê xe máy Vision giá 150k/ngày, giao xe tận nơi, "
             "liên hệ 0905123456")
REFUSAL_WINDOW = 15     # owner 5/11, findings bug 3
# Queue sentence when a second post waits behind an open card
# (feat_intake._process_buffer: "Em đã lưu nháp tin này rồi ... xác nhận tin trước").
QUEUED_WORDS = "xác nhận tin trước"
MERGE = "paste:merge:"       # spec section 2: "Ghép" reuses the kept-post merge handler
NO_MERGE = "paste:nomerge:"  # spec section 2: new "Không" button


@pytest.fixture
def h(monkeypatch, tmp_path):
    harness = RaceHarness(monkeypatch, tmp_path)
    yield harness
    harness.close()


def run(coro):  # kept for reading; tests call h.run
    asyncio.run(coro)


# ---------------------------------------------------------------- set-ups
async def open_card(h, uid):
    """Post A sent as a captioned photo: its summary card waits for confirmation."""
    await h.photo_with_caption(uid, "cardA", POST_A)
    await h.run_out(10)
    cfm = h.ctx(uid).user_data.get("confirming") or {}
    assert cfm.get("listing_id"), h.shape(uid)
    return cfm["listing_id"]


async def keep_text(h, uid, post=POST_A):
    """A text-only post, kept after its 5 s window (PASTE-NOPHOTO)."""
    await h.text(uid, post)
    await h.run_out(10)
    rows = [r for r in h.kept(uid) if (r.get("raw_text") or "").strip() == post]
    assert len(rows) == 1, h.shape(uid)
    return rows[0]


async def keep_photo_only(h, uid, file_id="old1"):
    """A photo-only post, kept after its window."""
    await h.photo(uid, file_id)
    await h.run_out(10)
    rows = [r for r in h.kept(uid) if r.get("photo_file_ids") == [file_id]
            and not (r.get("raw_text") or "").strip()]
    assert len(rows) == 1, h.shape(uid)
    return rows[0]


def photos_of(h, uid, phrase):
    rows = h.listing_with(uid, phrase)
    assert len(rows) == 1, f"want one listing with {phrase}: {h.shape(uid)}"
    return rows[0]["photo_file_ids"]


# ============================================================ bug 1
# Text basket closes while a manual album is still collecting.
def test_text_then_album_racing_the_basket_with_open_card_makes_one_listing(h):
    # findings bug 1: card open; text, album from 3.5 s, last photo 4.5 s.
    async def go():
        uid = h.broker(7301)
        card_id = await open_card(h, uid)
        mark = len(h.outbox)
        await h.text(uid, POST_B)
        await h.advance(3.5)
        await h.album(uid, [f"b{i}" for i in range(6)], spread=1.0)
        await h.run_out(15)
        assert photos_of(h, uid, "RACEB") == [f"b{i}" for i in range(6)], h.shape(uid)
        assert not h.any_text_has(uid, mark, KEPT_WORDS)
        assert not h.any_text_has(uid, mark, ASK_PICK_WORDS)
        assert h.kept(uid) == [], h.shape(uid)
        assert db.get_listing(card_id)["photo_file_ids"] == ["cardA"]
    h.run(go())


def test_text_then_album_racing_the_basket_without_card_says_nothing_about_keeping(h):
    # findings bug 1, no-card variant: the listing is right today, but the
    # broker is told "giữ bài, gửi ít nhất 1 ảnh" although the photos came.
    async def go():
        uid = h.broker(7302)
        mark = len(h.outbox)
        await h.text(uid, POST_B)
        await h.advance(3.5)
        await h.album(uid, [f"f{i}" for i in range(6)], spread=1.0)
        await h.run_out(15)
        assert photos_of(h, uid, "RACEB") == [f"f{i}" for i in range(6)], h.shape(uid)
        assert not h.any_text_has(uid, mark, KEPT_WORDS)
        assert h.kept(uid) == [], h.shape(uid)
    h.run(go())


def test_album_inside_the_basket_window_with_open_card_still_queues_one_listing(h):
    # control (green today): album done before the basket closes.
    async def go():
        uid = h.broker(7303)
        card_id = await open_card(h, uid)
        mark = len(h.outbox)
        await h.text(uid, POST_B)
        await h.advance(1.0)
        await h.album(uid, [f"k{i}" for i in range(6)], spread=1.0)
        await h.run_out(15)
        assert photos_of(h, uid, "RACEB") == [f"k{i}" for i in range(6)]
        assert h.any_text_has(uid, mark, QUEUED_WORDS)
        assert not h.any_text_has(uid, mark, KEPT_WORDS)
        assert db.get_listing(card_id)["photo_file_ids"] == ["cardA"]
    h.run(go())


def test_album_after_the_basket_closed_completes_the_kept_post(h):
    # control (green today): album starts after the basket already closed,
    # so the post is kept first and the album completes it.
    async def go():
        uid = h.broker(7304)
        await h.text(uid, POST_B)
        await h.advance(7.0)
        assert len(h.kept(uid)) == 1, h.shape(uid)
        await h.album(uid, [f"m{i}" for i in range(4)], spread=0.6)
        await h.run_out(15)
        assert photos_of(h, uid, "RACEB") == [f"m{i}" for i in range(4)]
        assert h.kept(uid) == []
    h.run(go())


# ============================================================ bug 2
# A photo-only post of any age completes the next text (route_text).
def _vn_hhmm(ts):
    return dt.datetime.fromtimestamp(ts, vntime.VN_TZ).strftime("%H:%M")


def _clock_at_vn_quarter_past_one(h):
    """Move the clock so Vietnam reads 01:15 tomorrow: Calgary and UTC are
    still on the previous date (rule R12)."""
    now = dt.datetime.fromtimestamp(h.now() + h.t0, vntime.VN_TZ)
    target = (now + dt.timedelta(days=1)).replace(hour=1, minute=15, second=0,
                                                   microsecond=0)
    h.set_clock(target.timestamp())


def test_old_photo_only_post_is_not_merged_silently_with_new_text(h):
    # findings bug 2, owner 5/11: older than LATE_PHOTO_AUTO_WINDOW -> ask.
    async def go():
        uid = h.broker(7311)
        _clock_at_vn_quarter_past_one(h)
        photo_row = await keep_photo_only(h, uid)
        h.move_clock(2 * HOUR)
        mark = len(h.outbox)
        await h.text(uid, POST_B)
        await h.run_out(10)
        assert h.listing_with(uid, "RACEB") == [], h.shape(uid)
        data = h.data_since(uid, mark)
        assert any(d.startswith(MERGE) for d in data), data
        assert any(d.startswith(NO_MERGE) for d in data), data
        ask = [t for t in h.texts_since(uid, mark) if _vn_hhmm(photo_row["created_at"]) in t]
        assert ask, (h.texts_since(uid, mark), _vn_hhmm(photo_row["created_at"]))
        assert db.get_paste_draft(photo_row["id"], broker_id=uid)["photo_file_ids"] == ["old1"]
    h.run(go())


async def _ask_old_photo(h, uid):
    photo_row = await keep_photo_only(h, uid)
    h.move_clock(2 * HOUR)
    mark = len(h.outbox)
    await h.text(uid, POST_B)
    await h.run_out(10)
    data = h.data_since(uid, mark)
    merge = [d for d in data if d.startswith(MERGE)]
    no = [d for d in data if d.startswith(NO_MERGE)]
    assert merge and no, data
    asks = [m for m in h.to(uid, mark)
            if any(d and d.startswith(MERGE) for _t, d in h.buttons(m))]
    assert len(asks) == 1, [m["text"] for m in asks]      # exactly ONE question
    return photo_row, merge[-1], no[-1]


def test_old_photo_question_no_keeps_text_waiting_and_old_photo_untouched(h):
    async def go():
        uid = h.broker(7312)
        photo_row, _merge, no = await _ask_old_photo(h, uid)
        tapped = len(h.outbox)
        await h.tap(uid, no)
        await h.run_out(5)
        assert h.listing_with(uid, "RACEB") == [], h.shape(uid)
        text_rows = [r for r in h.kept(uid) if "RACEB" in (r.get("raw_text") or "")]
        assert len(text_rows) == 1 and text_rows[0]["photo_file_ids"] == [], h.shape(uid)
        # spec section 2: "Không" turns the question into the kept notice with Hủy bài này
        assert "paste:cancel:" + text_rows[0]["id"] in h.data_since(uid, tapped),             h.data_since(uid, tapped)
        still = db.get_paste_draft(photo_row["id"], broker_id=uid)
        assert still and still["photo_file_ids"] == ["old1"], h.shape(uid)
    h.run(go())


def test_old_photo_question_merge_makes_the_listing_with_the_old_photo(h):
    async def go():
        uid = h.broker(7313)
        photo_row, merge, _no = await _ask_old_photo(h, uid)
        await h.tap(uid, merge)
        await h.run_out(5)
        assert photos_of(h, uid, "RACEB") == ["old1"], h.shape(uid)
        assert db.get_paste_draft(photo_row["id"], broker_id=uid) is None
        assert h.kept(uid) == [], h.shape(uid)
    h.run(go())


def test_old_photo_question_merge_tapped_twice_makes_one_listing(h):
    # rule R11: double tap.
    async def go():
        uid = h.broker(7314)
        _photo_row, merge, _no = await _ask_old_photo(h, uid)
        await h.tap(uid, merge)
        await h.tap(uid, merge)
        await h.run_out(5)
        assert len(h.listing_with(uid, "RACEB")) == 1, h.shape(uid)
    h.run(go())


def test_old_photo_question_buttons_do_nothing_for_another_broker(h):
    # rule R11: another broker's tap; ownership is checked by broker id.
    async def go():
        uid = h.broker(7315)
        other = h.broker(7316, phone="0905000000")
        photo_row, merge, no = await _ask_old_photo(h, uid)
        await h.tap(other, merge)
        await h.tap(other, no)
        await h.run_out(5)
        assert h.listing_with(uid, "RACEB") == []
        assert h.listings(other) == []
        assert db.get_paste_draft(photo_row["id"], broker_id=uid)["photo_file_ids"] == ["old1"]
    h.run(go())


def test_recent_photo_only_post_still_merges_with_text_at_once(h):
    # control (green today), owner 5/11: <= LATE_PHOTO_AUTO_WINDOW auto-joins.
    async def go():
        uid = h.broker(7317)
        await keep_photo_only(h, uid)
        h.move_clock(5 * 60)
        assert 5 * 60 <= LATE_PHOTO_AUTO_WINDOW
        mark = len(h.outbox)
        await h.text(uid, POST_B)
        await h.run_out(10)
        assert photos_of(h, uid, "RACEB") == ["old1"], h.shape(uid)
        assert not any(d.startswith(NO_MERGE) for d in h.data_since(uid, mark))
    h.run(go())


# ============================================================ bug 3
# Captionless photos right after a refused text stick to the newest kept post.
def test_album_right_after_refused_text_is_not_attached_anywhere(h):
    # findings bug 3, owner 5/11: <= 15 s after the refusal -> no join,
    # no listing, no extra message.
    async def go():
        uid = h.broker(7321)
        kept_a = await keep_text(h, uid)
        await h.advance(60)
        await h.text(uid, MOTORBIKE)
        await h.advance(3)
        mark = len(h.outbox)
        await h.album(uid, ["x1", "x2", "x3", "x4"], spread=0.5)
        await h.run_out(15)
        assert h.listings(uid) == [], h.shape(uid)
        row = db.get_paste_draft(kept_a["id"], broker_id=uid)
        assert row and row["photo_file_ids"] == [], h.shape(uid)
        assert h.texts_since(uid, mark) == []
    h.run(go())


def test_single_photo_right_after_refused_text_is_not_attached_anywhere(h):
    # findings bug 3: the owner rule says "ảnh không chú thích", album or not.
    async def go():
        uid = h.broker(7322)
        kept_a = await keep_text(h, uid)
        await h.advance(60)
        await h.text(uid, MOTORBIKE)
        await h.advance(5)
        mark = len(h.outbox)
        await h.photo(uid, "x9")
        await h.run_out(15)
        assert h.listings(uid) == [], h.shape(uid)
        assert db.get_paste_draft(kept_a["id"], broker_id=uid)["photo_file_ids"] == []
        assert h.texts_since(uid, mark) == []
    h.run(go())


def test_album_twenty_seconds_after_refused_text_takes_the_normal_path(h):
    # control (green today): outside the 15 s window the album completes the kept post.
    async def go():
        uid = h.broker(7323)
        await keep_text(h, uid)
        await h.advance(60)
        await h.text(uid, MOTORBIKE)
        await h.advance(20)
        await h.album(uid, ["y1", "y2", "y3", "y4"], spread=0.5)
        await h.run_out(15)
        assert photos_of(h, uid, "RACEA") == ["y1", "y2", "y3", "y4"], h.shape(uid)
    h.run(go())


def test_captioned_album_right_after_refused_text_is_its_own_post(h):
    # control (green today): only captionless photos are tied to the refusal.
    async def go():
        uid = h.broker(7324)
        await h.text(uid, MOTORBIKE)
        await h.advance(3)
        await h.album(uid, ["z1", "z2", "z3"], caption=POST_B, spread=0.5)
        await h.run_out(15)
        assert photos_of(h, uid, "RACEB") == ["z1", "z2", "z3"], h.shape(uid)
    h.run(go())


def test_refusal_window_belongs_to_the_refused_broker_only(h):
    # control (green today): another broker's refusal changes nothing for this one.
    async def go():
        uid = h.broker(7325)
        other = h.broker(7326, phone="0905000000")
        await keep_text(h, uid)
        await h.advance(60)
        await h.text(other, MOTORBIKE)
        await h.advance(3)
        await h.album(uid, ["w1", "w2"], spread=0.4)
        await h.run_out(15)
        assert photos_of(h, uid, "RACEA") == ["w1", "w2"], h.shape(uid)
    h.run(go())


# ============================================================ bug 4
# Captioned album while a card is open is treated as photos for the card.
def test_captioned_album_with_open_card_is_acknowledged_within_two_seconds(h):
    # findings bug 4: "Đã nhận ảnh…" <= 2 s after the first photo, then the
    # queue sentence; the photos never join the open card.
    async def go():
        uid = h.broker(7331)
        card_id = await open_card(h, uid)
        mark = len(h.outbox)
        await h.album(uid, [f"c{i}" for i in range(5)], caption=POST_B, spread=0.5)
        await h.advance(1.4)          # 1.9 s after the first photo
        early = h.texts_since(uid, mark)
        assert any(PHOTO_ACK_WORDS in t for t in early), early
        await h.run_out(15)
        texts = h.texts_since(uid, mark)
        ack_i = next(i for i, t in enumerate(texts) if PHOTO_ACK_WORDS in t)
        queued = [i for i, t in enumerate(texts) if QUEUED_WORDS in t]
        assert queued and queued[0] > ack_i, texts
        assert photos_of(h, uid, "RACEB") == [f"c{i}" for i in range(5)]
        assert db.get_listing(card_id)["photo_file_ids"] == ["cardA"]
    h.run(go())


def test_captionless_album_with_open_card_still_goes_into_the_card(h):
    # control (green today): no caption, card open, no basket -> card photos.
    async def go():
        uid = h.broker(7332)
        card_id = await open_card(h, uid)
        mark = len(h.outbox)
        await h.album(uid, ["e0", "e1", "e2"], spread=0.5)
        await h.run_out(15)
        assert db.get_listing(card_id)["photo_file_ids"] == ["cardA", "e0", "e1", "e2"]
        assert not h.any_text_has(uid, mark, ASK_PICK_WORDS)
        assert h.kept(uid) == []
    h.run(go())


# ============================================================ bug 5
# Album first, text while the album is still collecting.
def test_text_during_album_collection_gets_no_waiting_for_photo_line(h):
    # findings bug 5: text 1.3 s after the first photo.
    async def go():
        uid = h.broker(7341)
        mark = len(h.outbox)
        await h.album(uid, [f"d{i}" for i in range(6)], spread=1.0)
        await h.advance(0.3)
        await h.text(uid, POST_B)
        await h.run_out(15)
        assert not h.any_text_has(uid, mark, WAITING_PHOTO_WORDS), h.texts_since(uid, mark)
        assert photos_of(h, uid, "RACEB") == [f"d{i}" for i in range(6)]
    h.run(go())


async def _album_then_text(h, uid, letter):
    # RID50 run 2 (6/11): 6 photos over 0.5 s, the text 1.0 s after the first photo.
    await h.album(uid, [f"{letter}{i}" for i in range(6)], spread=0.5)
    await h.advance(0.5)
    await h.text(uid, POST_B)


def test_album_then_text_acknowledges_photos_within_two_seconds(h):
    # RID50 run 2: 7/7 album-then-text cases had no photo ack at all.
    async def go():
        uid = h.broker(7345)
        mark = len(h.outbox)
        await _album_then_text(h, uid, "g")
        await h.advance(0.9)                     # 1.9 s after the first photo
        assert h.any_text_has(uid, mark, PHOTO_ACK_WORDS), h.texts_since(uid, mark)
        await h.run_out(15)
        assert len(h.any_text_has(uid, mark, PHOTO_ACK_WORDS)) == 1, h.texts_since(uid, mark)
        assert not h.any_text_has(uid, mark, WAITING_PHOTO_WORDS)
        assert photos_of(h, uid, "RACEB") == [f"g{i}" for i in range(6)]
    h.run(go())


def test_album_then_text_after_a_recent_listing_still_acknowledges(h):
    # The trial account always had a listing from the last 2 hours; then the
    # photo path sends neither the ack nor the "waiting for text" line.
    async def go():
        uid = h.broker(7346)
        await open_card(h, uid)
        h.ctx(uid).user_data.pop("confirming", None)   # card left behind (/huy)
        mark = len(h.outbox)
        await _album_then_text(h, uid, "k")
        await h.advance(0.9)
        assert h.any_text_has(uid, mark, PHOTO_ACK_WORDS), h.texts_since(uid, mark)
        await h.run_out(15)
        assert photos_of(h, uid, "RACEB") == [f"k{i}" for i in range(6)], h.shape(uid)
    h.run(go())


def test_album_then_text_decides_two_seconds_after_the_text_not_five(h):
    # Owner 6/11: album done (2.5 s) and text in (1.0 s) -> decide at text + 2 s,
    # not album + 5 s (7.5 s). No run_out on purpose.
    async def go():
        uid = h.broker(7347)
        await _album_then_text(h, uid, "m")
        await h.advance(3.2)                     # 4.2 s after the first photo
        assert [r["photo_file_ids"] for r in h.listing_with(uid, "RACEB")] == \
            [[f"m{i}" for i in range(6)]], h.shape(uid)
    h.run(go())


def test_text_then_album_decides_two_seconds_after_the_album_not_five(h):
    # Owner popup 06/11 (RID50 run 3: cards at 11-13 s): text at 0, album
    # 1.0-1.5 s, album closes at 3.5 s -> decide at 5.5 s, not 8.5 s.
    async def go():
        uid = h.broker(7349)
        await h.text(uid, POST_B)
        await h.advance(1.0)
        await h.album(uid, [f"t{i}" for i in range(4)], spread=0.5)
        await h.advance(5.0)                     # 6.5 s after the text
        assert [r["photo_file_ids"] for r in h.listing_with(uid, "RACEB")] == \
            [[f"t{i}" for i in range(4)]], h.shape(uid)
    h.run(go())


def test_two_text_posts_in_a_row_keep_notice_names_and_quotes_the_first(h):
    # Button run 6/11 scenario 6 + owner popup: "Em đã giữ bài… ảnh của căn này"
    # did not say which post; it must name it and quote the broker's message.
    async def go():
        uid = h.broker(7348)
        mark = len(h.outbox)
        first = await h.text(uid, POST_A)
        await h.advance(1.0)
        await h.text(uid, POST_B)
        await h.run_out(10)
        rows = [r for r in h.kept(uid) if "RACEA" in (r.get("raw_text") or "")]
        assert len(rows) == 1, h.shape(uid)
        from db.paste_drafts import photo_target_label
        label = photo_target_label(rows[0])
        assert label, rows[0]
        kept = [m for m in h.to(uid, mark) if KEPT_WORDS in (m["text"] or "")]
        assert kept, h.texts_since(uid, mark)
        assert label in kept[0]["text"], (label, kept[0]["text"])
        assert kept[0]["reply_to"] == first.message_id, kept[0]
    h.run(go())


def test_text_with_no_album_collecting_still_says_waiting_for_photo(h):
    # control (green today): plain text, nothing collecting.
    async def go():
        uid = h.broker(7342)
        mark = len(h.outbox)
        await h.text(uid, POST_B)
        assert h.any_text_has(uid, mark, WAITING_PHOTO_WORDS), h.texts_since(uid, mark)
    h.run(go())


def test_another_brokers_album_does_not_silence_the_waiting_line(h):
    # control (green today): the album check is per broker.
    async def go():
        uid = h.broker(7343)
        other = h.broker(7344, phone="0905000000")
        await h.album(other, ["o1", "o2"], mg_id="other-album", spread=0.3)
        mark = len(h.outbox)
        await h.text(uid, POST_B)
        assert h.any_text_has(uid, mark, WAITING_PHOTO_WORDS), h.texts_since(uid, mark)
    h.run(go())


# ============================================================ album route log
# findings "Thêm": one log line per album naming its route (spec section 6).
def _route_lines(h, uid):
    pat = re.compile(rf"(^|\s)uid={uid}(\s|$)")
    return [line for line in h.log.lines
            if "album route" in line and pat.search(line)]


ROUTES = ["attach", "attach_recent", "ask", "confirm", "buffer"]
# FIX5 (owner 29/11): an album that would ask is first held quietly for 5 minutes; its one route
# line says so, and the question comes when the window ends.
LOGGED_ROUTE = {"ask": "quiet_hold"}


@pytest.mark.parametrize("route", ROUTES)
def test_each_album_logs_its_route_once(h, route):
    async def go():
        uid = h.broker(7350 + ROUTES.index(route))
        if route == "attach":
            await keep_text(h, uid)
        elif route == "attach_recent":
            # Khanh 20/11 + FIX5: attach_recent needs exactly ONE kept post still without a photo (the newest)
            first = await keep_text(h, uid)
            db.add_photos_to_draft(uid, first["id"], ["old-a"])
            await h.advance(60)
            await keep_text(h, uid, POST_B)
        elif route == "ask":
            kept_a = await keep_text(h, uid)
            kept_b = await keep_text(h, uid, POST_B)
            h.move_clock(LATE_PHOTO_AUTO_WINDOW + 60)
        elif route == "confirm":
            await open_card(h, uid)
        else:
            await h.text(uid, POST_B)
            await h.advance(1.0)
        mark = len(h.outbox)
        await h.album(uid, ["r1", "r2", "r3"], spread=0.4)
        await h.run_out(15)
        # the scenario really took that route (green today) ...
        if route == "attach":
            assert photos_of(h, uid, "RACEA") == ["r1", "r2", "r3"], h.shape(uid)
        elif route == "attach_recent":
            assert photos_of(h, uid, "RACEB") == ["r1", "r2", "r3"], h.shape(uid)
        elif route == "ask":
            # FIX5: held quietly, no question inside the 5-minute window ...
            assert not h.any_text_has(uid, mark, ASK_PICK_WORDS), h.texts_since(uid, mark)
            await h.expire_quiet_photos(uid)
            # ... then the question, listing both kept posts newest first, one pick button each
            asks = [m for m in h.to(uid, mark) if ASK_PICK_WORDS in (m["text"] or "")]
            assert len(asks) == 1, h.texts_since(uid, mark)
            picks = [d for _t, d in h.buttons(asks[0]) if (d or "").startswith("paste:pick:")]
            assert [d[len("paste:pick:"):].split(":ph:")[0] for d in picks] == [kept_b["id"], kept_a["id"]], picks
            holds = {d.split(":ph:")[1] for d in picks}
            assert len(holds) == 1, picks
            held = db.peek_held_photos(uid, "ph:" + holds.pop())
            assert held == ["r1", "r2", "r3"], held
            lines = [ln for ln in asks[0]["text"].splitlines()[1:] if ln[:1].isdigit()]
            assert [ln[:3] for ln in lines] == ["1. ", "2. "], asks[0]["text"]
        elif route == "confirm":
            assert photos_of(h, uid, "RACEA") == ["cardA", "r1", "r2", "r3"], h.shape(uid)
        else:
            assert photos_of(h, uid, "RACEB") == ["r1", "r2", "r3"], h.shape(uid)
        # ... and said so in exactly one log line (red today: no such line)
        lines = _route_lines(h, uid)
        assert len(lines) == 1, lines
        assert re.search(rf"route={LOGGED_ROUTE.get(route, route)}(\s|$)", lines[0]), lines
        assert re.search(r"photos=3(\s|$)", lines[0]), lines
    h.run(go())


def test_album_dropped_after_refusal_logs_rejected_window(h):
    async def go():
        uid = h.broker(7360)
        await keep_text(h, uid)
        await h.advance(60)
        await h.text(uid, MOTORBIKE)
        await h.advance(3)
        await h.album(uid, ["q1", "q2"], spread=0.4)
        await h.run_out(15)
        assert h.listings(uid) == [], h.shape(uid)   # red today (bug 3), before the log
        lines = _route_lines(h, uid)
        assert len(lines) == 1 and "route=rejected_window" in lines[0], lines
    h.run(go())


# ============================================================ owner decisions 5/11 (after round 0)
# spec.md, section "Owner decisions 5/11".
RENTER_REQUEST = ("Mình cần tìm thuê căn hộ 2PN ở Sơn Trà, giá khoảng 10tr/tháng, "
                  "ai có căn nhắn mình 0905123456")


def test_basket_held_for_album_decides_within_a_second_after_album_finishes(h):
    # decision 1: decide IMMEDIATELY when the album finishes (last photo + 2 s
    # quiet). A fix that waits another 5 s is red here. No run_out on purpose.
    async def go():
        uid = h.broker(7371)
        await open_card(h, uid)
        await h.text(uid, POST_B)
        await h.advance(3.5)
        await h.album(uid, [f"i{i}" for i in range(6)], spread=1.0)   # last photo at 4.5 s
        await h.advance(2.0 + 0.9)                                     # album done + 0.9 s
        assert [r["photo_file_ids"] for r in h.listing_with(uid, "RACEB")] == \
            [[f"i{i}" for i in range(6)]], h.shape(uid)
    h.run(go())


def test_valid_post_inside_refusal_window_clears_it(h):
    # decision 2 (control, green today): a valid rental text inside the 15 s
    # window clears it; the captionless album after it belongs to that text.
    async def go():
        uid = h.broker(7372)
        kept_a = await keep_text(h, uid)
        await h.advance(60)
        await h.text(uid, MOTORBIKE)
        await h.advance(3)
        await h.text(uid, POST_B)
        await h.advance(2)
        await h.album(uid, ["v1", "v2", "v3"], spread=0.5)    # 5-5.5 s after the refusal
        await h.run_out(15)
        assert photos_of(h, uid, "RACEB") == ["v1", "v2", "v3"], h.shape(uid)
        assert db.get_paste_draft(kept_a["id"], broker_id=uid)["photo_file_ids"] == []
    h.run(go())


def test_album_right_after_renter_request_is_dropped_like_a_refusal(h):
    # decision 3: the "tìm nhà" suggestion (send_renter_suggestion) counts as a
    # refused text for the 15 s photo window.
    async def go():
        uid = h.broker(7373)
        kept_a = await keep_text(h, uid)
        await h.advance(60)
        await h.text(uid, RENTER_REQUEST)
        assert h.listings(uid) == [] and len(h.kept(uid)) == 1, h.shape(uid)
        await h.advance(3)
        mark = len(h.outbox)
        await h.album(uid, ["u1", "u2", "u3"], spread=0.5)
        await h.run_out(15)
        assert h.listings(uid) == [], h.shape(uid)
        assert db.get_paste_draft(kept_a["id"], broker_id=uid)["photo_file_ids"] == []
        assert h.texts_since(uid, mark) == []
    h.run(go())


def time_now(h):
    return h.base + h.offset


def _set_vn(h, days_ahead, hour, minute):
    now = dt.datetime.fromtimestamp(time_now(h), vntime.VN_TZ)
    target = (now + dt.timedelta(days=days_ahead)).replace(
        hour=hour, minute=minute, second=0, microsecond=0)
    h.set_clock(target.timestamp())


def _ddmm(ts):
    return dt.datetime.fromtimestamp(ts, vntime.VN_TZ).strftime("%d/%m")


async def _old_photo_question_text(h, uid, hour, minute):
    _set_vn(h, 1, hour, minute)
    photo_row = await keep_photo_only(h, uid)
    h.move_clock(2 * HOUR)
    mark = len(h.outbox)
    await h.text(uid, POST_B)
    await h.run_out(10)
    asks = [m["text"] or "" for m in h.to(uid, mark)
            if any(d and d.startswith(MERGE) for _t, d in h.buttons(m))]
    assert len(asks) == 1, h.texts_since(uid, mark)
    return photo_row, asks[0]


def test_old_photo_from_an_earlier_vietnam_day_question_names_the_date(h):
    # decision 4: photo at 23:50 VN, text 2 h later (01:50 VN next day).
    async def go():
        uid = h.broker(7374)
        photo_row, ask = await _old_photo_question_text(h, uid, 23, 50)
        assert _vn_hhmm(photo_row["created_at"]) in ask, ask
        assert _ddmm(photo_row["created_at"]) in ask, ask
    h.run(go())


def test_old_photo_from_the_same_vietnam_day_question_has_no_date(h):
    # decision 4: photo at 01:15 VN, text at 03:15 VN the same day -> HH:MM only.
    async def go():
        uid = h.broker(7375)
        photo_row, ask = await _old_photo_question_text(h, uid, 1, 15)
        assert _vn_hhmm(photo_row["created_at"]) in ask, ask
        assert not re.search(r"\b\d{2}/\d{2}\b", ask), ask
    h.run(go())


# ============================================================ boundaries (spec sections 2, 3)
async def _refuse_at(h, uid):
    """Keep post A, then refuse a text at an integer clock time T; returns (A, T)."""
    kept_a = await keep_text(h, uid)
    t = float(int(time_now(h)) + 60)
    h.set_clock(t)
    await h.text(uid, MOTORBIKE)
    return kept_a, t


def test_single_photo_exactly_fifteen_seconds_after_refusal_is_dropped(h):
    async def go():
        uid = h.broker(7381)
        kept_a, t = await _refuse_at(h, uid)
        h.set_clock(t + REFUSAL_WINDOW)
        await h.photo(uid, "edge15")
        await h.run_out(15)
        assert h.listings(uid) == [], h.shape(uid)
        assert db.get_paste_draft(kept_a["id"], broker_id=uid)["photo_file_ids"] == []
    h.run(go())


def test_single_photo_just_past_fifteen_seconds_takes_the_normal_path(h):
    # control (green today)
    async def go():
        uid = h.broker(7382)
        _kept_a, t = await _refuse_at(h, uid)
        h.set_clock(t + REFUSAL_WINDOW + 0.1)
        await h.photo(uid, "edge151")
        await h.run_out(15)
        assert photos_of(h, uid, "RACEA") == ["edge151"], h.shape(uid)
    h.run(go())


def test_album_starting_at_fourteen_seconds_and_ending_after_fifteen_is_dropped(h):
    # spec section 3: the window is measured at the album's FIRST photo.
    async def go():
        uid = h.broker(7383)
        kept_a, t = await _refuse_at(h, uid)
        h.set_clock(t + 14)
        await h.album(uid, ["s1", "s2", "s3", "s4", "s5"], spread=2.0)   # last at 16 s
        await h.run_out(15)
        assert h.listings(uid) == [], h.shape(uid)
        assert db.get_paste_draft(kept_a["id"], broker_id=uid)["photo_file_ids"] == []
    h.run(go())


def test_photo_only_post_exactly_ten_minutes_old_still_auto_joins(h):
    # control (green today): <= LATE_PHOTO_AUTO_WINDOW auto-joins (spec section 2).
    async def go():
        uid = h.broker(7384)
        photo_row = await keep_photo_only(h, uid)
        h.set_clock(photo_row["created_at"] + LATE_PHOTO_AUTO_WINDOW)
        while time_now(h) - photo_row["created_at"] > LATE_PHOTO_AUTO_WINDOW:
            h.offset = math.nextafter(h.offset, -math.inf)
        assert time_now(h) - photo_row["created_at"] > LATE_PHOTO_AUTO_WINDOW - 1e-3
        assert time_now(h) - photo_row["created_at"] <= LATE_PHOTO_AUTO_WINDOW
        mark = len(h.outbox)
        await h.text(uid, POST_B)
        await h.run_out(10)
        assert photos_of(h, uid, "RACEB") == ["old1"], h.shape(uid)
        assert not any(d.startswith(NO_MERGE) for d in h.data_since(uid, mark))
    h.run(go())
