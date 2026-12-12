"""FEEVERSION 06/12 (Khanh): changing TRUENEST_FEE_RATE or TRUENEST_FEE_WINDOW_DAYS creates a new version of the fee
terms (article 6: "Mỗi lần thay đổi là một phiên bản mới. ... cần đồng ý phiên bản mới thì mới tiếp tục nhận khách
TrueNest mới. Khách đang dở luồng không bị ảnh hưởng.").

Choice recorded here: changing back to an earlier value (25% -> 20% -> 25%) is still a change, so it makes a NEW
version (brokers agree again); a set/reset that leaves the value equal makes none.
The file name holds "feeblock" so tests/conftest.py does not stub broker_terms.has_accepted.
"""
import sqlite3

import pytest

from core import config
from db import broker_terms, consent, settings
from db.brokers import get_or_create_broker
from db.core import connect, init_db

ADMIN = 1
OLD_B = 5101      # agreed before the fee change
NEW_B = 5102      # never agreed


@pytest.fixture
def db(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "is_admin", lambda uid: uid == ADMIN)
    path = str(tmp_path / "t.db")
    init_db(path)
    return path


def _clock(monkeypatch, t):
    import db.core as core
    monkeypatch.setattr(core, "_now", lambda: t)
    for mod in (consent, broker_terms, settings):
        if hasattr(mod, "_now"):
            monkeypatch.setattr(mod, "_now", lambda: t)


def test_rate_change_makes_a_new_version_in_the_settings_transaction(db):
    assert broker_terms.current_version(db) == broker_terms.CURRENT_VERSION
    settings.set("TRUENEST_FEE_RATE", 0.20, actor=ADMIN, path=db)
    v1 = broker_terms.current_version(db)
    assert v1 != broker_terms.CURRENT_VERSION
    with connect(db) as conn:
        row = conn.execute("SELECT rate, window_days, audit_id FROM fee_terms_versions WHERE version=?", (v1,)).fetchone()
        audit = conn.execute("SELECT id FROM settings_audit WHERE key='TRUENEST_FEE_RATE' ORDER BY id DESC").fetchone()
    assert (row["rate"], row["window_days"], row["audit_id"]) == (0.20, 90, audit["id"])


def test_back_to_the_old_value_is_a_new_version_and_no_change_is_none(db):
    settings.set("TRUENEST_FEE_RATE", 0.20, actor=ADMIN, path=db)
    v1 = broker_terms.current_version(db)
    settings.set("TRUENEST_FEE_RATE", 0.25, actor=ADMIN, path=db)
    v2 = broker_terms.current_version(db)
    assert v2 not in (v1, broker_terms.CURRENT_VERSION)
    settings.set("TRUENEST_FEE_RATE", 0.25, actor=ADMIN, path=db)          # same value: nothing
    assert broker_terms.current_version(db) == v2
    settings.reset("TRUENEST_FEE_WINDOW_DAYS", actor=ADMIN, path=db)       # no db row: nothing
    assert broker_terms.current_version(db) == v2
    settings.set("TRUENEST_FEE_WINDOW_DAYS", 60, actor=ADMIN, path=db)
    v3 = broker_terms.current_version(db)
    assert v3 != v2
    settings.reset("TRUENEST_FEE_WINDOW_DAYS", actor=ADMIN, path=db)       # 60 -> 90 is a real change
    assert broker_terms.current_version(db) != v3
    with connect(db) as conn:
        assert conn.execute("SELECT window_days FROM fee_terms_versions ORDER BY rowid DESC").fetchone()[0] == 90


def test_other_settings_make_no_version(db):
    settings.set("TRUENEST_FEE_ENABLED", True, actor=ADMIN, path=db)
    assert broker_terms.current_version(db) == broker_terms.CURRENT_VERSION


def test_old_broker_only_stops_new_truenest_clients_and_agreeing_again_reopens(db, monkeypatch):
    settings.set("CONSENT_GATE_ENABLED", True, actor=ADMIN, path=db)
    broker_terms.rule_since(now=900_000.0, path=db)      # terms rule began before everything below
    _clock(monkeypatch, 1_000_000.0)
    get_or_create_broker(OLD_B, path=db)
    consent.accept(OLD_B, consent.TOS_VERSION, consent.PRIVACY_VERSION, path=db)
    assert broker_terms.terms_block(OLD_B, 1_000_100.0, path=db) is False
    in_flight = 1_000_200.0
    _clock(monkeypatch, 1_000_300.0)
    settings.set("TRUENEST_FEE_RATE", 0.20, actor=ADMIN, path=db)
    # (b) agreed to the old version: the bot is not blocked ...
    assert consent.state(OLD_B, path=db) == "ok"
    # ... only new TrueNest clients stop; a client already in flight before the change is kept
    assert broker_terms.terms_block(OLD_B, 1_000_400.0, path=db) is True
    assert broker_terms.terms_block(OLD_B, in_flight, path=db) is False
    assert broker_terms.can_receive_truenest_clients(OLD_B, path=db) == (False, "terms_missing")
    _clock(monkeypatch, 1_000_500.0)
    consent.accept(OLD_B, consent.TOS_VERSION, consent.PRIVACY_VERSION, path=db)
    assert broker_terms.terms_block(OLD_B, 1_000_600.0, path=db) is False
    assert broker_terms.can_receive_truenest_clients(OLD_B, path=db) == (True, None)
    with connect(db) as conn:
        rows = conn.execute("SELECT fee_version, fee_rate, fee_window_days FROM broker_consent "
                            "WHERE broker_id=? AND doc='tos' ORDER BY rowid", (OLD_B,)).fetchall()
    assert [(r["fee_rate"], r["fee_window_days"]) for r in rows] == [(0.25, 90), (0.20, 90)]
    assert rows[-1]["fee_version"] == broker_terms.current_version(db)


def test_never_agreed_broker_is_still_fully_gated(db):
    settings.set("CONSENT_GATE_ENABLED", True, actor=ADMIN, path=db)
    consent.rule_since(path=db)
    get_or_create_broker(NEW_B, path=db)
    settings.set("TRUENEST_FEE_RATE", 0.20, actor=ADMIN, path=db)
    assert consent.state(NEW_B, path=db) == "required"


def test_terms_page_data_shows_new_rate_and_asks_again(db):
    get_or_create_broker(OLD_B, path=db)
    consent.accept(OLD_B, consent.TOS_VERSION, consent.PRIVACY_VERSION, path=db)
    assert broker_terms.terms_payload(OLD_B, path=db)["accepted"] is True
    settings.set("TRUENEST_FEE_RATE", 0.20, actor=ADMIN, path=db)
    data = broker_terms.terms_payload(OLD_B, path=db)
    assert data["accepted"] is False and data["version"] == broker_terms.current_version(db)
    assert data["numbers"]["rate_text"] == "20%"


def test_pilot_mode_still_makes_a_version(db):
    settings.set("PILOT_MODE", True, actor=ADMIN, path=db)
    settings.set("TRUENEST_FEE_RATE", 0.15, actor=ADMIN, path=db)
    assert broker_terms.current_version(db) != broker_terms.CURRENT_VERSION


def test_migration_adds_columns_and_keeps_old_rows(tmp_path):
    path = str(tmp_path / "old.db")
    conn = sqlite3.connect(path)
    conn.executescript("CREATE TABLE broker_consent (broker_id INTEGER NOT NULL, doc TEXT NOT NULL, version TEXT NOT NULL,"
                       " accepted_at REAL NOT NULL, channel TEXT NOT NULL);"
                       "INSERT INTO broker_consent VALUES (7,'tos','2026-12-04',1.0,'miniapp');")
    conn.commit()
    conn.close()
    init_db(path)
    with connect(path) as c:
        cols = {r[1] for r in c.execute("PRAGMA table_info(broker_consent)")}
        assert {"fee_version", "fee_rate", "fee_window_days"} <= cols
        assert c.execute("SELECT COUNT(*) FROM broker_consent").fetchone()[0] == 1
