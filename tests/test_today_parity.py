"""Parity checks for the shared Today selection rules, via real HTTP."""
import os
import sqlite3
import tempfile
import time

from core import config
import db
import db.today as today
from db import vntime
from parity_helpers import web_call


DAY = 86400
A = 910001
B = 910002


def _set_client_times(client_id, *, contact_days, updated_days):
    conn = sqlite3.connect(config.DB_PATH)
    try:
        now = time.time()
        conn.execute(
            "UPDATE clients SET last_contact_at = ?, updated_at = ? WHERE id = ?",
            (now - contact_days * DAY, now - updated_days * DAY, client_id),
        )
        conn.commit()
    finally:
        conn.close()


def _set_listing_times(listing_id, *, confirmed_days):
    conn = sqlite3.connect(config.DB_PATH)
    try:
        now = time.time()
        conn.execute(
            "UPDATE tg_listings SET confirmed_at = ?, updated_at = ? WHERE id = ?",
            (now - confirmed_days * DAY, now, listing_id),
        )
        conn.commit()
    finally:
        conn.close()


def _client(broker, name, *, urgency="normal", contact_days=0, updated_days=0,
            status="new"):
    client_id = db.create_client(broker, name=name, urgency=urgency, status=status)
    _set_client_times(client_id, contact_days=contact_days,
                      updated_days=updated_days)
    return client_id


def _listing(broker, *, status="submitted", confirmed_days=0):
    listing_id = db.create_listing(broker, status=status)
    _set_listing_times(listing_id, confirmed_days=confirmed_days)
    return listing_id


def _setup_db(monkeypatch):
    tmp = tempfile.mkdtemp(prefix="tn_today_")
    monkeypatch.setattr(config, "DB_PATH", os.path.join(tmp, "today.db"))
    db.init_db()
    for broker in (A, B):
        db.get_or_create_broker(broker, f"broker{broker}", f"Broker {broker}")
    return tmp


def test_followup_last_contact_edges_and_broker_scope(monkeypatch):
    """A recent edit never hides a client silent for four days."""
    _setup_db(monkeypatch)
    reference = time.time()
    quiet = _client(A, "quiet-four-days", contact_days=4)
    exact = _client(A, "exactly-three-days", contact_days=3)
    urgent = _client(A, "urgent-recent", urgency="urgent", contact_days=0)
    edited = _client(A, "edited-recently-no-contact", contact_days=4,
                     updated_days=0)
    other = _client(B, "other-broker", contact_days=10)
    conn = sqlite3.connect(config.DB_PATH)
    try:
        conn.execute("UPDATE clients SET last_contact_at = ? WHERE id = ?",
                     (reference - 3 * DAY, exact))
        conn.commit()
    finally:
        conn.close()
    monkeypatch.setattr(today, "_now", lambda: reference)

    got = {client["id"] for client in today.followup_clients_for(A)}
    assert got == {quiet, urgent, edited}
    assert exact not in got
    assert other not in got


def test_listings_refresh_edges_and_broker_scope(monkeypatch):
    _setup_db(monkeypatch)
    reference = time.time()
    fourteen = _listing(A, confirmed_days=14)
    fifteen = _listing(A, confirmed_days=15)
    draft = _listing(A, status="draft", confirmed_days=30)
    pending = _listing(A, status="pending_info", confirmed_days=30)
    deleted = _listing(A, status="deleted", confirmed_days=30)
    other = _listing(B, confirmed_days=30)
    conn = sqlite3.connect(config.DB_PATH)
    try:
        conn.execute("UPDATE tg_listings SET confirmed_at = ? WHERE id = ?",
                     (reference - 14 * DAY, fourteen))
        conn.commit()
    finally:
        conn.close()
    monkeypatch.setattr(today, "_now", lambda: reference)

    got = {listing["id"] for listing in today.listings_to_refresh(A)}
    assert got == {fifteen}
    assert fourteen not in got
    assert draft not in got
    assert pending not in got
    assert deleted not in got
    assert other not in got


def test_uncertain_listing_older_than_fourteen_days_requires_refresh(monkeypatch):
    """Mutation proof: removing uncertain from published statuses turns red."""
    _setup_db(monkeypatch)
    reference = time.time()
    uncertain = _listing(A, status="uncertain", confirmed_days=15)
    monkeypatch.setattr(today, "_now", lambda: reference)

    assert [listing["id"] for listing in today.listings_to_refresh(A)] == [uncertain]


def test_non_published_listing_statuses_never_require_refresh(monkeypatch):
    _setup_db(monkeypatch)
    reference = time.time()
    excluded = {
        status: _listing(A, status=status, confirmed_days=30)
        for status in ("negotiating", "deposited", "rented", "expired")
    }
    monkeypatch.setattr(today, "_now", lambda: reference)

    got = {listing["id"] for listing in today.listings_to_refresh(A)}
    assert got.isdisjoint(excluded.values())


def test_today_over_http_matches_shared_followups(monkeypatch):
    """The mini app must expose precisely the selection the shared rule makes."""
    fixed_vn = vntime.now().replace(microsecond=0)
    monkeypatch.setattr(vntime, "now", lambda: fixed_vn)
    _setup_db(monkeypatch)
    reference = vntime.to_ts(fixed_vn)
    quiet = _client(A, "quiet-four-days", contact_days=4)
    urgent = _client(A, "urgent-recent", urgency="urgent", contact_days=0)
    exact = _client(A, "exactly-three-days", contact_days=3)
    _listing(A, confirmed_days=15)
    conn = sqlite3.connect(config.DB_PATH)
    try:
        conn.execute("UPDATE clients SET last_contact_at = ? WHERE id = ?",
                     (reference - 3 * DAY, exact))
        conn.commit()
    finally:
        conn.close()
    monkeypatch.setattr(today, "_now", lambda: reference)

    status, body = web_call("GET", "/api/today", None, A)
    assert status == 200, body
    assert {client["id"] for client in body["followups"]} == {
        client["id"] for client in today.followup_clients_for(A)
    } == {quiet, urgent}
    assert body["stale_listings"] == {"count": 1, "window_days": 14}


def test_today_over_http_counts_all_stale_published_listings(monkeypatch):
    """The hub count is not constrained by the ten-item refresh list."""
    _setup_db(monkeypatch)
    reference = time.time()
    for _ in range(12):
        _listing(A, confirmed_days=15)
    monkeypatch.setattr(today, "_now", lambda: reference)

    status, body = web_call("GET", "/api/today", None, A)

    assert status == 200, body
    assert body["stale_listings"]["count"] == 12


def test_today_over_http_does_not_call_old_five_day_reader(monkeypatch):
    """Mutation proof: restoring db.followup_clients(quiet_days=5) turns red."""
    _setup_db(monkeypatch)
    _client(A, "quiet-four-days", contact_days=4)

    def old_reader_must_not_run(*args, **kwargs):
        raise AssertionError("old five-day reader was called")

    monkeypatch.setattr(db, "followup_clients", old_reader_must_not_run)
    status, body = web_call("GET", "/api/today", None, A)
    assert status == 200, body
    assert [client["name"] for client in body["followups"]] == ["quiet-four-days"]
