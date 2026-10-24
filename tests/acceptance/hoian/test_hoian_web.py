"""HOIAN acceptance: the mini app never refuses an area its own reader returned.

Written by the gate (round 0, base f01dfb2). Codex must not edit this file (R21).
All calls go through the real HTTP server (parity_helpers.web_call).
"""
import pytest

import db
from hoian_harness import UID, client_text, fold, fresh_db, web_parse_then_create
from parity_helpers import web_call


@pytest.mark.parametrize("place", ["Hội An", "Điện Bàn"])
def test_hoian_web_create_accepts_what_the_parse_route_read(place, fresh_db):
    req, status, created = web_parse_then_create(UID, client_text(place))
    # webapp/api_clients_deals.py:85-92 returns 400 bad_field with the field name.
    assert not (status == 400 and created.get("field") in ("district", "ward")), (req, created)  # PINNED: red on f01dfb2


def test_hoian_web_direct_ward_outside_old_danang_is_saved_or_explained(fresh_db):
    # POST /api/clients accepts a ward field (webapp/api_clients_deals.py:230-256).
    status, body = web_call("POST", "/api/clients", {"name": "Lan", "ward": "Hội An"}, UID)
    # Today: 400 with error_vi "Thông tin này chưa đúng định dạng..." from
    # db/client_rules.client_error_text (:70-89), which names no place.
    assert status in (200, 201) or "hoi an" in fold(body.get("error_vi")) \
        or "da nang" in fold(body.get("error_vi")), body  # PINNED: red on f01dfb2
    # Same rule on the edit route (webapp/server.py:357-359, PUT /api/client/{id}).
    cid = db.create_client(UID, name="Mai")
    status, body = web_call("PUT", f"/api/client/{cid}", {"fields": {"ward": "Hội An"}}, UID)
    assert status in (200, 201) or "hoi an" in fold(body.get("error_vi")) \
        or "da nang" in fold(body.get("error_vi")), body
