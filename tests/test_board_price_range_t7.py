"""T7 (review 19/11): the cross-broker board item carries the posted range ('10–12tr'), not just the low end."""
from webapp import api


def _row(price=10_000_000, rng=None):
    parsed = {"property_type": "apartment", "bedrooms": 2, "district": "Sơn Trà",
              "price_vnd": price}
    if rng:
        parsed["price_range"] = rng
    return {"listing": {"id": 7, "status": "available", "parsed": parsed},
            "listing_id": 7, "label": "x", "score": 80, "shortlisted": False, "skipped": False,
            "confirmed": False, "rented": False}


def test_board_item_shows_range():
    item = api._xc_item(_row(rng=[10_000_000, 12_000_000]), False)
    assert item["price"] == "10–12tr"
    assert item["price_vnd"] == 10_000_000


def test_board_item_single_price_unchanged():
    assert api._xc_item(_row(), False)["price"] == "10tr"
