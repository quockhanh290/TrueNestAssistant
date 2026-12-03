"""A3: the confirm card lists every field the reader understood (furnishing, both amenity sources, SOFTREQ wishes,
property type, minimum budget) and the Vietnamese "Đã ghi thêm:" line has its space."""
import sys
import pathlib

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from ria_harness import (EXAMPLE_VI, FURN_CARD, LANGS, STORE_KEY, base_fields, confirm_card, env, prod,  # noqa: E402,F401
                         text)

from db import softreq  # noqa: E402


def test_a3_furnishing_is_on_the_card():
    for lang in ("vi", "en"):
        for code, word in FURN_CARD[lang].items():
            body = confirm_card(lang, base_fields(furnishing=code))
            assert word in body, (lang, code, body)
    for lang in ("ru", "zh", "ko"):
        plain = confirm_card(lang, base_fields())
        assert confirm_card(lang, base_fields(furnishing="full")) != plain, lang


def test_a3_vietnamese_extra_line_has_a_space():
    body = confirm_card("vi", base_fields(lease_months=12))
    assert "Đã ghi thêm: " in body and "Đã ghi thêm:t" not in body, body


def test_a3_both_amenity_sources_show_and_free_words_become_wishes():
    # The rule reader's real output for "gần biển yên tĩnh có máy giặt" (report 03/12, client_request._requirements)
    fields = base_fields(amenities=["washing machine", "quiet", "near beach"], want_amenities=["washing_machine"])
    lc = prod("listings.listing_codes")
    for lang, labels in (("vi", softreq.LABEL_VI), ("en", softreq.LABEL_EN)):
        body = confirm_card(lang, fields)
        machine = lc.label("amenities", "washing_machine", lang)
        assert machine and body.count(machine) == 1, (lang, body)
        assert labels["near_beach"] in body and labels["quiet"] in body, (lang, body)
    # amenities alone (no want_amenities): the free words are not dropped any more
    body = confirm_card("vi", base_fields(amenities=["balcony", "near beach"]))
    assert lc.label("amenities", "balcony", "vi") in body and softreq.LABEL_VI["near_beach"] in body, body


def test_a3_stored_wishes_are_listed():
    fields = base_fields(**{STORE_KEY: ["workspace", "car"]})
    for lang, labels in (("vi", softreq.LABEL_VI), ("en", softreq.LABEL_EN)):
        body = confirm_card(lang, fields)
        assert labels["workspace"] in body and labels["car"] in body, (lang, body)
    for lang in ("ru", "zh", "ko"):
        assert confirm_card(lang, fields) != confirm_card(lang, base_fields()), lang


def test_a3_min_budget_and_property_type_are_listed():
    body = confirm_card("vi", base_fields(min_price=10_000_000, property_type="apartment"))
    t = prod("renter.renter_text")
    assert "từ " + t.money(10, "vi") in body, body                     # «từ {X}», X as the budget is written
    assert text("edit_property_apartment", "vi") in body, body          # existing label (renter_text.py:268 en)


def test_a3_bot_card_after_the_example_sentence(env):
    out = env.say(881300, EXAMPLE_VI, "vi")
    body = " ".join(e["text"] for e in out)
    assert FURN_CARD["vi"]["full"] in body, body
    assert softreq.LABEL_VI["near_beach"] in body and softreq.LABEL_VI["quiet"] in body, body
