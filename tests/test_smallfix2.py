"""SMALLFIX2: proximity wording must not promote a district marker."""

import pytest

from geo import locations


@pytest.mark.parametrize("text", [
    "Thanh Kh\u00ea, gi\u00e1p v\u1edbi qu\u1eadn H\u1ea3i Ch\u00e2u",
    "Thanh Khe, giap voi quan Hai Chau",
    "Thanh Kh\u00ea, g\u1ea7n v\u1edbi qu\u1eadn H\u1ea3i Ch\u00e2u",
    "Thanh Khe, gan voi quan Hai Chau",
    "Thanh Kh\u00ea, near the Hai Chau district",
    "Thanh Khe, near the Hai Chau district",
    "Thanh Kh\u00ea, close to Hai Chau district",
    "Thanh Khe, close to Hai Chau district",
    "Thanh Kh\u00ea, c\u00e1ch qu\u1eadn H\u1ea3i Ch\u00e2u 5 ph\u00fat",
    "Thanh Khe, cach quan Hai Chau 2km",
])
def test_proximity_district_markers_keep_main_ward(text):
    result = locations.guess_area(text)
    assert result["district"] == "Thanh Kh\u00ea"


def test_direct_district_marker_still_overrides_same_named_ward():
    assert locations.guess_area("qu\u1eadn Li\u00ean Chi\u1ec3u")["district"] == "Li\u00ean Chi\u1ec3u"
