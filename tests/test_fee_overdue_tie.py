"""R2REMIND 02/12: two unpaid deals with the same closed_at (deals are dated by day) must not be ordered by the
random uuid in deals.id. Before the fix the ops alert key "fee_overdue:<broker>:<oldest deal>" changed whenever a
same-day deal got a smaller uuid, so the open alert went stale (opsact r2 remind tests were red about half the time).
"""
import sqlite3

import pytest

import db
from account import ops_signals_money

BROKER = 8101

@pytest.fixture(autouse=True)
def _fee_on(monkeypatch):
    # FEETOGGLE 04/12: nợ chỉ chặn/nhắc khi đang thu phí (Q1 «treo»)
    monkeypatch.setenv("TRUENEST_FEE_ENABLED", "true")
DAY = 86400
NOW = 1_795_000_000.0


def test_same_day_deals_keep_the_first_recorded_as_oldest(tmp_path):
    path = str(tmp_path / "tie.db")
    db.init_db(path)
    db.get_or_create_broker(BROKER, username="mg1", display_name="Lan Anh", path=path)
    closed = NOW - 8 * DAY
    first = db.create_deal(BROKER, client_name="A", commission_vnd=47_000_000, closed_at=closed, path=path)
    second = db.create_deal(BROKER, client_name="B", commission_vnd=47_000_000, closed_at=closed, path=path)
    with sqlite3.connect(path) as conn:
        conn.execute("UPDATE deals SET fee_rate=0.3, fee_vnd=1, fee_reason='charged'")
        # force the worst case: the later deal has the smaller id
        conn.execute("UPDATE deals SET id='deal:000000000000' WHERE id=?", (second,))
        conn.execute("UPDATE deals SET id='deal:ffffffffffff' WHERE id=?", (first,))
    # unpaid_deals keeps its id order on a tie (OPSACT2C bill list pins it); only the alert key must not follow it
    assert [d["client_name"] for d in db.unpaid_deals(BROKER, path=path)] == ["B", "A"]
    items = [i for i in ops_signals_money.fee_overdue(NOW, path=path) if i["target"] == str(BROKER)]
    assert len(items) == 1
    assert items[0]["key"] == f"fee_overdue:{BROKER}:deal:ffffffffffff:7"
    assert items[0]["data"]["count"] == 2
