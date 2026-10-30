"""CLIENTBR-WEB acceptance: GET/PUT/POST of a client and the client page (gate round 0).

ACCEPTANCE FILE (rule R21): Codex must not edit, rename, skip or xfail it.

Spec _spec_clientbr_web.md sections 3.2 (API), 3.3 (write), 3.4 (studio type),
3.5 (label) and 3.6 (old rows).  Web = the real server on port 0; page = the
real /clients/:id route in node (pages-lists.js:82) fed by that server.
"""
import pytest

import db
from cbw_harness import OTHER, OWNER, Harness, tile_value

# CLIENTBR-WEB gate r4: strict xfail mark removed, the test passes on the lane.

# spec 3.5: the label reuses the wording the cross-broker summary already
# prints for the same list (db/match.py:57-61: " hoặc " for two choices,
# ", " for three or more; "Studio", "<n>PN").
STUDIO_OR_1PN = "Studio hoặc 1PN"


@pytest.fixture
def h(monkeypatch, tmp_path):
    harness = Harness(monkeypatch, tmp_path)
    yield harness
    harness.close()


def test_get_client_returns_every_choice_and_its_label(h):
    cid = h.studio_or_1pn_client()
    body = h.get_client(cid)
    # spec 3.2: new keys accepted_bedrooms (read list) and bedroom_label
    assert body.get("accepted_bedrooms") == ["studio", 1], body
    assert body.get("bedroom_label") == STUDIO_OR_1PN, body
    # the legacy single number stays for old readers (api_clients_deals.py:152)
    assert body["bedrooms"] == 1
    # req_summary (api_clients_deals.py:99-121, printed on the client list and
    # the page's Yêu cầu block) is the same label. B7AUD1 (owner 22/10 + 29/10):
    # one bot-style text, joined by a space, and the word studio is not repeated.
    assert body["req_summary"] == STUDIO_OR_1PN, body["req_summary"]
    three = h.client(name="Anh Ba", accepted_bedrooms=[3, "studio", 2])
    assert h.get_client(three).get("bedroom_label") == "Studio, 2PN, 3PN"


def test_client_page_prints_every_choice_in_the_bedroom_tile(h):
    cid = h.studio_or_1pn_client()
    res = h.client_page(cid)
    html = res["snapshots"][-1]["html"]
    # pages-lists.js:110 tile 'Phòng ngủ', value printed by ui2.js:494
    assert tile_value(html) == [STUDIO_OR_1PN], tile_value(html)


def test_old_single_value_and_legacy_zero_clients_still_render(h):
    # saved before this lane: single number only, accepted_bedrooms [] (db/clients.py:32)
    two = h.client(name="Anh Hai", bedrooms=2)
    body = h.get_client(two)
    assert body.get("accepted_bedrooms") == [2], body
    assert body.get("bedroom_label") == "2PN", body
    assert tile_value(h.client_page(two)["snapshots"][-1]["html"]) == ["2PN"]
    # a single-value web edit of bedrooms 0 writes accepted_bedrooms [0]
    # (db/clients.py:442-445); 0 is a studio (db/matching.py:101-103)
    zero = h.client(name="Chị Không")
    db.update_client(zero, broker_id=OWNER, bedrooms=0)
    assert db.get_client(zero)["accepted_bedrooms"] == [0]
    body = h.get_client(zero)
    assert body.get("accepted_bedrooms") == ["studio"], body
    assert body.get("bedroom_label") == "Studio", body
    assert tile_value(h.client_page(zero)["snapshots"][-1]["html"]) == ["Studio"]
    # no bedroom need at all: empty list, empty label, no tile
    none = h.client(name="Chị Trống", district="Hải Châu")
    body = h.get_client(none)
    assert body.get("accepted_bedrooms") == [] and body.get("bedroom_label") == "", body
    assert tile_value(h.client_page(none)["snapshots"][-1]["html"]) == []


def test_put_writes_the_list_and_refuses_bad_values_with_a_vietnamese_reason(h):
    cid = h.studio_or_1pn_client()
    status, body = h.web("PUT", f"/api/client/{cid}", {"fields": {"accepted_bedrooms": ["abc"]}})
    # R14: 400 with a reason, never 500. Reason words: db/clients.py:93-109
    # (not_a_list, out_of_range) and db/validate.to_number (not_a_number).
    assert status == 400, (status, body)
    assert {"field": "accepted_bedrooms", "reason": "not_a_number"} in (body.get("fields") or []), body
    assert body.get("error_vi"), body
    status, body = h.web("PUT", f"/api/client/{cid}", {"fields": {"accepted_bedrooms": [99]}})
    assert status == 400 and {"field": "accepted_bedrooms", "reason": "out_of_range"} in (body.get("fields") or []), body
    status, body = h.web("PUT", f"/api/client/{cid}", {"fields": {"accepted_bedrooms": "studio"}})
    assert status == 400 and {"field": "accepted_bedrooms", "reason": "not_a_list"} in (body.get("fields") or []), body
    assert db.get_client(cid)["accepted_bedrooms"] == ["studio", 1]
    # strings from the chips, a repeated studio in another case: one shared
    # canonical list (spec 3.3: numbers as int, "studio" once, first-seen order)
    status, body = h.web("PUT", f"/api/client/{cid}",
                         {"fields": {"accepted_bedrooms": ["1", "Studio", "studio"]}})
    assert status == 200, (status, body)
    assert "accepted_bedrooms" in body["updated"], body
    row = db.get_client(cid)
    assert row["accepted_bedrooms"] == [1, "studio"], row
    assert row["bedrooms"] == 1, row
    assert body["client"].get("bedroom_label") == STUDIO_OR_1PN, body["client"]
    # another broker cannot write it (webapp/api_clients_deals.py:308-310)
    status, _ = h.web("PUT", f"/api/client/{cid}", {"fields": {"accepted_bedrooms": [3]}}, uid=OTHER)
    assert status == 404
    assert db.get_client(cid)["accepted_bedrooms"] == [1, "studio"]


def test_post_creates_a_client_with_several_choices(h):
    status, body = h.web("POST", "/api/clients",
                         {"name": "Anh Tư", "accepted_bedrooms": ["studio", 1]})
    assert status == 201, (status, body)
    row = db.get_client(body["id"])
    assert row["accepted_bedrooms"] == ["studio", 1], row
    assert row["bedrooms"] == 1, row
    assert body["client"].get("bedroom_label") == STUDIO_OR_1PN, body["client"]
    status, body = h.web("POST", "/api/clients", {"name": "Anh Năm", "accepted_bedrooms": ["x"]})
    assert status == 400 and {"field": "accepted_bedrooms", "reason": "not_a_number"} in (body.get("fields") or []), body


def test_dropping_studio_on_the_web_changes_the_matches(h):
    cid = h.studio_or_1pn_client()
    studio = h.listing(property_type="studio", bedrooms=0)
    one = h.listing(property_type="apartment", bedrooms=1)

    def match_ids():
        status, body = h.web("GET", f"/api/client/{cid}/matches")
        assert status == 200, (status, body)
        return {item["id"] for item in body["items"]}, body["client"]

    ids, _ = match_ids()
    assert {studio, one} <= ids, ids          # studio + 1PN takes both (db/matching.py:143-156)
    status, body = h.web("PUT", f"/api/client/{cid}", {"fields": {"accepted_bedrooms": [1]}})
    assert status == 200, (status, body)
    ids, client = match_ids()
    assert one in ids and studio not in ids, ids
    # spec 3.2: the matches header (pages-more.js:61-67 needTags) gets the list too
    assert client.get("accepted_bedrooms") == [1], client
