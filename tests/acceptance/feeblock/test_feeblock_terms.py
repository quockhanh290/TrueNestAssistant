"""FEEBLOCK, terms acceptance table + the one gate function (spec sections 3 and 5).

Contract fixed by this test file (spec 5.2):
- db.broker_terms.CURRENT_VERSION: str, the version the broker must have accepted.
- db.broker_terms.accept(broker_id, version) -> appends ONE row to broker_terms_acceptance
  (broker_id, terms_version, accepted_at); never updates or deletes a row.
- db.broker_terms.has_accepted(broker_id, version=None) -> bool (None = CURRENT_VERSION).
- db.broker_terms.can_receive_truenest_clients(broker_id) -> (bool, reason); reason None when True, else
  "fee_overdue" (checked first: the broker can act on it) or "terms_missing".
All red today: the module does not exist (the harness turns the ImportError into an assertion).
"""
import pathlib
import sqlite3
import sys
from contextlib import closing

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

from feeblock_harness import (  # noqa: E402
    DAY, HOUR, L, M, T, accept, current_version, gate, need_fn, owe, pay, premium, prod, rw,
)


def _rows(rw, uid):
    return rw.q("SELECT * FROM broker_terms_acceptance WHERE broker_id=? ORDER BY rowid", uid)


def test_accepting_writes_one_row_with_version_and_time(rw):
    rw.named_broker(L)
    accept(L)
    rows = _rows(rw, L)
    assert len(rows) == 1
    assert rows[0]["terms_version"] == current_version()
    assert abs(float(rows[0]["accepted_at"]) - rw.clock.t) < 5


def test_the_table_only_grows(rw):
    """Append only: accepting again (same or new version) adds a row, the first row is never changed."""
    rw.named_broker(L)
    accept(L)
    first = _rows(rw, L)[0]
    rw.clock.advance(3600)
    accept(L)
    accept(L, "test-next-version")
    rows = _rows(rw, L)
    assert len(rows) == 3
    assert rows[0] == first


def test_a_new_terms_version_must_be_accepted_again(rw, monkeypatch):
    rw.named_broker(L)
    accept(L)
    has = need_fn("has_accepted")
    assert has(L) is True
    mod = sys.modules["db.broker_terms"]
    monkeypatch.setattr(mod, "CURRENT_VERSION", current_version() + "-next")
    assert has(L) is False
    assert gate(L) == (False, "terms_missing")
    accept(L)
    assert has(L) is True and gate(L) == (True, None)


def test_without_acceptance_the_gate_says_terms_missing(rw):
    rw.named_broker(M)
    assert gate(M) == (False, "terms_missing")


def test_accepted_and_clean_broker_may_receive(rw):
    rw.named_broker(T)
    accept(T)
    assert gate(T) == (True, None)


def test_overdue_fee_wins_over_terms_and_premium_does_not_help(rw):
    """One function, both rules. Debt is reported first: it is the one the broker can fix by paying."""
    premium(rw, L)
    owe(rw, L, 8)
    assert gate(L) == (False, "fee_overdue")
    accept(L)
    assert gate(L) == (False, "fee_overdue")


def test_grace_boundary_and_payment_in_the_gate(rw):
    """4.1 + 4.2: 7 days 23 hours open, 8 days closed, paid open again at once."""
    rw.named_broker(L)
    accept(L)
    young = owe(rw, L, 7 + 23 * HOUR / DAY)
    assert gate(L) == (True, None)
    pay(rw, young)
    old = owe(rw, L, 8)
    assert gate(L) == (False, "fee_overdue")
    pay(rw, old)
    assert gate(L) == (True, None)


def test_every_plan_card_says_premium_does_not_include_truenest_clients(rw):
    """Khanh 01/12: Premium does NOT include clients introduced by TrueNest; the TrueNest fee applies to every plan.
    db.brokers.plan_cards is the one catalogue of the bot /premium screen, mini app v2 and v3 and /api/premium/status,
    so the sentence lives there as "note_vi" on every card (not as a benefit bullet). Red today."""
    cards = prod("db.brokers").plan_cards()
    assert {c["tier"] for c in cards} >= {"free", "premium"}
    for card in cards:
        note = (card.get("note_vi") or "").lower()
        assert "không miễn phí giới thiệu khách" in note and "truenest" in note and "mọi gói" in note, (card["tier"], note)


def test_accept_rejects_an_unknown_broker_or_empty_version(rw):
    """No row for a broker that does not exist or for an empty version string."""
    fn = need_fn("accept")
    for bad in ((999_999_001, current_version()), (L, "")):
        try:
            fn(*bad)
        except (ValueError, TypeError):
            pass
    with closing(sqlite3.connect(rw.path)) as conn:
        try:
            n = conn.execute("SELECT COUNT(*) FROM broker_terms_acceptance").fetchone()[0]
        except sqlite3.OperationalError:
            n = 0
    assert n == 0
