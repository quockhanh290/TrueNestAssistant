"""PASTE-NOPHOTO NEW acceptance tests from gate round 1 (rule G1: product bugs
shown by reproduction). Fix list: _gate_paste_round2.md (items F1 to F7).

ACCEPTANCE FILE (rule R21): written by the gate. Codex must not edit, rename,
skip or xfail these tests; remove the xfail mark only when the test is green.
Make them pass by changing product code only. If a test looks wrong, stop and
report file:line and the reason.

Sources (rule R8):
  spec   = _spec_paste_no_photo.md (section 4 items 2 and 5, section 6 T3, T4)
  owner  = 21/10 question 4 (one kept post: attach; several: ask with
           buttons), questions 3 and 5 (each paste its own post), 19/10 (no
           photo, no listing); 23/10 (cap of 5 with a plain notice; expiry
           told once by one line in the morning digest, then the row is gone).
Every test enters through the real handlers (see pnp_harness.py).
"""
import asyncio
import re
import unicodedata

import pytest

from intake import feat_intake
from db.paste_drafts import LATE_PHOTO_AUTO_WINDOW
from pnp_harness import DAY, HOUR, FakeUpdate, Harness, fake_post

@pytest.fixture
def h(monkeypatch, tmp_path):
    harness = Harness(monkeypatch, tmp_path)
    yield harness
    harness.close()


def run(coro):
    asyncio.run(coro)


async def _album(h, uid, ids, caption=None, mg="pnp-r1-album"):
    """An album whose first photo may carry the caption, as Telegram sends it."""
    for i, fid in enumerate(ids):
        msg = h._msg(uid, photo_ids=[fid], media_group_id=mg,
                     caption=caption if i == 0 else None)
        await feat_intake.on_photo(FakeUpdate(message=msg), h.ctx(uid))
    await h.drain()


async def _photo_with_caption(h, uid, fid, caption):
    msg = h._msg(uid, photo_ids=[fid], caption=caption)
    await feat_intake.on_photo(FakeUpdate(message=msg), h.ctx(uid))
    await h.drain()


def _choices(h, entry):
    """Post-choice buttons of a question (same filter as
    test_paste_no_photo_bot.py:183-185)."""
    return [d for t, d in h.buttons(entry)
            if d and not h.is_cancel_label(t) and d not in ("buf:done", "buf:more")]


async def _keep(h, uid, marker):
    await h.text(uid, fake_post(marker))
    await h.settle(uid)
    assert h.is_kept(marker), f"guard: {marker} was not kept"


# Text that was UTF-8 encoded and then decoded again as cp1252 / latin-1:
# a Latin-1 lead letter followed by a C1 / cp1252 punctuation character. This
# pair never occurs in Vietnamese (measured on the round 1 strings
# feat_intake.py:113, 118, 120, 1624, 1627).
_DOUBLE_ENCODED = re.compile(
    "[Â-Æ][\u0080-¿‘-„€™œšž"
    "ƒˆ˜‹›•]"
    "|á[º-¿]"
    "|â[\u0080-¿€‚-„™ˆ]")


def _broken(texts):
    return [t for t in texts if _DOUBLE_ENCODED.search(t or "")]


# ---------------------------------------------------------------- F2 (P1, P2)
def test_album_with_caption_is_a_new_post_not_swallowed_by_the_kept_post(h):
    # F2 / P1: one kept post A, then an album of 3 photos carrying caption B.
    # Owner 21/10 q4 covers photos WITHOUT text; a caption is a new post
    # (owner 21/10 q3/q5: each pasted post is its own listing).
    async def go():
        uid = h.broker(7401)
        await _keep(h, uid, "PNPR1KA")
        await _album(h, uid, ["r1alb1", "r1alb2", "r1alb3"], caption=fake_post("PNPR1ALB"))
        await h.settle(uid)
        assert h.listings_with(uid, "PNPR1KA") == [], \
            "the album was attached to the kept post and its caption dropped"
        assert h.is_kept("PNPR1KA")
        h.completed_listing(uid, "PNPR1ALB", ["r1alb1", "r1alb2", "r1alb3"])
    run(go())


def test_single_photo_with_caption_is_a_new_post_not_swallowed(h):
    # F2 / P2: same with one photo + caption.
    async def go():
        uid = h.broker(7402)
        await _keep(h, uid, "PNPR1KB")
        await _photo_with_caption(h, uid, "r1cap", fake_post("PNPR1CAP"))
        await h.settle(uid)
        assert h.listings_with(uid, "PNPR1KB") == [], \
            "the captioned photo was attached to the kept post and its caption dropped"
        assert h.is_kept("PNPR1KB")
        h.completed_listing(uid, "PNPR1CAP", ["r1cap"])
    run(go())


def test_captionless_album_with_one_kept_post_attaches_every_photo(h):
    # F2: owner 21/10 q4 (one kept post: photos attach). All photos of the
    # album, not only the last one (feat_intake.py:1617 takes photos[-1]).
    async def go():
        uid = h.broker(7403)
        await _keep(h, uid, "PNPR1ALL")
        await _album(h, uid, ["r1all1", "r1all2", "r1all3"])
        await h.settle(uid)
        rows = h.listings_with(uid, "PNPR1ALL")
        assert len(rows) == 1, "guard: the kept post was not completed by the album"
        assert all(p in rows[0]["photo_file_ids"] for p in ("r1all1", "r1all2", "r1all3")), \
            f"album photos dropped: {rows[0]['photo_file_ids']}"
    run(go())


# ---------------------------------------------------------------- F3 (P3)
def test_album_with_several_kept_posts_completes_the_chosen_post(h):
    # F3 / P3: owner 21/10 q4 (several kept posts: ask with buttons). The
    # album photos must still be there when the broker taps a choice.
    async def go():
        uid = h.broker(7404)
        await _keep(h, uid, "PNPR1TWOA")
        await _keep(h, uid, "PNPR1TWOB")
        cursor = len(h.outbox)
        # LATEPHOTO-2 5/11: past the 10-minute auto-attach window, so the bot asks which post.
        h.move_clock(LATE_PHOTO_AUTO_WINDOW + 1)
        await _album(h, uid, ["r1two1", "r1two2"], mg="pnp-r1-two")
        await h.expire_quiet_photos(uid)   # FIX5: the question waits 5 minutes
        await h.settle(uid)
        asks = [m for m in h.to(uid, cursor) if len(_choices(h, m)) >= 2]
        assert asks, "guard: no question asking which kept post"
        assert h.listing_rows(uid) == 0, "guard: attached before the broker chose"
        await h.tap(uid, _choices(h, asks[-1])[0])
        await h.settle(uid)
        made = h.listings_with(uid, "PNPR1TWOA") + h.listings_with(uid, "PNPR1TWOB")
        assert len(made) == 1, "tapping a choice lost the album photos"
        assert all(p in made[0]["photo_file_ids"] for p in ("r1two1", "r1two2"))
        other = "PNPR1TWOB" if "PNPR1TWOA" in made[0]["raw_text"] else "PNPR1TWOA"
        assert h.is_kept(other), "the other post was lost"
    run(go())


# ---------------------------------------------------------------- F4 (P4, P5)
def test_photo_after_window_ended_without_tap_gets_an_answer(h):
    # F4 / P4b; spec section 6 T3: paste, let the window end, never tap,
    # send a photo (no restart): the bot must not stay silent.
    async def go():
        uid = h.broker(7405)
        await h.text(uid, fake_post("PNPR1SIL"))
        await h.settle(uid, tap_done=False)
        assert h.is_kept("PNPR1SIL"), "guard: post not kept at window end"
        cursor = len(h.outbox)
        await h.photo(uid, "r1sil-photo")
        assert h.to(uid, cursor), "the photo got no answer at all"
    run(go())


def test_completed_post_leaves_no_kept_copy_and_never_makes_a_second_listing(h):
    # F4 / P4c-d: the post must live in one place. After it becomes a
    # listing no kept copy may remain, so a later photo cannot make a second
    # listing from the same text.
    async def go():
        uid = h.broker(7406)
        await h.text(uid, fake_post("PNPR1DUP"))
        await h.settle(uid, tap_done=False)
        await h.photo(uid, "r1dup-photo")
        await h.settle(uid)
        h.completed_listing(uid, "PNPR1DUP", ["r1dup-photo"])   # guard
        assert h.tables_holding("PNPR1DUP") == [], \
            "a kept copy of a post already made into a listing is still stored"
        h.restart()
        h.move_clock(DAY)
        await h.photo(uid, "r1dup-next-day")
        await h.settle(uid)
        assert len(h.listings_with(uid, "PNPR1DUP")) == 1
    run(go())


def test_second_paste_after_window_end_keeps_each_post_once(h):
    # F4 / P5; owner 21/10 q3/q5; spec T4: two posts, so a photo asks
    # between exactly two posts (round 1 stored the first post twice).
    async def go():
        uid = h.broker(7407)
        await h.text(uid, fake_post("PNPR1ONCEA"))
        await h.settle(uid, tap_done=False)
        await h.text(uid, fake_post("PNPR1ONCEB"))
        await h.settle(uid)
        assert h.is_kept("PNPR1ONCEA") and h.is_kept("PNPR1ONCEB")   # guard
        cursor = len(h.outbox)
        # LATEPHOTO-2 5/11: past the 10-minute auto-attach window, so the bot asks which post.
        h.move_clock(LATE_PHOTO_AUTO_WINDOW + 1)
        await h.photo(uid, "r1once-photo")
        await h.expire_quiet_photos(uid)   # FIX5: the question waits 5 minutes
        await h.settle(uid)
        asks = [m for m in h.to(uid, cursor) if _choices(h, m)]
        assert asks, "guard: no question asking which kept post"
        # L5-E 30/11: the question also carries the "Can moi" button; count posts only.
        posts = [c for c in _choices(h, asks[-1]) if not c.startswith("paste:new")]
        assert len(posts) == 2, \
            f"expected 2 posts to choose from, got {len(posts)}"
    run(go())


# ---------------------------------------------------------------- F5 (P10)
def test_second_photo_joins_the_photo_first_post_instead_of_an_empty_listing(h):
    # F5 / P10; owner 21/10 q12 (photo first, text later); owner 19/10 (no
    # listing without the post): photos keep waiting for the text together.
    async def go():
        uid = h.broker(7408)
        await h.photo(uid, "r1pf-1")
        await h.settle(uid, tap_done=False)
        assert h.is_kept("r1pf-1"), "guard: photo-first post not kept"
        await h.photo(uid, "r1pf-2")
        await h.settle(uid, tap_done=False)
        assert h.listing_rows(uid) == 0, \
            "a second photo turned the photo-first post into a listing with no text"
        assert h.is_kept("r1pf-1") and h.is_kept("r1pf-2")
        h.restart()
        await h.text(uid, fake_post("PNPR1PF"))
        await h.settle(uid)
        h.completed_listing(uid, "PNPR1PF", ["r1pf-1", "r1pf-2"])
    run(go())


# ---------------------------------------------------------------- F7 (P7)
def test_expired_posts_do_not_count_toward_the_cap_of_five(h):
    # F7 / P7; owner 23/10 (cap of 5 waiting posts). Five posts all past 3
    # days are no longer waiting, so a new paste must get the same answer as
    # an ordinary first paste, without any "oldest dropped" sentence.
    async def go():
        uid = h.broker(7409)
        markers = [f"PNPR1EXP{i}" for i in range(5)]
        first_cursor = len(h.outbox)
        for i, marker in enumerate(markers):
            h.move_clock(60)
            if i == 1:
                first_cursor_end = len(h.outbox)
            await h.text(uid, fake_post(marker))
            await h.settle(uid)
        first = {(m["text"] or "").replace(markers[0], "<M>")
                 for m in h.outbox[first_cursor:first_cursor_end] if m["chat_id"] == uid}
        assert first, "guard: nothing was said for an ordinary paste"
        h.move_clock(5 * DAY + HOUR)
        cursor = len(h.outbox)
        await h.text(uid, fake_post("PNPR1EXPNEW"))
        await h.settle(uid)
        assert h.is_kept("PNPR1EXPNEW"), "guard: the new post was not kept"
        now = {(m["text"] or "").replace("PNPR1EXPNEW", "<M>")
               for m in h.outbox[cursor:] if m["chat_id"] == uid}
        assert now == first, f"extra text for a paste with no post waiting: {now - first}"
    run(go())


# ---------------------------------------------------------------- F6 (P9)
def test_post_expiring_after_the_morning_brief_is_told_next_morning(h):
    # F6 / P9; owner 23/10: expiry told once by one line in the morning
    # digest, then the row is gone. Kept at 09:30 VN on 18/10, so it expires
    # at 09:30 on 23/10 (5 days), after that morning's digest (sent 08:00). Broker C
    # has the same data without a kept post (same method as
    # test_paste_no_photo_bot.py:403-462).
    from reminders import feat_reminders
    from db import vntime
    from reminder_helpers import FakeBot, make_now
    from test_paste_no_photo_bot import _lines, _stale_listing

    a, c = 7410, 7411

    async def go():
        t0 = make_now(2026, 10, 18, 9, 30)
        h.set_clock(vntime.to_ts(t0))
        for uid in (a, c):
            h.broker(uid)
            _stale_listing(uid, t0)
        await h.text(a, fake_post("PNPR1LATE"))
        await h.settle(a)
        assert h.is_kept("PNPR1LATE")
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

        times = ((8, 0), (8, 5), (9, 0), (9, 35), (10, 0), (12, 30), (21, 30))
        for day in (19, 20, 21, 22):
            for hour, minute in times:
                await tick(day, hour, minute)
        assert h.is_kept("PNPR1LATE"), "guard: dropped before 5 days"

        extra_lines = []
        for day in (23, 24, 25):
            for hour, minute in times:
                to_a, to_c = await tick(day, hour, minute)
                assert len(to_a) == len(to_c), "guard: separate message to the broker"
                for text_a, text_c in zip(to_a, to_c):
                    # CANXEM 8/11 (owner): the brief keeps the "N tin chờ <xưng hô> xem" line while a post is held (FIXPACK 09/11: broker's own address).
                    extra = [l for l in _lines(text_a) if l not in _lines(text_c)
                             and not re.search(r"tin chờ (bạn|anh|chị) xem", l)]
                    if extra:
                        extra_lines.append(((day, hour, minute), extra))
        assert len(extra_lines) == 1, \
            f"expiry after the morning brief told {len(extra_lines)} times: {extra_lines}"
        (when, extra), = extra_lines
        assert when == (24, 8, 0) and len(extra) == 1, extra_lines
        assert not h.is_kept("PNPR1LATE")
    run(go())


# ---------------------------------------------------------------- F1
def test_cancel_confirmation_is_readable_vietnamese(h):
    # F1: feat_intake.py:113 sends double-encoded text after Hủy bài này.
    async def go():
        uid = h.broker(7412)
        cursor = len(h.outbox)
        await h.text(uid, fake_post("PNPR1CANTXT"))
        await h.settle(uid)
        cancel = h.cancel_buttons_since(cursor, uid)
        assert cancel, "guard: no cancel button"
        cursor = len(h.outbox)
        await h.tap(uid, cancel[-1])
        await h.tap(uid, cancel[-1].replace("paste:cancel:", "paste:cancelyes:"))
        assert not h.is_kept("PNPR1CANTXT"), "guard: cancel did not delete"
        said = h.texts_to(uid, cursor)
        assert said, "guard: nothing said after cancel"
        assert not _broken(said), f"double-encoded text: {[ascii(t) for t in _broken(said)]}"
        low = unicodedata.normalize("NFC", said[-1]).lower()
        assert "hủy" in low or "hủy" in low
    run(go())


def test_album_choice_question_and_labels_are_readable_vietnamese(h):
    # F1: feat_intake.py:1624 (question) and :1627 (labels "Bài N").
    async def go():
        uid = h.broker(7413)
        await _keep(h, uid, "PNPR1QA")
        await _keep(h, uid, "PNPR1QB")
        cursor = len(h.outbox)
        await _album(h, uid, ["r1q1", "r1q2"], mg="pnp-r1-q")
        await h.expire_quiet_photos(uid)   # FIX5: the question waits 5 minutes
        asks = [m for m in h.to(uid, cursor) if len(_choices(h, m)) >= 2]
        assert asks, "guard: no question asking which kept post"
        labels = [t for t, d in h.buttons(asks[-1]) if d in _choices(h, asks[-1])]
        assert not _broken([asks[-1]["text"]] + labels), \
            f"double-encoded: {ascii(asks[-1]['text'])} {[ascii(l) for l in labels]}"
        assert "ảnh" in asks[-1]["text"]
    run(go())


def test_text_after_picking_a_post_is_readable_vietnamese(h):
    # F1: feat_intake.py:118 and :120 (edit text after a choice tap).
    async def go():
        uid = h.broker(7414)
        await _keep(h, uid, "PNPR1PA")
        await _keep(h, uid, "PNPR1PB")
        cursor = len(h.outbox)
        await h.photo(uid, "r1pick-photo")
        await h.expire_quiet_photos(uid)   # FIX5: the question waits 5 minutes
        asks = [m for m in h.to(uid, cursor) if len(_choices(h, m)) >= 2]
        assert asks, "guard: no question asking which kept post"
        cursor = len(h.outbox)
        await h.tap(uid, _choices(h, asks[-1])[0])
        said = h.texts_to(uid, cursor)
        assert said, "guard: nothing said after the choice"
        assert not _broken(said), f"double-encoded text: {[ascii(t) for t in _broken(said)]}"
    run(go())
