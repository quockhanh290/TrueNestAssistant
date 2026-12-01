"""PAIRLOG (01/12/2026): own tests of what the acceptance suite in tests/acceptance/pairlog does not pin down:
backfill dry run + counts, the ops button opening the exact pair, admin-only access, a failing event write never breaking the caller."""
import sqlite3
from contextlib import closing

import pytest

from core import config
from db import core, pair_events, renter


@pytest.fixture
def db_path(tmp_path):
    path = str(tmp_path / "pairlog.db")
    core.init_db(path)
    renter.migrate(path)
    return path


def _rows(path, where="1=1"):
    with closing(sqlite3.connect(path)) as c:
        return c.execute("SELECT kind, source FROM pair_events WHERE " + where + " ORDER BY id").fetchall()


def _seed_old(path):
    with closing(sqlite3.connect(path)) as c:
        for lid, t in (("L1", 100.0), ("L2", 101.0), ("L3", 102.0)):
            c.execute("INSERT INTO renter_shortlist(request_id, broker_id, listing_id, created_at) VALUES (?,?,?,?)",
                      ("rr:old", 7, lid, t))
        c.execute("INSERT INTO renter_contact_intents(request_id, broker_id, status, listing_count, created_at, updated_at)"
                  " VALUES (?,?,?,?,?,?)", ("rr:old", 7, "declined", 3, 110.0, 120.0))
        c.commit()


def test_backfill_dry_run_counts_and_writes_nothing(db_path):
    _seed_old(db_path)
    report = {}
    assert pair_events.backfill(db_path, dry_run=True, report=report) == 5
    assert report == {"home_picked": 3, "times_sent": 1, "viewing_declined": 1}
    assert _rows(db_path) == []                                   # dry run: not one row written


def test_backfill_real_run_is_idempotent_and_marked_backfill(db_path):
    _seed_old(db_path)
    assert pair_events.backfill(db_path) == 5
    assert {s for _, s in _rows(db_path)} == {"backfill"}
    assert pair_events.backfill(db_path) == 0                     # same dedup keys: a rerun adds nothing
    report = {}
    assert pair_events.backfill(db_path, dry_run=True, report=report) == 0 and report == {}


def test_backfill_skips_a_pair_that_already_has_live_events(db_path):
    _seed_old(db_path)
    assert pair_events.record(request_id="rr:old", broker_id=7, kind="home_picked", actor="renter", listing_id="L1",
                              now=200.0, path=db_path)
    assert pair_events.backfill(db_path, dry_run=True) == 0
    assert [k for k, _ in _rows(db_path)] == ["home_picked"]


def test_ops_button_opens_the_exact_pair(monkeypatch):
    from account import ops_signals_deal as osd
    monkeypatch.setattr(config, "WEBAPP_URL", "https://app.example.test/", raising=False)
    data = {"request_id": "rr:ab cd", "broker_id": 4242}
    assert osd.timeline_url(data) == "https://app.example.test/v3/admin/timeline/rr%3Aab%20cd/4242"
    labels = osd._labels(data)
    assert ("Nhắc ghi deal", "remind") in labels
    assert ("Xem dòng thời gian", {"web_app": {"url": osd.timeline_url(data)}}) in labels


def test_ops_button_absent_without_https_app_address_or_pair(monkeypatch):
    from account import ops_signals_deal as osd
    monkeypatch.setattr(config, "WEBAPP_URL", "http://insecure.test", raising=False)
    assert osd.timeline_url({"request_id": "rr:1", "broker_id": 1}) == ""
    monkeypatch.setattr(config, "WEBAPP_URL", "https://app.example.test", raising=False)
    assert osd.timeline_url({"request_id": "", "broker_id": 1}) == ""
    assert osd.timeline_url({"request_id": "rr:1"}) == ""
    assert [l for l, _ in osd._labels({"request_id": "rr:1"})] == ["Nhắc ghi deal"]


def test_timeline_api_is_admin_only(monkeypatch):
    from webapp import api_admin
    monkeypatch.setattr(config, "ADMIN_TELEGRAM_ID", 555)
    q = {"request_id": "rr:x"}
    assert api_admin.get_timeline_api(555, q, signed=False)[1] == 401           # demo / unsigned never reaches it
    assert api_admin.get_timeline_api(556, q)[1] == 403
    assert api_admin.get_timeline_pairs_api(556, {})[1] == 403
    assert api_admin.post_timeline_nudge_api(556, {"request_id": "rr:x", "broker_id": 1})[1] == 403
    assert api_admin.get_timeline_api(555, {})[1] == 400                        # no filter at all
    assert api_admin.get_timeline_api(555, {"broker_id": "abc"})[1] == 400      # not a number


def test_a_failing_event_write_never_breaks_the_caller(db_path, monkeypatch, caplog):
    def boom(*a, **k):
        raise sqlite3.OperationalError("disk I/O error")
    monkeypatch.setattr(pair_events, "_write", boom)
    with caplog.at_level("WARNING", logger="db.pair_events"):
        assert pair_events.record(request_id="rr:1", broker_id=1, kind="home_picked", actor="renter", path=db_path) is False
    assert "could not write" in caplog.text
    # the helper used by the call sites swallows errors too
    with closing(sqlite3.connect(db_path)) as c:
        c.row_factory = sqlite3.Row
        assert pair_events.on_listing_status(c, "L1", "available", "rented", "broker") is None   # no owner: nothing, no raise
        assert pair_events.on_listing_status(None, "L1", "available", "rented", "broker") is False  # broken connection: swallowed
    assert _rows(db_path) == []


def test_a_missing_table_is_silent_and_a_bad_kind_is_refused(tmp_path):
    bare = str(tmp_path / "bare.db")
    core.init_db(bare)
    assert pair_events.record(request_id="rr:1", broker_id=1, kind="home_picked", actor="renter", path=bare) is False
    ok = str(tmp_path / "ok.db")
    core.init_db(ok)
    renter.migrate(ok)
    assert pair_events.record(request_id="rr:1", broker_id=1, kind="made_up", actor="renter", path=ok) is False
    assert pair_events.record(request_id="rr:1", broker_id=1, kind="home_picked", actor="nobody", path=ok) is False


def test_events_are_append_only(db_path):
    assert pair_events.record(request_id="rr:1", broker_id=1, kind="home_picked", actor="renter", listing_id="L1", path=db_path)
    with closing(sqlite3.connect(db_path)) as c:
        with pytest.raises(sqlite3.DatabaseError):
            c.execute("UPDATE pair_events SET actor='admin'")
        with pytest.raises(sqlite3.DatabaseError):
            c.execute("DELETE FROM pair_events")


def test_backfill_dry_run_does_not_create_the_table(db_path):
    _seed_old(db_path)
    with closing(sqlite3.connect(db_path)) as c:
        c.execute("DROP TABLE pair_events")
        c.commit()
    report = {}
    assert pair_events.backfill(db_path, dry_run=True, report=report) == 5
    assert report == {"home_picked": 3, "times_sent": 1, "viewing_declined": 1}
    with closing(sqlite3.connect(db_path)) as c:
        assert c.execute("SELECT 1 FROM sqlite_master WHERE name='pair_events'").fetchone() is None
    assert pair_events.backfill(db_path) == 5                      # a real run still creates it and fills it


def test_pair_list_broker_filter_is_exact_not_substring(db_path):
    for bid, rid in ((5, "rr:a"), (15, "rr:b"), (105, "rr:c"), (7, "rr:5x")):
        assert pair_events.record(request_id=rid, broker_id=bid, kind="home_picked", actor="renter",
                                  listing_id="L1", now=100.0, path=db_path)
    got = pair_events.pair_list(path=db_path, broker_id=5)
    assert [(p["request_id"], p["broker_id"]) for p in got] == [("rr:a", 5)]
    assert len(pair_events.pair_list("5", path=db_path)) == 4      # the old text search still matches loosely
    assert len(pair_events.pair_list(path=db_path)) == 4
    assert len(pair_events.pair_list(path=db_path, broker_id="")) == 4


def test_timeline_pairs_api_takes_broker_id(monkeypatch):
    from webapp import api_admin
    monkeypatch.setattr(config, "ADMIN_TELEGRAM_ID", 555)
    assert api_admin.get_timeline_pairs_api(555, {"broker_id": "x5"})[1] == 400
    assert api_admin.get_timeline_pairs_api(556, {"broker_id": "5"})[1] == 403
    seen = {}
    monkeypatch.setattr(pair_events, "pair_list", lambda q=None, limit=60, **kw: seen.update(kw) or [])
    assert api_admin.get_timeline_pairs_api(555, {"broker_id": "5"})[1] == 200
    assert seen == {"broker_id": 5}
