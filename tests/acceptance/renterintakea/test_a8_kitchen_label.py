"""A8: the kitchen code reads «Có bếp» / «Kitchen» on the RENTER side; the broker-side label in
listings/listing_codes.py is unchanged (out of scope, shared with brokers)."""
import sys
import pathlib

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from ria_harness import KITCHEN, base_fields, confirm_card, prod  # noqa: E402


def test_a8_renter_card_says_has_kitchen():
    lc = prod("listings.listing_codes")
    broker_vi = lc.label("amenities", "kitchen", "vi")
    for lang in ("vi", "en"):
        body = confirm_card(lang, base_fields(want_amenities=["kitchen", "balcony"]))
        assert KITCHEN[lang] in body, (lang, body)
        assert lang != "vi" or broker_vi not in body, body          # «Bếp đầy đủ» is not what the renter said
        assert lc.label("amenities", "balcony", lang) in body, body  # other codes keep the shared label
    # the shared broker label is untouched (A8 must not edit listing_codes)
    assert broker_vi and broker_vi != KITCHEN["vi"], broker_vi
    # ru/zh/ko: a label is shown (translation comes later), never the raw code
    for lang in ("ru", "zh", "ko"):
        body = confirm_card(lang, base_fields(want_amenities=["kitchen"]))
        assert "kitchen" not in body, (lang, body)
