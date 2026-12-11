"""ADMINCFG-APPLY (Khanh 09/12/2026): three admin settings that were read live in one place and as a constant in another.

DEBT_GRACE_DAYS (overdue_fees vs payable_fees), LEAD_BROKERS_PER_ROUND (invite vs the "round is full" check of
request_more), GROUPGATE_CHAT_ID / RENTERGATE_CHAT_ID (membership answers kept 10 minutes for the OLD group).
Run: python -m pytest tests/test_admincfg_apply_09_12.py -q --timeout=120
"""
import os
import sqlite3
import sys
from contextlib import closing

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for p in (ROOT, os.path.join(ROOT, "webapp")):
    if p not in sys.path:
        sys.path.insert(0, p)

from core import config, group_gate, renter_gate  # noqa: E402
from db import deals, lead_priority, settings  # noqa: E402

ADMIN = 777


@pytest.fixture(autouse=True)
def _world(monkeypatch, tmp_path):
    import db
    monkeypatch.setattr(config, "DB_PATH", str(tmp_path / "s.db"))
    db.init_db()
    monkeypatch.setattr(config, "is_admin", lambda actor: actor == ADMIN)
    monkeypatch.setattr(config, "ADMIN_TELEGRAM_ID", ADMIN)
    settings._cache.clear()
    group_gate.reset_state()
    renter_gate.reset_state()
    yield
    settings._cache.clear()
    group_gate.reset_state()
    renter_gate.reset_state()


def api_put(key, value):
    from webapp import api_admin
    body, status = api_admin.put_setting_api(ADMIN, {"key": key, "value": value})
    assert status == 200, body
    return body


def test_grace_days_overdue_and_payable_agree(monkeypatch):
    now = 1_800_000_000
    monkeypatch.setattr(deals, "unpaid_deals",
                        lambda *a, **k: [{"id": "d1", "closed_at": now - 10 * 86400 - 60}])
    import db.deal_source as ds
    monkeypatch.setattr(ds, "deal_fee_vnd", lambda deal: 1_000_000)
    assert deals.overdue_fees(1, now=now)["count"] == 1
    assert deals.payable_fees(1, now=now)["overdue_count"] == 1
    # money keys go through settings.set here (the API files them as a 7-day pending Terms version)
    settings.set("DEBT_GRACE_DAYS", 14, ADMIN, source="webapp")
    assert deals.overdue_fees(1, now=now)["count"] == 0
    pay = deals.payable_fees(1, now=now)
    assert pay["overdue_count"] == 0 and pay["oldest_overdue_days"] == 0
    settings.set("DEBT_GRACE_DAYS", 3, ADMIN, source="webapp")
    assert (deals.overdue_fees(1, now=now)["oldest_overdue_days"]
            == deals.payable_fees(1, now=now)["oldest_overdue_days"] == 7)


def test_debt_sentences_use_live_grace_days():
    """DEBTDAYS (Khanh 11/12): the debt sentences sent to a broker say the live grace days, 7 by default."""
    from account import debt_text
    from db import listing_rules
    debt = {"count": 2, "total_vnd": 3_000_000, "oldest_overdue_days": 9}
    assert "khoản phí quá 7 ngày, tổng" in debt_text.c1_text(1, debt)
    assert "còn phí quá 7 ngày chưa thanh toán" in listing_rules.listing_status_refusal_text("debt_overdue", 1)
    settings.set("DEBT_GRACE_DAYS", 10, ADMIN, source="webapp")
    assert "khoản phí quá 10 ngày, tổng" in debt_text.c1_text(1, debt)
    assert "còn phí quá 10 ngày chưa thanh toán" in listing_rules.listing_status_refusal_text("debt_overdue", 1)


def test_ops_fee_alert_first_mark_follows_grace(monkeypatch):
    import db
    from account import ops_signals_money as osm
    from db.core import connect
    now = 1_800_000_000.0
    with closing(connect()) as conn:
        conn.execute("INSERT INTO brokers(user_id, name, created_at, updated_at) VALUES (5, 'x', 1.0, 1.0)")
        conn.commit()
    monkeypatch.setattr(db, "unpaid_deals", lambda *a, **k: [{"id": "d1", "closed_at": now - 10 * 86400,
                                                              "fee_vnd": 100000, "bill_sent_at": None}])
    import db.deal_source as ds
    monkeypatch.setattr(ds, "fee_enforced", lambda path=None: True)
    monkeypatch.setattr(osm.premium, "premium_expiry_suppressed", lambda path=None: False)
    monkeypatch.setattr(osm, "_name", lambda *a, **k: "x")
    assert [s["data"]["mark"] for s in osm.fee_overdue(now)] == [7]
    settings.set("DEBT_GRACE_DAYS", 14, ADMIN, source="webapp")
    assert osm.fee_overdue(now) == []


def test_lead_brokers_per_round_api_change_reaches_the_full_round_check(monkeypatch):
    from db import lead_more
    from db import renter as renter_db
    from renter import renter_rules

    def fresh():
        c = sqlite3.connect(":memory:")
        c.row_factory = sqlite3.Row
        c.executescript("CREATE TABLE lead_rounds(match_request_id TEXT, round INT, opened_at REAL, "
                        "PRIMARY KEY(match_request_id, round));"
                        "CREATE TABLE match_responses(request_id TEXT);")
        c.execute("INSERT INTO lead_rounds VALUES ('m1', 1, 1.0)")
        for _ in range(3):
            c.execute("INSERT INTO match_responses VALUES ('m1')")
        c.commit()
        return c

    monkeypatch.setattr(lead_priority, "can_request_more", lambda *a, **k: {"ok": True, "match_request_id": "m1"})
    monkeypatch.setattr(renter_db, "get_request", lambda rid: None)
    monkeypatch.setattr(renter_db, "connect", fresh)
    monkeypatch.setattr(lead_more, "log", lambda *a, **k: None)
    monkeypatch.setattr(lead_priority, "round_state", lambda *a, **k: {"cap": 6})
    assert renter_rules.request_more(42, "r1", 1_800_000_000)["reason"] == "not_full"      # 3 held < 5 per round
    api_put("LEAD_BROKERS_PER_ROUND", 3)
    settings._cache.clear()
    out = renter_rules.request_more(42, "r1", 1_800_000_000)
    assert out.get("reason") != "not_full" and out["ok"] is True                           # 3 held >= 3 per round
    assert lead_priority.brokers_per_round() == 3


@pytest.mark.parametrize("mod,key,enable", [(group_gate, "GROUPGATE_CHAT_ID", "GROUPGATE_ENABLED"),
                                            (renter_gate, "RENTERGATE_CHAT_ID", None)])
def test_changing_the_gate_group_drops_old_answers_within_the_settings_cache(monkeypatch, mod, key, enable):
    clock = [1_800_000_000.0]
    monkeypatch.setattr(mod, "_clock", lambda: clock[0])
    monkeypatch.setattr(mod, "exempt", lambda uid: False)
    api_put(key, "-1001")
    if enable:
        settings.set(enable, True, ADMIN, source="webapp")
    else:
        settings.set("RENTERGATE_MODE", 2, ADMIN, source="webapp")
        monkeypatch.setattr(mod, "has_pass", lambda uid: False)
    settings._cache.clear()
    members = {-1001: True, -1002: False}
    asked = []

    def fetch(chat, uid):
        asked.append(chat)
        return ("member" if members[chat] else "left", None)

    assert mod.allowed(900, fetch=fetch) is True and asked == [-1001]
    clock[0] += 120                                          # inside the 10 minute positive cache
    assert mod.allowed(900, fetch=fetch) is True and asked == [-1001]          # unchanged group: cache kept
    api_put(key, "-1002")
    clock[0] += 2.1                                          # the settings cache lives 2 s
    assert mod.allowed(900, fetch=fetch) is False and asked == [-1001, -1002]  # old member loses access

    def broken(chat, uid):
        raise RuntimeError("down")
    api_put(key, "-1001")                                    # back to the first group, Telegram down
    clock[0] += 2.1
    assert mod.allowed(900, fetch=broken) is False           # the 24 h grace memory of the old group is gone
