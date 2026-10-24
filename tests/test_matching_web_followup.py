import pytest

import db.matching as matching
from webapp import api


def test_web_proposal_uses_bot_full_matching_criteria(monkeypatch):
    broker = 9301
    full_client = {"id": "cli:web-r2", "broker_id": broker,
                   "bedrooms": 2, "budget_max": 20_000_000,
                   "accepted_bedrooms": [1, 2],
                   "accepted_areas": [], "excluded_areas": []}
    request = {"id": "mr:web-r2", "client_id": full_client["id"],
               "broker_id": 1, "status": "open", "requirements_summary": "",
               "bedrooms": 2, "budget_max": 20_000_000,
               "district": None, "property_type": None}
    rows = [{"id": "listing:web-r2", "broker_id": broker,
             "status": "submitted", "photo_file_ids": ["p"],
             "created_at": 1, "updated_at": 1, "confirmed_at": 1,
             "parsed": {"price_vnd": 10_000_000, "bedrooms": 1,
                        "district": "Sơn Trà", "property_type": "apartment"}}]
    monkeypatch.setattr(api.db, "get_propose_request", lambda rid: request)
    monkeypatch.setattr(api.db, "get_client", lambda cid: full_client)
    import db.clients
    monkeypatch.setattr(db.clients, "get_client", lambda cid, path=None: full_client)
    monkeypatch.setattr(api.db, "get_match_response", lambda *args: None)
    monkeypatch.setattr(api.db, "get_propose_response", lambda *args: None)
    monkeypatch.setattr(api.db, "get_refresh_cooldown", lambda *args: None)
    monkeypatch.setattr(api.xmatch, "propose_refusal", lambda *args: None)
    monkeypatch.setattr(api.xmatch, "request_open", lambda *args: True)
    monkeypatch.setattr(api.xmatch, "slot_expires_at", lambda *args: None)
    monkeypatch.setattr(matching, "list_broker_listings", lambda *args, **kwargs: rows)
    monkeypatch.setattr(matching, "is_sendable", lambda row: True)
    bot = matching.responder_candidates(broker, full_client)
    result, status = api.get_propose(broker, request["id"])
    assert status == 200
    expected = matching.client_criteria(full_client)
    got = result["request"]["requirements"]
    assert {key: got.get(key) for key in expected} == expected
    assert [item["listing"]["id"] for item in bot["items"]] == [
        item["id"] for item in result["listings"]]
