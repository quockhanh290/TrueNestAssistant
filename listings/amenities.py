"""Compatibility facade for the canonical listing-code source."""
import os as _lo, sys as _ls  # reorg: topic dirs on sys.path (see _layout.py)
_ls.path.insert(0, _lo.path.abspath(_lo.path.join(_lo.path.dirname(__file__), "..")))
import _layout  # noqa: E402,F401
from listing_codes import CODE_TABLE, label

AMENITY_LABELS = {code: meta["vi"] for code, meta in CODE_TABLE["amenities"].items()}
# Read-only compatibility for historic rows that stored a view as an amenity.
AMENITY_LABELS.update({"seaview": "View " + label("view", "sea").lower(),
                       "cityview": "View " + label("view", "city").lower()})

def amenity_label(value):
    return label("amenities", value)
