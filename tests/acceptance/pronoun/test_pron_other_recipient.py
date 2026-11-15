"""PRONOUN acceptance: a message sent to a broker other than the one who
acted uses the receiver's word (spec section 3.5).

Real paths: bot.cmd_start with an invite link (the inviter is told), and the
pilot end message sent by feat_match.process_outbox_notifications (today
feat_payment.pilot_ended_text turns any word other than anh, chị, anh/chị
into "anh", so a broker who never chose would read "anh" once utils says
"bạn").
"""
import asyncio
from types import SimpleNamespace

import pytest

import bot
from core import config
import db
import db.gate as gate
from broker_clients import feat_match
from pron_harness import Harness, KINDS, address_problems, plain, run, word_for

XFAIL = pytest.mark.xfail(strict=True, raises=AssertionError,
                          reason="PRONOUN-1 not built yet (gate round 0)")
# REQSPECS-CLEAN round 2 fixed the visible pilot end text. Refreshed on 3d84d4a:
# it passes on main for anh, chị and never chosen, so the marker is dropped and
# the test is a GUARD. pilot_ended_text still keeps its own list of words
# (feat_payment.py:91-93): that second rule stays pinned by
# test_pron_inventory.py::test_no_second_pronoun_rule_outside_db_brokers.


def _check(bad, where, p, text):
    probs = address_problems(text, p)
    if probs:
        bad.append((where, word_for(p), probs, plain(text)[:200]))


def test_invite_announcement_uses_the_inviters_word(monkeypatch, tmp_path):
    h = Harness(monkeypatch, tmp_path)
    inviters = h.three(8400)
    bad = []

    async def go():
        for i, (p, inviter) in enumerate(inviters.items()):
            invitee = 8450 + i
            since = len(h.outbox)
            await h.call(bot.cmd_start, invitee, text=f"/start ref_{inviter}",
                         args=[f"ref_{inviter}"])
            got = h.texts_to(inviter, since)
            assert got, (p, "inviter was not told")
            _check(bad, "invite announcement", p, got[-1])
    run(go())
    h.close()
    assert not bad, bad


def test_pilot_end_message_uses_each_brokers_word(monkeypatch, tmp_path):
    h = Harness(monkeypatch, tmp_path)
    admin = 8490
    monkeypatch.setattr(config, "ADMIN_TELEGRAM_ID", admin)
    ids = h.three(8500)
    gate.set_pilot_mode(admin, True)
    for uid in ids.values():
        gate.note_bot_use(uid)
    gate.set_pilot_mode(admin, False)

    class Bot:
        sent = []

        async def send_message(self, **kw):
            self.sent.append(kw)

    fake = Bot()
    asyncio.run(feat_match.process_outbox_notifications(
        SimpleNamespace(bot=fake), _release_expired=False))
    by_uid = {kw["chat_id"]: kw["text"] for kw in fake.sent}
    bad = []
    for p, uid in ids.items():
        assert uid in by_uid, (p, "no pilot end message", list(by_uid))
        _check(bad, "pilot end", p, by_uid[uid])
    h.close()
    assert not bad, bad
