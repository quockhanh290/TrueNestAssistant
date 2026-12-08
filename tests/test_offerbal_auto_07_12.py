"""OFFERBAL 07/12: the three points the acceptance folder leaves «chưa ai kiểm» (tests/acceptance/offerbal/README.md):
B7 a booked viewing stops the automatic run, the cap of AUTO_MORE_MAX_ROUNDS runs, and the renter's quiet hours for the
OB5 message. Small unit tests on db.lead_more.due and renter_notify.plan_auto_more over a temporary database."""
import datetime as dt
import json
from contextlib import closing
from zoneinfo import ZoneInfo

import pytest

from core import config
from db import core, lead_more, renter, settings
from renter import renter_notify, renter_offers

VN = ZoneInfo("Asia/Ho_Chi_Minh")
RID, MR = "rr:obunit00001", "mr:obunit00001"


def vn(day, hour, minute=0):
    return dt.datetime.combine(day, dt.time(hour, minute), VN).timestamp()


DAY = dt.date(2026, 12, 8)
START = vn(DAY, 10)                         # the round's first lead


@pytest.fixture
def db(tmp_path, monkeypatch):
    path = str(tmp_path / "ob.db")
    monkeypatch.setattr(config, "DB_PATH", path)
    core.init_db(path)
    renter.migrate(path)
    with closing(core.connect(path)) as conn:
        conn.execute("INSERT INTO renter_requests(id,renter_telegram_id,status,parsed_fields,match_request_ids,"
                     "created_at,expires_at) VALUES (?,?,?,?,?,?,?)",
                     (RID, 555, "open", "{}", json.dumps([MR]), START - 600, START + 7 * 86400))
        conn.execute("INSERT INTO lead_rounds(match_request_id,round,opened_at,first_sent_at) VALUES (?,1,?,?)",
                     (MR, START - 60, START))
        conn.commit()
    from db import match
    monkeypatch.setattr(match, "get_match_request", lambda mid, path=None: {"id": mid})
    monkeypatch.setattr(match, "request_open", lambda request, now: True)
    return path


def _row(path):
    with closing(core.connect(path)) as conn:
        row = dict(conn.execute("SELECT * FROM renter_requests WHERE id=?", (RID,)).fetchone())
    row["match_request_ids"] = json.loads(row["match_request_ids"])
    return row


def _due(path, now):
    with closing(core.connect(path)) as conn:
        return lead_more.due(conn, _row(path), now)


def test_due_two_hours_after_the_first_lead(db):
    # db/settings.py AUTO_MORE_MINUTES = 120
    assert _due(db, START + 119 * 60) is None
    assert _due(db, START + 121 * 60) == MR


def test_b7_a_booked_viewing_stops_the_automatic_run(db):
    with closing(core.connect(db)) as conn:
        conn.execute("INSERT INTO renter_contact_intents(request_id,broker_id,status,created_at,updated_at)"
                     " VALUES (?,?,?,?,?)", (RID, 9001, "booked", START, START))
        conn.commit()
    assert _due(db, START + 121 * 60) is None


def test_b7_at_most_three_automatic_runs(db):
    assert settings.get("AUTO_MORE_MAX_ROUNDS") == 3
    with closing(core.connect(db)) as conn:
        for n in (1, 2, 3):                       # three runs, the last one long ago
            conn.execute("INSERT INTO renter_notice_log(request_id,kind,ref,created_at) VALUES (?,?,?,?)",
                         (RID, lead_more.MORE_KIND, str(n), START + n * 60))
        conn.commit()
    assert _due(db, START + 30 * 3600) is None
    with closing(core.connect(db)) as conn:
        conn.execute("DELETE FROM renter_notice_log WHERE ref='3'")
        conn.commit()
    assert _due(db, START + 30 * 3600) == MR   # two runs: still allowed


def test_a_tap_restarts_the_clock(db):
    with closing(core.connect(db)) as conn:
        lead_more.log(conn, RID, lead_more.TAP_KIND, "x", START + 30 * 60)
        conn.commit()
    assert _due(db, START + 121 * 60) is None
    assert _due(db, START + 151 * 60) == MR


def _run(db, monkeypatch, now):
    monkeypatch.setattr(renter_offers, "offer_stats", lambda row, now: {"count": 2, "new": 0, "new_brokers": 0})
    monkeypatch.setattr(lead_more, "plan_more", lambda *a, **k: {"round": 1, "full": True, "next_round": 2,
                                                                  "remind": [], "near": [], "remaining": True,
                                                                  "near_uses": 0})
    made = renter_notify.plan_auto_more(now, db)
    with closing(core.connect(db)) as conn:
        rows = [dict(r) for r in conn.execute("SELECT * FROM renter_message_queue WHERE request_id=? AND kind=?",
                                               (RID, lead_more.MORE_KIND))]
        rounds = conn.execute("SELECT MAX(round) FROM lead_rounds WHERE match_request_id=?", (MR,)).fetchone()[0]
    return made, rows, rounds


def test_b8_quiet_hours_hold_ob5_until_morning_but_the_round_opens_now(db, monkeypatch):
    late = vn(DAY, 23, 0)
    made, rows, rounds = _run(db, monkeypatch, late)
    assert made == 1 and rounds == 2
    assert rows[0]["next_try_at"] == vn(DAY + dt.timedelta(days=1), 7, 0)    # RENTER_QUIET_END 07:00


def test_b8_daytime_ob5_goes_out_at_once(db, monkeypatch):
    noon = START + 121 * 60
    made, rows, _rounds = _run(db, monkeypatch, noon)
    assert made == 1 and rows[0]["next_try_at"] == noon
