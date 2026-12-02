"""PAIRLOG-OUTCOME (02/12/2026): the post-viewing answers of db/deal_outcome.py write the pair timeline.

Spec: docs/design/pairlog-spec-2026-12-01.md (rows viewing_closed + home_outcome).  Uses the deal30 harness.
"""
import json
import pathlib
import sqlite3
import sys
from contextlib import closing

_ACC = pathlib.Path(__file__).resolve().parent / "acceptance"
if str(_ACC / "deal30") not in sys.path:
    sys.path.insert(0, str(_ACC / "deal30"))

from core import config  # noqa: E402
from db import deal_outcome, pair_events  # noqa: E402
from deal30_harness import OWNER, at, h, truenest_renter  # noqa: E402,F401


def _ev(kind=None):
    pair_events.migrate()
    with closing(sqlite3.connect(config.DB_PATH)) as conn:
        conn.row_factory = sqlite3.Row
        sql = "SELECT * FROM pair_events" + (" WHERE kind=?" if kind else "") + " ORDER BY id"
        rows = [dict(r) for r in conn.execute(sql, (kind,) if kind else ())]
    for r in rows:
        r["detail"] = json.loads(r["detail"])
    return rows


def _renter(h):
    lids = [h.listing(building_name="Toà Một"), h.listing(building_name="Toà Hai")]
    pair_events.migrate()
    return lids, truenest_renter(h, lids, viewing_at=at(10, 0))


def test_happened_true_writes_done_once_and_repeat_adds_nothing(h):
    _lids, a = _renter(h)
    deal_outcome.record_happened(OWNER, a["viewing_id"], True, "bot")
    deal_outcome.record_happened(OWNER, a["viewing_id"], True, "webapp")
    rows = _ev("viewing_closed")
    assert len(rows) == 1
    assert rows[0]["detail"] == {"outcome": "done"} and rows[0]["actor"] == "broker"
    assert rows[0]["request_id"] == a["request_id"] and rows[0]["viewing_id"] == a["viewing_id"]


def test_happened_false_writes_no_show(h):
    _lids, a = _renter(h)
    deal_outcome.record_happened(OWNER, a["viewing_id"], False, "bot")
    assert [r["detail"] for r in _ev("viewing_closed")] == [{"outcome": "no_show"}]


def test_first_only_repeat_changes_nothing_and_writes_nothing(h):
    _lids, a = _renter(h)
    deal_outcome.record_happened(OWNER, a["viewing_id"], True, "bot", first_only=True)
    res = deal_outcome.record_happened(OWNER, a["viewing_id"], False, "bot", first_only=True)
    assert res["changed"] is False
    assert [r["detail"] for r in _ev("viewing_closed")] == [{"outcome": "done"}]


def test_listing_outcome_writes_home_outcome_and_first_done(h):
    lids, a = _renter(h)
    deal_outcome.record_happened(OWNER, a["viewing_id"], True, "bot")
    deal_outcome.record_listing_outcome(OWNER, a["viewing_id"], lids[0], "considering", "bot")
    deal_outcome.record_listing_outcome(OWNER, a["viewing_id"], lids[0], "considering", "webapp")   # repeat
    deal_outcome.record_listing_outcome(OWNER, a["viewing_id"], lids[1], "closing", "bot")
    rows = _ev("home_outcome")
    assert [(r["listing_id"], r["detail"]["outcome"], r["actor"]) for r in rows] == [
        (lids[0], "considering", "broker"), (lids[1], "closing", "broker")]
    assert all(r["viewing_id"] == a["viewing_id"] and r["request_id"] == a["request_id"] for r in rows)
    assert len(_ev("viewing_closed")) == 1                      # answered before: no second "done"


def test_listing_outcome_alone_implies_done_once(h):
    lids, a = _renter(h)
    deal_outcome.record_listing_outcome(OWNER, a["viewing_id"], lids[0], "dropped", "webapp")
    deal_outcome.record_listing_outcome(OWNER, a["viewing_id"], lids[1], "dropped", "webapp")
    assert [r["detail"] for r in _ev("viewing_closed")] == [{"outcome": "done"}]
    assert len(_ev("home_outcome")) == 2


def test_close_unknown_result_writes_unknown_once(h):
    _lids, a = _renter(h)
    assert deal_outcome.close_unknown_result(a["viewing_id"]) is not None
    assert deal_outcome.close_unknown_result(a["viewing_id"]) is None          # already closed
    rows = _ev("viewing_closed")
    assert [r["detail"] for r in rows] == [{"outcome": "unknown"}] and rows[0]["actor"] == "system"
    item = pair_events._item({**rows[0], "detail": json.dumps(rows[0]["detail"])})
    assert item["label_vi"] == "Buổi xem kết thúc: không rõ kết quả"


def test_home_outcome_label(h):
    row = {"id": 1, "request_id": "r", "broker_id": 1, "listing_id": "L", "viewing_id": "v", "kind": "home_outcome",
           "actor": "broker", "source": "live", "created_at": 1.0, "detail": '{"outcome": "closed"}'}
    assert pair_events._item(row)["label_vi"] == "Môi giới báo kết quả căn: đã chốt"


def test_record_failure_does_not_break_deal_outcome(h, monkeypatch):
    lids, a = _renter(h)

    def boom(*args, **kw):
        raise RuntimeError("pairlog down")
    monkeypatch.setattr(pair_events, "record", boom)
    assert deal_outcome.record_happened(OWNER, a["viewing_id"], True, "bot")["changed"] is True
    assert deal_outcome.record_listing_outcome(OWNER, a["viewing_id"], lids[0], "dropped", "bot")["outcome"] == "dropped"
    assert deal_outcome.close_unknown_result(a["viewing_id"]) is not None
    assert _ev() == []
    with closing(sqlite3.connect(config.DB_PATH)) as conn:                      # the real answers are saved
        assert conn.execute("SELECT happened FROM deal_viewing_state WHERE viewing_id=?",
                            (a["viewing_id"],)).fetchone()[0] == 1
        assert conn.execute("SELECT outcome FROM deal_outcomes WHERE viewing_id=?",
                            (a["viewing_id"],)).fetchone()[0] == "dropped"


def test_backfill_adds_outcome_rows_and_is_idempotent(h):
    lids, a = _renter(h)
    with closing(sqlite3.connect(config.DB_PATH)) as conn:
        conn.execute("INSERT INTO deal_viewing_state (viewing_id, broker_id, happened, happened_at) VALUES (?,?,1,?)",
                     (a["viewing_id"], OWNER, 1000.0))
        conn.execute("INSERT INTO deal_outcomes (viewing_id, listing_id, broker_id, outcome, source, at)"
                     " VALUES (?,?,?,?,?,?)", (a["viewing_id"], lids[0], OWNER, "closed", "bot", 1001.0))
        conn.execute("UPDATE viewings SET status='done', notes='Không rõ kết quả' WHERE id=?", (a["viewing_id"],))
        conn.commit()
    assert pair_events.backfill() >= 3
    assert pair_events.backfill() == 0
    closed = sorted(r["detail"]["outcome"] for r in _ev("viewing_closed"))
    assert closed == ["done", "unknown"]
    assert [r["detail"] for r in _ev("home_outcome")] == [{"outcome": "closed"}]
    assert all(r["source"] == "backfill" for r in _ev("home_outcome"))


def test_close_viewing_then_deal_outcome_same_outcome_not_doubled(h):
    _lids, a = _renter(h)
    pair_events.on_viewing_closed(a["viewing_id"], "done")
    deal_outcome.record_happened(OWNER, a["viewing_id"], True, "bot")
    assert len(_ev("viewing_closed")) == 1


def test_happened_flip_and_back_records_three_rows_ending_on_db_value(h):
    _lids, a = _renter(h)
    for ans in (True, False, True, True):
        deal_outcome.record_happened(OWNER, a["viewing_id"], ans, "webapp")
    assert [r["detail"]["outcome"] for r in _ev("viewing_closed")] == ["done", "no_show", "done"]
    with closing(sqlite3.connect(config.DB_PATH)) as conn:
        assert conn.execute("SELECT happened FROM deal_viewing_state WHERE viewing_id=?",
                            (a["viewing_id"],)).fetchone()[0] == 1


def test_home_outcome_flip_and_back_records_three_rows_ending_on_db_value(h):
    lids, a = _renter(h)
    for o in ("considering", "closed", "considering", "considering"):
        deal_outcome.record_listing_outcome(OWNER, a["viewing_id"], lids[0], o, "webapp")
    deal_outcome.record_listing_outcome(OWNER, a["viewing_id"], lids[1], "considering", "webapp")   # other home: own history
    rows = [r for r in _ev("home_outcome") if r["listing_id"] == lids[0]]
    assert [r["detail"]["outcome"] for r in rows] == ["considering", "closed", "considering"]
    assert len(_ev("home_outcome")) == 4
    assert deal_outcome.listing_outcomes(a["viewing_id"])[lids[0]] == "considering"


def test_close_viewing_twice_gives_one_row(h):
    _lids, a = _renter(h)
    pair_events.on_viewing_closed(a["viewing_id"], "done")
    pair_events.on_viewing_closed(a["viewing_id"], "done")
    assert len(_ev("viewing_closed")) == 1


def test_backfill_ignores_viewing_without_intent(h):
    import db
    lids, _a = _renter(h)
    cid = db.create_client(OWNER, name="Own", phone="0977000222", status="new")
    vid = db.create_viewing(OWNER, client_id=cid, client_name="Own", listing_id=lids[0], listing_ids=list(lids),
                            scheduled_at=int(at(11, 0).timestamp()))
    with closing(sqlite3.connect(config.DB_PATH)) as conn:
        conn.execute("INSERT INTO deal_viewing_state (viewing_id, broker_id, happened, happened_at) VALUES (?,?,1,5.0)",
                     (vid, OWNER))
        conn.execute("INSERT INTO deal_outcomes (viewing_id, listing_id, broker_id, outcome, source, at)"
                     " VALUES (?,?,?,?,?,?)", (vid, lids[0], OWNER, "closed", "bot", 6.0))
        conn.execute("UPDATE viewings SET status='done', notes='Không rõ kết quả' WHERE id=?", (vid,))
        conn.commit()
    pair_events.backfill()
    assert [r for r in _ev() if r["viewing_id"] == vid] == []
