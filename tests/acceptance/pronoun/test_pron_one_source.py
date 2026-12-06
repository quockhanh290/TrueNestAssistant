"""PRONOUN acceptance: one source for the word (spec section 4).

db.brokers.broker_pronoun(broker_id, broker=None) returns "anh", "chị" or
"bạn" (never chosen). utils.get_pronoun is that function or calls it; the
mini app learns the same word from GET /api/profile field "address". A
replaced domain function must be followed by both, so no second rule can hide
in utils or in the web layer.
"""
import pytest

import db
import db.brokers as brokers
from core import utils
from parity_helpers import web_call
from pron_harness import Harness, KINDS, word_for

# Refreshed on 3d84d4a: db.brokers.broker_pronoun exists on main (ERR1-CLEAN /
# HOIAN, db/brokers.py:34) and gives anh, chị, bạn and bạn for an unknown
# broker, so test_domain_function_gives_the_owners_word is a GUARD (no xfail).
# utils.get_pronoun still has its own rule (utils.py:298) and /api/profile has
# no "address": those two tests stay strict xfail.
XFAIL = pytest.mark.xfail(strict=True, raises=AssertionError,
                          reason="PRONOUN not built yet (gate round 0)")


def _domain():
    fn = getattr(brokers, "broker_pronoun", None)
    assert callable(fn), "db.brokers.broker_pronoun is missing"
    return fn


def test_domain_function_gives_the_owners_word(monkeypatch, tmp_path):
    h = Harness(monkeypatch, tmp_path)
    ids = h.three(8000)
    fn = _domain()
    got = {p: (fn(uid), fn(uid, broker=db.get_broker(uid))) for p, uid in ids.items()}
    want = {p: (word_for(p), word_for(p)) for p in KINDS}
    assert got == want, got
    assert fn(8999) == "anh/chị", fn(8999)          # unknown broker
    h.close()


def test_utils_get_pronoun_follows_the_domain_function(monkeypatch, tmp_path):
    h = Harness(monkeypatch, tmp_path)
    ids = h.three(8100)
    orig = _domain()
    assert {p: utils.get_pronoun(uid) for p, uid in ids.items()} == \
        {p: word_for(p) for p in KINDS}
    if utils.get_pronoun is orig:
        return                                   # a plain alias is one source
    marker = "⟨domain⟩"
    fake = lambda *_a, **_k: marker
    for mod in (brokers, db, utils):
        for name, val in list(vars(mod).items()):
            if val is orig:
                monkeypatch.setattr(mod, name, fake)
    got = {p: (utils.get_pronoun(uid), utils.get_pronoun(uid, db.get_broker(uid)))
           for p, uid in ids.items()}
    assert all(v == (marker, marker) for v in got.values()), got
    h.close()


def test_profile_address_equals_bot_word_and_follows_domain(monkeypatch, tmp_path):
    h = Harness(monkeypatch, tmp_path)
    ids = h.three(8200)
    web = {}
    for p, uid in ids.items():
        st, body = web_call("GET", "/api/profile", None, uid)
        assert st == 200, (p, st, body)
        web[p] = body.get("address")
    bot = {p: utils.get_pronoun(uid) for p, uid in ids.items()}
    assert web == bot == {p: word_for(p) for p in KINDS}, (web, bot)
    orig = _domain()
    marker = "⟨domain⟩"
    for mod in (brokers, db):
        for name, val in list(vars(mod).items()):
            if val is orig:
                monkeypatch.setattr(mod, name, lambda *_a, **_k: marker)
    st, body = web_call("GET", "/api/profile", None, ids["chị"])
    assert body.get("address") == marker, body.get("address")
    h.close()
