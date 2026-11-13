"""W3 intake2: safe area inference, date parity, and one-shot submission."""
import datetime as dt
import os
import tempfile
from unittest.mock import patch

import pytest
from core import config
import db
from geo import locations
from intake import parser
from listings import write_core
from db import listing_rules


def test_area_reader_fills_unique_sources_and_refuses_ambiguous_road():
    # locations.py: legacy locations.json is the measured street catalogue.
    assert locations.guess_area("Căn hộ đường Ông Ích Khiêm") == {
        "district": "Hải Châu", "ward": None}
    assert locations.guess_area("Căn hộ đường Nguyễn Tất Thành") == {
        "district": None, "ward": None}
    # parser.py: parse_listing consumes the same domain area reader.
    parsed = parser.parse_listing("Căn hộ Danang Golden Bay, 2PN", photo_count=1)
    assert parsed["fields"]["district"] == "Sơn Trà"


@pytest.mark.parametrize("text, iso", [
    ("đầu tháng 11", "2026-11-01"),
    ("ngay", "2026-10-26"),
    ("15/11", "2026-11-15"),
])
def test_free_dates_are_normalized_by_the_shared_domain_reader(text, iso):
    today = dt.date(2026, 10, 26)
    # db/listing_rules.py: normalize_available_from is the bot/web domain boundary.
    assert listing_rules.normalize_available_from(text, today=today) == iso
    # parser.py: free-text bot input reaches the same normalized ISO value.
    avail, _ = parser.parse_availability(text)
    parsed = listing_rules.normalize_available_from(
        "now" if avail == "available" else avail.removeprefix("from "),
        today=today)
    assert parsed == iso


def test_one_save_creates_one_listing_match_outbox_row():
    path = os.path.join(tempfile.mkdtemp(), "w3_intake.sqlite")
    with patch.object(config, "DB_PATH", path):
        db.init_db()
        broker_id = 880002
        db.get_or_create_broker(broker_id, "w3", "W3")
        fields = {
            "price_vnd": 12_000_000, "primary_phone": "0905123456",
            "district": "Hải Châu", "bedrooms": 2, "bathrooms": 1,
            "property_type": "apartment", "furnishing": "full",
            "available_from": "2026-11-15", "min_lease_months": 1,
            "deposit_months": 1, "pet_policy": "ask",
        }
        first = write_core.submit_listing(broker_id, parsed=fields,
                                          photos=["w3-photo"],
                                          source="webapp", duplicate_action="new")
        second = write_core.submit_listing(broker_id, first["listing_id"],
                                           source="webapp", duplicate_action="new")
        rows = db.pop_unsent_notifications()
        # write_core.py: submitted guard makes repeated finalisation a no-op.
        assert second["kind"] == "already_submitted"
        # write_core.py: queue_notification calls at the single submit boundary.
        assert [row["ntype"] for row in rows].count("listing_match") == 1
        assert [row["ntype"] for row in rows].count("referral_check") == 1
