"""SENDLINK acceptance, added by the gate in round 3 (NEW, rule G1: reproduces
a product bug measured on the round 3 hand-in; the same test passes on the
round 2 hand-in, so it is a round 3 regression).

ACCEPTANCE FILE (rule R21): Codex must not edit, rename or skip anything here;
only the gate removes the xfail mark once the product is fixed.

Bug: db/send_rules.dropped_listing_ids ignores the client-level and plan-level
refusals, so for a cancelled client whose selection also holds a deleted
listing the bot reopens the picker instead of showing the cancelled-client
refusal text.
"""
import pytest

from sl_harness import Harness

A = 81977


@pytest.fixture
def h(monkeypatch, tmp_path):
    return Harness(monkeypatch, tmp_path)


@pytest.mark.parametrize("step", ["sent", "lang"])
def test_cancelled_client_with_deleted_listing_shows_the_refusal_text(h, step):
    import db
    from db import client_rules
    h.broker(A)
    cid = h.client(A)
    lids = h.listings(A, 2, tag="GX")
    if step == "sent":
        h.compose(A, cid, lids, "vi")
    else:
        h.tap(A, f"send2client:start:{cid}")
        for lid in lids:
            h.tap(A, f"send2client:toggle:{lid}")
        h.tap(A, "send2client:done")
    db.update_client(cid, broker_id=A, status="cancelled")
    db.set_listing_status(lids[1], "deleted")
    since = h.tap(A, "send2client:sent" if step == "sent" else "send2client:lang:vi")
    assert h.sent_ids(cid) == []
    shown = "\n".join(h.texts(A, since))
    assert client_rules.CLIENT_CANCELLED_REFUSAL_TEXT in shown, shown
