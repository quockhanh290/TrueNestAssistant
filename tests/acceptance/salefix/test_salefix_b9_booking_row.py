"""B9 — a confirmed-viewing row on /v2/schedule shows the day (dd/mm) and the home name, not only broker + hour.

Spec: coordinator addendum 06/11 (run5 report, defect C). Row = [data-booking]. Data contract proposal: each item of
GET /api/renter/schedule "bookings" gets "titles": [home titles of that broker's shortlisted homes, same function as
/offers (renter_offers.safe_title)]; the day is derived from slot_at in Vietnam time. The tests read the screen.
"""
import datetime as dt
import json
import sqlite3
from contextlib import closing

import pytest

from salefix_harness import *  # noqa: F401,F403
from cb3_harness import VN
from salefix_harness import L, app, booked, phone, prod, rw  # noqa: F401


def titles_of(rw, uid):
    safe = prod("renter_offers").safe_title
    with closing(sqlite3.connect(rw.path)) as conn:
        rows = conn.execute("SELECT parsed FROM tg_listings WHERE broker_id=?", (uid,)).fetchall()
    return [safe(json.loads(r[0] or "{}"), "vi") for r in rows]


@pytest.mark.xfail(strict=True, raises=AssertionError,
                   reason="RENTERUI4: bookings moved from /v2/schedule to /v2/booked (owner 08/11)")
def test_booking_row_has_the_day_and_a_home_title(app, rw, phone):
    """RENTERUI4 (owner 08/11/2026): the booking card lives on "Booked viewings" /v2/booked/<rid>; same meaning."""
    s = booked(app, rw)
    p = phone()
    p.go("/v2/booked/" + s.rid, "[data-booked-page]")
    p.wait("[data-booking]")
    row = p.page.locator("[data-booking]").first.inner_text()
    day = dt.datetime.fromtimestamp(s.slot, VN)
    assert f"{day.day:02d}/{day.month:02d}" in row or f"{day.day}/{day.month}" in row, f"no day in the row: {row!r}"
    titles = [t for t in titles_of(rw, L) if t and t != "Căn đã chọn"]
    assert titles and any(t in row for t in titles), f"no home name {titles} in the row: {row!r}"


def test_the_api_row_carries_the_titles(app, rw):
    s = booked(app, rw)
    status, body = app.call("GET", "/api/renter/schedule/" + s.rid, uid=RENTER_TG)
    assert status == 200, body
    item = body["bookings"][0]
    assert item.get("titles"), f"booking item has no titles: {item}"
    assert set(item["titles"]) <= set(titles_of(rw, L)), item["titles"]
