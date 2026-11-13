"""ACCEPTANCE FILE (rule R21): written by the gate (S2CFAST gate-1, Opus).
Do not edit, rename, skip or xfail. Spec: .coord/s2cfast/spec.md section 1.

Spec 1.1: every tap of the send-to-client flow is answered exactly once.
feat_sendclient._acked answers in its `finally` when the handler left without
calling _ack. These tests pin every such exit found on f8d4a1f:

  * s2c_toggle, the session's client is not this broker's any more
    (deleted after the picker opened, or the session points at another
    broker's client): require_owned_client edits the screen and the handler
    returns before any _ack (feat_sendclient.py ~401-403);
  * s2c_toggle, the ownership lookup itself fails (database error) before _ack;
  * s2c_done, nothing ticked, building the alert fails before _ack is called.

Each tap must get exactly one answer: not 0 (Telegram keeps the spinner) and
not 2 (Telegram rejects the second; strict harness raises on it). Behaviour
only, no literal texts.
"""
import pytest

import db
from broker_clients import feat_sendclient
from s2c_harness import Harness

A, B = 83111, 83112


@pytest.fixture
def h(monkeypatch, tmp_path):
    harness = Harness(monkeypatch, tmp_path, strict=True)
    harness.broker(A)
    return harness


def _count(h, qid):
    got = h.answers_of(qid)
    return len(got), [(a["data"], a["text"], a["show_alert"]) for a in got]


def _picker_open(h):
    lids = h.listings(A, 2)
    cid = h.client(A)
    h.tap(A, f"send2client:start:{cid}")
    assert h.errors == [], h.errors
    assert h.ctx(A).user_data.get("send2client"), "picker session not opened"
    return cid, lids


def test_noack_toggle_after_client_deleted_answers_once(h):
    cid, lids = _picker_open(h)
    db.delete_client(cid, broker_id=A)
    cur, qid = h.tap(A, f"send2client:toggle:{lids[0]}")
    assert h.errors == [], h.errors
    n, got = _count(h, qid)
    assert n == 1, got
    # the missing-client path was really taken: screen changed, session dropped
    assert h.to(A, cur), "no screen change on the missing-client path"
    assert not h.ctx(A).user_data.get("send2client")


def test_noack_toggle_with_client_of_another_broker_answers_once(h):
    h.broker(B)
    _cid, lids = _picker_open(h)
    other = h.client(B, name="Mai")
    h.ctx(A).user_data["send2client"]["client_id"] = other
    cur, qid = h.tap(A, f"send2client:toggle:{lids[0]}")
    assert h.errors == [], h.errors
    n, got = _count(h, qid)
    assert n == 1, got
    assert h.to(A, cur), "no screen change on the not-owned path"
    assert not h.ctx(A).user_data.get("send2client")
    assert db.get_client(other) is not None   # B's client untouched


def test_noack_toggle_when_ownership_lookup_fails_answers_once(h, monkeypatch):
    _cid, lids = _picker_open(h)

    async def boom(*_a, **_k):
        raise RuntimeError("db down")

    monkeypatch.setattr(feat_sendclient, "require_owned_client", boom)
    _cur, qid = h.tap(A, f"send2client:toggle:{lids[0]}")
    assert h.errors, "the failure must still surface to bot.on_error"
    n, got = _count(h, qid)
    assert n == 1, got


def test_noack_done_when_alert_build_fails_answers_once(h, monkeypatch):
    _picker_open(h)                     # nothing ticked

    def boom(*_a, **_k):
        raise RuntimeError("pronoun lookup failed")

    monkeypatch.setattr(feat_sendclient, "get_pronoun", boom)
    _cur, qid = h.tap(A, "send2client:done")
    assert h.errors, "the failure must still surface to bot.on_error"
    n, got = _count(h, qid)
    assert n == 1, got
