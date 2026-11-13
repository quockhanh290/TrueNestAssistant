"""PRONOUN acceptance: the lines that tell a broker the bot is waiting for a
photo or for the description address the broker the owner's way (spec
section 3.2; owner 23/10, ERR1-CLEAN Q4 sent the waiting-for-photo line here).

Real paths: bot.on_text (text first), feat_intake.on_photo (photo first), the
end of the 5 second window (kept post notice, both variants) and the final
submit refusal that says photos are still missing.
"""
import pytest

import db
from intake import feat_intake
from listings import write_core
from pron_harness import (
    FakeChat, FakeMessage, FakeUpdate, FakeUser, Harness, address_problems,
    fake_post, plain, run, word_for)



def _check(bad, where, p, text):
    probs = address_problems(text, p)
    if probs:
        bad.append((where, word_for(p), probs, plain(text)[:160]))


def test_text_first_wait_line_and_kept_notice(monkeypatch, tmp_path):
    h = Harness(monkeypatch, tmp_path)
    ids = h.three(7600)
    bad = []

    async def go():
        for p, uid in ids.items():
            since = len(h.outbox)
            await h.text(uid, fake_post(f"tf{uid}"))
            first = h.one_with(uid, "Đang đợi ảnh", since)
            _check(bad, "text-first wait line", p, first)
            mark = len(h.outbox)
            await h.settle(uid)
            kept = h.one_with(uid, "Huỷ bài này", mark)
            _check(bad, "kept notice (text kept)", p, kept)
    run(go())
    h.close()
    assert not bad, bad


def test_photo_first_wait_line_and_kept_notice(monkeypatch, tmp_path):
    h = Harness(monkeypatch, tmp_path)
    ids = h.three(7700)
    bad = []

    async def go():
        for p, uid in ids.items():
            since = len(h.outbox)
            await h.photo(uid, f"ph-{uid}-1")
            first = h.one_with(uid, "Đang đợi text", since)
            _check(bad, "photo-first wait line", p, first)
            mark = len(h.outbox)
            await h.settle(uid)
            kept = h.one_with(uid, "Huỷ bài này", mark)
            _check(bad, "kept notice (photo kept)", p, kept)
    run(go())
    h.close()
    assert not bad, bad


def test_final_submit_waiting_for_photos_line(monkeypatch, tmp_path):
    """Final submit refused with photos still missing: the one line the bot
    says (today listing_rules.WAITING_FOR_PHOTOS_TEXT, fixed "anh")."""
    h = Harness(monkeypatch, tmp_path)
    ids = h.three(7800)
    # the publication rule is the input; the line the bot says is under test
    monkeypatch.setattr(write_core, "submit_listing", lambda *_a, **_k: {
        "submitted": False, "kind": "pending_info", "missing_fields": ["photos"]})
    monkeypatch.setattr(feat_intake.write_core, "submit_listing", write_core.submit_listing)
    monkeypatch.setattr(db, "find_potential_duplicates", lambda *_a, **_k: [])
    monkeypatch.setattr(db, "find_exact_duplicate_by_hash", lambda *_a, **_k: None)
    bad = []

    async def go():
        for p, uid in ids.items():
            lid = db.create_listing(uid, raw_text=fake_post(f"fs{uid}"),
                                    photo_file_ids=[f"fs-{uid}"],
                                    parsed={"district": "Sơn Trà", "price_vnd": 12000000})
            msg = FakeMessage(h, FakeChat(uid), FakeUser(uid), text="x")
            since = len(h.outbox)
            ok = await feat_intake._try_final_submit(
                FakeUpdate(message=msg), h.ctx(uid), uid, lid, uid, word_for(p), False)
            assert ok is False, (p, ok)
            seen = h.texts_to(uid, since)
            assert seen, (p, "no line")
            _check(bad, "waiting-for-photos line", p, seen[-1])
    run(go())
    h.close()
    assert not bad, bad
