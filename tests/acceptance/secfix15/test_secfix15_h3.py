"""SECFIX15 H3 (15/11/2026): a broker display name that carries a phone / Zalo / link must reach the renter
cleaned (renter_offers.public_broker_name) on every screen BEFORE the broker fixes a viewing time.

World: CB3 harness (temporary SQLite, real threaded server, renter bot token). Sample D brokers Linh (L), Tuan (T),
Mai (M). After the renter picked homes and sent her hours, Linh renames herself "Linh Trần 0905123456 zalo".
"""
import json
import pathlib
import sqlite3
import sys
from contextlib import closing

HERE = pathlib.Path(__file__).resolve().parent
for sub in ("cb3", "compare"):
    p = str(HERE.parent / sub)
    if p not in sys.path:
        sys.path.insert(0, p)

from cb3_harness import L, M, RENTER_TG, T, app, confirm, get_times, prod, rw, stage, vn_ts  # noqa: E402,F401

DIRTY = "Linh Trần 0905123456 zalo"
LEAKS = ("0905123456", "zalo", "Zalo")


def rename(rw, uid, name):
    with closing(sqlite3.connect(rw.path)) as conn:
        conn.execute("UPDATE brokers SET display_name=? WHERE user_id=?", (name, uid))
        conn.commit()


def names_in(body):
    out = []

    def walk(v):
        if isinstance(v, dict):
            for k, x in v.items():
                if k in ("broker_name", "share_with"):
                    out.extend(x if isinstance(x, list) else [x])
                walk(x)
        elif isinstance(v, list):
            for x in v:
                walk(x)
    walk(body)
    return out


def test_schedule_screen_shows_the_clean_name_in_homes_and_share_list(app, rw):
    s = stage(app, rw, uids=(L, T, M))
    rename(rw, L, DIRTY)
    status, body = get_times(app, s.rid)
    assert status == 200, body
    names = names_in(body)
    assert names, "the schedule answer must carry broker names"
    assert "Linh Trần" in names, names
    assert not [n for n in names if any(x in str(n) for x in LEAKS)], names


def test_booked_screen_waiting_list_shows_the_clean_name(app, rw):
    s = stage(app, rw, uids=(L, T, M))
    rename(rw, L, DIRTY)
    status, body = app.call("GET", "/api/renter/booked/" + s.rid, uid=RENTER_TG)
    assert status == 200, body
    waiting = [w["broker_name"] for w in body.get("waiting", [])]
    assert "Linh Trần" in waiting, waiting
    assert not any(x in json.dumps(body.get("waiting"), ensure_ascii=False) for x in LEAKS), body.get("waiting")


def test_share_brokers_is_clean(app, rw):
    s = stage(app, rw, uids=(L, T, M))
    rename(rw, L, DIRTY)
    schedule = prod("renter.renter_schedule")
    names = schedule.share_brokers(s.rid, path=rw.path)
    assert "Linh Trần" in names and not [n for n in names if any(x in n for x in LEAKS)], names


def test_after_booking_the_booked_card_may_show_the_broker_as_named(app, rw):
    """Booked = contact already released (CB3): the card keeps the full number field; the name rule only matters
    before. Pin that the booking card still carries the phone so the fix did not hide it."""
    s = stage(app, rw, uids=(L, T, M))
    assert confirm(app, s.rid, L, vn_ts(1, 9))[0] == 200
    rename(rw, L, DIRTY)
    status, body = app.call("GET", "/api/renter/booked/" + s.rid, uid=RENTER_TG)
    assert status == 200, body
    assert body["bookings"] and body["bookings"][0]["broker_phone"], body["bookings"]
