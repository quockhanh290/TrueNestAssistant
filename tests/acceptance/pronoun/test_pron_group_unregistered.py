"""PRONOUN-1 acceptance: owner answers 23/10.

Q1: a sentence that addresses both brokers of a cross-broker match says
"2 bạn", never "2 anh" (feat_match: the accept wait line and the two
"Kết nối thành công" cards). The rest of a sentence that addresses one broker
still uses that broker's word.

Q4: a person with no broker row (never pressed /start) is addressed "bạn";
"Anh/chị chưa đăng ký" goes. The word still comes from the one shared
function (db.brokers.broker_pronoun answers "bạn" for a missing broker), not
from a fixed "bạn" literal (test_pron_inventory checks the literal side).

Real handlers: feat_match.match_connect_accept, feat_match._reveal_contacts,
feat_match.cmd_matchstats, feat_referral.cmd_moi. The match request rows are
stubbed (db.set_match_consent, db.get_match_request, db.bump_match_stats):
the text, not the consent logic, is under test.
"""
import re

import pytest

import db
from broker_clients import feat_match
from account import feat_referral
from pron_harness import Harness, KINDS, address_problems, plain, run, word_for


GROUP_OK = re.compile(r"(?<!\w)2 bạn(?!\w)")
GROUP_OLD = re.compile(r"(?<!\w)2 (anh|chị)(?!\w)", re.I)


def test_accept_wait_line_says_2_ban(monkeypatch, tmp_path):
    h = Harness(monkeypatch, tmp_path)
    ids = h.three(9100)
    monkeypatch.setattr(db, "set_match_consent", lambda *a, **k: ({"id": "r1"}, False))
    bad = []

    async def go():
        for p, uid in ids.items():
            since = len(h.outbox)
            await h.call(feat_match.match_connect_accept, uid, data="mresp:accept:r1")
            got = h.texts_to(uid, since)
            assert got, (p, "no reply to the accept tap")
            t = plain(got[-1])
            if not GROUP_OK.search(t) or GROUP_OLD.search(t):
                bad.append((word_for(p), "group address", t))
            probs = address_problems(t, p)
            if probs:
                bad.append((word_for(p), probs, t))
    run(go())
    h.close()
    assert not bad, bad


def test_connected_cards_say_2_ban(monkeypatch, tmp_path):
    h = Harness(monkeypatch, tmp_path)
    ids = list(h.three(9200).items())
    monkeypatch.setattr(db, "bump_match_stats", lambda *a, **k: None)
    bad = []

    async def go():
        # each kind once as requester and once as responder
        for (pq, requester), (pr, responder) in zip(ids, ids[1:] + ids[:1]):
            monkeypatch.setattr(db, "get_match_request", lambda rid, _r=requester: {"broker_id": _r, "id": rid})
            since = len(h.outbox)
            await feat_match._reveal_contacts(h.ctx(responder), "r1", responder)
            for p, uid in ((pq, requester), (pr, responder)):
                got = h.texts_to(uid, since)
                assert got, (word_for(p), uid, "no contact card")
                t = plain(got[-1])
                if not GROUP_OK.search(t) or GROUP_OLD.search(t):
                    bad.append((word_for(p), "group address", t[-80:]))
    run(go())
    h.close()
    assert not bad, bad


def test_unregistered_person_is_addressed_ban(monkeypatch, tmp_path):
    h = Harness(monkeypatch, tmp_path)
    stranger = 9399
    assert db.get_broker(stranger) is None
    bad = []

    async def go():
        for handler, text in ((feat_match.cmd_matchstats, "/matchstats"),
                              (feat_referral.cmd_moi, "/moi")):
            since = len(h.outbox)
            await h.call(handler, stranger, text=text)
            got = h.texts_to(stranger, since)
            assert got, (text, "no reply")
            probs = address_problems(got[-1], None)
            if probs:
                bad.append((text, probs, plain(got[-1])))
    run(go())
    h.close()
    assert not bad, bad
