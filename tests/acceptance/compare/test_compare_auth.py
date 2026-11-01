"""COMPARE spec section 7: role renter, ownership layer, same 404 for a stranger and for a missing thing."""
import ast
import time

import pytest

from compare_harness import (B1, BROKER_TOKEN, L, NAMES, OTHER_TG, RENTER_TG, ROOT, ROUTE, SALE_TOKEN, app, broker_key,
                             need, page_of, post_contact, prod, rw, sign_init_data)

PATTERNS = {("GET", "/api/renter/offers/{request}"), ("GET", "/api/renter/offers/{request}/home/{offer}"),
            ("POST", "/api/renter/offers/{request}/contact")}


def _routes():
    server = prod("webapp.server")
    return {(r.method, r.pattern): r for r in server.ROUTES}


def test_the_three_routes_exist_with_role_renter():
    routes = _routes()
    for key in PATTERNS:
        assert key in routes, key
        assert routes[key].role == "renter" and routes[key].public is False


def test_offer_is_a_declared_unowned_kind_and_no_route_uses_a_broker_owned_name():
    server = prod("webapp.server")
    assert "offer" in server.UNOWNED_PARAMS and "offer" not in server.OWNED_KINDS
    for key in PATTERNS:
        route = _routes()[key]
        assert not (set(route.params) & set(server.OWNED_KINDS)), route


def test_owner_with_the_sale_ticket_gets_in(app, rw):
    rid, _, _ = rw.scene()
    assert page_of(app, rid)["request"]["id"] == rid


def test_broker_ticket_is_refused_on_all_three_even_for_the_same_id(app, rw):
    rid, _, _ = rw.scene()
    page = page_of(app, rid)
    key, home = page["brokers"][0]["key"], page["homes"][0]["key"]
    assert app.call("GET", ROUTE + rid, uid=RENTER_TG, token=BROKER_TOKEN)[0] == 401
    assert app.call("GET", ROUTE + rid + "/home/" + home, uid=RENTER_TG, token=BROKER_TOKEN)[0] == 401
    status, _ = app.call("POST", ROUTE + rid + "/contact", uid=RENTER_TG, token=BROKER_TOKEN, body={"broker_keys": [key]})
    assert status == 401
    assert rw.intents(rid) == []


def test_forged_old_and_absent_tickets_are_refused(app, rw):
    rid, _, _ = rw.scene()
    assert app.call("GET", ROUTE + rid, uid=RENTER_TG)[0] == 200
    assert app.call("GET", ROUTE + rid, init=sign_init_data(SALE_TOKEN, RENTER_TG, tamper=True))[0] == 401
    assert app.call("GET", ROUTE + rid, init=sign_init_data(SALE_TOKEN, RENTER_TG, auth_date=time.time() - 3 * 86400))[0] == 401
    assert app.call("GET", ROUTE + rid)[0] == 401


@pytest.mark.parametrize("value", ["", None, BROKER_TOKEN])
def test_no_sale_token_is_a_clear_503_on_all_three(app, rw, monkeypatch, value):
    rid, _, _ = rw.scene()
    page = page_of(app, rid)
    home, key = page["homes"][0]["key"], page["brokers"][0]["key"]
    monkeypatch.setattr(prod("webapp.server"), "RENTER_BOT_TOKEN", value, raising=False)
    for method, path, body in (("GET", ROUTE + rid, None), ("GET", ROUTE + rid + "/home/" + home, None),
                               ("POST", ROUTE + rid + "/contact", {"broker_keys": [key]})):
        status, data = app.call(method, path, uid=RENTER_TG, token=SALE_TOKEN, body=body)
        assert status == 503 and data.get("error") == "renter_auth_not_configured", (path, status, data)


def test_demo_mode_never_opens_this_screen(app, rw, monkeypatch):
    rid, _, _ = rw.scene()
    assert page_of(app, rid)
    monkeypatch.setattr(prod("webapp.server"), "DEV_MODE", True)
    assert app.call("GET", ROUTE + rid + f"?demo=1&broker_id={RENTER_TG}")[0] == 401


def test_a_stranger_and_a_missing_request_get_the_same_answer(app, rw):
    rid, _, _ = rw.scene()
    page = page_of(app, rid)
    home = page["homes"][0]["key"]
    s1, b1 = app.call("GET", ROUTE + rid, uid=OTHER_TG)
    s2, b2 = app.call("GET", ROUTE + "rr:doesnotexist", uid=OTHER_TG)
    s3, b3 = app.call("GET", ROUTE + rid + "/home/" + home, uid=OTHER_TG)
    assert s1 == s2 == s3 == 404
    assert b1 == b2 == b3 == {"error": "not_found"}


def test_a_stranger_who_is_a_broker_with_his_own_ticket_is_still_a_stranger(app, rw):
    """The brokers who proposed must not read the screen by way of the sale bot either."""
    rid, _, _ = rw.scene()
    assert page_of(app, rid)
    assert app.call("GET", ROUTE + rid, uid=L, token=SALE_TOKEN)[0] == 404


def test_unknown_home_key_and_the_real_listing_id_are_the_same_404(app, rw):
    rid, _, ids = rw.scene()
    assert page_of(app, rid)
    s1, b1 = app.call("GET", ROUTE + rid + "/home/nosuchkey00", uid=RENTER_TG)
    s2, b2 = app.call("GET", ROUTE + rid + "/home/" + ids["a"], uid=RENTER_TG)
    assert s1 == s2 == 404 and b1 == b2 == {"error": "not_found"}


def test_a_home_key_of_another_request_is_unknown(app, rw):
    rid, _, _ = rw.scene()
    assert page_of(app, rid)
    other, _, _ = rw.one_home_request(B1, tg=OTHER_TG, price=9_000_000)
    theirs = page_of(app, other, uid=OTHER_TG)
    status, body = app.call("GET", ROUTE + rid + "/home/" + theirs["homes"][0]["key"], uid=RENTER_TG)
    assert status == 404 and body == {"error": "not_found"}


def test_a_request_owned_listing_id_in_the_body_is_stopped_by_the_ownership_layer(app, rw):
    """Why the body may carry broker_keys only: server.OWNED_BODY_KEYS applies to renter routes too."""
    rid, _, ids = rw.scene()
    key = broker_key(page_of(app, rid), NAMES[L])
    status, _ = app.call("POST", ROUTE + rid + "/contact", uid=RENTER_TG,
                         body={"broker_keys": [key], "listing_ids": [ids["a"]]})
    assert status == 404
    assert rw.intents(rid) == []


def test_reading_and_writing_leave_no_broker_row_and_no_pilot_usage(app, rw):
    rw.pilot(True)
    rid, _, _ = rw.scene()
    before = rw.db.get_trial_usage(RENTER_TG, "xbroker_match"), rw.db.get_trial_usage(L, "xbroker_match")
    key = broker_key(page_of(app, rid), NAMES[L])
    assert post_contact(app, rid, [key])[0] == 200
    assert rw.broker_row(RENTER_TG) is None
    assert (rw.db.get_trial_usage(RENTER_TG, "xbroker_match"), rw.db.get_trial_usage(L, "xbroker_match")) == before


def test_the_adapter_holds_no_rule():
    need("api_renter", "get_offers")
    need("api_renter", "get_offer_home")
    need("api_renter", "post_contact")
    src = (ROOT / "webapp" / "api_renter.py").read_text(encoding="utf-8")
    tree = ast.parse(src)
    for fn in tree.body:
        if isinstance(fn, ast.FunctionDef) and fn.name in ("get_offers", "get_offer_home", "post_contact"):
            body = ast.get_source_segment(src, fn)
            assert "renter_offers." in body, fn.name
            for word in ("sorted(", "price_vnd", "broker_id", "listing_ids"):
                assert word not in body, f"{word}: logic belongs in renter_offers.py (R24)"
