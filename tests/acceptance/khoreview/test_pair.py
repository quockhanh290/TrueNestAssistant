"""KHOREVIEW v2 L1: the one-pair screen, field by field (spec v2 0.2 D16-D19, 6).
Red on main: GET /api/admin/khoreview/pair does not exist (404) and db/kho_review.py is missing."""
import re
import sqlite3
from contextlib import closing

from khoreview_harness import A, ADMIN, B, OTHER, PHONES, POST_PHONE, T0, app, kr, world  # noqa: F401

PAIR = "/api/admin/khoreview/pair"
ROW_KEYS = [  # spec v2 6.1, in this order
    "price_vnd", "deposit_months", "min_lease_months", "management_fee", "electricity_price", "water_price",
    "property_type", "bedrooms", "bathrooms", "area_m2", "floor_number", "house_floors", "unit_number",
    "building_name", "balcony_direction", "view", "furnishing",
    "district", "ward", "street", "alley_info",
    "available_from", "pet_policy", "foreigner_ok", "ev_policy", "lease_type",
    "highlights", "amenities", "description", "photo_count",
    "primary_phone", "username",
]
GROUPS = {"price": 6, "unit": 11, "location": 4, "terms": 5, "content": 4, "contact": 2}
LOCKED = {"price_vnd", "available_from", "primary_phone", "username"}
ROW_FIELDS = {"key", "group", "label_vi", "a", "b", "state", "on_kho", "locked", "choosable", "default"}


def _queued(app, tag=0):
    a, b = app.world.maybe_pair(tag)                  # a 12tr Hải Châu, b 11,5tr Sơn Trà, one shared photo
    kr().scan(path=app.world.path, now=T0)
    return a, b


def _pair(app, a, b, shown=None, uid=ADMIN):
    q = f"{PAIR}?a={a}&b={b}" + (f"&shown={shown}" if shown else "")
    return app.call("GET", q, uid=uid)


def _rows(data):
    return {r["key"]: r for r in data["rows"]}


def test_rows_are_the_spec_rows_in_order(app):
    a, b = _queued(app)
    status, data, _ = _pair(app, a, b)
    assert status == 200, data
    assert [r["key"] for r in data["rows"]] == ROW_KEYS
    assert len(ROW_KEYS) == 32
    for row in data["rows"]:
        assert set(row) == ROW_FIELDS, row
        assert row["label_vi"]
    groups = {}
    for row in data["rows"]:
        groups[row["group"]] = groups.get(row["group"], 0) + 1
    assert groups == GROUPS
    rows = _rows(data)
    assert rows["price_vnd"]["label_vi"] == "Giá thuê" and rows["photo_count"]["label_vi"] == "Số ảnh"
    assert rows["photo_count"]["a"] == 5 and rows["photo_count"]["b"] == 5


def test_states_defaults_and_counts(app):
    a, b = _queued(app)
    app.world.set_parsed(b, balcony_direction=None)
    status, data, _ = _pair(app, a, b)
    assert status == 200, data
    rows = _rows(data)
    assert data["shown"] == b and data["shown_default"] == b                         # 11,5tr < 12tr (D18)
    assert rows["bedrooms"]["state"] == "same" and rows["bedrooms"]["choosable"] is False
    assert rows["district"]["state"] == "diff" and rows["district"]["choosable"] is True
    assert rows["district"]["default"] == "b"                                         # side of the shown listing
    assert rows["balcony_direction"]["state"] == "b_empty"
    assert rows["balcony_direction"]["default"] == "a"                                # shown empty -> the other side
    assert rows["view"]["state"] == "both_empty" and rows["view"]["choosable"] is False
    assert rows["building_name"]["on_kho"] is False and rows["building_name"]["choosable"] is False
    assert rows["amenities"]["on_kho"] is True and rows["description"]["on_kho"] is True
    assert data["counts"] == {"diff": 2, "one_empty": 1}                               # price + district; balcony


def test_locked_rows_are_not_choosable(app):
    a, b = _queued(app)
    app.world.set_parsed(a, available_from="2026-12-15")
    status, data, _ = _pair(app, a, b)
    assert status == 200, data
    rows = _rows(data)
    for key in LOCKED:
        assert rows[key]["locked"] is True and rows[key]["choosable"] is False, key
        assert rows[key]["default"] == "b", key                                       # locked = shown side
    assert rows["price_vnd"]["state"] == "diff" and rows["available_from"]["state"] == "diff"
    assert all(r["locked"] is False for r in data["rows"] if r["key"] not in LOCKED)


def test_shown_default_is_the_lowest_price_and_can_be_switched(app):
    a, b = _queued(app)
    status, data, _ = _pair(app, a, b)
    assert status == 200, data
    assert data["shown_reason_vi"] == "còn trống, giá thấp nhất (11,5tr)"
    status, data, _ = _pair(app, a, b, shown=b)                       # the machine's own pick is accepted
    assert status == 200 and data["shown"] == b and data["shown_default"] == b
    # KHO-RULE (db/kho_review.py:928): the shown copy is chosen by the system on the main price, not by hand.
    status, data, _ = _pair(app, a, b, shown=a)
    assert status == 400 and data.get("error") == "bad_request"
    assert data.get("error_vi") == "Tin hiện do hệ thống chọn theo giá chính."
    status, data, _ = _pair(app, a, b, shown="kzzz")
    assert status == 400 and data.get("error") == "bad_request" and data.get("error_vi")


def test_pair_payload_never_leaks_private_fields(app):
    a, b = _queued(app)
    app.world.set_parsed(a, landlord_phone="0977111222")
    with closing(sqlite3.connect(app.world.path)) as conn:
        conn.execute("UPDATE tg_listings SET private_note=? WHERE id=?", ("chủ nhà khó tính ghi chú riêng", a))
        conn.execute("UPDATE brokers SET username=? WHERE user_id=?", ("linh_broker", A))
        conn.commit()
    status, data, raw = _pair(app, a, b)
    assert status == 200, data
    for secret in [POST_PHONE, "0977111222", "chủ nhà khó tính", "12 Bach Dang", "45 Bach", "Cho thuê",
                   *PHONES.values()]:
        assert secret not in raw, secret
    rows = _rows(data)
    assert rows["primary_phone"]["a"] == "0909 ••• 999" == rows["primary_phone"]["b"]   # spec v2 6.1 mask
    assert rows["street"]["a"] == "Bach Dang"                                          # house number dropped
    assert rows["username"]["a"] == "@linh_broker" and rows["username"]["b"] is None
    assert rows["username"]["state"] == "b_empty" and rows["username"]["choosable"] is False
    assert not re.search(r"\d{8,}", raw)


def test_description_row_shows_only_confirmed_text(app):
    a, b = _queued(app)
    app.world.set_description(a, "Căn góc sáng, gọi 0909999999 để xem", source="broker")
    app.world.set_description(b, "Tin gốc chưa ai xác nhận", source="raw")
    status, data, raw = _pair(app, a, b)
    assert status == 200, data
    row = _rows(data)["description"]
    assert row["a"] and "Căn góc sáng" in row["a"] and "0909999999" not in row["a"]
    assert row["b"] in (None, "") and "chưa ai xác nhận" not in raw
    assert row["state"] == "b_empty" and row["choosable"] is True and row["default"] == "a"


def test_pair_header_has_age_date_and_photo_count(app):
    a, b = _queued(app)
    status, data, _ = _pair(app, a, b)
    assert status == 200, data
    for side in ("a", "b"):
        head = data[side]
        assert head["photo_count"] == 5
        assert isinstance(head["age_days"], int) and head["age_days"] >= 0
        assert re.fullmatch(r"\d{2}/\d{2}", head["posted_dm"])
    assert data["a"]["id"] == a and data["b"]["id"] == b                              # a_id < b_id
    from db import today
    assert hasattr(today, "listing_age_days")                                          # spec v2 6.3 shared helper


def test_pair_errors(app):
    a, b = _queued(app)
    assert _pair(app, a, b, uid=OTHER)[0] == 403
    app.world.add("km1", A, ["X1"])
    app.world.add("km2", A, ["X2"])
    status, data, _ = _pair(app, "km1", "km2")                      # KHO-RULE: no same_broker error any more; a
    assert status == 404 and data.get("error") == "not_found", data   # same-broker pair is never in the queue
    app.world.add("ku1", A, ["Y1"])
    app.world.add("ku2", B, ["Y2"])
    status, data, _ = _pair(app, "ku1", "ku2")
    assert status == 404 and data.get("error") == "not_found", data
    app.world.set_status(a, "deleted")
    status, data, _ = _pair(app, a, b)
    assert status == 409 and data.get("error") == "gone", data
