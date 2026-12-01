"""PAIRLOG: append-only, failure isolation, backfill, timeline, admin endpoint, privacy (spec sections 2 and 4-8).

ACCEPTANCE FILE: do not edit; make it pass by changing product code only.
"""
import logging
import sqlite3

import pytest

from pairlog_harness import (  # noqa: F401
    ACTORS, ADMIN, HOUR, KINDS, L, T, admin_get, after_visit, app, booked_pair, cancel_visit, detail, do_confirm,
    events, full_story, kinds, leaks, need, only_pair, prod, rate_all_homes, rate_broker, raw_conn, rebook, reschedule,
    rw, staged, step, timeline, vn_ts)


# ---- append-only -------------------------------------------------------------------------------------------------------

def test_sqlite_itself_refuses_update_and_delete(app, rw):
    s = staged(app, rw)
    before = events(rw)
    assert before, "sending hours wrote events"
    with raw_conn(rw) as conn:
        with pytest.raises(sqlite3.DatabaseError):
            conn.execute("UPDATE pair_events SET kind='times_updated' WHERE id=?", (before[0]["id"],))
        with pytest.raises(sqlite3.DatabaseError):
            conn.execute("DELETE FROM pair_events WHERE id=?", (before[0]["id"],))
        conn.rollback()
    assert events(rw) == before


def test_old_rows_stay_exactly_as_written_through_later_steps(app, rw):
    s = booked_pair(app, rw)
    snapshot = {r["id"]: dict(r) for r in events(rw)}
    assert snapshot
    reschedule(rw, s, vn_ts(1, 14))
    cancel_visit(app, s)
    rebook(app, s)
    rw.clock.t += 49 * HOUR
    rw.bind()
    need("renter.renter_schedule", "expire_stale_invites")(rw.clock.t)
    now = {r["id"]: dict(r) for r in events(rw)}
    assert len(now) > len(snapshot), "the later steps added events"
    for rid_, row in snapshot.items():
        assert now.get(rid_) == row, f"event {rid_} was changed or removed"


# ---- a broken event write never breaks the real action ----------------------------------------------------------------

def test_a_failing_event_write_leaves_the_confirm_working_and_logs(app, rw, monkeypatch, caplog):
    s = staged(app, rw)
    mod = prod("db.pair_events")
    need("db.pair_events", "_write")

    def broken(*a, **k):
        raise sqlite3.OperationalError("disk I/O error")

    monkeypatch.setattr(mod, "_write", broken)
    caplog.set_level(logging.WARNING)
    _, added = step(rw, lambda: do_confirm(app, rw, s, L))
    intent = rw.intent(s.rid, L)
    assert intent["status"] == "booked" and intent["viewing_id"], "the booking itself went through"
    assert only_pair(added, s.rid, L) == []
    assert any(r.name.startswith("db.pair_events") and r.levelno >= logging.WARNING for r in caplog.records), \
        "the failed write is logged on the db.pair_events logger"


# ---- backfill ----------------------------------------------------------------------------------------------------------

def test_backfill_rebuilds_the_last_known_steps_and_a_second_run_adds_nothing(app, rw):
    mod = prod("db.pair_events")
    need("db.pair_events", "record")
    mp = pytest.MonkeyPatch()
    mp.setattr(mod, "record", lambda *a, **k: False)       # the world before PAIRLOG: nothing written live
    try:
        s = booked_pair(app, rw)
        after_visit(rw, s)
        rate_all_homes(app, s)
        rate_broker(rw, s)
    finally:
        mp.undo()
    assert events(rw, s.rid, L) == [], "harness: nothing was written live"
    first = need("db.pair_events", "backfill")()
    rows = events(rw, s.rid, L)
    assert first >= len(rows) > 0, (first, len(rows))
    assert {r["source"] for r in rows} == {"backfill"}
    got = set(kinds(rows))
    for k in ("times_sent", "viewing_confirmed", "contact_opened", "home_rated", "broker_rated"):
        assert k in got, (k, sorted(got))
    total = len(events(rw))
    assert need("db.pair_events", "backfill")() == 0
    assert len(events(rw)) == total, "a second backfill duplicates nothing"


def test_backfill_leaves_a_pair_with_live_events_alone(app, rw):
    s = booked_pair(app, rw)
    live = events(rw, s.rid, L)
    assert live and {r["source"] for r in live} == {"live"}
    need("db.pair_events", "backfill")()
    assert events(rw, s.rid, L) == live


# ---- reading -----------------------------------------------------------------------------------------------------------

def test_timeline_of_a_pair_never_mixes_another_broker(app, rw):
    s = staged(app, rw)
    do_confirm(app, rw, s, L)
    mine = timeline(request_id=s.rid, broker_id=L)
    other = timeline(request_id=s.rid, broker_id=T)
    assert mine and other
    assert {e["broker_id"] for e in mine} == {L} and {e["broker_id"] for e in other} == {T}
    assert "viewing_confirmed" in [e["kind"] for e in mine]
    assert "viewing_confirmed" not in [e["kind"] for e in other]
    assert [(e["created_at"], e["id"]) for e in mine] == sorted((e["created_at"], e["id"]) for e in mine)
    lid = s.homes[L][0]
    by_home = timeline(listing_id=lid)
    assert by_home and {e["listing_id"] for e in by_home} == {lid}
    assert {e["broker_id"] for e in timeline(broker_id=T)} == {T}
    with pytest.raises(ValueError):
        timeline()


def test_admin_endpoint_admin_only(app, rw):
    s = staged(app, rw)
    query = f"request_id={s.rid}&broker_id={L}"
    status, body = admin_get(app, query)
    assert status == 200, (status, body)
    assert [e["kind"] for e in body["items"]] == [e["kind"] for e in timeline(request_id=s.rid, broker_id=L)]
    assert {e["broker_id"] for e in body["items"]} == {L}
    status, body = admin_get(app, query, uid=L)
    assert status == 403, (status, body)
    assert "items" not in body
    status, body = admin_get(app, query, signed=False)
    assert status == 401, (status, body)
    status, body = admin_get(app, "")
    assert status == 400, (status, body)


# ---- privacy and the fixed lists ---------------------------------------------------------------------------------------

def test_no_phone_number_or_private_words_in_any_event(app, rw):
    s = full_story(app, rw)
    rows = events(rw)
    assert rows
    for r in rows:
        assert r["kind"] in KINDS, r["kind"]
        assert r["actor"] in ACTORS, r["actor"]
        assert leaks(str(r["detail"])) == [], (r["kind"], r["detail"])
    for e in timeline(request_id=s.rid):
        assert leaks(e["label_vi"]) == [] and leaks(str(e["detail"])) == [], e
    status, body = admin_get(app, f"request_id={s.rid}")
    assert status == 200 and leaks(str(body)) == [], (status, str(body)[:300])
