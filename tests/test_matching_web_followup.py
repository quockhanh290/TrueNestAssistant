import pytest

import db.matching as matching
from webapp import api


PUBLIC_KEYS = {"budget_min", "budget_max", "bedrooms", "district", "ward", "property_type",
               "accepted_bedrooms", "accepted_areas", "excluded_areas", "budget_approx", "pets", "status"}


def _web_proposal(monkeypatch, slot_row):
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
    monkeypatch.setattr(api.db, "get_match_response", lambda *args: slot_row)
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
    # The web page ranks the broker's listings with the bot's full matching criteria.
    assert [item["listing"]["id"] for item in bot["items"]] == [
        item["id"] for item in result["listings"]]
    return matching.client_criteria(full_client), result["request"]["requirements"]


def test_web_proposal_uses_bot_full_matching_criteria(monkeypatch):
    """A broker holding a slot sees the full criteria the bot matches with."""
    expected, got = _web_proposal(monkeypatch, {"id": "resp:web-r2", "listing_ids": "[]", "created_at": 1})
    # ANTICLONE 06/12: the slot holder keeps every matching criterion; only the identities (client id, owner broker id)
    # are withheld (no screen reads them; the ranking still uses the full criteria, asserted in _web_proposal).
    expected = {key: value for key, value in expected.items() if key not in ("id", "broker_id")}
    assert expected, "the matching criteria are still there"
    assert {key: got.get(key) for key in expected} == expected
    assert "id" not in got and "broker_id" not in got, got


def test_web_proposal_without_slot_shows_only_public_criteria(monkeypatch):
    """SEC1 5.2 (Khanh 10/11): before holding a slot, the page shows the public criteria only (no client id,
    no owner broker id); the ranking still uses the bot's full criteria (asserted in _web_proposal)."""
    expected, got = _web_proposal(monkeypatch, None)
    assert {key: got.get(key) for key in PUBLIC_KEYS} == {key: expected.get(key) for key in PUBLIC_KEYS}
    assert "id" not in got and "broker_id" not in got, got
