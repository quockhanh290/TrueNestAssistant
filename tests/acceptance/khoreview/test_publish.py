"""KHOREVIEW v2 L1: choose fields -> preview -> "Đăng lên danh mục", unmerge, recently labeled, /kho detail
(spec v2 0.2 D9, D18-D24, 7). Red on main: the preview/publish/unmerge/labeled routes and db/kho_review.py do not
exist (a signed request gets 404); /api/kho/<id> has no description and no map."""
import base64
import sqlite3
from contextlib import closing

import pytest

from khoreview_harness import A, ADMIN, B, OTHER, POST_PHONE, T0, app, kr, world  # noqa: F401

LABEL = "/api/admin/khoreview/label"
PREVIEW = "/api/admin/khoreview/preview"
PUBLISH = "/api/admin/khoreview/publish"
UNMERGE = "/api/admin/khoreview/unmerge"
LABELED = "/api/admin/khoreview/labeled"
OLD_ENTRY_KEYS = {"id", "price_vnd", "copies", "quality", "broker", "updated_at", "photos", "amenities", "highlights",
                  "district", "ward", "property_type", "bedrooms", "bathrooms", "area_m2", "floor_number",
                  "furnishing", "available_from", "min_lease_months", "deposit_months", "pet_policy",
                  "management_fee", "electricity_price", "water_price", "balcony_direction"}   # public_stock._entry

# fields public_stock._entry gained after the old shape (KHO-RULE / KHOCARD): measured 29/11 on 4bc153b8
NEW_ENTRY_KEYS = {"broker_count", "electricity_unit", "ev_policy", "foreigner_ok", "house_floors", "lease_type",
                  "pay_months", "property_subtype", "view", "water_unit"}


def _queued(app, tag=0, web=True, **kw):
    w = app.world
    a, b = (w.web_pair if web else w.maybe_pair)(tag, **kw)
    kr().scan(path=w.path, now=T0)
    return a, b


def _post(app, route, uid=ADMIN, **body):
    return app.call("POST", route, uid=uid, body=body)


def _count(app, table):
    with closing(sqlite3.connect(app.world.path)) as conn:
        exists = conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (table,)).fetchone()
        return conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0] if exists else None


def _urls(entry):
    return [p["web_url"] for p in entry["photos"]]


def test_label_route_refuses_same(app):
    a, b = _queued(app)
    status, data, _ = _post(app, LABEL, a=a, b=b, label="same")
    assert status == 400 and data.get("error") == "use_publish" and data.get("error_vi"), (status, data)
    assert _count(app, "kho_review_labels") == 0
    assert app.world.stock_ids() == sorted([a, b])


def test_preview_writes_nothing(app):
    a, b = _queued(app)
    before = app.world.stock()
    status, data, _ = _post(app, PREVIEW, a=a, b=b, choices={"district": "a"})
    assert status == 200, data
    assert data["entry"]["id"] == b and data["entry"]["copies"] == 2
    assert _count(app, "kho_review_labels") == 0 and _count(app, "kho_review_merges") == 0    # table exists, empty
    assert app.world.stock() == before


def test_publish_writes_the_label_and_merges_kho(app):
    a, b = _queued(app, web=False)
    status, body, _ = app.call("GET", "/api/kho")                       # fills the 60 s cache with two entries
    assert status == 200 and sorted(i["id"] for i in body["items"]) == sorted([a, b])
    status, data, _ = _post(app, PUBLISH, a=a, b=b)
    assert status == 200 and data == {"label": "same", "changed": True, "entry_id": b}, data
    assert [(e["id"], e["copies"]) for e in app.world.stock()] == [(b, 2)]     # cheaper copy (11,5tr) shown
    assert kr().open_groups(path=app.world.path) == []
    rows = app.world.rows("SELECT a_id, b_id, label, labeled_by FROM kho_review_labels WHERE superseded_at IS NULL")
    assert rows == [{"a_id": a, "b_id": b, "label": "same", "labeled_by": ADMIN}]
    _, after, _ = app.call("GET", "/api/kho")                           # forget_stock(): no stale cache
    assert [i["id"] for i in after["items"]] == [b]
    assert _post(app, PUBLISH, uid=OTHER, a=a, b=b)[0] == 403


def test_preview_equals_the_kho_entry_after_publish(app):
    a, b = _queued(app)
    app.world.set_parsed(b, balcony_direction=None)
    choices = {"district": "a"}
    status, preview, _ = _post(app, PREVIEW, a=a, b=b, choices=choices)
    assert status == 200, preview
    entry = preview["entry"]
    assert entry["marks"] == {"district": "chosen", "balcony_direction": "filled"}       # spec v2 7.1 step 7
    assert entry["district"] == "Hải Châu" and entry["balcony_direction"] == "east" and entry["price_vnd"] == 11_500_000
    assert preview["summary"]["chosen"] == ["district"] and preview["summary"]["filled"] == ["balcony_direction"]
    assert _post(app, PUBLISH, a=a, b=b, choices=choices)[0] == 200
    [published] = app.world.stock()
    assert "marks" not in published
    assert {k: v for k, v in entry.items() if k not in ("marks", "map")} == published     # ONE builder (D21)


def test_choices_validation(app):
    a, b = _queued(app)
    app.world.set_parsed(b, balcony_direction=None)
    cases = [({"price_vnd": "a"}, "locked_field"), ({"available_from": "a"}, "locked_field"),
             ({"bogus": "a"}, "bad_field"), ({"bedrooms": "a"}, "bad_field"),           # same on both -> not choosable
             ({"building_name": "a"}, "bad_field"),                                     # not on kho
             ({"balcony_direction": "b"}, "empty_choice"), ({"district": "c"}, "bad_request")]
    for choices, error in cases:
        for route in (PREVIEW, PUBLISH):
            status, data, _ = _post(app, route, a=a, b=b, choices=choices)
            assert status == 400 and data.get("error") == error and data.get("error_vi"), (route, choices, data)
    assert _count(app, "kho_review_labels") == 0


def test_shown_override_is_refused_the_system_picks_the_entry(app):
    # KHO-RULE (db/kho_review.py:994): "Tin hiện do hệ thống chọn theo giá chính" - the old manual switch is gone.
    a, b = _queued(app)
    status, data, _ = _post(app, PUBLISH, a=a, b=b, shown=a)
    assert status == 400 and data.get("error_vi") == "Tin hiện do hệ thống chọn theo giá chính.", data
    assert app.world.stock_ids() == sorted([a, b])                       # nothing was merged
    assert _post(app, PUBLISH, a=a, b=b, shown="kzzz")[0] == 400
    status, data, _ = _post(app, PUBLISH, a=a, b=b, shown=b)             # the machine's own pick (cheaper) is fine
    assert status == 200 and data["entry_id"] == b, data
    [entry] = app.world.stock()
    assert entry["id"] == b and entry["price_vnd"] == 11_500_000


def test_photos_are_merged_without_duplicates(app):
    a, b = _queued(app)                                      # a = [S0, Ua0]; b = [S0, Ub0, Vb0]; b shown (cheaper)
    status, preview, _ = _post(app, PREVIEW, a=a, b=b)
    assert status == 200, preview
    # add_web pads each copy to the 5-public-photo card gate: b = 5 (S0, Ub0, Vb0, pad3, pad4), a adds 4 of its own
    assert preview["summary"]["photos"] == {"shown": 5, "other": 4, "dropped": 1}
    assert _post(app, PUBLISH, a=a, b=b)[0] == 200
    [entry] = app.world.stock()
    assert _urls(entry) == [f"https://cdn.truenest.test/{b}/S0.jpg", f"https://cdn.truenest.test/{b}/Ub0.jpg",
                            f"https://cdn.truenest.test/{b}/Vb0.jpg", f"https://cdn.truenest.test/{b}/pad3.jpg",
                            f"https://cdn.truenest.test/{b}/pad4.jpg", f"https://cdn.truenest.test/{a}/Ua0.jpg",
                            f"https://cdn.truenest.test/{a}/pad2.jpg", f"https://cdn.truenest.test/{a}/pad3.jpg",
                            f"https://cdn.truenest.test/{a}/pad4.jpg"]       # S0 of a dropped (same photo as b's)


def test_publish_never_edits_the_brokers_listings(app):
    a, b = _queued(app)
    app.world.set_parsed(b, balcony_direction=None)
    before = app.world.snapshot(a, b)
    assert _post(app, PUBLISH, a=a, b=b, choices={"district": "a"})[0] == 200
    assert app.world.snapshot(a, b) == before                                          # D22
    assert _post(app, UNMERGE, a=a, b=b)[0] == 200
    assert app.world.snapshot(a, b) == before


def test_choice_reverts_when_the_source_changes_that_field(app):
    a, b = _queued(app)
    assert _post(app, PUBLISH, a=a, b=b, choices={"district": "a"})[0] == 200
    assert app.world.stock()[0]["district"] == "Hải Châu"
    app.world.set_parsed(a, district="Thanh Khê")                     # the broker edits the chosen field afterwards
    [entry] = app.world.stock()
    assert entry["district"] == "Sơn Trà" and entry["copies"] == 2    # back to the shown side; still one home (D19)
    status, data, _ = app.call("GET", LABELED, uid=ADMIN)
    assert status == 200, data
    assert data["counts"] == {"all": 1, "same": 1, "different": 0}
    [item] = data["items"]
    assert (item["a"], item["b"], item["label"]) == (a, b, "same")
    assert item["changed_after"] is True and item["changed_fields"] == ["district"]


def test_labeled_list_flags_changed_after_label(app):
    a, b = _queued(app, 0)
    c, d = _queued(app, 1, broker_a=B, broker_b=A)
    e, f = _queued(app, 2)
    assert _post(app, PUBLISH, a=a, b=b)[0] == 200
    assert _post(app, LABEL, a=c, b=d, label="different")[0] == 200
    assert _post(app, LABEL, a=e, b=f, label="skip")[0] == 200
    status, data, raw = app.call("GET", LABELED, uid=ADMIN)
    assert status == 200, data
    assert data["counts"] == {"all": 2, "same": 1, "different": 1}                    # skip is not listed
    assert {(i["a"], i["label"]) for i in data["items"]} == {(a, "same"), (c, "different")}
    assert all(i["changed_after"] is False and i["changed_fields"] == [] for i in data["items"])
    assert all(" ↔ " in i["line"] for i in data["items"])
    assert POST_PHONE not in raw and "Bach Dang" not in raw
    _, only, _ = app.call("GET", LABELED + "?label=different", uid=ADMIN)
    assert [i["a"] for i in only["items"]] == [c]
    assert app.call("GET", LABELED, uid=OTHER)[0] == 403


def test_unmerge_restores_two_entries_and_reopens_the_pair(app):
    a, b = _queued(app)
    assert _post(app, PUBLISH, a=a, b=b)[0] == 200
    assert app.world.stock_ids() == [b]
    status, data, _ = _post(app, UNMERGE, a=a, b=b)
    assert status == 200, data
    assert app.world.stock_ids() == sorted([a, b])
    assert app.world.rows("SELECT COUNT(*) AS n FROM kho_review_labels WHERE superseded_at IS NULL") == [{"n": 0}]
    ended = app.world.rows("SELECT ended_reason FROM kho_review_merges")
    assert ended == [{"ended_reason": "unmerge"}]
    groups = kr().open_groups(path=app.world.path)
    assert [g["listing_ids"] for g in groups] == [[a, b]]                              # back in the queue
    status, data, _ = _post(app, UNMERGE, a=a, b=b)
    assert status == 409 and data.get("error") == "not_merged", data


def test_no_merge_entry_keeps_its_old_shape_plus_description(world):
    world.add_web("ks1", A, ["Z1", "Z2"])
    [entry] = world.stock()
    # KHO-RULE added entry fields since the old shape (public_stock._entry): compare the old keys are all kept
    assert OLD_ENTRY_KEYS | {"description"} <= set(entry), (OLD_ENTRY_KEYS | {"description"}) - set(entry)
    assert set(entry) - OLD_ENTRY_KEYS - {"description"} == NEW_ENTRY_KEYS, set(entry) ^ OLD_ENTRY_KEYS
    assert entry["description"] == ""


@pytest.fixture
def maps(monkeypatch):
    monkeypatch.setenv("GOOGLE_MAPS_KEY", "AIzaTEST-key-not-real")
    monkeypatch.setenv("GOOGLE_MAPS_SIGNING_SECRET", base64.urlsafe_b64encode(b"khoreview-secret-0123456789").decode())


def test_kho_detail_has_confirmed_description_and_a_ward_level_map(app, maps):
    w = app.world
    w.add_web("kd1", A, ["D1", "D2"], ward="Hải Châu")              # street "45 Bach Dang", building "Secret Tower"
    w.set_description("kd1", "Căn góc sáng, gọi 0909999999 để xem", source="broker")
    status, data, raw = app.call("GET", "/api/kho/kd1")
    assert status == 200, data
    assert "Căn góc sáng" in data["description"] and "0909999999" not in data["description"]   # D24 + DESCSRC
    assert data["map"] and data["map"]["level"] == "ward"                                      # D13: never building
    assert data["map"]["url"].startswith("https://maps.googleapis.com/") and "signature=" in data["map"]["url"]
    for secret in ("Bach", "Secret Tower", "45 ", POST_PHONE):
        assert secret not in raw, secret
    _, lst, raw_list = app.call("GET", "/api/kho")
    assert all("description" not in item for item in lst["items"])                           # _card drops it
    w.set_description("kd1", "Tin gốc chưa xác nhận", source="raw")
    import kho_public                                      # the module object the app fixture patched
    kho_public.forget_stock()
    _, data, _ = app.call("GET", "/api/kho/kd1")
    assert data["description"] == ""


def test_kho_detail_map_is_null_without_google_keys(app, monkeypatch):
    monkeypatch.delenv("GOOGLE_MAPS_KEY", raising=False)
    monkeypatch.delenv("GOOGLE_MAPS_SIGNING_SECRET", raising=False)
    app.world.add_web("kd2", A, ["E1"], ward="Hải Châu")
    status, data, _ = app.call("GET", "/api/kho/kd2")
    assert status == 200 and "map" in data and data["map"] is None, data


# --- Khanh 21/11 Q5 (D32, spec v2 7.7): an old /kho link and an old k_ code follow the home ---------------------
TA, TB = "tg:aaaaaaaaaaa1", "tg:bbbbbbbbbbb2"          # real kho ids are "tg:" + 12 hex (public_stock.start_code)


def _tg_pair(app):
    w = app.world
    w.add_web(TA, A, ["Q5s", "Q5a"], price_vnd=12_000_000, district="Hải Châu")
    w.add_web(TB, B, ["Q5s", "Q5b", "Q5c"], price_vnd=11_500_000, district="Sơn Trà")
    kr().scan(path=w.path, now=T0)
    assert w.stock_ids() == sorted([TA, TB])                    # the maybe pair: two entries until Khanh decides
    return TA, TB


def test_old_link_and_start_code_follow_the_home(app):
    a, b = _tg_pair(app)
    from db import public_stock
    code_b = public_stock.start_code(b)
    assert code_b == "k_bbbbbbbbbbb2"
    # KHO-RULE: the system shows the cheaper copy (b), so it is the OLD link of a that follows the home.
    code_a = public_stock.start_code(a)
    status, data, _ = _post(app, PUBLISH, a=a, b=b)
    assert status == 200 and data["entry_id"] == b, data
    status, entry, _ = app.call("GET", f"/api/kho/{a}")
    assert status == 200, entry
    assert entry["id"] == b and entry["moved_from"] == a and entry["copies"] == 2
    status, entry, _ = app.call("GET", f"/api/kho/{b}")
    assert status == 200 and entry["id"] == b and entry.get("moved_from") is None
    found = public_stock.entry_from_start_code(code_a, path=app.world.path)
    assert found is not None and found["id"] == b              # the client bot opens the merged home
    found, moved = public_stock.find_entry(a, path=app.world.path)
    assert found["id"] == b and moved == a


def test_old_link_survives_the_old_copy_leaving(app):
    a, b = _tg_pair(app)
    assert _post(app, PUBLISH, a=a, b=b)[0] == 200             # entry = b (cheaper, chosen by the system)
    app.world.set_status(a, "deleted")                         # a leaves: the alias is remembered (7.7 step 3)
    import kho_public
    kho_public.forget_stock()
    status, entry, _ = app.call("GET", f"/api/kho/{a}")
    assert status == 200 and entry["id"] == b and entry["moved_from"] == a, entry
    status, entry, _ = app.call("GET", "/api/kho/tg:ccccccccccc3")
    assert status == 404


def test_unmerged_copy_is_its_own_entry_again(app):
    a, b = _tg_pair(app)
    assert _post(app, PUBLISH, a=a, b=b)[0] == 200
    assert _post(app, UNMERGE, a=a, b=b)[0] == 200
    status, entry, _ = app.call("GET", f"/api/kho/{a}")
    assert status == 200 and entry["id"] == a and entry.get("moved_from") is None    # exact id wins (7.7 step 1)


# --- Khanh 21/11 Q2 (D33, spec v2 7.1): homes merged by rule F alone are filled and photo-merged too ------------
def _rule_pair(app, b_over=None):
    w = app.world
    w.add_web("kr1", A, ["R1", "R2", "Ra"], price_vnd=12_000_000, available_from="2026-12-15")
    w.add_web("kr2", B, ["R1", "R2", "Rb"], price_vnd=11_500_000, **(b_over or {}))
    from db import same_unit
    assert same_unit.same_unit_groups(["kr1", "kr2"], w.path) == [["kr1", "kr2"]]    # rule F: sure, no Khanh
    return "kr1", "kr2"


def test_rule_merged_home_is_filled_and_photos_merged(app):
    a, b = _rule_pair(app)
    app.world.set_parsed(b, balcony_direction=None, highlights=[])
    [entry] = app.world.stock()
    assert entry["id"] == b and entry["copies"] == 2                                   # cheaper copy shown
    assert entry["balcony_direction"] == "east"                                        # filled from kr1
    assert entry["highlights"] == ["river view", "new building", "near market"]       # empty list = empty field
    # add_web pads each copy to 5 public photos: b's five first, then a's own (R1/R2 of a dropped as duplicates)
    assert _urls(entry) == [f"https://cdn.truenest.test/{b}/R1.jpg", f"https://cdn.truenest.test/{b}/R2.jpg",
                            f"https://cdn.truenest.test/{b}/Rb.jpg", f"https://cdn.truenest.test/{b}/pad3.jpg",
                            f"https://cdn.truenest.test/{b}/pad4.jpg", f"https://cdn.truenest.test/{a}/Ra.jpg",
                            f"https://cdn.truenest.test/{a}/pad3.jpg", f"https://cdn.truenest.test/{a}/pad4.jpg"]
    assert app.world.rows("SELECT COUNT(*) AS n FROM kho_review_labels") == [{"n": 0}]  # no label was written


def test_rule_merged_home_never_crosses_locked_fields(app):
    a, b = _rule_pair(app)
    [entry] = app.world.stock()
    assert entry["price_vnd"] == 11_500_000                                            # price of the shown copy
    # available_from is locked: the shown copy's date, never kr1's. Needs KHODATE first (spec 17): on main the
    # date is wiped to None by _clean, so this line is red for that reason until KHODATE lands.
    assert entry["available_from"] == "2026-12-01"
    assert "primary_phone" not in entry and "username" not in entry
