"""SPONSOR1 (07/12/2026) — sổ cái credit quảng cáo + chỗ giữ. Đặc tả: docs/research/sponsor-credit-1-spec-07-12.md mục 2.

ACCEPTANCE FILE: Opus viết trước code. Codex không sửa, đổi tên, skip hay xfail; chỉ sửa mã sản phẩm.
Run: python -m pytest tests/acceptance/sponsor_credit_1 --timeout=120 -q
"""
import os
import sqlite3
import sys
import threading

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
for p in (os.path.join(ROOT, "tests"), ROOT):
    if p not in sys.path:
        sys.path.insert(0, p)

from core import config  # noqa: E402
import db  # noqa: E402

MG = 88101
MG2 = 88102


@pytest.fixture
def sc(monkeypatch, tmp_path):
    path = str(tmp_path / "sponsor1.db")
    monkeypatch.setenv("BOT_DB_PATH", path)
    monkeypatch.setattr(config, "DB_PATH", path)
    db.init_db()
    db.init_db()            # idempotent
    for b in (MG, MG2):
        db.get_or_create_broker(b, str(b), "Broker %s" % b)
    from db import sponsor_credit
    return sponsor_credit


def _rows(table):
    con = sqlite3.connect(config.DB_PATH)
    try:
        return con.execute("SELECT * FROM %s" % table).fetchall()
    finally:
        con.close()


def test_tables_exist_and_empty_balance_is_zero(sc):
    for t in ("sponsor_credit_ledger", "sponsor_holds", "sponsor_topups"):
        assert _rows(t) == []
    assert sc.total(MG) == 0 and sc.available(MG) == 0 and sc.held_count(MG) == 0
    assert sc.has_history(MG) is False


def test_grant_adds_one_row_and_balance(sc):
    sc.grant(MG, 5, actor="admin", note="thử")
    assert sc.total(MG) == 5 and sc.available(MG) == 5
    assert sc.total(MG2) == 0, "balance is per broker"
    assert sc.has_history(MG) is True
    assert len(_rows("sponsor_credit_ledger")) == 1


@pytest.mark.parametrize("bad", [0, -3])
def test_grant_needs_a_positive_number(sc, bad):
    with pytest.raises(ValueError):
        sc.grant(MG, bad, actor="admin")
    assert _rows("sponsor_credit_ledger") == []


@pytest.mark.parametrize("sql", ["UPDATE sponsor_credit_ledger SET delta = 99",
                                 "DELETE FROM sponsor_credit_ledger"])
def test_ledger_is_append_only(sc, sql):
    sc.grant(MG, 2, actor="admin")
    con = sqlite3.connect(config.DB_PATH)
    try:
        with pytest.raises(sqlite3.DatabaseError) as err:
            con.execute(sql)
            con.commit()
        assert "append-only" in str(err.value)
    finally:
        con.close()
    assert sc.total(MG) == 2


def test_hold_spend_release_cycle(sc):
    sc.grant(MG, 2, actor="admin")
    h1 = sc.hold(501, MG, 9001, offer_key="k1")
    assert h1["ok"] is True
    assert sc.available(MG) == 1 and sc.total(MG) == 2 and sc.held_count(MG) == 1
    assert len(_rows("sponsor_credit_ledger")) == 1, "holding writes no ledger row"

    again = sc.hold(501, MG, 9002)
    assert again["ok"] is False and again["reason"] == "already_held"

    s = sc.spend(h1["hold_id"])
    assert s["ok"] is True
    assert sc.total(MG) == 1 and sc.held_count(MG) == 0 and sc.available(MG) == 1
    spends = [r for r in _rows("sponsor_credit_ledger") if "spend" in r]
    assert len(spends) == 1
    s2 = sc.spend(h1["hold_id"])
    assert s2["ok"] is False and s2["reason"] == "not_held"
    assert sc.total(MG) == 1, "a second spend never charges twice"

    h2 = sc.hold(502, MG, 9001)
    assert h2["ok"] is True and sc.available(MG) == 0
    r = sc.release(h2["hold_id"], "7_days_unopened")
    assert r["ok"] is True
    assert sc.available(MG) == 1 and sc.total(MG) == 1
    assert sc.release(h2["hold_id"], "again")["ok"] is False
    assert sc.spend(h2["hold_id"])["ok"] is False, "a released hold cannot be spent"
    assert sc.total(MG) == 1


def test_hold_needs_available_credit(sc):
    first = sc.hold(601, MG, 9001)
    assert first["ok"] is False and first["reason"] == "no_credit"
    assert sc.held_count(MG) == 0
    sc.grant(MG, 1, actor="admin")
    assert sc.hold(601, MG, 9001)["ok"] is True
    other = sc.hold(602, MG, 9003)
    assert other["ok"] is False and other["reason"] == "no_credit", "1 credit held → nothing left to hold"


def test_parallel_holds_on_one_credit_give_exactly_one(sc):
    sc.grant(MG, 1, actor="admin")
    results, start = [], threading.Barrier(8)

    def go(i):
        start.wait()
        results.append(sc.hold(700 + i, MG, 9000 + i))
    ts = [threading.Thread(target=go, args=(i,)) for i in range(8)]
    for t in ts:
        t.start()
    for t in ts:
        t.join(timeout=30)
    assert sum(1 for r in results if r["ok"]) == 1, results
    assert sc.available(MG) == 0 and sc.held_count(MG) == 1


def test_parallel_holds_same_request_broker_give_one(sc):
    sc.grant(MG, 5, actor="admin")
    results, start = [], threading.Barrier(6)

    def go():
        start.wait()
        results.append(sc.hold(800, MG, 9001))
    ts = [threading.Thread(target=go) for _ in range(6)]
    for t in ts:
        t.start()
    for t in ts:
        t.join(timeout=30)
    assert sum(1 for r in results if r["ok"]) == 1
    assert sc.held_count(MG) == 1


def test_adjust_cannot_go_below_held(sc):
    sc.grant(MG, 2, actor="admin")
    sc.hold(900, MG, 9001)
    sc.adjust(MG, -1, actor="admin", note="trả lại")
    assert sc.total(MG) == 1 and sc.available(MG) == 0
    with pytest.raises(ValueError):
        sc.adjust(MG, -1, actor="admin", note="quá tay")
    assert sc.total(MG) == 1
    with pytest.raises(ValueError):
        sc.adjust(MG, 0, actor="admin", note="không")


def test_topup_one_pending_and_atomic_decision(sc):
    t = sc.create_topup(MG, 50_000, 10, 5_000, sent_at=1000.5)
    assert isinstance(t, int)
    assert sc.create_topup(MG, 100_000, 20, 5_000, sent_at=1001.0) is None, "one pending topup per broker"
    assert sc.pending_topup(MG)["credits"] == 10
    assert sc.decide_topup(t, "confirm", expected_sent_at=999.0, actor="ops")["state"] == "changed"
    assert sc.total(MG) == 0
    won = sc.decide_topup(t, "confirm", expected_sent_at=1000.5, actor="ops")
    assert won["state"] == "approved" and won["decided_now"] is True and won["credits"] == 10
    lost = sc.decide_topup(t, "confirm", expected_sent_at=1000.5, actor="ops")
    assert lost["decided_now"] is False
    assert sc.total(MG) == 10
    topups = [r for r in _rows("sponsor_credit_ledger") if "topup" in r]
    assert len(topups) == 1
    assert sc.pending_topup(MG) is None
    t2 = sc.create_topup(MG, 50_000, 10, 5_000, sent_at=2000.0)
    rej = sc.decide_topup(t2, "reject", expected_sent_at=2000.0, actor="ops")
    assert rej["state"] == "rejected" and rej["decided_now"] is True
    assert sc.total(MG) == 10


def test_parallel_confirms_add_credit_once(sc):
    t = sc.create_topup(MG, 50_000, 10, 5_000, sent_at=3000.0)
    out, start = [], threading.Barrier(6)

    def go():
        start.wait()
        out.append(sc.decide_topup(t, "confirm", expected_sent_at=3000.0, actor="ops"))
    ts = [threading.Thread(target=go) for _ in range(6)]
    for x in ts:
        x.start()
    for x in ts:
        x.join(timeout=30)
    assert sum(1 for r in out if r["decided_now"]) == 1
    assert sc.total(MG) == 10
