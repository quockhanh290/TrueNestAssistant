"""GEOLITE item 2 (Khanh 10/11): when the bot or the mini app asks again for the district, offer district
buttons for EVERY listing whose district is empty: a street the existing street tables know -> the
districts that table gives for it when the street has at least 3 listings in total (round 0b); any other
street (or none, or fewer than 3 listings) -> the 7 districts (locations.OLD_DISTRICTS).
One shared function for bot and web (R24). Source of "the street knows its districts": data already on main
(data/street_district_counts.json through locations._street_evidence), never data/street_segments.json (Khanh 10/11: no street-segment rules merged). Spec section 2.

ACCEPTANCE FILE (rule R21): the coder must not edit, rename, skip or xfail anything here.
Real paths (R7): feat_intake._ask_missing (the one entry that asks missing fields, feat_intake.py:3825),
bot.on_callback with the button's own callback_data (feat_listings.edit_value_cb, feat_listings.py:1435),
bot.on_text for a typed answer, GET /api/listing/{id} and POST /api/listings/parse on the real server, and
the real /listings/:id/edit page of pages-forms.js in node.
Measured on main 33184bf: the district question has no buttons (feat_intake.py:3789-3802 has no
"district" key); the data rows used below were read from data/street_district_counts.json on 10/11.
"""
import pytest

from geo import locations
from gl_harness import OTHER, OWNER, Harness, district_buttons, parsed_of

SEVEN = list(locations.OLD_DISTRICTS)          # locations.py:20-21, order = the client form order
UNKNOWN_STREET = "Đường Phố Lạ Không Có"        # no row in any street table
# data/street_district_counts.json "nguyen tat thanh": Thanh Khê 29, Hải Châu 23, Liên Chiểu 5
# (51% top share < STREET_MIN_SHARE 0.9, so the parser leaves the district empty)
NTT = "Nguyễn Tất Thành"
NTT_DISTRICTS = ["Thanh Khê", "Hải Châu", "Liên Chiểu"]


@pytest.fixture
def h(monkeypatch, tmp_path):
    harness = Harness(monkeypatch, tmp_path)
    yield harness
    harness.close()


def _labels(buttons):
    return [label for label, _value, _data in buttons]


def _text(entries):
    return "\n".join(e.get("text") or "" for e in entries)


def test_gl2_unknown_street_gets_the_seven_districts(h):
    # blocks: no district entry in the intake choice map (feat_intake.py:3789-3802); a list cut to 6.
    lid = h.draft(street=UNKNOWN_STREET)
    sent = h.ask(lid, ["district"])
    assert _labels(district_buttons(sent, lid)) == SEVEN, sent
    assert "Căn còn thiếu" not in _text(sent)          # still asked in the bot, not handed to the form


def test_gl2_no_street_gets_the_seven_districts(h):
    # edge: no street at all -> 7 districts (blocks: options only for listings with a street).
    lid = h.draft(drop=("district", "street"))
    assert _labels(district_buttons(h.ask(lid, ["district"]), lid)) == SEVEN


def test_gl2_known_street_gets_only_its_districts_most_seen_first(h):
    # blocks: ignoring the street tables (always 7) and an order that is not by listing count.
    lid = h.draft(street=NTT)
    assert _labels(district_buttons(h.ask(lid, ["district"]), lid)) == NTT_DISTRICTS


# Khanh 10/11 (round 0b): a street with a TOTAL under 3 listings in data/street_district_counts.json gets the
# 7 districts; from 3 listings on, the districts that have listings, most listings first.  Rows are injected
# through the loader cache locations._STREET_EVIDENCE (locations.py:505-530), the only reader the spec allows.
THRESHOLD_ROWS = {
    "glite hai": {"Sơn Trà": 2},                          # exactly 2 -> 7 districts
    "glite ba": {"Cẩm Lệ": 3},                            # exactly 3, one district -> [Cẩm Lệ]
    "glite chia": {"Hải Châu": 1, "Ngũ Hành Sơn": 2},     # 3 over 2 districts -> [Ngũ Hành Sơn, Hải Châu]
    "glite mot hai": {"Thanh Khê": 1, "Sơn Trà": 1},      # 2 over 2 districts -> 7 districts
}


@pytest.fixture
def rows(h, monkeypatch):
    from geo import cities
    counts, conflicts, wards = locations._street_evidence()
    merged = dict(counts)
    merged.update(THRESHOLD_ROWS)
    monkeypatch.setitem(locations._STREET_EVIDENCE, cities.DEFAULT_CITY, (merged, conflicts, wards))
    return h


@pytest.mark.parametrize("street,want", [
    ("Glite Hai", SEVEN),
    ("Glite Ba", ["Cẩm Lệ"]),
    ("Glite Chia", ["Ngũ Hành Sơn", "Hải Châu"]),
    ("Glite Mot Hai", SEVEN),
])
def test_gl2_threshold_three_listings(rows, street, want):
    # blocks: no threshold (2 listings -> 1-2 buttons), threshold > 3 (3 listings -> 7), threshold per district
    # instead of the street total ("Glite Chia"), and an order not by listing count.
    h = rows
    lid = h.draft(street=street)
    bot_list = _labels(district_buttons(h.ask(lid, ["district"]), lid))
    assert bot_list == want, (street, bot_list)
    status, body = h.web("GET", f"/api/listing/{lid}")
    assert status == 200 and body.get("district_options") == bot_list, (street, body.get("district_options"))


def test_gl2_bot_and_web_offer_the_same_list(h):
    # blocks: bot and web computing the list in two places (R24, memory "Bot = mini app").
    for street in (NTT, UNKNOWN_STREET):
        lid = h.draft(street=street)
        bot_list = _labels(district_buttons(h.ask(lid, ["district"]), lid))
        assert bot_list, (street, bot_list)                  # the bot offers buttons at all
        status, body = h.web("GET", f"/api/listing/{lid}")
        assert status == 200, body
        assert body.get("district_options") == bot_list, (street, body.get("district_options"), bot_list)


def test_gl2_paste_parse_offers_the_same_list(h):
    # blocks: the new-listing paste form (POST /api/listings/parse) without suggestions.
    text = f"Cho thuê căn hộ 2PN đường {NTT} 7 triệu/tháng. LH 0905000301"
    status, body = h.web("POST", "/api/listings/parse", {"text": text})
    assert status == 200, body
    assert not (body.get("fields") or {}).get("district"), body       # precondition: parser leaves it empty
    lid = h.draft(street=(body["fields"].get("street") or NTT))
    bot_list = _labels(district_buttons(h.ask(lid, ["district"]), lid))
    assert bot_list == NTT_DISTRICTS, bot_list
    assert body.get("district_options") == bot_list, (body.get("district_options"), bot_list)


def test_gl2_listing_with_a_district_offers_nothing(h):
    # must-stay (green on main): a district already set -> no suggestions anywhere.
    lid = h.draft(drop=(), street=NTT)
    status, body = h.web("GET", f"/api/listing/{lid}")
    assert status == 200 and not body.get("district_options"), body


def test_gl2_tapping_a_district_button_saves_that_district(h):
    # blocks: the button value not mapped back to the district name (feat_intake._handle_answer
    # district branch, feat_intake.py:5242-5249, reads listing_parser.parse_district only).
    lid = h.draft(street=NTT)
    buttons = district_buttons(h.ask(lid, ["district"]), lid)
    data = [d for label, _v, d in buttons if label == "Liên Chiểu"]
    assert data, buttons
    assert all(len(d.encode("utf-8")) <= 64 for _l, _v, d in buttons), buttons   # Telegram callback limit
    h.tap(OWNER, data[0])
    assert parsed_of(lid).get("district") == "Liên Chiểu", parsed_of(lid)


def test_gl2_second_tap_and_other_broker_tap_change_nothing(h):
    # R11: tap twice; another broker's tap. blocks: an edit path that skips the owner / answered checks.
    lid = h.draft(street=UNKNOWN_STREET)
    buttons = {label: d for label, _v, d in district_buttons(h.ask(lid, ["district"]), lid)}
    assert "Sơn Trà" in buttons and "Cẩm Lệ" in buttons, buttons
    h.tap(OTHER, buttons["Cẩm Lệ"])
    assert not parsed_of(lid).get("district"), parsed_of(lid)
    h.tap(OWNER, buttons["Sơn Trà"])
    h.tap(OWNER, buttons["Cẩm Lệ"])            # old question, already answered
    assert parsed_of(lid).get("district") == "Sơn Trà", parsed_of(lid)


def test_gl2_typed_district_still_works(h):
    # must-stay (green on main): a typed answer is still read (feat_intake.py:5242-5249).
    lid = h.draft(street=UNKNOWN_STREET)
    h.ask(lid, ["district"])
    h.text(OWNER, "Ngũ Hành Sơn")
    assert parsed_of(lid).get("district") == "Ngũ Hành Sơn", parsed_of(lid)


def test_gl2_buttons_do_not_push_the_question_to_the_web_form(h):
    # blocks: counting 7 district buttons in the 6-button packing (feat_intake.py:3836-3858), which would
    # hand district + bedrooms to "Mở form bổ sung" instead of asking in the bot.
    lid = h.draft(drop=("district", "bedrooms"), street=UNKNOWN_STREET)
    sent = h.ask(lid, ["district", "bedrooms"])
    assert "Căn còn thiếu" not in _text(sent), _text(sent)
    assert h.ctx(OWNER).user_data["awaiting"]["field"] != "web_required_fields"
    assert _labels(district_buttons(sent, lid)) == SEVEN, sent


def test_gl2_question_plan_unchanged_for_three_fields(h):
    # must-stay (green on main): district + bedrooms + furnishing is still asked in the bot (R16: same taps).
    lid = h.draft(drop=("district", "bedrooms", "furnishing"), street=UNKNOWN_STREET)
    sent = h.ask(lid, ["district", "bedrooms", "furnishing"])
    assert "Căn còn thiếu" not in _text(sent), _text(sent)


def test_gl2_edit_page_shows_the_same_chips(h):
    # blocks: the mini app form without chips (pages-forms.js /listings/:id/edit, afterPaint ~line 593).
    lid = h.draft(street=NTT)
    res = h.run_page("/listings/:id/edit", {"id": lid}, [])
    html = res["snapshots"][-1]["html"]
    for name in NTT_DISTRICTS:
        assert f'data-district-pick="{name}"' in html, html[-3000:]
    assert 'data-district-pick="Sơn Trà"' not in html
