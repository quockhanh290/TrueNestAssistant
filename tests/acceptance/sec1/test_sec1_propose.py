"""SEC1 section 5: GET /api/propose/{request} shows a broker without a slot only the public criteria.

Spec: tests/acceptance/sec1/spec.md section 5.  ACCEPTANCE FILE (R21): do not edit/skip/xfail.
Intent kept (xbroker): another broker still opens the page and sees the criteria (no 404) so they can decide to
hold a slot; only the identifying data is withheld until they hold one.
"""
import json
import re
import sqlite3
import time
import uuid
from contextlib import closing

import pytest

from sec1_harness import BROKER, OTHER, THIRD, app, sec, world  # noqa: F401

NAME = "Nguyễn Thị Hoa"
PHONE = "0905111222"
HANDLE = "@hoa_rent_dn"
LINK = "https://facebook.com/hoa.rent.dn"
RAW = f"Chị Hoa {PHONE} cần 2PN Sơn Trà dưới 12tr, nuôi mèo, zalo {HANDLE}, xem {LINK}"


@pytest.fixture
def req(app):
    cid = app.db.create_client(BROKER, name=NAME, phone=PHONE, requirements_raw=RAW,
                               requirements={"max_price": 12_000_000, "bedrooms": 2, "district": "Sơn Trà"},
                               path=app.path)
    rid = app.db.create_match_request(BROKER, cid, "2PN · Sơn Trà · dưới 12tr", path=app.path)
    app.cid, app.rid = cid, rid
    return app


def hold(w, uid):
    """THIRD holds a slot: the row xmatch.hold_slot writes (match_responses), created now."""
    now = time.time()
    with closing(sqlite3.connect(w.path)) as conn:
        conn.execute("INSERT INTO match_responses (id, request_id, responder_broker_id, responder_username,"
                     " created_at, updated_at) VALUES (?,?,?,?,?,?)",
                     ("resp:" + uuid.uuid4().hex[:12], w.rid, uid, "third", now, now))
        conn.commit()


def test_broker_without_slot_gets_no_client_identity(req):
    status, data = req.call("GET", f"/api/propose/{req.rid}", OTHER)
    assert status == 200, data
    blob = json.dumps(data, ensure_ascii=False)
    for secret in (PHONE, NAME, "Chị Hoa", HANDLE, "facebook.com", req.cid):
        assert secret not in blob, f"{secret!r} leaked to a broker without a slot"
    request = data["request"]
    assert not request.get("requirements_raw"), "the free text of broker A is not public"
    criteria = request.get("requirements") or {}
    assert "id" not in criteria and "broker_id" not in criteria, criteria


def test_broker_without_slot_still_sees_the_public_criteria(req):
    """Do not 404 the route: the other broker needs the criteria to decide whether to propose."""
    status, data = req.call("GET", f"/api/propose/{req.rid}", OTHER)
    assert status == 200, data
    criteria = data["request"].get("requirements") or {}
    assert criteria.get("budget_max") == 12_000_000
    assert criteria.get("bedrooms") == 2
    assert data["request"].get("summary"), "the privacy-safe summary line stays"


def test_slot_holder_sees_the_request_text_with_contacts_masked(req):
    """Khanh quyết 10/11: B (holds a slot on A's request) reads the text, but phone, @username and links are masked."""
    hold(req, THIRD)
    status, data = req.call("GET", f"/api/propose/{req.rid}", THIRD)
    assert status == 200, data
    assert data["has_slot"] is True
    raw = data["request"]["requirements_raw"]
    assert "Sơn Trà" in raw and "nuôi mèo" in raw, "the request text itself is kept for the slot holder"
    assert PHONE not in re.sub(r"\D", "", raw), raw
    assert HANDLE not in raw and "facebook.com" not in raw, raw
    blob = json.dumps(data, ensure_ascii=False)
    assert PHONE not in blob and HANDLE not in blob and "facebook.com" not in blob


def test_owner_keeps_the_full_request(req):
    """Only A, the client's own broker, sees the text unmasked."""
    status, data = req.call("GET", f"/api/propose/{req.rid}", BROKER)
    assert status == 200, data
    assert data["request"]["requirements_raw"] == RAW


def test_unknown_request_is_404(req):
    status, _ = req.call("GET", "/api/propose/mr:000000000000", OTHER)
    assert status == 404


def test_other_brokers_client_record_is_404(req):
    status, _ = req.call("GET", f"/api/client/{req.cid}", OTHER)
    assert status == 404
