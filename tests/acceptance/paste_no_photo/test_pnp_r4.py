"""Round 4 regressions for the durable paste/photo draft routing.

Sources: _gate_paste_round4.md F16-F19 and feat_intake.py:55-62,
100-124, 1608-1689, 1802-1944, 1967-2026; bot.py:794-824.
"""
import asyncio

import pytest

import db
from pnp_harness import Harness, fake_post
from db.paste_drafts import LATE_PHOTO_AUTO_WINDOW
from core.utils import _buffers


@pytest.fixture
def h(monkeypatch, tmp_path):
    harness = Harness(monkeypatch, tmp_path)
    yield harness
    harness.close()


def run(coro):
    asyncio.run(coro)


def test_tap_on_a_cancelled_choice_reads_plain_vietnamese(h):
    async def go():
        uid = h.broker(7601)
        for marker in ("PNPR4A", "PNPR4B"):
            await h.text(uid, fake_post(marker))
            await h.settle(uid)
        cursor = len(h.outbox)
        # LATEPHOTO-2 5/11: past the 10-minute auto-attach window, so the bot asks which post.
        h.move_clock(LATE_PHOTO_AUTO_WINDOW + 1)
        await h.photo(uid, "pnp-r4-choice-photo")
        await h.expire_quiet_photos(uid)   # FIX5: the question waits 5 minutes
        picks = [d for m in h.to(uid, cursor) for _t, d in h.buttons(m)
                 if d and d.startswith("paste:pick:")]
        assert len(picks) == 2
        first_id = picks[0][len("paste:pick:"):].split(":ph:")[0]
        await h.tap(uid, "paste:cancelyes:" + first_id)
        await h.tap(uid, picks[0])
        # feat_intake.py:120 is the client-visible expired/deleted-choice reply.
        assert h.to(uid)[-1]["text"] == \
            "Bài này đã hết hạn hoặc đã được xử lý."
    run(go())


def test_photo_then_text_in_the_window_is_one_listing_with_no_kept_row(h):
    async def go():
        uid = h.broker(7602)
        cursor = len(h.outbox)
        await h.photo(uid, "pnp-r4-first-photo")
        await h.text(uid, fake_post("PNPR4JOIN"))
        await h.settle(uid)
        assert len(h.listings_with(uid, "PNPR4JOIN")) == 1
        assert h.tables_holding("pnp-r4-first-photo") == []
        notices = [t for t in h.texts_to(uid, cursor)
                   if "Em đã giữ bài của anh rồi" in t]
        assert len(notices) == 0
        first = h.listings_with(uid, "PNPR4JOIN")[0]
        await h.tap(uid, "cfm:hl_done:" + first["id"])
        await h.tap(uid, "cfm:save:" + first["id"])
        await h.command(uid, "huy")
        await h.text(uid, fake_post("PNPR4NEXT"))
        await h.photo(uid, "pnp-r4-next-photo")
        await h.settle(uid)
        rows = h.listings_with(uid, "PNPR4NEXT")
        assert len(rows) == 1
        assert "pnp-r4-first-photo" not in (rows[0].get("photo_file_ids") or [])
    run(go())


def test_photo_only_kept_notice_asks_for_the_description(h):
    async def go():
        uid = h.broker(7603)
        cursor = len(h.outbox)
        await h.photo(uid, "pnp-r4-photo-only")
        await h.settle(uid, tap_done=False)
        texts = h.texts_to(uid, cursor)
        assert len([t for t in texts if "Em đã nhận ảnh rồi" in t]) == 1
        assert texts[-1] == (
            "Em đã nhận ảnh rồi 📝 Anh gửi giúp em text mô tả căn này, "
            "em sẽ ghép vào và lưu tin ngay. Bài được giữ trong 5 ngày. "
            "Nếu không đăng nữa anh bấm Hủy bài này nhé.")
    run(go())


def test_photo_with_summary_and_kept_post_asks_then_uses_chosen_summary(h):
    async def go():
        uid = h.broker(7604)
        await h.text(uid, fake_post("PNPR4KEPT"))
        await h.settle(uid, tap_done=False)
        await h.text(uid, fake_post("PNPR4SUMMARY"))
        await h.photo(uid, "pnp-r4-summary-seed")
        await h.settle(uid)
        cursor = len(h.outbox)
        await h.photo(uid, "pnp-r4-summary-first")
        # FIX5/FIX5b (Khanh 29/11): card waiting + a kept post, photo without text: held quietly 5 minutes, only the
        # photo receipt goes out; the question comes when the window ends.
        await h.drain()
        quiet = h.texts_to(uid, cursor)
        assert len(quiet) <= 1 and all("Đã nhận ảnh" in t for t in quiet), quiet
        assert not any(h.buttons(m) for m in h.to(uid, cursor)), h.to(uid, cursor)
        await h.expire_quiet_photos(uid)
        choices = [m for m in h.to(uid, cursor)
                   if "căn/bài nào" in (m.get("text") or "")]
        assert len(choices) == 1
        # test_trialfix2.py:35-37 requires an explicit named choice for 2 homes.
        summary_buttons = [data for _label, data in h.buttons(choices[0])
                           if data.startswith("paste:cur:")]
        assert len(summary_buttons) == 1
        await h.tap(uid, summary_buttons[0])
        rows = h.listings_with(uid, "PNPR4SUMMARY")
        assert len(rows) == 1
        assert rows[0].get("photo_file_ids") == [
            "pnp-r4-summary-seed", "pnp-r4-summary-first"]
        kept = [row for row in db.list_paste_drafts(uid)
                if "PNPR4KEPT" in (row.get("raw_text") or "")]
        assert len(kept) == 1 and not kept[0].get("photo_file_ids")
    run(go())


def test_photo_in_add_photos_mode_goes_to_that_listing_not_the_kept_post(h):
    async def go():
        uid = h.broker(7605)
        await h.text(uid, fake_post("PNPR4KEPT2"))
        await h.settle(uid, tap_done=False)
        listing_id = h.saved_listing(uid, "PNPR4SAVED")
        ctx = h.ctx(uid)
        ctx.user_data["adding_photos"] = {"listing_id": listing_id}
        await h.photo(uid, "pnp-r4-added")
        saved = db.get_listing(listing_id)
        assert saved.get("photo_file_ids") == ["saved-photo", "pnp-r4-added"]
        assert h.is_kept("PNPR4KEPT2")
    run(go())


def test_old_more_button_with_two_kept_posts_still_asks_which_post(h):
    async def go():
        uid = h.broker(7606)
        for marker in ("PNPR4OLD", "PNPR4NEW"):
            await h.text(uid, fake_post(marker))
            await h.settle(uid, tap_done=False)
        await h.tap(uid, "buf:more")
        assert uid not in _buffers
        assert h.to(uid)[-1]["text"] == "Hết hạn rồi, anh gửi lại giúp em nhé 😅"
        # LATEPHOTO-2 5/11: past the 10-minute auto-attach window, so the bot asks which post.
        h.move_clock(LATE_PHOTO_AUTO_WINDOW + 1)
        await h.photo(uid, "pnp-r4-never-attached")
        assert h.is_kept("PNPR4OLD") and h.is_kept("PNPR4NEW")
        assert not h.listings_with(uid, "PNPR4OLD")
        assert not h.listings_with(uid, "PNPR4NEW")
    run(go())
