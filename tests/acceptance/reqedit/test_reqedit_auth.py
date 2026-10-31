"""REQEDIT section 1 of the spec: two bot tokens, two roles, ownership. Real HTTP server, real _auth path."""
import json
import sqlite3
import time
from contextlib import closing

import pytest

from reqedit_harness import (B1, BROKER_TOKEN, OTHER_TG, ORIGINAL, RENTER_NAME, RENTER_PHONE, RENTER_TG,
                             SALE_TOKEN, app, need, prod, rw, sign_init_data)

PATH = "/api/renter/request/"


def _own(rw):
    return rw.request(tg=RENTER_TG, bridge=False)


def test_sale_signed_initdata_opens_own_request(app, rw):
    rid = _own(rw)
    status, body = app.call("GET", PATH + rid, uid=RENTER_TG, token=SALE_TOKEN)
    assert status == 200, body
    req = body["request"]
    assert req["id"] == rid and req["language"] == "vi"
    assert req["editable"] is True


def test_broker_signed_initdata_does_not_open_renter_route_even_for_same_telegram_id(app, rw):
    rid = _own(rw)
    status, body = app.call("GET", PATH + rid, uid=RENTER_TG, token=BROKER_TOKEN)
    assert status == 401, (status, body)
    assert "request" not in body


def test_sale_signed_initdata_does_not_open_any_broker_route_even_for_a_real_broker(app, rw):
    """A person who is both renter and broker: the renter-bot ticket must not act as a broker."""
    rw.broker(B1)
    for path in ("/api/listings", "/api/xbroker", "/api/clients"):
        status, body = app.call("GET", path, uid=B1, token=SALE_TOKEN)
        assert status == 401, (path, status)
    ok, _ = app.call("GET", "/api/listings", uid=B1, token=BROKER_TOKEN)
    assert ok == 200            # control: the same id with the broker token works


def test_forged_and_stale_initdata_are_refused(app, rw):
    rid = _own(rw)
    assert app.call("GET", PATH + rid, uid=RENTER_TG)[0] == 200          # control: a good ticket works
    assert app.call("GET", PATH + rid, init=sign_init_data(SALE_TOKEN, RENTER_TG, tamper=True))[0] == 401
    assert app.call("GET", PATH + rid, init=sign_init_data("333:OTHER", RENTER_TG))[0] == 401
    old = time.time() - 3 * 86400
    assert app.call("GET", PATH + rid, init=sign_init_data(SALE_TOKEN, RENTER_TG, auth_date=old))[0] == 401
    assert app.call("GET", PATH + rid, init="")[0] == 401
    assert app.call("GET", PATH + rid)[0] == 401
    assert app.call("PUT", PATH + rid, body={"changes": {"pets": "allowed"}})[0] == 401
    assert rw.rr(rid)["parsed_fields"].get("pets") is None, "an unauthenticated PUT changed data"


def test_other_renter_gets_the_same_answer_as_a_missing_request(app, rw):
    rid = _own(rw)
    rw.request(tg=OTHER_TG, bridge=False)
    s1, b1 = app.call("GET", PATH + rid, uid=OTHER_TG)
    s2, b2 = app.call("GET", PATH + "rr:doesnotexist", uid=OTHER_TG)
    assert s1 == s2 == 404, (s1, s2)
    assert b1 == b2, "the answer for someone else's request must not differ from a missing one"
    before = json.dumps(rw.rr(rid)["parsed_fields"], sort_keys=True)
    s3, b3 = app.call("PUT", PATH + rid, uid=OTHER_TG, body={"changes": {"max_price": 9_000_000}})
    assert s3 == 404 and b3 == b2
    assert json.dumps(rw.rr(rid)["parsed_fields"], sort_keys=True) == before


def test_renter_calls_leave_no_broker_record_and_no_pilot_usage(app, rw):
    rw.pilot(True)
    rid = _own(rw)
    for _ in range(2):
        assert app.call("GET", PATH + rid, uid=RENTER_TG)[0] == 200
    assert app.call("PUT", PATH + rid, uid=RENTER_TG, body={"changes": {"pets": "allowed"}})[0] == 200
    assert rw.broker_row(RENTER_TG) is None, "the renter became a broker row"
    assert rw.q("SELECT * FROM pilot_round_usage WHERE broker_id=?", RENTER_TG) == []
    # control: the same pilot switch does record a broker on a broker route
    rw.broker(B1)
    assert app.call("GET", "/api/listings", uid=B1, token=BROKER_TOKEN)[0] == 200
    assert rw.q("SELECT * FROM pilot_round_usage WHERE broker_id=?", B1), "control failed: pilot marker not written"


@pytest.mark.parametrize("value", ["", None])
def test_missing_sale_token_refuses_renter_route_clearly_and_leaves_brokers_alone(app, rw, monkeypatch, value):
    server = prod("webapp.server")
    rid = _own(rw)
    monkeypatch.setattr(server, "RENTER_BOT_TOKEN", value, raising=False)
    status, body = app.call("GET", PATH + rid, uid=RENTER_TG, token=SALE_TOKEN)
    assert status == 503 and body.get("error") == "renter_auth_not_configured", (status, body)
    assert app.call("GET", PATH + rid, uid=RENTER_TG, token=BROKER_TOKEN)[0] == 503
    rw.broker(B1)
    assert app.call("GET", "/api/listings", uid=B1, token=BROKER_TOKEN)[0] == 200


def test_sale_token_equal_to_broker_token_counts_as_not_configured(app, rw, monkeypatch):
    """Same rule as renter_bot.py: one token for both bots would erase the separation."""
    server = prod("webapp.server")
    rid = _own(rw)
    monkeypatch.setattr(server, "RENTER_BOT_TOKEN", BROKER_TOKEN, raising=False)
    status, body = app.call("GET", PATH + rid, uid=RENTER_TG, token=BROKER_TOKEN)
    assert status == 503, (status, body)


def test_demo_mode_never_opens_the_renter_route(app, rw, monkeypatch):
    server = prod("webapp.server")
    monkeypatch.setattr(server, "DEV_MODE", True)
    rid = _own(rw)
    status, _ = app.call("GET", PATH + rid + f"?demo=1&broker_id={RENTER_TG}")
    assert status == 401


def test_role_is_a_route_property_and_only_renter_routes_use_it(app):
    server = prod("webapp.server")
    renter_routes = [r for r in server.ROUTES if r.pattern.startswith("/api/renter/")]
    assert {r.method for r in renter_routes} >= {"GET", "PUT"}, "GET and PUT /api/renter/request/{id} are missing"
    for r in server.ROUTES:
        role = getattr(r, "role", None)
        if r.pattern.startswith("/api/renter/"):
            assert role == "renter", r
        elif not r.public:
            assert role in (None, "broker"), f"{r} must stay a broker route"


def test_renter_response_carries_no_contact_or_raw_text(app, rw):
    rid = _own(rw)
    status, body = app.call("GET", PATH + rid, uid=RENTER_TG)
    assert status == 200
    raw = json.dumps(body, ensure_ascii=False)
    assert RENTER_PHONE not in raw and "hoa.thue@example.com" not in raw
    assert ORIGINAL[:20] not in raw and RENTER_NAME not in raw
    assert "renter_telegram_id" not in raw
    status, body = app.call("PUT", PATH + rid, uid=RENTER_TG, body={"changes": {"pets": "allowed"}})
    assert RENTER_PHONE not in json.dumps(body, ensure_ascii=False)


def test_renter_route_idempotent_replay_is_harmless(app, rw):
    """The page may send the same save twice (double tap): the second is a no-change, not an error or a count."""
    rid = _own(rw)
    changes = {"changes": {"pets": "allowed"}}
    s1, b1 = app.call("PUT", PATH + rid, uid=RENTER_TG, body=changes)
    s2, b2 = app.call("PUT", PATH + rid, uid=RENTER_TG, body=changes)
    assert s1 == 200 and s2 == 200, (b1, b2)
    assert b2["changed"] == []
