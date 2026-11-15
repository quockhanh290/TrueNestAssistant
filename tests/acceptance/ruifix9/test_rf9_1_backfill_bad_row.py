"""RUIFIX9 item 1 - one old request the reader cannot handle must not break renter.migrate() (every renter screen).
Default (spec): that request is skipped, still marked done (renter_wants_backfilled) so it is not retried on every call,
and a warning naming the request id is logged. Only ValueError / TypeError are skipped; any other error (for example
sqlite3.OperationalError) still surfaces. Other requests in the same run are still filled.  Meaning only (G10)."""
import datetime as dt
import logging
import sqlite3

import pytest

import rf9_harness  # noqa: F401
from mc_harness import UID, fresh_db  # noqa: F401

NOW = dt.datetime(2026, 11, 10, 9, 0).timestamp()
GOOD = "Need 2 bedrooms in Son Tra under 15m, with a swimming pool, sea view, move in 2026-12-01, stay 12 months"
BARE = "Need 1 bedroom in Hai Chau under 9m"


def _request(text, tg):
    from renter import renter_rules
    from db import renter
    return renter.create_request(tg, "Lan", renter_rules.read_request(text, NOW)["parsed"], text, language="en", now=NOW)


def _make_old(*rids, parsed=None):
    """Turn rows back into pre-RUIFIX7 rows: empty soft wants, and nothing marked as backfilled yet."""
    from core import config
    from db import renter
    conn = sqlite3.connect(config.DB_PATH)
    for rid in rids:
        conn.execute("UPDATE clients SET want_amenities='[]', want_views='[]', want_lease_type=NULL,"
                     " needs_foreigner_ok=0, needs_ev=0, lease_months=NULL, move_in_date=NULL WHERE id=?",
                     (renter.VIRTUAL_CLIENT_PREFIX + rid,))
        if parsed and rid in parsed:
            conn.execute("UPDATE renter_requests SET parsed_fields=? WHERE id=?", (parsed[rid], rid))
    conn.execute("DELETE FROM renter_wants_backfilled")
    conn.commit()
    conn.close()


def _marked(rid):
    from core import config
    conn = sqlite3.connect(config.DB_PATH)
    try:
        return conn.execute("SELECT 1 FROM renter_wants_backfilled WHERE request_id=?", (rid,)).fetchone() is not None
    finally:
        conn.close()


def _criteria(rid):
    from db import match, renter
    return match.request_criteria({"client_id": renter.VIRTUAL_CLIENT_PREFIX + rid})


def _reader_raises(monkeypatch, exc, on_text=BARE):
    """The text reader fails on one request text only; counts every call."""
    from broker_clients import client_request
    real = client_request.parse_client_request
    calls = []

    def reader(text, *a, **k):
        calls.append(text)
        if text == on_text:
            raise exc
        return real(text, *a, **k)
    monkeypatch.setattr(client_request, "parse_client_request", reader)
    return calls


def _migrate_ok():
    from db import renter
    try:
        renter.migrate()
    except (ValueError, TypeError) as e:
        pytest.fail(f"one bad old request breaks renter.migrate() and every renter screen: {type(e).__name__}: {e}")


def test_1a_reader_value_error_skips_that_request_only(fresh_db, monkeypatch, caplog):
    bad = _request(BARE, 70091)                       # made first: processed before the good one
    good = _request(GOOD, 70092)
    _make_old(bad, good)
    _reader_raises(monkeypatch, ValueError("unreadable old text"))
    with caplog.at_level(logging.WARNING):
        _migrate_ok()
    c = _criteria(good)
    assert "pool" in (c.get("want_amenities") or []) and c.get("lease_months") == 12, ("the good request is filled", c)
    assert _marked(bad), "the skipped request is marked done, so it is not read again"
    assert any(bad in r.getMessage() for r in caplog.records if r.levelno >= logging.WARNING), \
        ("a warning names the skipped request id", [r.getMessage() for r in caplog.records])


def test_1b_bad_request_is_not_read_again(fresh_db, monkeypatch):
    bad = _request(BARE, 70093)
    _make_old(bad)
    calls = _reader_raises(monkeypatch, ValueError("unreadable old text"))
    _migrate_ok()
    first = len(calls)
    _migrate_ok()
    _migrate_ok()
    assert first == 1 and len(calls) == first, ("read once, then never again", calls)


def test_1c_odd_parsed_fields_type_error_is_skipped(fresh_db, caplog):
    """A real-data TypeError: parsed_fields with a number where a list belongs ({"want_amenities": 5})."""
    bad = _request(BARE, 70094)
    good = _request(GOOD, 70095)
    _make_old(bad, good, parsed={bad: '{"want_amenities": 5}'})
    with caplog.at_level(logging.WARNING):
        _migrate_ok()
    assert "pool" in (_criteria(good).get("want_amenities") or []), _criteria(good)
    assert _marked(bad)
    assert any(bad in r.getMessage() for r in caplog.records if r.levelno >= logging.WARNING), \
        [r.getMessage() for r in caplog.records]


def test_1d_guard_database_error_still_surfaces(fresh_db, monkeypatch):
    """Not a broad except: a database error is not swallowed (green today, must stay green)."""
    from db import renter
    bad = _request(BARE, 70096)
    _make_old(bad)
    _reader_raises(monkeypatch, sqlite3.OperationalError("database is locked"))
    with pytest.raises(sqlite3.OperationalError):
        renter.migrate()


def test_1e_guard_other_error_types_still_surface(fresh_db, monkeypatch):
    """Only ValueError / TypeError are a 'bad old row'; a KeyError is a bug and still surfaces."""
    from db import renter
    bad = _request(BARE, 70097)
    _make_old(bad)
    _reader_raises(monkeypatch, KeyError("bug"))
    with pytest.raises(KeyError):
        renter.migrate()


def test_1f_guard_good_rows_alone_still_filled(fresh_db):
    good = _request(GOOD, 70098)
    _make_old(good)
    _migrate_ok()
    c = _criteria(good)
    assert "sea" in (c.get("want_views") or []) and c.get("move_in_date") == "2026-12-01", c
