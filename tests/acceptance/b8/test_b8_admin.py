"""B8 spec 4: admin-only summary GET /api/admin/reviews and detail GET /api/admin/reviews/{broker}.

The rows are seeded straight into renter_broker_review (the schema is the spec's contract), on one real request, so
the numbers are known: count, average, 1..5 spread, skips, chips by group, enough-data split and order, day filter.
"""
import json
import sqlite3
from contextlib import closing

import pytest

from b8_harness import (  # noqa: F401
    ADMIN_URL, BROKER_TOKEN, DAY, L, M, NAMES, RENTER_TG, T, admin_call, app, booked_one, broker_row, check_row, migrate,
    prod, rw)

from cb3_harness import CONTACT, RENTER_NAME  # noqa: E402


def seeded_world(app, rw):
    s = booked_one(app, rw)
    migrate(rw)
    now = rw.clock.t
    rows = [  # broker, stars, tags, days ago
        (L, 5, ["on_time", "helpful"], 1), (L, 4, ["on_time"], 2), (L, 4, ["on_time", "pushy_deposit"], 3),
        (L, 1, ["pushy_deposit", "late"], 4), (L, None, [], 5), (L, 2, ["extra_fees"], 40),
        (M, 2, ["late"], 1), (M, 2, [], 2), (M, 3, ["no_pressure"], 3),
        (T, 5, ["no_pressure"], 1), (T, 5, [], 2),
    ]
    with closing(sqlite3.connect(rw.path)) as conn:
        for i, (broker, stars, tags, ago) in enumerate(rows):
            at = now - ago * DAY
            conn.execute("INSERT INTO renter_broker_review(viewing_id,request_id,broker_id,stars,tags,source,created_at,"
                         "updated_at) VALUES (?,?,?,?,?,?,?,?)",
                         (f"vw:{i:012x}", s.rid, broker, stars, json.dumps(tags), "bot", at, at))
        conn.commit()
    return s


@pytest.fixture
def seeded(app, rw):
    """The world only; each test seeds itself so a missing table is a red test, not a fixture error."""
    return None


def _ok(app, path):
    status, body = admin_call(app, path)
    assert status == 200, (path, status, body)
    return body


def test_summary_numbers_last_30_days(app, rw, seeded):
    seeded = seeded_world(app, rw)
    body = _ok(app, ADMIN_URL + "?days=30")
    check_row(broker_row(body, L), n=4, avg=3.5, dist=[1, 0, 0, 2, 1], skipped=1,
              bad={"pushy_deposit": 2, "late": 1}, good={"on_time": 3, "helpful": 1}, enough=True)
    check_row(broker_row(body, M), n=3, avg=2.3, dist=[0, 2, 1, 0, 0], skipped=0,
              bad={"late": 1}, good={"no_pressure": 1}, enough=True)
    check_row(broker_row(body, T), n=2, avg=5.0, dist=[0, 0, 0, 0, 2], skipped=0,
              bad={}, good={"no_pressure": 1}, enough=False)
    assert NAMES[L] in str(broker_row(body, L).get("name")), "the row names the broker"


def test_summary_default_is_90_days(app, rw, seeded):
    seeded = seeded_world(app, rw)
    body = _ok(app, ADMIN_URL)
    check_row(broker_row(body, L), n=5, avg=3.2, dist=[1, 1, 0, 2, 1], skipped=1,
              bad={"pushy_deposit": 2, "extra_fees": 1, "late": 1}, good={"on_time": 3}, enough=True)


def test_summary_order_enough_first_lowest_average_first(app, rw, seeded):
    seeded = seeded_world(app, rw)
    ids = [int(r["broker_id"]) for r in _ok(app, ADMIN_URL + "?days=30")["brokers"]]
    assert [b for b in ids if b in (L, M, T)] == [M, L, T], ids


def test_detail_lists_each_review_without_renter_identity(app, rw, seeded):
    seeded = seeded_world(app, rw)
    body = _ok(app, f"{ADMIN_URL}/{L}?days=30")
    got = sorted(r["stars"] for r in body["reviews"] if r.get("stars") is not None)
    assert got == [1, 4, 4, 5], got
    raw = json.dumps(body, ensure_ascii=False)
    phone = rw.q("SELECT phone FROM renter_requests WHERE id=?", seeded.rid)[0]["phone"]
    for secret in (RENTER_NAME, CONTACT, str(RENTER_TG)) + ((phone,) if phone else ()):
        assert secret not in raw, f"the admin detail shows the renter ({secret})"


def test_empty_summary_is_a_200_with_no_rows(app, rw):
    booked_one(app, rw)
    migrate(rw)
    body = _ok(app, ADMIN_URL)
    assert body.get("brokers") == [], body


# ---- only the admin -----------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("path", [ADMIN_URL, f"{ADMIN_URL}/{L}"])
def test_a_broker_who_is_not_admin_gets_403(app, rw, seeded, path):
    booked_one(app, rw)
    assert admin_call(app, path)[0] == 200, "control: the admin opens it"
    status, body = app.call("GET", path, uid=L, token=BROKER_TOKEN)
    assert status == 403, (status, body)
    assert "brokers" not in body and "reviews" not in body


@pytest.mark.parametrize("path", [ADMIN_URL, f"{ADMIN_URL}/{L}"])
def test_unsigned_or_demo_gets_401(app, rw, seeded, path):
    booked_one(app, rw)
    assert admin_call(app, path)[0] == 200, "control: the admin opens it"
    admin = prod("core.config").ADMIN_TELEGRAM_ID
    status, body = app.call("GET", path)
    assert status == 401, (status, body)
    status, body = app.call("GET", f"{path}?demo=1&broker_id={admin}")
    assert status in (401, 403), (status, body)
    assert "brokers" not in body and "reviews" not in body


def test_the_renter_bot_signature_does_not_open_it(app, rw, seeded):
    booked_one(app, rw)
    assert admin_call(app, ADMIN_URL)[0] == 200, "control: the admin opens it"
    admin = prod("core.config").ADMIN_TELEGRAM_ID
    status, body = app.call("GET", ADMIN_URL, uid=admin)          # signed by the renter (sale) bot token
    assert status in (401, 403), (status, body)
    assert "brokers" not in body
