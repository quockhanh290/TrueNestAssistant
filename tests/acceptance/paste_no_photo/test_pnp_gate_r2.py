"""PASTE-NOPHOTO NEW acceptance tests from gate round 2 (rule G1: product bugs
shown by reproduction). Fix list: _gate_paste_round3.md (items F10 to F13).

ACCEPTANCE FILE (rule R21): written by the gate. Codex must not edit, rename,
skip or xfail these tests; remove the xfail mark only when the test is green.
Make them pass by changing product code only. If a test looks wrong, stop and
report file:line and the reason.

Sources (rule R8):
  spec   = _spec_paste_no_photo.md section 4 item 2(b) (window end: the post
           moves to the store and leaves RAM, the kept notice is sent then)
  fix    = _gate_paste_round2.md F4 (one place per post), F8 (keep_buffer
           decides: not guided, missing text or photo), F9 (each caller sends
           the notice); MUTATIONS_r1.md "Must not happen" (photos waiting for a
           choice are never lost on the tap)
  owner  = 23/10 (a kept post is told plainly); utils.clear_pending_steps
           docstring (/start, /huy and new listing drop a guided intake)
Every test enters through the real handlers (see pnp_harness.py).
"""
import asyncio

import pytest

from broker_clients import feat_clients
from core.utils import _buffers
from pnp_harness import FakeUpdate, Harness, fake_post
from db.paste_drafts import LATE_PHOTO_AUTO_WINDOW

KEPT = "Em đã giữ bài của anh rồi"   # feat_intake._kept_notice


@pytest.fixture
def h(monkeypatch, tmp_path):
    harness = Harness(monkeypatch, tmp_path)
    yield harness
    harness.close()


def run(coro):
    asyncio.run(coro)


def test_window_end_without_tap_sends_only_the_kept_notice_and_leaves_ram(h):
    # F10. Measured round 2: the kept notice, then "Anh gửi đủ chưa ạ?" with
    # Đủ rồi / Đợi em gửi thêm (feat_intake.py _flush_after), buffer still in RAM.
    async def go():
        uid = h.broker(7501)
        await h.text(uid, fake_post("PNPR2WIN"))
        cursor = len(h.outbox)
        await h.settle(uid, tap_done=False)
        texts = h.texts_to(uid, cursor)
        assert h.is_kept("PNPR2WIN")                          # guard
        assert any(KEPT in t for t in texts), texts           # guard
        assert len(texts) == 1, texts
        assert not h.button_since(cursor, uid, "buf:done")
        assert uid not in _buffers, "the kept post is still in RAM"
    run(go())


def test_clients_command_during_collection_tells_the_kept_post_then_and_never_later(h):
    # F11. Measured round 2: /clients keeps the post silently (notice parked in
    # ctx.user_data); after the post became a listing, /start sends a stale
    # kept notice whose cancel button points to a deleted row.
    async def go():
        uid = h.broker(7502)
        await h.text(uid, fake_post("PNPR2CLI"))
        cursor = len(h.outbox)
        msg = h._msg(uid, text="/clients")
        await feat_clients.cmd_clients(FakeUpdate(message=msg), h.ctx(uid))
        await h.drain()
        assert h.is_kept("PNPR2CLI")                            # guard
        assert any(KEPT in t for t in h.texts_to(uid, cursor)), \
            "post kept with no notice"
        await h.photo(uid, "pnp-r2-cli-photo")
        await h.settle(uid)
        h.completed_listing(uid, "PNPR2CLI", ["pnp-r2-cli-photo"])   # guard
        cursor = len(h.outbox)
        await h.command(uid, "start")
        assert not any(KEPT in t for t in h.texts_to(uid, cursor)), \
            "stale kept notice for a post already made into a listing"
    run(go())


def test_guided_photos_dropped_by_start_never_join_the_next_post(h):
    # F12. The guided photo buffer as feat_intake._guided_arm_photos builds it.
    # Measured round 2: /start kept it as a photo-only post and the next pasted
    # post became a listing carrying those photos.
    async def go():
        uid = h.broker(7503)
        ctx = h.ctx(uid)
        ctx.user_data["guided"] = {"answers": {"photos": []}, "step": "photos"}
        _buffers[uid] = {"texts": [], "photos": ["pnp-guided-1", "pnp-guided-2"],
                         "deadline": 0, "chat_id": uid, "guided": True}
        await h.command(uid, "start")
        assert uid not in _buffers                              # guard: dropped
        await h.text(uid, fake_post("PNPR2NEXT"))
        await h.settle(uid)
        carried = [r["id"] for r in h.listings_with(uid, "PNPR2NEXT")
                   if "pnp-guided-1" in (r.get("photo_file_ids") or [])]
        assert carried == [], "the next post became a listing with the guided photos"
        assert h.tables_holding("pnp-guided-1") == [], \
            "guided photos kept after /start dropped the intake"
    run(go())


def test_choice_tap_on_a_cancelled_post_keeps_the_photo_for_the_other_choice(h):
    # F13. Measured round 2: the tap on the cancelled post consumed the waiting
    # photo; the tap on the live post then said it had expired; photo lost.
    async def go():
        uid = h.broker(7504)
        for marker in ("PNPR2PA", "PNPR2PB"):
            await h.text(uid, fake_post(marker))
            await h.settle(uid)
        cursor = len(h.outbox)
        # LATEPHOTO-2 5/11: past the 10-minute auto-attach window, so the bot asks which post.
        h.move_clock(LATE_PHOTO_AUTO_WINDOW + 1)
        await h.photo(uid, "pnp-r2-pick-photo")
        await h.expire_quiet_photos(uid)   # FIX5: the question waits 5 minutes
        picks = [d for m in h.to(uid, cursor) for _t, d in h.buttons(m)
                 if d and d.startswith("paste:pick:")]
        assert len(picks) == 2, picks                            # guard
        # LATEPHOTO 5/11: the choice lists the newest post first, so find PA by its text.
        import db

        def raw(d):
            return (db.get_paste_draft(d[len("paste:pick:"):].split(":ph:")[0]) or {}).get(
                "raw_text") or ""
        first, second = sorted(picks, key=lambda d: "PNPR2PA" not in raw(d))
        first_id = first[len("paste:pick:"):].split(":ph:")[0]
        await h.tap(uid, "paste:cancelyes:" + first_id)
        assert not h.is_kept("PNPR2PA")                          # guard
        await h.tap(uid, first)
        await h.tap(uid, second)
        await h.settle(uid)
        h.completed_listing(uid, "PNPR2PB", ["pnp-r2-pick-photo"])
    run(go())
