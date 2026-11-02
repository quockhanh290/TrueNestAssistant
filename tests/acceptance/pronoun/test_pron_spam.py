"""PRONOUN acceptance: spam refusals and spam warnings address the broker the
owner's way (spec section 3.1; owner 23/10, ERR1-CLEAN Q4 sent them here).

Real path: bot.on_text with a non-rental text, a repeated text and the strike
ladder of db.record_spam_violation (1 warn, 2 mute 1 hour, 3 mute 24 hours,
4 ban). Every test runs one broker who chose anh, one who chose chị and one
who never chose (bạn), and fails listing every wrong case at once.
"""
import pytest

import db
from pron_harness import (
    Harness, KINDS, address_problems, assert_no_wrong_address, fake_post, plain, run, word_for)


NOT_RENTAL = "Bán xe máy Honda Vision đời 2020 giá rẻ, liên hệ 0905111222"
LEVELS = ("warn", "mute_1h", "mute_24h", "ban")


def _unmute(h, uid):
    with db.connect(h.db_path) as conn:
        conn.execute("UPDATE spam_strikes SET muted_until = 0 WHERE broker_id = ?", (uid,))
        conn.commit()


def test_non_rental_refusal_uses_brokers_word(monkeypatch, tmp_path):
    h = Harness(monkeypatch, tmp_path)
    ids = h.three(7100)
    bad = []

    async def go():
        for p, uid in ids.items():
            since = len(h.outbox)
            await h.text(uid, NOT_RENTAL)
            seen = h.texts_to(uid, since)
            assert seen, (p, "no refusal")
            probs = address_problems(seen[-1], p)
            if probs:
                bad.append((word_for(p), probs, plain(seen[-1])[:160]))
    run(go())
    h.close()
    assert not bad, bad


async def _walk_ladder(h, uid, p, kind, send, bad):
    """Climb the strike ladder warn -> mute_1h -> mute_24h -> ban through the
    real handler; the mute between steps is lifted so the next text reaches
    the spam check."""
    for level in LEVELS:
        _unmute(h, uid)
        db.log_spam_event(uid, kind)
        db.log_spam_event(uid, kind)
        since = len(h.outbox)
        await send()
        seen = h.texts_to(uid, since)
        assert seen, (p, kind, level, "no strike message")
        text = seen[-1]
        st = db.get_spam_status(uid)
        assert st["strikes"] == LEVELS.index(level) + 1, (p, kind, level, st)
        if level == "mute_24h":
            # no address in this one today; it must not gain a wrong one
            try:
                assert_no_wrong_address(text, p, (kind, level))
            except AssertionError as e:
                bad.append(e.args)
            continue
        probs = address_problems(text, p)
        if probs:
            bad.append((kind, level, word_for(p), probs, plain(text)[:160]))


def test_spam_content_strike_ladder_uses_brokers_word(monkeypatch, tmp_path):
    h = Harness(monkeypatch, tmp_path)
    ids = h.three(7200)
    bad = []

    async def go():
        for p, uid in ids.items():
            await _walk_ladder(h, uid, p, "spam_content",
                               lambda uid=uid: h.text(uid, NOT_RENTAL), bad)
    run(go())
    h.close()
    assert not bad, bad


def _copies(h, uid, marker):
    """Records of this post in any state; a repeat within 10 minutes must not add one."""
    with db.connect(h.db_path) as conn:
        return sum(conn.execute(f"SELECT COUNT(*) FROM {table} WHERE broker_id = ? AND raw_text LIKE ?",
                                (uid, f"%{marker}%")).fetchone()[0]
                   for table in ("tg_listings", "paste_drafts"))


def test_duplicate_refusal_uses_brokers_word(monkeypatch, tmp_path):
    """Owner 1/11 rule 3: the same post inside 10 minutes gets "received", in the broker's word,
    no second copy, no strike. Clock and sending are real; no counter is patched."""
    h = Harness(monkeypatch, tmp_path)
    ids = h.three(7300)
    bad = []

    async def go():
        for p, uid in ids.items():
            marker = f"dup{uid}"
            for _ in range(3):
                since = len(h.outbox)
                await h.text(uid, fake_post(marker))
                seen = h.texts_to(uid, since)
                assert seen, (p, "no reply to a repeated post")
            assert "trùng" not in seen[-1], (p, plain(seen[-1]))
            assert _copies(h, uid, marker) <= 1, (p, _copies(h, uid, marker))
            assert db.get_spam_status(uid)["strikes"] == 0, (p, db.get_spam_status(uid))
            probs = address_problems(seen[-1], p)
            if probs:
                bad.append((word_for(p), probs, plain(seen[-1])[:160]))
    run(go())
    h.close()
    assert not bad, bad


def test_duplicate_strike_ladder_uses_brokers_word(monkeypatch, tmp_path):
    """Owner 1/11 rule 3: a repeat never earns a strike. The old trigger is held at its threshold
    with duplicate events on record, the broker repeats four times: never a strike, never a mute,
    and every reply keeps the broker's word."""
    h = Harness(monkeypatch, tmp_path)
    ids = h.three(7400)
    monkeypatch.setattr(db, "count_recent_identical_texts", lambda *_a, **_k: 2)
    bad = []

    async def go():
        for p, uid in ids.items():
            db.log_spam_event(uid, "duplicate")
            db.log_spam_event(uid, "duplicate")
            for attempt in range(4):
                since = len(h.outbox)
                await h.text(uid, fake_post(f"dup{uid}"))
                seen = h.texts_to(uid, since)
                assert seen, (p, attempt, "no reply to a repeated post")
                st = db.get_spam_status(uid)
                assert st["strikes"] == 0, (p, attempt, st)
                assert not db.is_muted_or_banned(uid)[0], (p, attempt, st)
                probs = address_problems(seen[-1], p)
                if probs:
                    bad.append((word_for(p), attempt, probs, plain(seen[-1])[:160]))
    run(go())
    h.close()
    assert not bad, bad


def test_rate_limit_strike_ladder_uses_brokers_word(monkeypatch, tmp_path):
    """The limit refusal itself belongs to ERR1-CLEAN; here it is replaced by a
    sentence with no address so only the strike wording is measured."""
    import bot
    h = Harness(monkeypatch, tmp_path)
    ids = h.three(7500)
    monkeypatch.setattr(bot.listing_rules, "listing_create_gate",
                        lambda *_a, **_k: {"kind": "rate_limited", "limit": 10,
                                              "text_vi": "Gói Free tối đa 10 tin/giờ"})
    bad = []

    async def go():
        for p, uid in ids.items():
            await _walk_ladder(h, uid, p, "rate_limit",
                               lambda uid=uid: h.text(uid, fake_post(f"rl{uid}")), bad)
    run(go())
    h.close()
    assert not bad, bad
