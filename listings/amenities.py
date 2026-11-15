"""Compatibility facade for the canonical listing-code source."""
from listings.listing_codes import CODE_TABLE, label

AMENITY_LABELS = {code: meta["vi"] for code, meta in CODE_TABLE["amenities"].items()}
# Read-only compatibility for historic rows that stored a view as an amenity.
AMENITY_LABELS.update({"seaview": "View " + label("view", "sea").lower(),
                       "cityview": "View " + label("view", "city").lower()})

def amenity_label(value):
    return label("amenities", value)
