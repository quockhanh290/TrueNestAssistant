"""PASTE-NOPHOTO acceptance tests, bot side (gate round 0, rule G1).

ACCEPTANCE FILE (rule R21): Codex must not edit, rename, skip or xfail these
tests. Make them pass by changing product code only. If a test looks wrong,
stop and report file:line and the reason.

Sources (rule R8):
  spec   = _spec_paste_no_photo.md (worktree root copy of
           docs/design/paste-no-photo-2026-10-21.md)
  owner  = spec section 9 (owner popup 21/10), the lane brief, and owner
           decisions 23/10: sixth post drops the oldest with a plain notice;
           /huy keeps kept posts (only the cancel button deletes); expiry is
           told by one line in the morning digest; no mini app change.
  Owner 19/10 stays: no photo = no listing row.
Every test enters through the real handlers (see pnp_harness.py).
"""
from contextlib import closing
import asyncio

import pytest

from core import config
import db
from db.paste_drafts import LATE_PHOTO_AUTO_WINDOW
from pnp_harness import (DAY, HOUR, OLD_NO_PHOTO_TEXT, OLD_PROMISE,
                         STRAY_QUESTION, Harness, fake_post)



@pytest.fixture
def h(monkeypatch, tmp_path):
    harness = Harness(monkeypatch, tmp_path)
    yield harness
    harness.close()


def run(coro):
    asyncio.run(coro)


# ---------------------------------------------------------------- the paste itself
def test_paste_reply_no_longer_promises_a_listing_without_photo(h):
    # spec section 4 item 4; bot.py:876-878 says "không có ảnh cũng được".
    async def go():
        uid = h.broker(7101)
        await h.text(uid, fake_post("PNPPROMISE"))
        first = h.texts_to(uid)[0]
        assert OLD_PROMISE not in first
        # V4 (17/11): tin đầu là biên nhận ngắn, rồi chính tin đó được sửa thành câu đòi ảnh
        # (kiểm trong test_done_without_photo... và tests/test_broker_ux_walk_v4_v5.py).
        assert "Em nhận bài" in first
    run(go())


def test_done_without_photo_keeps_post_tells_photo_needed_and_creates_no_listing(h):
    # spec K1 / T1, section 4 items 1-3; owner 19/10 (no photo, no listing).
    async def go():
        uid = h.broker(7102)
        await h.text(uid, fake_post("PNPKEEP"))
        await h.settle(uid)                       # taps "Đủ rồi" with 0 photos
        seen = h.texts_to(uid)
        assert seen[-1] != OLD_NO_PHOTO_TEXT      # feat_intake.py:350 today
        assert "ảnh" in seen[-1]                  # says a photo is still needed
        assert h.is_kept("PNPKEEP"), "pasted text was not stored durably"
        assert h.listing_rows(uid) == 0
        assert h.listings_count(uid) == 0         # db/listings.py:107-110
        # spec section 4 item 3 and item 7: notice carries a cancel button
        assert h.cancel_buttons_since(0, uid), "no cancel button on the notice"
    run(go())


def test_photo_after_kept_post_completes_it_instead_of_stray_question(h):
    # spec K3 / T2, section 4 item 5: kept post wins over the 2-hour stray
    # branch (feat_intake.py:1636-1664). A saved listing a minute old makes
    # that branch reachable.
    async def go():
        uid = h.broker(7103)
        h.saved_listing(uid)
        await h.text(uid, fake_post("PNPMERGE"))
        await h.settle(uid)
        assert h.is_kept("PNPMERGE")
        cursor = len(h.outbox)
        await h.photo(uid, "pnp-merge-photo")
        await h.settle(uid)
        assert not any(STRAY_QUESTION in t for t in h.texts_to(uid, cursor))
        h.completed_listing(uid, "PNPMERGE", ["pnp-merge-photo"])
        assert h.tables_holding("PNPMERGE") == [], "kept copy not removed after use"
        assert h.listing_rows(uid) == 2           # old saved one + this one
    run(go())


# ---------------------------------------------------------------- restart and time
def test_kept_post_survives_restart_and_photo_completes_it(h):
    # spec K5 / T11; owner 21/10 "bền qua restart".
    async def go():
        uid = h.broker(7104)
        await h.text(uid, fake_post("PNPRESTART"))
        await h.settle(uid)
        h.restart()
        await h.photo(uid, "pnp-restart-photo")
        await h.settle(uid)
        h.completed_listing(uid, "PNPRESTART", ["pnp-restart-photo"])
    run(go())


def test_post_is_kept_when_collection_window_ends_without_tapping_done(h):
    # spec K2 / T3, section 4 item 2(b): the broker never taps anything.
    async def go():
        uid = h.broker(7105)
        await h.text(uid, fake_post("PNPNOTAP"))
        await h.settle(uid, tap_done=False)
        h.restart()
        await h.photo(uid, "pnp-notap-photo")
        await h.settle(uid)
        h.completed_listing(uid, "PNPNOTAP", ["pnp-notap-photo"])
    run(go())


def test_kept_post_still_completes_just_inside_five_days(h):
    # owner 21/10 question 1: kept 3 days; 13/11 (TTL5) raised to 5.
    async def go():
        uid = h.broker(7106)
        await h.text(uid, fake_post("PNPINSIDE"))
        await h.settle(uid)
        h.move_clock(5 * DAY - HOUR)
        h.restart()
        await h.photo(uid, "pnp-inside-photo")
        await h.settle(uid)
        h.completed_listing(uid, "PNPINSIDE", ["pnp-inside-photo"])
    run(go())


def test_kept_post_older_than_five_days_is_never_completed(h):
    # owner 21/10 question 1; spec T8 (no photo attached to an expired post).
    async def go():
        uid = h.broker(7107)
        await h.text(uid, fake_post("PNPEXPIRED"))
        await h.settle(uid)
        assert h.is_kept("PNPEXPIRED")
        h.move_clock(5 * DAY + HOUR)
        h.restart()
        await h.photo(uid, "pnp-expired-photo")
        await h.settle(uid)
        assert h.listings_with(uid, "PNPEXPIRED") == []
    run(go())


# ---------------------------------------------------------------- forward
def test_forwarded_text_without_photo_is_kept_answers_the_forward_and_completes(h):
    # spec K8 / T5; owner default question 10 (forward kept like a paste).
    async def go():
        uid = h.broker(7108)
        fwd = await h.text(uid, fake_post("PNPFWD"), forward_title="Kenh Thu")
        assert h.listing_rows(uid) == 0
        assert h.is_kept("PNPFWD")
        assert OLD_NO_PHOTO_TEXT not in h.texts_to(uid)
        notices = [m for m in h.to(uid)
                   if any(h.is_cancel_label(t) for t, _d in h.buttons(m))]
        assert notices, "no kept-post notice with a cancel button"
        assert notices[-1]["reply_to"] == fwd.message_id
        await h.photo(uid, "pnp-fwd-photo")
        await h.settle(uid)
        h.completed_listing(uid, "PNPFWD", ["pnp-fwd-photo"])
    run(go())


# ---------------------------------------------------------------- two posts
@pytest.mark.parametrize("second_paste", ["after_first_kept", "inside_first_window"])
def test_second_paste_is_its_own_post_and_photo_asks_which(h, second_paste):
    # owner 21/10 questions 3, 5 (separate post, never joined) and 4 (several
    # kept posts -> ask with buttons); spec K4 / T4.
    async def go():
        uid = h.broker(7109 if second_paste == "after_first_kept" else 7110)
        await h.text(uid, fake_post("PNPPOSTA"))
        if second_paste == "after_first_kept":
            await h.settle(uid)
        await h.text(uid, fake_post("PNPPOSTB"))
        await h.settle(uid)
        assert h.is_kept("PNPPOSTA") and h.is_kept("PNPPOSTB")
        assert h.listing_rows(uid) == 0
        cursor = len(h.outbox)
        # LATEPHOTO-2 5/11: past the 10-minute auto-attach window, so the bot asks which post.
        h.move_clock(LATE_PHOTO_AUTO_WINDOW + 1)
        await h.photo(uid, "pnp-two-photo")
        await h.settle(uid)
        assert h.listing_rows(uid) == 0, "photo attached before the broker chose a post"
        keyboards = [m for m in h.to(uid, cursor) if h.buttons(m)]
        assert keyboards, "no question asking which kept post the photo is for"
        choices = [d for t, d in h.buttons(keyboards[-1])
                   if d and not h.is_cancel_label(t)
                   and d not in ("buf:done", "buf:more")]
        assert len(choices) >= 2
        await h.tap(uid, choices[0])
        await h.settle(uid)
        made_a = h.listings_with(uid, "PNPPOSTA")
        made_b = h.listings_with(uid, "PNPPOSTB")
        assert len(made_a) + len(made_b) == 1
        made = (made_a or made_b)[0]
        assert not ("PNPPOSTA" in made["raw_text"] and "PNPPOSTB" in made["raw_text"])
        assert "pnp-two-photo" in made["photo_file_ids"]
        assert h.is_kept("PNPPOSTB" if made_a else "PNPPOSTA"), "the other post was lost"
    run(go())


# ---------------------------------------------------------------- quota and duplicates
def test_kept_posts_use_no_hourly_quota_and_no_listings_count(h, monkeypatch):
    # owner (brief) and spec section 4 item 9, T9: separate store, not counted.
    monkeypatch.setitem(config.RATE_LIMITS_PER_HOUR, "free", 2)

    async def go():
        uid = h.broker(7111)
        for marker in ("PNPQUOTAA", "PNPQUOTAB"):
            await h.text(uid, fake_post(marker))
            await h.settle(uid)
        assert h.is_kept("PNPQUOTAA") and h.is_kept("PNPQUOTAB")
        assert db.count_recent_listings(uid, hours=1) == 0   # db/listings.py:694
        assert h.listings_count(uid) == 0
        await h.text(uid, fake_post("PNPQUOTAC"))
        await h.photo(uid, "pnp-quota-photo")
        await h.settle(uid)
        assert len(h.listings_with(uid, "PNPQUOTAC")) == 1, \
            "a real listing was refused because kept posts used the hourly quota"
    run(go())


def test_same_text_kept_three_times_is_not_punished_as_duplicate(h):
    # owner (brief) and spec T9: db/spam.py:186-207 must not see kept posts;
    # bot.py:839-853 answers "gửi trùng" and strikes on the 3rd copy.
    async def go():
        uid = h.broker(7112)
        same = fake_post("PNPSAME")
        for _ in range(3):
            await h.text(uid, same)
            await h.settle(uid)
        assert h.is_kept("PNPSAME")
        assert not any("trùng" in t for t in h.texts_to(uid))
        assert db.is_muted_or_banned(uid)[0] is False
        await h.text(uid, same)
        await h.photo(uid, "pnp-same-photo")
        await h.settle(uid)
        assert len(h.listings_with(uid, "PNPSAME")) == 1
    run(go())


# ---------------------------------------------------------------- clearing steps
@pytest.mark.parametrize("how,state", [
    ("start", "kept"), ("menu", "kept"), ("menu_button", "kept"),
    ("start", "still_collecting"),
])
def test_start_and_menu_never_drop_the_post(h, how, state):
    # owner (brief): clearing steps must not silently drop a kept post;
    # spec section 4 item 2(d) and K9 (utils.py:587-617 drops the buffer).
    async def go():
        uid = h.broker({"start": 7113, "menu": 7114, "menu_button": 7115}[how]
                       + (10 if state == "still_collecting" else 0))
        await h.text(uid, fake_post("PNPCLEAR"))
        if state == "kept":
            await h.settle(uid)
        if how == "menu_button":
            await h.tap(uid, "menu:back")
        else:
            await h.command(uid, how)
        assert h.is_kept("PNPCLEAR")
        await h.photo(uid, "pnp-clear-photo")
        await h.settle(uid)
        h.completed_listing(uid, "PNPCLEAR", ["pnp-clear-photo"])
    run(go())


def test_huy_keeps_kept_posts_and_photo_still_completes_it(h):
    # owner 23/10: /huy cancels only the step in progress; kept posts stay;
    # deleting is only via the cancel button. Spec T7: never another
    # broker's post, never a saved listing.
    async def go():
        a, b = h.broker(7120), h.broker(7121)
        saved = h.saved_listing(a, "PNPHUYSAVED")
        await h.text(b, fake_post("PNPHUYB"))
        await h.settle(b)
        await h.text(a, fake_post("PNPHUYA"))
        await h.settle(a)
        assert h.is_kept("PNPHUYA") and h.is_kept("PNPHUYB")
        await h.command(a, "huy")
        assert h.is_kept("PNPHUYA"), "/huy deleted the broker's kept post"
        assert h.is_kept("PNPHUYB")
        assert db.get_listing(saved)["status"] == "submitted"
        await h.photo(a, "pnp-huy-photo")
        await h.settle(a)
        h.completed_listing(a, "PNPHUYA", ["pnp-huy-photo"])
    run(go())


def test_cancel_button_deletes_only_own_post_even_after_restart(h):
    # spec section 4 item 7, T7, T12; rule R11 (other broker, old message,
    # after restart, tap twice).
    async def go():
        a, b = h.broker(7130), h.broker(7131)
        saved = h.saved_listing(a, "PNPCANSAVED")
        await h.text(b, fake_post("PNPCANB"))
        await h.settle(b)
        cursor = len(h.outbox)
        await h.text(a, fake_post("PNPCANA"))
        await h.settle(a)
        cancel = h.cancel_buttons_since(cursor, a)
        assert cancel, "kept-post notice has no cancel button"
        data = cancel[-1]
        await h.tap(b, data)                      # another broker's tap
        assert h.is_kept("PNPCANA") and h.is_kept("PNPCANB")
        await h.tap(b, data.replace("paste:cancel:", "paste:cancelyes:"))   # even the confirm
        assert h.is_kept("PNPCANA") and h.is_kept("PNPCANB")
        h.restart()
        await h.tap(a, data)                      # old message, after restart: only asks (TTL5)
        assert h.is_kept("PNPCANA")
        await h.tap(a, data.replace("paste:cancel:", "paste:cancelyes:"))
        assert not h.is_kept("PNPCANA")
        assert h.is_kept("PNPCANB")
        assert db.get_listing(saved)["status"] == "submitted"
        await h.tap(a, data)                      # second tap must not raise
        await h.tap(a, data.replace("paste:cancel:", "paste:cancelyes:"))
        await h.photo(a, "pnp-cancel-photo")
        await h.settle(a)
        assert h.listings_with(a, "PNPCANA") == []
    run(go())


# ---------------------------------------------------------------- isolation
def test_another_brokers_photo_never_completes_my_kept_post(h):
    # spec T10.
    async def go():
        a, b = h.broker(7140), h.broker(7141)
        await h.text(a, fake_post("PNPISOA"))
        await h.settle(a)
        assert h.is_kept("PNPISOA")
        await h.photo(b, "pnp-b-photo")
        await h.settle(b)
        assert h.listings_with(b, "PNPISOA") == []
        assert h.listings_with(a, "PNPISOA") == []
        assert h.is_kept("PNPISOA")
        await h.photo(a, "pnp-a-photo")
        await h.settle(a)
        row = h.completed_listing(a, "PNPISOA", ["pnp-a-photo"])
        assert "pnp-b-photo" not in row["photo_file_ids"]
    run(go())


# ---------------------------------------------------------------- photo first
@pytest.mark.parametrize("shape", ["single_photo", "album_no_caption"])
def test_photos_first_are_kept_and_text_after_restart_completes_one_listing(h, shape):
    # owner 21/10 question 12 (photo first, text later is in this lane);
    # spec K6 / K7, T6.
    async def go():
        uid = h.broker(7150 if shape == "single_photo" else 7151)
        if shape == "single_photo":
            ids = ["pnp-first-1"]
            await h.photo(uid, ids[0])
        else:
            ids = ["pnp-album-1", "pnp-album-2"]
            await h.album(uid, ids)
        await h.settle(uid, tap_done=False)
        assert all(h.is_kept(i) for i in ids), "photos waiting for text are not durable"
        assert h.listing_rows(uid) == 0
        h.restart()
        await h.text(uid, fake_post("PNPPHOTOFIRST"))
        await h.settle(uid)
        h.completed_listing(uid, "PNPPHOTOFIRST", ids)
        assert h.listing_rows(uid) == 1
    run(go())


# ---------------------------------------------------------------- owner 23/10
def test_sixth_kept_post_drops_the_oldest_and_says_so(h):
    # owner 23/10: a sixth post while 5 are kept is kept, the oldest kept post
    # is dropped, and the broker is told plainly that the oldest was dropped
    # because more than 5 posts were waiting for photos. Wording is not fixed:
    # the test asks for a new text (not seen after the fifth post) that
    # mentions 5 and photos.
    async def go():
        uid = h.broker(7160)
        markers = [f"PNPCAP{i}" for i in range(1, 7)]
        cursors = []
        for marker in markers:
            h.move_clock(60)                      # oldest = first pasted
            cursors.append(len(h.outbox))
            await h.text(uid, fake_post(marker))
            await h.settle(uid)
        assert all(h.is_kept(m) for m in markers[1:]), "a newer kept post was lost"
        assert not h.is_kept(markers[0]), "the oldest kept post was not dropped"
        assert h.listing_rows(uid) == 0

        after_fifth = {(m["text"] or "").replace(markers[4], "<M>")
                       for m in h.outbox[cursors[4]:cursors[5]] if m["chat_id"] == uid}
        after_sixth = {(m["text"] or "").replace(markers[5], "<M>")
                       for m in h.outbox[cursors[5]:] if m["chat_id"] == uid}
        new = [t for t in after_sixth - after_fifth if "5" in t and "ảnh" in t]
        assert new, "the broker was not told that the oldest post was dropped"
    run(go())


def _stale_listing(uid, when):
    """A listing 15 days unconfirmed, so every morning digest has content for
    both brokers (same as tests/test_morning_brief.py:32-34)."""
    import datetime as _dt
    import sqlite3
    from db import vntime
    lid = db.create_listing(uid, status="uncertain")
    with closing(sqlite3.connect(config.DB_PATH)) as conn, conn:
        conn.execute("UPDATE tg_listings SET confirmed_at = ? WHERE id = ?",
                     (vntime.to_ts(when - _dt.timedelta(days=15)), lid))


def _lines(text):
    return [line.strip() for line in (text or "").splitlines() if line.strip()]


def test_expiry_is_told_once_in_the_morning_digest_and_the_row_is_dropped(h):
    # owner 23/10: after the hold time (5 days since TTL5) the post is dropped and the broker is told by
    # one line in the existing morning digest, no separate message, not again
    # the next morning. Broker C has the same data without a kept post; every
    # message to A must equal the one to C, except one extra line in A's
    # morning digest on the expiry morning. Drives the real reminder tick
    # (feat_reminders.reminder_tick -> feat_remind_digests.run).
    from reminders import feat_reminders
    from db import vntime
    from reminder_helpers import FakeBot, make_now

    a, c = 7170, 7171

    async def go():
        t0 = make_now(2026, 10, 18, 7, 0)         # kept at 07:00 VN on 18/10
        h.set_clock(vntime.to_ts(t0))
        for uid in (a, c):
            h.broker(uid)
            _stale_listing(uid, t0)
        await h.text(a, fake_post("PNPDIGEST"))
        await h.settle(a)
        assert h.is_kept("PNPDIGEST")
        telegram_cursor = len(h.outbox)
        bot = FakeBot()
        ctx = type("Ctx", (), {"bot": bot})()

        async def tick(day, hour, minute):
            when = make_now(2026, 10, day, hour, minute)
            h.set_clock(vntime.to_ts(when))
            start = len(bot.calls)
            await feat_reminders.reminder_tick(ctx, when)
            sent = bot.calls[start:]
            return ([x[1] for x in sent if x[0] == a],
                    [x[1] for x in sent if x[0] == c])

        times = ((7, 5), (7, 30), (8, 0), (8, 5), (9, 0), (12, 30), (21, 30))
        for day in (19, 20, 21, 22):
            for hour, minute in times:
                await tick(day, hour, minute)
        assert h.is_kept("PNPDIGEST"), "dropped before 5 days"

        extra_lines = []
        for day in (23, 24):                      # expiry at 07:00 on 23/10 (5 days)
            for hour, minute in times:
                to_a, to_c = await tick(day, hour, minute)
                assert len(to_a) == len(to_c), \
                    f"{day}/10 {hour:02d}:{minute:02d}: separate message to the broker"
                for text_a, text_c in zip(to_a, to_c):
                    extra = [l for l in _lines(text_a) if l not in _lines(text_c)]
                    missing = [l for l in _lines(text_c) if l not in _lines(text_a)]
                    assert not missing
                    if extra:
                        assert "Chào buổi sáng" in text_a, "expiry told outside the morning digest"
                        extra_lines.append(((day, hour, minute), extra))
        assert len(extra_lines) == 1, f"expiry line count over two days: {extra_lines}"
        (when, extra), = extra_lines
        assert when == (23, 8, 0) and len(extra) == 1, extra_lines
        assert not h.is_kept("PNPDIGEST"), "expired post still stored"
        assert h.to(a, telegram_cursor) == [], "a standalone message reached the broker"
    run(go())
