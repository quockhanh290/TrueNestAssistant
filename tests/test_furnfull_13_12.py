"""FURNFULL 13/12: the furnishing cell shows «Full», not «Fully furnished», and free text never leaks raw."""
import pytest

from db import validate
from listings import listing_labels
from core import schema


@pytest.mark.parametrize("raw", ["Fully furnished", "fully_furnished", "FULLY FURNISHED", "nội thất đầy đủ",
                                 "Full nội thất", "Đầy đủ", "full furnish", "đầy đủ nội thất"])
def test_free_text_full(raw):
    assert listing_labels.furnishing_code(raw) == "full"
    assert listing_labels.furnishing_short(raw, "vi") == "Đầy đủ"
    assert listing_labels.furnishing_short(raw, "en") == "Full"


@pytest.mark.parametrize("raw", ["semi furnished", "Semi-furnished", "basic furnishing", "nội thất cơ bản", "partial"])
def test_free_text_basic(raw):
    assert listing_labels.furnishing_code(raw) == "basic"
    assert listing_labels.furnishing_short(raw, "vi") == "Cơ bản"
    assert listing_labels.furnishing_short(raw, "en") == "Basic"


@pytest.mark.parametrize("raw", ["unfurnished", "Không nội thất", "none", "nhà trống", "empty"])
def test_free_text_empty(raw):
    assert listing_labels.furnishing_code(raw) == "empty"
    assert listing_labels.furnishing_short(raw, "vi") == "Trống"
    assert listing_labels.furnishing_short(raw, "en") == "Unfurnished"


def test_codes_unchanged_and_unknown_kept():
    for code in ("full", "basic", "empty"):
        assert listing_labels.furnishing_code(code) == code
    assert listing_labels.furnishing_short("", "en") == ""
    assert listing_labels.furnishing_short("xyz lạ", "vi") == "xyz lạ"
    assert listing_labels.fields({"furnishing": "Fully furnished"}, None, "en")["furnishing"] == "Full"


@pytest.mark.parametrize("raw,code", [("fully_furnished", "full"), ("Semi furnished", "basic"), ("unfurnished", "empty"),
                                      ("full", "full")])
def test_new_listing_saves_canonical_code(raw, code):
    got = validate.listing_value("furnishing", raw, property_types=schema.PROPERTY_TYPES,
                                 furnishing_values=schema.FURNISHING_VALUES,
                                 balcony_directions=schema.BALCONY_DIRECTIONS)
    assert got == code


def test_unreadable_still_rejected():
    with pytest.raises(Exception):
        validate.listing_value("furnishing", "banana", property_types=schema.PROPERTY_TYPES,
                               furnishing_values=schema.FURNISHING_VALUES,
                               balcony_directions=schema.BALCONY_DIRECTIONS)


def test_share_tile_en_full_and_wraps():
    from webapp import share
    f = {"bedrooms": "2", "bathrooms": "2", "area": "70", "furnishing": listing_labels.furnishing_short("Fully furnished", "en")}
    html = share._spec_tiles(f, lang="en")
    assert ">Full<" in html and "Fully" not in html
    css = open("webapp/static/v2/renter.css", encoding="utf-8").read()
    line = [l for l in css.splitlines() if ".s2-specs .spec__v{" in l][0]
    assert "ellipsis" not in line and "nowrap" not in line
