"""PRONOUN acceptance: first contact and profile lines (spec section 3.4).

A broker who has not chosen yet is addressed "bạn" (owner 23/10), so the
welcome of a brand-new broker and the pronoun question say "bạn". After the
choice the next line uses the chosen word, and the returning greeting and
the contacts card use the broker's word.
Real paths: bot.cmd_start, the onboard2 choice callback, bot.cmd_contacts.
"""
import pytest

import bot
import db
from pron_harness import Harness, KINDS, address_problems, plain, run, word_for



def _check(bad, where, p, text):
    probs = address_problems(text, p)
    if probs:
        bad.append((where, word_for(p), probs, plain(text)[:200]))


def test_new_broker_welcome_says_ban(monkeypatch, tmp_path):
    h = Harness(monkeypatch, tmp_path)
    uid = 8300                                    # never seen before
    bad = []

    async def go():
        await h.call(bot.cmd_start, uid, text="/start", args=[])
        seen = h.texts_to(uid)
        assert seen, "no welcome"
        _check(bad, "new broker welcome", None, seen[0])
    run(go())
    assert (db.get_broker(uid) or {}).get("pronoun") in (None, ""), "welcome must not choose"
    h.close()
    assert not bad, bad


def test_choice_reply_uses_the_chosen_word(monkeypatch, tmp_path):
    h = Harness(monkeypatch, tmp_path)
    bad = []

    async def go():
        for i, (code, p) in enumerate((("anh", "anh"), ("chi", "chị"))):
            uid = 8310 + i
            await h.call(bot.cmd_start, uid, text="/start", args=[])
            since = len(h.outbox)
            await h.tap(uid, f"onboard2:pronoun:{code}")
            assert db.get_broker(uid)["pronoun"] == p
            seen = h.texts_to(uid, since)
            assert seen, (p, "no reply to the choice")
            _check(bad, "reply to the choice", p, seen[-1])
    run(go())
    h.close()
    assert not bad, bad


def test_old_broker_without_choice_is_asked_with_ban(monkeypatch, tmp_path):
    h = Harness(monkeypatch, tmp_path)
    uid = h.broker(8320, None)                    # has a phone, never chose
    bad = []

    async def go():
        since = len(h.outbox)
        await h.call(bot.cmd_start, uid, text="/start", args=[])
        seen = h.texts_to(uid, since)
        ask = [t for t in seen if "hay chị" in t]
        assert ask, [plain(t)[:80] for t in seen]
        if plain(ask[-1]) != "Em gọi anh hay chị ạ?":   # Khanh 05/12: nguyên văn, không có chữ xưng hô
            bad.append(("pronoun question", plain(ask[-1])))
    run(go())
    h.close()
    assert not bad, bad


def test_returning_greeting_and_contacts_card(monkeypatch, tmp_path):
    h = Harness(monkeypatch, tmp_path)
    ids = h.three(8330)
    bad = []

    async def go():
        for p, uid in ids.items():
            since = len(h.outbox)
            await h.call(bot.cmd_start, uid, text="/start", args=[])
            greet = [t for t in h.texts_to(uid, since) if t.startswith("Chào")]
            assert greet, (p, [plain(t)[:60] for t in h.texts_to(uid, since)])
            first_line = greet[0].split("\n", 1)[0]
            _check(bad, "returning greeting", p, first_line)
            since = len(h.outbox)
            await h.call(bot.cmd_contacts, uid, text="/contacts")
            card = h.one_with(uid, "THÔNG TIN CỦA", since)
            _check(bad, "contacts card", p, card)
    run(go())
    h.close()
    assert not bad, bad
