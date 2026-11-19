"""XT4 (Khanh 18/11): a lead's requirement summary shows the property type as a code ("apartment").

Real case: the xbroker lead post and the "💰 ..." requirement lines said "2PN Sơn Trà <15tr apartment".
Every place that builds a requirement summary now prints the label of the reader's language
(vi: "căn hộ") through db.send_message.property_type_label, and every property type has a label."""
import json

import pytest

from core import schema, utils
from db import client_rules, match, send_message
from listings import post_template
from renter import renter_post, renter_rules
from webapp import share

VI = {"apartment": "căn hộ", "house": "nhà", "villa": "villa", "room": "phòng",
      "studio": "studio", "commercial": "mặt bằng"}
TYPES = sorted(schema.PROPERTY_TYPES)
SAME_WORD = ("villa", "studio")  # the Vietnamese label equals the code


def test_scan_every_property_type_has_a_label_in_every_table():
    """A new type added to the schema without a label fails here, not in a broker's chat."""
    assert TYPES and set(TYPES) == set(VI)
    for lang, table in send_message.PTYPE_MAP.items():
        for code in TYPES:
            assert table.get(code), (lang, code)
    for lang, table in post_template.LANG_TABLES.items():
        for code in TYPES:
            assert table["property_type"].get(code), ("post_template", lang, code)
    for code in TYPES:
        assert share._TYPE_LABEL.get(code), ("share", code)
        assert utils._PTYPE_SHORT.get(code), ("utils", code)


@pytest.mark.parametrize("code", TYPES)
def test_label_is_vietnamese_and_never_the_code(code):
    label = send_message.property_type_label(code)
    assert label == VI[code]
    if code not in SAME_WORD:
        assert label != code


def test_label_follows_the_language_and_tolerates_unknown_values():
    assert send_message.property_type_label("apartment", "en") == "apartment"
    assert send_message.property_type_label("apartment", "ko") == "아파트"
    assert send_message.property_type_label("Apartment") == "căn hộ"
    assert send_message.property_type_label("tàu ngầm") == "tàu ngầm"
    assert send_message.property_type_label(None) == ""


@pytest.mark.parametrize("code", TYPES)
def test_client_summary_shows_the_label(code):
    text = client_rules.client_req_summary(
        {"bedrooms": 2, "district": "Sơn Trà", "budget_max": 15_000_000, "property_type": code})
    assert VI[code] in text, text
    if code not in SAME_WORD:
        assert code not in text, text


def test_client_summary_real_case():
    text = client_rules.client_req_summary(
        {"bedrooms": 2, "district": "Sơn Trà", "budget_max": 15_000_000, "property_type": "apartment"})
    assert "apartment" not in text
    assert "căn hộ" in text


@pytest.mark.parametrize("code", TYPES)
def test_renter_lead_summary_and_post_show_the_label(code):
    fields = {"bedrooms": 1, "areas": ["Sơn Trà"], "budget_max": 9_000_000, "property_type": code}
    texts = (renter_post._summary(fields),
             renter_rules._summary_from_criteria(
                 {"bedrooms": 1, "accepted_areas": ["Sơn Trà"], "budget_max": 9_000_000,
                  "property_type": code}),
             renter_post.build_broker_post({"parsed_fields": json.dumps(fields)}))
    for text in texts:
        assert VI[code] in text, (code, text)
        if code not in SAME_WORD:
            assert code not in text, (code, text)


def test_request_summary_line_shows_the_label():
    snapshot = json.dumps({"bedrooms": 2, "accepted_areas": ["Sơn Trà"], "property_type": "house"})
    text = match.request_summary_line({"requirements_snapshot": snapshot})
    assert "nhà" in text and "house" not in text


def test_only_the_text_changes_the_stored_code_stays_a_code():
    fields = {"property_type": "apartment"}
    client_rules.client_req_summary(fields)
    assert fields["property_type"] == "apartment"
