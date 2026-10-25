"""CLIENTBR-WEB gate round 1: deciding tests (gate file, rule G1 NEW items).

ACCEPTANCE FILE (rule R21): written by the gate.  Codex must not edit, rename,
skip or xfail it; make it pass in product code.  Each test below is a product
bug reproduced on the round 1 code (main 03ef898 plus the lane), measured
24/10/2026 in the merged tree D:/TrueNest/g_clientbr1:

- N1 the listing add/edit form shares the BEDS chip table with the client form
  (pages-forms.js listingSections, two "bedrooms" fields with options BEDS);
  the lane changed its values to "studio" and "4+", so a studio or 4-bedroom
  listing opens with no bedroom chip on, and tapping Studio sends
  {"bedrooms": "studio"} and the server answers 400 (main sends 0, 200).
- N2 db/match.request_summary_line prints a studio need as "0PN" (main
  printed "Studio") and joins the choices in stored order with its own
  wording ("3PN hoặc Studio", "4PN+ hoặc 2PN") instead of the shared label
  (spec 3.5).
- N3 parser.parse_query widens "từ 2PN đến 3PN" to ["2+", 3] (spec 3.7: "từ
  <n>PN" gives "n+" only with no "đến" or "-" after it).
- N4 "<n>PN+", "<n>+PN" and "<n> phòng ngủ trở lên" below 4 stay exact or read
  nothing (spec 3.7 lists them as "n+" for any n from 1 to 10).
- N5 db/client_rules.merge_requirements turns a "4+" client into an exact 4
  when the broker types "studio cũng được" (lines that build
  ["studio", int(client["bedrooms"])]); spec section 6: no "4+" client
  matched as exactly 4.
- N6 the extra chip of the client form (an old exact 4, a typed "5+") draws a
  label made in the page (pages-forms.js extraOptions) instead of the
  server label (spec 3.1 "with its label from bedroom_choice_labels", R24).
- N8 GET /api/today answers 400 bad_field accepted_bedrooms for any follow-up
  client: db/today returns raw rows (JSON text) and client_bedroom_choices
  raises on them (main 200; tests/test_money_premium.py TestTodayApi red too).
- N9 a [0, 1] client takes a room with 0 bedrooms: _bedroom_accepts reads the
  raw list, 0 included (tests/test_matching_fix_a.py union test red too).
"""
import pytest

import db
from cbw_harness import (FORM_GROUP, OWNER, SAVE_EDIT, Harness, chip_group,
                         last_request)

R1 = "CLIENTBR-WEB gate r1: "
LISTING_EDIT = "/listings/:id/edit"


@pytest.fixture
def h(monkeypatch, tmp_path):
    harness = Harness(monkeypatch, tmp_path)
    yield harness
    harness.close()


def _chip(label):
    return {"chip": label, "group": FORM_GROUP}


def _listing(h, bedrooms, ptype):
    return h.listing(bedrooms=float(bedrooms), property_type=ptype, area_m2=50.0,
                     building_name=f"CBWG{bedrooms}")


# ---------------------------------------------------------------- N1
# CLIENTBR-WEB gate r4: strict xfail mark removed, the test passes on the lane.
@pytest.mark.parametrize("bedrooms,ptype,label", [(0, "studio", "Studio"), (4, "apartment", "4PN+")])
def test_listing_edit_form_still_shows_the_listing_bedroom_count(h, bedrooms, ptype, label):
    lid = _listing(h, bedrooms, ptype)
    res = h.run_page(LISTING_EDIT, {"id": lid}, [])
    chips = chip_group(res["snapshots"][-1]["html"])
    # main 03ef898 pages-forms.js:18 BEDS ['0','Studio'] ... ['4','4PN+'] and
    # :178/:230 listing bedrooms chips: the stored count is shown pressed
    assert chips.get(label) is True, chips


# CLIENTBR-WEB gate r4: strict xfail mark removed, the test passes on the lane.
@pytest.mark.parametrize("label,count", [("Studio", 0), ("4PN+", 4)])
def test_listing_edit_form_saves_studio_and_four_bedrooms_as_numbers(h, label, count):
    lid = _listing(h, 2, "apartment")
    res = h.run_page(LISTING_EDIT, {"id": lid}, [_chip(label), {"click": SAVE_EDIT}])
    put = last_request(res, "PUT", "/api/listing/")
    assert put is not None, res["requests"]
    # a listing's own count is a number (spec 2: listing intake "4PN+" = value 4, not touched)
    assert put["body"]["fields"].get("bedrooms") == count, put
    # the server saved it (the lane's PUT {"bedrooms": "studio"} got 400 and kept 2)
    assert (db.get_listing(lid).get("parsed") or {}).get("bedrooms") == count


# ---------------------------------------------------------------- N2
# CLIENTBR-WEB gate r4: strict xfail mark removed, the test passes on the lane.
@pytest.mark.parametrize("req,label", [
    ({"bedrooms": 0.0}, "Studio"),
    ({"accepted_bedrooms": [3, "studio"]}, "Studio hoặc 3PN"),
    ({"accepted_bedrooms": ["4+", 2]}, "2PN hoặc 4PN+"),
])
def test_cross_broker_summary_uses_the_shared_bedroom_label(h, req, label):
    from db import client_rules
    from db import match as xmatch
    cid = h.client(district="Hải Châu", **req)
    # spec 3.5: request_summary_line prints bedroom_choices_label of the read list (3.6)
    assert client_rules.bedroom_choices_label(
        client_rules.client_bedroom_choices(db.get_client(cid))) == label
    line = xmatch.request_summary_line({"client_id": cid})
    assert line.startswith(label), line
    assert "0PN" not in line, line


# ---------------------------------------------------------------- N3, N4
# CLIENTBR-WEB gate r4: strict xfail mark removed, the test passes on the lane.
def test_from_n_to_m_bedrooms_is_not_widened(h):
    row = h.bot_paste_client(OWNER, "Chị Hà cần từ 2PN đến 3PN Hải Châu")
    assert row is not None, h.outbox[-3:]
    # spec 3.7: "từ <n>PN" stores "n+" only with no "đến" or "-" after it;
    # 1PN-3PN stay exact (spec 6)
    assert not any(isinstance(x, str) and x.endswith("+") for x in row["accepted_bedrooms"]), row
    assert row["bedrooms"] == 2, row


# CLIENTBR-WEB gate r4: strict xfail mark removed, the test passes on the lane.
@pytest.mark.parametrize("phrase,want", [
    ("2PN+", "2+"), ("2PN trở lên", "2+"), ("3 phòng ngủ trở lên", "3+"), ("3+PN", "3+"), ("4+PN", "4+"),
])
def test_or_more_phrases_store_n_plus_for_any_count(h, phrase, want):
    row = h.bot_paste_client(OWNER, f"Anh Tú cần {phrase} Hải Châu")
    assert row is not None, h.outbox[-3:]
    # spec 3.7 second bullet: "<n>PN+", "<n>+PN", "<n> phòng ngủ trở lên" -> "n+", n 1-10
    assert row["accepted_bedrooms"] == [want], row
    assert row["bedrooms"] == int(want[:-1]), row


# ---------------------------------------------------------------- N5
# CLIENTBR-WEB gate r4: strict xfail mark removed, the test passes on the lane.
def test_adding_studio_keeps_the_or_more_choice(h):
    cid = h.client(district="Hải Châu", accepted_bedrooms=["4+"])
    row = h.bot_edit_requirements(OWNER, cid, "studio cũng được")
    # spec 6: a "4+" client is never matched as exactly 4
    assert "4+" in row["accepted_bedrooms"] and 4 not in row["accepted_bedrooms"], row
    assert "studio" in row["accepted_bedrooms"], row


# ---------------------------------------------------------------- N6
# CLIENTBR-WEB gate r4: strict xfail mark removed, the test passes on the lane.
def test_extra_chip_draws_the_server_label(h, monkeypatch):
    from db import client_rules
    real = client_rules.bedroom_choice_text

    def marked(value):
        # a server-side wording change must reach the extra chip (R24: the page
        # draws server labels; spec 3.1 extra chip label from bedroom_choice_labels)
        text = real(value)
        return "Đúng " + text if text == "4PN" else text
    monkeypatch.setattr(client_rules, "bedroom_choice_text", marked)
    cid = h.client(district="Hải Châu", bedrooms=4.0, accepted_bedrooms=[4])
    res = h.edit_form(cid, [])
    chips = chip_group(res["snapshots"][-1]["html"])
    assert chips.get("Đúng 4PN") is True, chips


# ---------------------------------------------------------------- N8
# CLIENTBR-WEB gate r4: strict xfail mark removed, the test passes on the lane.
@pytest.mark.parametrize("stored", [[], ["studio", 1], ["4+"]])
def test_today_lists_follow_up_clients_with_their_bedroom_label(h, stored):
    # db/today.followup_clients_for returns raw rows (accepted_bedrooms is the
    # JSON text); webapp/api.get_today -> api_clients_deals._client_summary ->
    # client_rules.client_bedroom_choices raised FieldError not_a_list, so the
    # whole Today call failed (tests/test_money_premium.py TestTodayApi too).
    cid = h.client(district="Hải Châu", accepted_bedrooms=stored)
    db.update_client(cid, urgency="urgent")
    status, body = h.web("GET", "/api/today")
    assert status == 200, (status, body)
    ids = [f.get("id") for f in body.get("followups") or []]
    assert cid in ids, body


# ---------------------------------------------------------------- N9
# CLIENTBR-WEB gate r4: strict xfail mark removed, the test passes on the lane.
def test_zero_choice_does_not_let_a_zero_bedroom_room_through(h):
    from db import matching
    room = h.listing(property_type="room", bedrooms=0.0, district="Hải Châu", building_name="CBWROOM0")
    apt1 = h.listing(property_type="apartment", bedrooms=1.0, district="Hải Châu", building_name="CBWAPT1")
    cid = h.client(district="Hải Châu", accepted_bedrooms=[0, 1])
    client = db.get_client(cid)
    # tests/test_matching_fix_a.py::test_studio_and_one_bedroom_choices_are_a_union
    # (main green): studio or 1 bedroom never takes a room with 0 bedrooms; the
    # lane's _bedroom_accepts reads the raw list, so the 0 matches the room.
    assert matching._passes_hard(db.get_listing(apt1), client)
    assert not matching._passes_hard(db.get_listing(room), client)

# ---------------------------------------------------------------- after A+B
# Not a CLIENTBR-WEB item: the lane's webapp/api.py send_listings addition
# (accepted_bedrooms + bedroom_choice_labels on the client object) makes the
# two after-A+B tests test_uistates_after_ab::test_client_with_needs_is_not_called_without_needs
# and test_multi_gate_r5::test_client_first_picker_header_tells_the_truth pass
# (their fixture clients have a room count), so the gate removed both marks (G2).
# The root cause the UISTATES gate named stays: GET /api/send/listings still
# gives the client as id, name and room choices only, so a client with only a
# district and a budget is still called a client without needs.
@pytest.mark.xfail(strict=True, reason="UISTATES gap kept for after A+B (CLIENTBR-WEB gate r1): "
                                       "district + budget client called a client without needs")
def test_client_with_only_district_and_budget_is_not_called_without_needs(h):
    h.listing(property_type="apartment", bedrooms=2, district="Sơn Trà")
    cid = h.client(district="Hải Châu", max_price=9_000_000.0)
    html = h.run_page("/clients/:id/matches", {"id": cid}, [])["snapshots"][-1]["html"]
    assert "chưa có yêu cầu cụ thể" not in html, html[-1500:]
    assert "Hải Châu" in html, html[-1500:]