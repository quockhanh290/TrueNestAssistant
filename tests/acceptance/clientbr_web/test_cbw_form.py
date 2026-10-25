"""CLIENTBR-WEB acceptance: the mini app client form (gate round 0).

ACCEPTANCE FILE (rule R21): Codex must not edit, rename, skip or xfail it.

Owner 23/10: the client form's bedroom field takes several choices (Studio,
1PN, 2PN, 3PN, 4PN+), so a client who takes a studio or a 1PN shows both and
the broker can drop studio on the web as on the bot ("không cần studio nữa").
Spec _spec_clientbr_web.md sections 3.1 (form), 3.3 (write) and 3.4 (studio
type).  The page is the real v2 code in node (cbw_page.js); the save is the
real PUT/POST through api2.js to the live server; the assertions read the row
the server wrote.
"""
import pytest

import db
from cbw_harness import (CHIP_LABELS, FORM_GROUP, NEW_ROUTE, OWNER, SAVE_EDIT,
                         SAVE_NEW, Harness, chip_group, last_request)

# CLIENTBR-WEB gate r4: strict xfail mark removed, the test passes on the lane.


@pytest.fixture
def h(monkeypatch, tmp_path):
    harness = Harness(monkeypatch, tmp_path)
    yield harness
    harness.close()


def _chip(label):
    return {"chip": label, "group": FORM_GROUP}


def test_edit_form_shows_one_chip_per_option_with_every_current_choice_selected(h):
    cid = h.studio_or_1pn_client()
    res = h.edit_form(cid, [])
    chips = chip_group(res["snapshots"][-1]["html"])
    # option labels: pages-forms.js:18 BEDS (spec 3.1 keeps them)
    assert list(chips) == CHIP_LABELS, chips
    # db/clients.py:32,46 stored ["studio", 1] -> both chips on (spec 3.1)
    assert chips == {"Studio": True, "1PN": True, "2PN": False, "3PN": False, "4PN+": False}, chips


def test_choosing_studio_and_1pn_saves_both_through_put(h):
    cid = h.client(district="Hải Châu")
    res = h.edit_form(cid, [_chip("Studio"), _chip("1PN"), {"click": SAVE_EDIT}])
    put = last_request(res, "PUT", f"/api/client/{cid}")
    assert put is not None, res["requests"]
    # spec 3.2: the form sends the list under accepted_bedrooms, option order
    assert put["body"]["fields"].get("accepted_bedrooms") == ["studio", 1], put
    row = db.get_client(cid)
    assert row["accepted_bedrooms"] == ["studio", 1], row
    # db/clients.py:67-79 _bedroom_scalar_from_choices: smallest number, studio skipped
    assert row["bedrooms"] == 1, row


def test_removing_studio_keeps_1pn_and_clears_the_studio_type(h):
    cid = h.studio_or_1pn_client()
    res = h.edit_form(cid, [_chip("Studio"), {"click": SAVE_EDIT}])
    put = last_request(res, "PUT", f"/api/client/{cid}")
    assert put is not None, res["requests"]
    assert put["body"]["fields"].get("accepted_bedrooms") == [1], put
    row = db.get_client(cid)
    assert row["accepted_bedrooms"] == [1], row
    assert row["bedrooms"] == 1, row
    # spec 3.4 (same rule as READERFIX 3.5): a studio type left on a client
    # who no longer takes a studio makes the matcher keep only studios
    # (db/matching.py:92-98, 146-147), so the shared write clears it.
    assert row["property_type"] in (None, ""), row


def test_old_single_value_client_keeps_its_number_when_a_choice_is_added(h):
    # a client saved before this lane: only the single number (db/clients.py:44),
    # accepted_bedrooms stays [] (db/clients.py:32 with no list given)
    cid = h.client(bedrooms=2)
    assert db.get_client(cid)["accepted_bedrooms"] == []
    res = h.edit_form(cid, [])
    chips = chip_group(res["snapshots"][-1]["html"])
    assert chips["2PN"] is True and chips["Studio"] is False, chips
    res = h.edit_form(cid, [_chip("1PN"), {"click": SAVE_EDIT}])
    row = db.get_client(cid)
    # spec 3.2: choices go out in option order (Studio, 1PN, 2PN, 3PN, 4PN+)
    assert row["accepted_bedrooms"] == [1, 2], row
    assert row["bedrooms"] == 1, row


def test_clearing_every_chip_clears_the_bedroom_need(h):
    cid = h.studio_or_1pn_client()
    h.edit_form(cid, [_chip("Studio"), _chip("1PN"), {"click": SAVE_EDIT}])
    row = db.get_client(cid)
    assert row["accepted_bedrooms"] == [], row
    assert row["bedrooms"] is None, row
    assert row["property_type"] in (None, ""), row


def test_new_client_form_saves_every_chosen_bedroom(h):
    before = {c["id"] for c in db.list_clients(OWNER, limit=100)}
    res = h.run_page(NEW_ROUTE, {}, [
        {"type": {"name": "name", "value": "Anh Minh"}},
        _chip("Studio"), _chip("2PN"), {"click": SAVE_NEW}])
    post = last_request(res, "POST", "/api/clients")
    assert post is not None, res["requests"]
    assert post["body"].get("accepted_bedrooms") == ["studio", 2], post
    new = [c for c in db.list_clients(OWNER, limit=100) if c["id"] not in before]
    assert len(new) == 1, (new, res["snapshots"][-1]["html"][-600:])
    row = db.get_client(new[0]["id"])
    assert row["name"] == "Anh Minh"
    assert row["accepted_bedrooms"] == ["studio", 2], row
    assert row["bedrooms"] == 2, row
