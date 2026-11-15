"""Parity anchored to the photo rules in commit 264b0bb.

The expected values below are deliberately literal outputs of the former
``max(len(file_ids), len(urls))`` policy, not values calculated by the new
implementation.  They cover the legacy states that existed before PHOTOSYNC.
"""
import pytest

from media import photo_rules
from db import listing_rules, matching


@pytest.mark.parametrize("legacy_count", [
    {"photo_file_ids": ["tg1", "tg2", "tg3"], "photo_urls": []},
    {"photo_file_ids": [], "photo_urls": ["https://img/1", "https://img/2", "https://img/3"]},
    {"photo_file_ids": ["tg1", "tg2", "tg3"],
     "photo_urls": ["https://img/1", "https://img/2", "https://img/3"]},
    {"photo_file_ids": [], "photo_urls": ["data:image/jpeg;base64,abc"]},
    {"photo_file_ids": [], "photo_urls": []},
])
def test_legacy_photo_counts_match_264b0bb(legacy_count):
    # 264b0bb: max(number of non-empty Telegram ids, number of non-empty URLs)
    expected = max(len(legacy_count["photo_file_ids"]), len(legacy_count["photo_urls"]))
    assert photo_rules.photo_count(legacy_count) == expected
    assert listing_rules.listing_photo_count(legacy_count) == expected
    assert matching.is_sendable({"status": "submitted",
                                 "parsed": {"price_vnd": 9_000_000},
                                 **legacy_count}) is (expected > 0)

