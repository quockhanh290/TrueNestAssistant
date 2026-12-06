"""ADMINBROKERS: the three admin APIs (spec section 5) and the new settings (section 3).

The server runs for real (webapp.server in a thread) on a temp DB; times are seeded relative to the wall clock.
"""
import datetime
import json
import time

import pytest

from adminbrokers_harness import (ADMIN, DAY, HOUR, NEW_SETTINGS, OTHER, SECRET_CLIENT_NAME,  # noqa: F401
                                  SECRET_CLIENT_PHONE, app, need, world)

LIST = "/api/admin/brokers"
VN = datetime.timezone(datetime.timedelta(hours=7))


def T():
    return time.time()


def seed_six(w):
    """Six brokers besides ADMIN/OTHER: a known mix of activity, tier and flags."""
    now = T()
    w.broker(9001, "Nguyễn Thị Lan", phone="0905118899", seen=now - HOUR)                 # active, clean
    w.broker(9002, "Phạm Lan Anh", phone="0905222333", seen=now - 10 * DAY)                # quiet
    w.broker(9003, "Lê Văn Hùng", phone="0905444555", seen=now - 2 * DAY,
             tier="premium", tier_expires_at=now + 2 * DAY)                                 # premium ending
    w.broker(9004, "Trần Minh", phone="0905666777", seen=now - 3 * DAY,
             tier="premium", tier_expires_at=now + 40 * DAY)                                # premium, clean
    w.broker(9005, "Đỗ Quang", phone="0905888999", seen=now - 30 * DAY)                   # quiet
    w.report(9005, created=now - DAY)                                                       # + reports
    w.broker(9006, "Võ Thu", phone="0905000123", seen=now - 5 * HOUR, trial_ends_at=now + 5 * DAY)  # trial, clean
    for uid in (9001, 9001, 9003):
        w.listing(uid, created=now - 2 * DAY)
    w.listing(9001, status="negotiating", created=now - 20 * DAY)
    w.listing(9001, status="rented", created=now - 40 * DAY)
    w.listing(9001, status="draft", created=now - DAY)


def body_ok(app, path, uid=ADMIN):
    status, data, raw = app.get(path, uid=uid)
    assert status == 200, (path, status, raw[:500])
    return data, raw


# ---------------------------------------------------------------- permissions
@pytest.mark.parametrize("path", [LIST, LIST + "/9001", LIST + "/9001/chart"])
def test_non_admin_gets_403(app, path):
    seed_six(app.world)
    status, data, _ = app.get(path, uid=OTHER)
    assert status == 403 and data.get("error") == "not_admin", (status, data)


@pytest.mark.parametrize("path", [LIST, LIST + "/9001", LIST + "/9001/chart"])
def test_no_init_data_gets_401(app, path):
    seed_six(app.world)
    status, _, _ = app.call("GET", path)
    assert status == 401, status


@pytest.mark.parametrize("path", [LIST, LIST + "/9001", LIST + "/9001/chart"])
def test_admin_gets_200(app, path):
    seed_six(app.world)
    body_ok(app, path)


# ---------------------------------------------------------------- list: shape, totals match the rows
def test_list_shape(app):
    seed_six(app.world)
    data, _ = body_ok(app, LIST)
    for key in ("totals", "counts_by_flag", "flags_ready", "settings", "filter", "q", "offset", "limit", "total", "items"):
        assert key in data, key
    assert set(data["totals"]) >= {"all", "active_7d", "premium", "premium_soon", "trial", "attention"}
    item = data["items"][0]
    for key in ("broker_id", "name", "tier", "last_active_at", "listings_open", "listings_total", "listings_new_7d",
                "sends_30d", "clients", "viewings_booked_30d", "viewings_done_30d", "deals", "flags"):
        assert key in item, key
    assert data["settings"] == {"quiet_days": 7, "lead_reply_hours": 24, "viewing_stale_hours": 24,
                                "review_min_count": 3, "premium_soon_days": 3}
    assert data["flags_ready"]["debt"] is True and data["flags_ready"]["quiet"] is True


def test_totals_match_the_full_list(app):
    seed_six(app.world)
    data, _ = body_ok(app, LIST + "?limit=200")
    items, tot, now = data["items"], data["totals"], T()
    assert tot["all"] == data["total"] == len(items) == 8          # 6 + ADMIN + OTHER
    assert tot["attention"] == sum(1 for i in items if i["flags"]) == 3       # 9002, 9003, 9005
    assert tot["active_7d"] == sum(1 for i in items if now - i["last_active_at"] <= 7 * DAY) == 6
    assert tot["premium"] == sum(1 for i in items if i["tier"] == "premium") == 2
    assert tot["premium_soon"] == 1 and tot["trial"] == 1
    for code, n in data["counts_by_flag"].items():
        assert n == sum(1 for i in items if code in [f["code"] for f in i["flags"]]), code
    assert data["counts_by_flag"]["quiet"] == 2 and data["counts_by_flag"]["reports"] == 1


def test_default_order_is_most_recent_activity_first(app):
    seed_six(app.world)
    items = body_ok(app, LIST + "?limit=200")[0]["items"]
    seen = [i["last_active_at"] for i in items]
    assert seen == sorted(seen, reverse=True)


def test_listing_counts(app):
    seed_six(app.world)
    items = body_ok(app, LIST + "?limit=200")[0]["items"]
    lan = next(i for i in items if i["broker_id"] == 9001)
    assert (lan["listings_open"], lan["listings_total"], lan["listings_new_7d"]) == (3, 4, 2), lan


# ---------------------------------------------------------------- filters
@pytest.mark.parametrize("flt,ids", [
    ("attention", {9002, 9003, 9005}),
    ("premium", {9003, 9004}),
    ("active", {ADMIN, OTHER, 9001, 9003, 9004, 9006}),
    ("all", {ADMIN, OTHER, 9001, 9002, 9003, 9004, 9005, 9006})])
def test_filters(app, flt, ids):
    seed_six(app.world)
    data, _ = body_ok(app, LIST + "?limit=200&filter=" + flt)
    assert {i["broker_id"] for i in data["items"]} == ids
    assert data["total"] == len(ids) and data["filter"] == flt
    assert data["totals"]["all"] == 8, "ô tổng không đổi theo bộ lọc"


def test_bad_filter_and_bad_numbers_are_400(app):
    seed_six(app.world)
    for q in ("?filter=xyz", "?limit=abc", "?offset=-x"):
        status, data, _ = app.get(LIST + q)
        assert status == 400 and data.get("error") == "bad_field", (q, status, data)


# ---------------------------------------------------------------- search
@pytest.mark.parametrize("q,ids", [
    ("lan", {9001, 9002}), ("LAN", {9001, 9002}), ("hung", {9003}), ("Hùng", {9003}), ("8899", {9001}),
    ("0905 118", {9001}), ("zzzz", set())])
def test_search_name_without_accents_and_phone_digits(app, q, ids):
    seed_six(app.world)
    from urllib.parse import quote
    data, _ = body_ok(app, LIST + "?limit=200&q=" + quote(q))
    assert {i["broker_id"] for i in data["items"]} == ids, (q, [i["name"] for i in data["items"]])
    assert data["total"] == len(ids)


def test_search_and_filter_combine(app):
    seed_six(app.world)
    data, _ = body_ok(app, LIST + "?filter=attention&q=lan")
    assert [i["broker_id"] for i in data["items"]] == [9002]


# ---------------------------------------------------------------- paging
def test_paging_slices_the_same_order(app):
    seed_six(app.world)
    full = [i["broker_id"] for i in body_ok(app, LIST + "?limit=200")[0]["items"]]
    page = body_ok(app, LIST + "?limit=3&offset=3")[0]
    assert [i["broker_id"] for i in page["items"]] == full[3:6]
    assert page["total"] == 8 and page["offset"] == 3 and page["limit"] == 3


def test_limit_is_clamped(app):
    seed_six(app.world)
    assert body_ok(app, LIST + "?limit=5000")[0]["limit"] == 200
    assert body_ok(app, LIST)[0]["limit"] == 50


# ---------------------------------------------------------------- detail
def test_detail(app):
    w = app.world
    seed_six(w)
    now = T()
    w.client(9001)
    w.client(9001, cid="renter-client:mr1")            # virtual renter client: not counted
    w.viewing(9001, now - 2 * DAY, status="done", created=now - 5 * DAY)
    w.viewing(9001, now + DAY, status="scheduled", created=now - DAY)
    w.viewing(9001, now + 2 * DAY, status="cancelled", created=now - DAY)
    w.send(9001, now - 3 * DAY)
    w.send(9001, now - 40 * DAY)
    w.deal(9001, closed=now - 10 * DAY, paid=1)
    w.bridge(9001, "zalo", now - 5 * DAY)
    w.review(9001, 5, created=now - DAY)
    w.review(9001, 4, created=now - DAY)
    data, _ = body_ok(app, LIST + "/9001")
    b = data["broker"]
    assert b["broker_id"] == 9001 and b["name"] == "Nguyễn Thị Lan" and b["phone"] == "0905118899"
    assert (b["listings_open"], b["listings_total"], b["listings_new_7d"]) == (3, 4, 2)
    assert b["clients"] == 1
    assert (b["viewings_booked_30d"], b["viewings_done_30d"]) == (2, 1)
    assert b["sends_30d"] == 1 and b["deals"] == 1
    assert b["channels"] == ["telegram", "zalo"]
    assert b["rating"] == {"avg": 4.5, "n": 2}
    assert b["debt"]["count"] == 0 and b["reports_open"] == 0
    assert b["group"] in ("in", "out", "unknown")
    assert data["flags"] == []
    assert data["links"] == {"timeline": "/admin/timeline/broker/9001", "reviews": "/admin/reviews/9001"}


def test_detail_flags_match_list_flags(app):
    seed_six(app.world)
    items = body_ok(app, LIST + "?limit=200")[0]["items"]
    for bid in (9002, 9003, 9005):
        want = next(i["flags"] for i in items if i["broker_id"] == bid)
        assert body_ok(app, LIST + "/%d" % bid)[0]["flags"] == want, bid


@pytest.mark.parametrize("bad", ["424242", "abc"])
def test_detail_unknown_is_404(app, bad):
    seed_six(app.world)
    for path in (LIST + "/" + bad, LIST + "/" + bad + "/chart"):
        status, _, _ = app.get(path)
        assert status == 404, (path, status)


# ---------------------------------------------------------------- chart: 30 VN days, three series
def test_chart_has_thirty_points_per_series(app):
    w = app.world
    seed_six(w)
    now = T()
    w.listing(9002, created=now)
    w.listing(9002, created=now - 3 * DAY)
    w.listing(9002, created=now - 3 * DAY)
    w.listing(9002, created=now - 40 * DAY)
    w.listing(9002, status="draft", created=now)
    w.send(9002, now - 3 * DAY)
    w.viewing(9002, now + DAY, created=now)
    w.viewing(9002, now + DAY, status="cancelled", created=now)
    data, _ = body_ok(app, LIST + "/9002/chart")
    assert data["days"] == 30 and len(data["dates"]) == 30
    today = datetime.datetime.fromtimestamp(now, VN).date()
    assert data["dates"][-1] == today.isoformat()
    assert data["dates"][0] == (today - datetime.timedelta(days=29)).isoformat()
    s = data["series"]
    assert set(s) == {"new_listings", "sends", "viewings_booked"}
    assert all(len(v) == 30 and all(isinstance(x, int) for x in v) for v in s.values())
    assert s["new_listings"][-1] == 1 and s["new_listings"][-4] == 2 and sum(s["new_listings"]) == 3
    assert s["sends"][-4] == 1 and sum(s["sends"]) == 1
    assert s["viewings_booked"][-1] == 1 and sum(s["viewings_booked"]) == 1


def test_chart_empty_broker_is_thirty_zeros(app):
    seed_six(app.world)
    data, _ = body_ok(app, LIST + "/9004/chart")
    assert all(v == [0] * 30 for v in data["series"].values())


# ---------------------------------------------------------------- privacy: counts only, never a client
def test_no_client_name_or_phone_leaves_the_server(app):
    w = app.world
    seed_six(w)
    now = T()
    w.client(9001)
    w.viewing(9001, now - 2 * DAY)
    w.deal(9001, closed=now - 3 * DAY)
    w.send(9001, now - DAY)
    for p in (LIST + "?limit=200", LIST + "?q=lan", LIST + "/9001", LIST + "/9001/chart"):
        _, raw = body_ok(app, p)
        assert SECRET_CLIENT_NAME not in raw and SECRET_CLIENT_PHONE not in raw, raw[:300]
        assert "client_name" not in raw and "client_id" not in raw, raw[:300]


# ---------------------------------------------------------------- settings with defaults
def test_new_settings_have_defaults(world):
    settings = need("db.settings")
    described = {i["key"]: i for i in settings.describe(path=world.path)}
    for key, default in NEW_SETTINGS.items():
        assert settings.get(key, path=world.path) == default, key
        assert key in described and described[key]["group"] == "broker", key
        assert described[key]["default"] == default, key


def test_new_settings_listed_and_editable_by_admin(app):
    data, _ = body_ok(app, "/api/admin/settings")
    keys = {i["key"] for g in data["groups"] for i in g["items"]}
    assert set(NEW_SETTINGS) <= keys, set(NEW_SETTINGS) - keys
    status, out, raw = app.call("PUT", "/api/admin/settings", uid=ADMIN, body={"key": "ADMIN_QUIET_DAYS", "value": 10})
    assert status == 200 and out["new"] == 10, raw
    seed_six(app.world)
    assert body_ok(app, LIST)[0]["settings"]["quiet_days"] == 10
    status, _, _ = app.call("PUT", "/api/admin/settings", uid=ADMIN, body={"key": "ADMIN_QUIET_DAYS", "value": 0})
    assert status == 400, "ngoài khoảng 1–90"


def test_detail_url_helper(world):
    url = need("db.admin_brokers", "detail_url")("https://app.example.test/", 9001)
    assert url == "https://app.example.test/v3/admin/brokers/9001"


def test_responses_are_json_numbers_not_strings(app):
    seed_six(app.world)
    items = body_ok(app, LIST + "?limit=200")[0]["items"]
    for i in items:
        assert isinstance(i["broker_id"], int) and isinstance(i["listings_open"], int)
        json.dumps(i)
