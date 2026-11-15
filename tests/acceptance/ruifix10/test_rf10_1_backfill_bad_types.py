"""RUIFIX10 items 1 and 3 - db/renter.py soft-wants backfill on old requests.
Item 1: parsed_fields whose directly-written fields (lease_months, want_lease_type, move_in, move_in_date) hold a list or
dict made sqlite refuse the UPDATE (sqlite3.ProgrammingError, not ValueError/TypeError), so renter.migrate() broke on
every renter screen, again on every call.  Item 3: broken JSON in parsed_fields was skipped silently.
Default (Opus, spec _spec_ruifix10.md sections 1 and 3): such a request is handled like a RUIFIX9 unreadable request -
skipped as a whole (its client row is not touched), still marked done, one warning naming the request id; the other
requests are filled.  No broad except: a database error that is not caused by the row's values still surfaces.
Meaning only (G10)."""
import datetime as dt
import inspect
import json
import logging
import sqlite3

import pytest

import rf10_harness  # noqa: F401
from mc_harness import UID, fresh_db  # noqa: F401

NOW = dt.datetime(2026, 11, 10, 9, 0).timestamp()
GOOD = "Need 2 bedrooms in Son Tra under 15m, with a swimming pool, sea view, move in 2026-12-01, stay 12 months"
BARE = "Need 1 bedroom in Hai Chau under 9m"


def _request(text, tg):
    from renter import renter_rules
    from db import renter
    return renter.create_request(tg, "Lan", renter_rules.read_request(text, NOW)["parsed"], text, language="en", now=NOW)


def _make_old(*rids, parsed=None):
    """Pre-RUIFIX7 rows: empty soft wants, nothing marked as backfilled yet; optionally raw parsed_fields text."""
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


def _client(rid):
    from core import config
    from db import renter
    conn = sqlite3.connect(config.DB_PATH)
    try:
        return conn.execute("SELECT want_amenities, want_views, want_lease_type, needs_foreigner_ok, needs_ev,"
                            " lease_months, move_in_date FROM clients WHERE id=?",
                            (renter.VIRTUAL_CLIENT_PREFIX + rid,)).fetchone()
    finally:
        conn.close()


EMPTY = ("[]", "[]", None, 0, 0, None, None)


def _criteria(rid):
    from db import match, renter
    return match.request_criteria({"client_id": renter.VIRTUAL_CLIENT_PREFIX + rid})


def _migrate_ok():
    from db import renter
    try:
        renter.migrate()
    except (sqlite3.Error, ValueError, TypeError) as e:
        pytest.fail(f"one old request with odd parsed_fields breaks renter.migrate(): {type(e).__name__}: {e}")


def _warned(caplog, rid):
    return any(rid in r.getMessage() for r in caplog.records if r.levelno >= logging.WARNING)


# Values sqlite cannot store, in each field the backfill writes as it is.  Each also holds a real soft want
# (want_amenities) so a "drop only the bad field" fill would be visible.
BAD_SHAPES = [
    ("lease_months_list", {"lease_months": [6, 12], "want_amenities": ["pool"]}),
    ("lease_months_dict", {"lease_months": {"min": 6}, "want_amenities": ["pool"]}),
    ("lease_type_dict", {"want_lease_type": {"kind": "long"}, "want_amenities": ["pool"]}),
    ("lease_type_list", {"want_lease_type": ["long"], "want_amenities": ["pool"]}),
    ("move_in_list", {"move_in": ["2026-12-01"], "want_amenities": ["pool"]}),
    ("move_in_date_dict", {"move_in_date": {"from": "2026-12-01"}, "want_amenities": ["pool"]}),
]


@pytest.mark.parametrize("name,fields", BAD_SHAPES, ids=[n for n, _ in BAD_SHAPES])
def test_1a_unstorable_value_skips_that_request_only(fresh_db, caplog, name, fields):
    bad = _request(BARE, 70101)                            # made first: processed before the good one
    good = _request(GOOD, 70102)
    _make_old(bad, good, parsed={bad: json.dumps(fields)})
    with caplog.at_level(logging.WARNING):
        _migrate_ok()
    c = _criteria(good)
    assert "pool" in (c.get("want_amenities") or []) and c.get("lease_months") == 12, ("the good request is filled", c)
    assert _marked(bad), "the skipped request is marked done, so it is not read again"
    assert _warned(caplog, bad), ("a warning names the skipped request id", [r.getMessage() for r in caplog.records])
    assert tuple(_client(bad)) == EMPTY, ("default: the whole request is skipped, its client row untouched",
                                          tuple(_client(bad)))


def test_1b_unstorable_request_is_not_tried_again(fresh_db, caplog):
    bad = _request(BARE, 70103)
    _make_old(bad, parsed={bad: json.dumps({"lease_months": [6, 12]})})
    _migrate_ok()
    caplog.clear()
    with caplog.at_level(logging.WARNING):
        _migrate_ok()
        _migrate_ok()
    assert not _warned(caplog, bad), ("a marked request is not read (nor warned about) again",
                                      [r.getMessage() for r in caplog.records])


def test_1_guard_plain_values_still_written(fresh_db):
    """Strings and numbers in those fields are still written (green today, must stay green)."""
    rid = _request(BARE, 70104)
    _make_old(rid, parsed={rid: json.dumps({"lease_months": 6, "want_lease_type": "long", "move_in": "2026-12-01"})})
    _migrate_ok()
    row = _client(rid)
    assert row[5] == 6 and row[2] == "long" and row[6] == "2026-12-01", tuple(row)


def test_1_guard_database_error_not_from_values_still_surfaces(fresh_db, monkeypatch):
    """No broad except: a sqlite3.ProgrammingError raised by something else than a row's value is not swallowed."""
    from broker_clients import client_request
    from db import renter
    bad = _request(BARE, 70105)
    _make_old(bad)

    def reader(text, *a, **k):
        raise sqlite3.ProgrammingError("Cannot operate on a closed database.")
    monkeypatch.setattr(client_request, "parse_client_request", reader)
    with pytest.raises(sqlite3.ProgrammingError):
        renter.migrate()


def test_1_guard_no_broad_except_in_backfill():
    """The fix checks values before the write; it does not catch Exception / sqlite errors around the backfill."""
    from db import renter
    src = inspect.getsource(renter._backfill_soft_wants) + inspect.getsource(renter._fill_soft_wants)
    for broad in ("except Exception", "except:", "except BaseException", "except sqlite3.Error",
                  "except sqlite3.DatabaseError", "except sqlite3.ProgrammingError", "except sqlite3.InterfaceError",
                  "ProgrammingError"):
        assert broad not in src, ("broad catch in the backfill", broad)


# ---- item 3: broken JSON is no longer silent ------------------------------------------------------------------------

@pytest.mark.parametrize("raw", ['{"lease_months": 6', "not json", "[1, 2]", '"text"'],
                         ids=["truncated", "garbage", "json_list", "json_string"])
def test_3a_broken_parsed_fields_warns_with_request_id(fresh_db, caplog, raw):
    bad = _request(BARE, 70106)
    good = _request(GOOD, 70107)
    _make_old(bad, good, parsed={bad: raw})
    with caplog.at_level(logging.WARNING):
        _migrate_ok()
    assert _warned(caplog, bad), ("broken parsed_fields skipped without a word", [r.getMessage() for r in caplog.records])
    assert _marked(bad)
    assert tuple(_client(bad)) == EMPTY, tuple(_client(bad))
    assert "pool" in (_criteria(good).get("want_amenities") or []), _criteria(good)


def test_3_guard_good_rows_no_warning(fresh_db, caplog):
    good = _request(GOOD, 70108)
    _make_old(good)
    with caplog.at_level(logging.WARNING):
        _migrate_ok()
    assert not _warned(caplog, good), [r.getMessage() for r in caplog.records]
    assert _criteria(good).get("move_in_date") == "2026-12-01"
