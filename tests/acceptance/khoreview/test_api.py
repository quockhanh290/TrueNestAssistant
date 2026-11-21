"""KHOREVIEW: admin dashboard API, labels and their effect on /kho (spec 0 D7-D11, 6, 7).
Red on main: the routes and db/kho_review.py do not exist (a signed request gets 404)."""
from khoreview_harness import (A, ADMIN, B, C, NAMES, OTHER, PHONES, POST_PHONE, T0, app, kr, world)  # noqa: F401

GET = "/api/admin/khoreview"
LABEL = "/api/admin/khoreview/label"
ALLOWED = {"id", "broker_name", "price_vnd", "price_text", "bedrooms", "property_type", "area_m2", "district",
           "street", "photos"}                                                          # spec 7.1


def _queued(app, n=1):
    pairs = [app.world.maybe_pair(i) for i in range(n)]
    kr().scan(path=app.world.path, now=T0)
    return pairs


def _label(app, a, b, label, uid=ADMIN):
    return app.call("POST", LABEL, uid=uid, body={"a": a, "b": b, "label": label})


def test_both_routes_are_declared_authenticated_routes():
    import webapp.server as server
    routes = {(r.method, r.pattern) for r in server.ROUTES}
    assert ("GET", GET) in routes and ("POST", LABEL) in routes


def test_no_initdata_401(app):
    _queued(app)
    for method, path, body in (("GET", GET, None), ("POST", LABEL, {"a": "k0a", "b": "k0b", "label": "same"})):
        status, data, _ = app.call(method, path, body=body)
        assert status == 401, (path, status, data)


def test_non_admin_403_and_learns_nothing(app):
    a, b = _queued(app)[0]
    status, data, raw = app.call("GET", GET, uid=OTHER)
    assert status == 403 and data.get("error") == "not_admin", (status, data)
    assert a not in raw and b not in raw
    status, data, _ = _label(app, a, b, "same", uid=OTHER)
    assert status == 403 and data.get("error") == "not_admin"
    assert app.world.rows("SELECT COUNT(*) AS n FROM kho_review_labels") == [{"n": 0}]
    assert app.world.stock_ids() == sorted([a, b])


def test_admin_gets_the_group_with_allowed_fields_only(app):
    a, b = _queued(app)[0]
    status, data, _ = app.call("GET", GET, uid=ADMIN)
    assert status == 200, data
    assert data["open_pairs"] == 1 and data["labeled"] == 0
    [group] = data["groups"]
    assert [x["id"] for x in group["listings"]] == [a, b]
    for item in group["listings"]:
        assert set(item) == ALLOWED, set(item) ^ ALLOWED
    first = group["listings"][0]
    assert (first["price_text"], first["bedrooms"], first["area_m2"], first["district"]) == ("12tr", 2, 65, "Hải Châu")
    from renter import renter_offers
    assert first["broker_name"] == renter_offers.public_broker_name(NAMES[A], "vi")          # spec 7.1 (as kho)
    assert [(p["a"], p["b"], p["source"], p["reason_vi"]) for p in group["pairs"]] == \
        [(a, b, "rule", "Chung 1 ảnh; lệch quận")]                                       # spec 7.1 reason_vi


def test_payload_has_no_house_number_or_phone(app):
    _queued(app)
    status, data, raw = app.call("GET", GET, uid=ADMIN)
    assert status == 200
    for secret in [POST_PHONE, "12 Bach Dang", "45 Bach", "Secret Tower", "Cho thuê", *PHONES.values()]:
        assert secret not in raw, secret
    assert {x["street"] for x in data["groups"][0]["listings"]} == {"Bach Dang"}         # house number stripped


def test_photos_are_admin_tokens_and_a_bad_token_is_404(app):
    _queued(app)
    _, data, _ = app.call("GET", GET, uid=ADMIN)
    photos = data["groups"][0]["listings"][0]["photos"]
    assert len(photos) == 4 and all(p.startswith("/api/admin/khophoto/") for p in photos)   # telegram-only photos
    status, _, _ = app.call("GET", "/api/admin/khophoto/garbage.token")
    assert status == 404


def test_label_same_merges_kho_at_once(app):
    a, b = _queued(app)[0]
    status, body, _ = app.call("GET", "/api/kho")             # fills the 5-minute cache with two entries
    assert status == 200 and sorted(i["id"] for i in body["items"]) == sorted([a, b])
    assert app.world.stock_ids() == sorted([a, b])
    status, data, _ = _label(app, a, b, "same")
    assert status == 200 and data == {"label": "same", "changed": True}, data
    stock = app.world.stock()
    assert [(e["id"], e["copies"]) for e in stock] == [(b, 2)]           # cheaper copy (11,5tr) shown
    assert kr().open_groups(path=app.world.path) == []
    _, after, _ = app.call("GET", "/api/kho")                 # spec 7.2: forget_stock() -> no stale cache
    assert [i["id"] for i in after["items"]] == [b]


def test_label_different_blocks_merge_even_when_rule_turns_sure(app):
    a, b = _queued(app)[0]
    assert _label(app, a, b, "different")[0] == 200
    app.world.set_hashes(b, ["S0", "Ua0", "Ub0"])             # now 2 shared photos with a -> rule F says sure
    from db import same_unit
    assert same_unit.same_unit_groups([a, b], app.world.path) == [[a, b]]     # sanity: the rule alone merges
    assert app.world.stock_ids() == sorted([a, b])                            # the human label wins (D9)
    kr().scan(path=app.world.path, now=T0 + 3600)
    assert kr().open_groups(path=app.world.path) == []


def test_skip_leaves_queue_and_kho_unchanged(app):
    a, b = _queued(app)[0]
    assert _label(app, a, b, "skip")[0] == 200
    assert kr().open_groups(path=app.world.path) == []
    assert app.world.stock_ids() == sorted([a, b])
    kr().scan(path=app.world.path, now=T0 + 3600)
    assert kr().open_groups(path=app.world.path) == []


def test_bad_input_is_400_with_a_vietnamese_reason(app):
    a, b = _queued(app)[0]
    for body in ({"a": a, "b": b, "label": "maybe"}, {"a": a, "label": "same"}, {"a": a, "b": b}, ["x"]):
        status, data, _ = app.call("POST", LABEL, uid=ADMIN, body=body)
        assert status == 400 and data.get("error_vi"), (body, status, data)
    assert app.world.rows("SELECT COUNT(*) AS n FROM kho_review_labels") == [{"n": 0}]


def test_same_broker_pair_is_400(app):
    app.world.add("km1", A, ["X1"])
    app.world.add("km2", A, ["X2"])
    status, data, _ = _label(app, "km1", "km2", "same")
    assert status == 400 and data.get("error") == "same_broker", data


def test_unknown_pair_is_404(app):
    app.world.add("ku1", A, ["X1"])
    app.world.add("ku2", B, ["X2"])
    assert app.call("GET", GET, uid=ADMIN)[0] == 200          # the route exists (a missing route is 404 too)
    status, data, _ = _label(app, "ku1", "ku2", "same")
    assert status == 404 and data.get("error") == "not_found", data


def test_deleted_side_is_409_gone(app):
    a, b = _queued(app)[0]
    app.world.set_status(a, "deleted")
    status, data, _ = _label(app, a, b, "same")
    assert status == 409 and data.get("error") == "gone", data


def test_relabel_keeps_history_and_twice_is_unchanged(app):
    a, b = _queued(app)[0]
    assert _label(app, a, b, "same")[1] == {"label": "same", "changed": True}
    assert _label(app, b, a, "same")[1] == {"label": "same", "changed": False}         # order of a/b does not matter
    assert _label(app, a, b, "different")[1] == {"label": "different", "changed": True}
    rows = app.world.rows("SELECT a_id, b_id, label, labeled_by, superseded_at IS NULL AS current"
                          " FROM kho_review_labels ORDER BY id")
    assert rows == [{"a_id": a, "b_id": b, "label": "same", "labeled_by": ADMIN, "current": 0},
                    {"a_id": a, "b_id": b, "label": "different", "labeled_by": ADMIN, "current": 1}]
    assert app.world.stock_ids() == sorted([a, b])


def test_human_labels_that_contradict_are_409(app):
    w = app.world
    w.add("kA", A, ["P1", "P3", "Ua"], district="Hải Châu")
    w.add("kB", B, ["P1", "P2", "Ub"], district="Sơn Trà")
    w.add("kC", C, ["P2", "P3", "Uc"], district="Ngũ Hành Sơn")
    kr().scan(path=w.path, now=T0)
    assert [g["listing_ids"] for g in kr().open_groups(path=w.path)] == [["kA", "kB", "kC"]]
    assert _label(app, "kA", "kB", "same")[0] == 200
    assert _label(app, "kB", "kC", "same")[0] == 200
    status, data, _ = _label(app, "kA", "kC", "different")
    assert status == 409 and data.get("error") == "conflict" and data.get("error_vi"), data
    assert w.rows("SELECT COUNT(*) AS n FROM kho_review_labels WHERE label='different'") == [{"n": 0}]
    assert [(e["id"], e["copies"]) for e in w.stock()] == [("kA", 3)]     # same price -> smallest id (unit_pick.py)


def test_rule_edge_against_a_different_label_is_refused_and_queued_as_conflict(app):
    w = app.world
    w.add("kA", A, ["S1", "S2", "S5"], district="Hải Châu")
    w.add("kB", B, ["S1", "S2", "S3", "S4"], district="Sơn Trà")
    w.add("kC", C, ["S3", "S4", "S6"], district="Ngũ Hành Sơn")
    from db import same_unit
    assert same_unit.same_unit_groups(["kA", "kB", "kC"], w.path) == [["kA", "kB", "kC"]]   # rule alone: one home
    # Khanh says kA and kC are different homes: offer the pair (as LF would) and label it.
    kr().offer_pairs([("kA", "kC", 0.5)], source="lf", path=w.path, now=T0)
    assert _label(app, "kA", "kC", "different")[0] == 200
    groups = same_unit.same_unit_groups(["kA", "kB", "kC"], w.path, human_labels=True)
    assert groups == [["kA", "kB"], ["kC"]]                  # spec 6.2: (kA,kB) first by pair key, (kB,kC) refused
    kr().scan(path=w.path, now=T0 + 3600)
    conflict = [(p["a"], p["b"]) for g in kr().open_groups(path=w.path) for p in g["pairs"]
                if p["source"] == "conflict"]
    assert conflict == [("kB", "kC")]


def test_no_labels_means_the_same_groups_as_before(world):
    world.add("kA", A, ["S1", "S2"], district="Hải Châu")
    world.add("kB", B, ["S1", "S2", "S3"], district="Sơn Trà")
    world.add("kC", C, ["S3", "Uc"], district="Ngũ Hành Sơn")
    from db import same_unit
    ids = ["kC", "kB", "kA"]
    assert same_unit.same_unit_groups(ids, world.path, human_labels=True) == same_unit.same_unit_groups(ids, world.path)
