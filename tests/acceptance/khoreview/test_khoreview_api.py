"""KHOREVIEW: admin dashboard API, labels and their effect on /kho (spec v1 0 D7-D11, 6, 7; v2 0.2 D21).
v2: the label route only takes different/skip; "same" is written by POST /publish (test_publish.py).
Red on main: the routes and db/kho_review.py do not exist (a signed request gets 404)."""
from khoreview_harness import (A, ADMIN, B, C, NAMES, OTHER, PHONES, POST_PHONE, T0, app, kr, world)  # noqa: F401

GET = "/api/admin/khoreview"
LABEL = "/api/admin/khoreview/label"
PUBLISH = "/api/admin/khoreview/publish"
ALLOWED = {"id", "broker_name", "price_vnd", "price_text", "bedrooms", "property_type", "area_m2", "district",
           "street", "photos"}                                                          # spec 7.1


def _queued(app, n=1):
    pairs = [app.world.maybe_pair(i) for i in range(n)]
    kr().scan(path=app.world.path, now=T0)
    return pairs


def _label(app, a, b, label, uid=ADMIN):
    return app.call("POST", LABEL, uid=uid, body={"a": a, "b": b, "label": label})


def _same(app, a, b, uid=ADMIN):
    """spec v2 7.3: "Cùng căn" is written by publishing (default choices)."""
    return app.call("POST", PUBLISH, uid=uid, body={"a": a, "b": b})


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
    # KHO-RULE: a kho card needs >= 5 public web photos, so the payload carries the public https URLs (no admin token).
    assert len(photos) == 5 and all(p.startswith("https://cdn.truenest.test/") for p in photos)
    status, _, _ = app.call("GET", "/api/admin/khophoto/garbage.token")
    assert status == 404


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


def test_same_broker_pair_is_404_not_in_the_queue(app):
    # KHO-RULE removed the old 400 same_broker error (db/kho_review.py:_resolve): a same-broker pair is simply
    # never in the queue, so labelling it is "not_found" 404 (owner 29/11: same broker is never the same home).
    app.world.add("km1", A, ["X1"])
    app.world.add("km2", A, ["X2"])
    status, data, _ = _label(app, "km1", "km2", "different")
    assert status == 404 and data.get("error") == "not_found", data


def test_unknown_pair_is_404(app):
    app.world.add("ku1", A, ["X1"])
    app.world.add("ku2", B, ["X2"])
    assert app.call("GET", GET, uid=ADMIN)[0] == 200          # the route exists (a missing route is 404 too)
    status, data, _ = _label(app, "ku1", "ku2", "different")
    assert status == 404 and data.get("error") == "not_found", data


def test_deleted_side_is_409_gone(app):
    a, b = _queued(app)[0]
    app.world.set_status(a, "deleted")
    status, data, _ = _label(app, a, b, "different")
    assert status == 409 and data.get("error") == "gone", data


def test_relabel_keeps_history_and_twice_is_unchanged(app):
    a, b = _queued(app)[0]
    first = _same(app, a, b)[1]
    assert (first.get("label"), first.get("changed")) == ("same", True), first
    again = _same(app, b, a)[1]
    assert (again.get("label"), again.get("changed")) == ("same", False), again     # order of a/b does not matter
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
    assert _same(app, "kA", "kB")[0] == 200
    assert _same(app, "kB", "kC")[0] == 200
    status, data, _ = _label(app, "kA", "kC", "different")
    assert status == 409 and data.get("error") == "conflict" and data.get("error_vi"), data
    assert w.rows("SELECT COUNT(*) AS n FROM kho_review_labels WHERE label='different'") == [{"n": 0}]
    [entry] = w.stock()                                                   # one home of 3 copies; same price ->
    assert entry["copies"] == 3 and entry["id"] in ("kA", "kB", "kC")     # quality then id decide (unit_pick.price_info)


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
