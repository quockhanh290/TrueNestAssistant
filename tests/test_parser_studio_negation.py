from intake.parser import parse_listing


def test_listing_negated_studio_keeps_explicit_bedroom_count():
    vietnamese = parse_listing(
        "Căn hộ 1PN, không phải studio, 12tr/tháng, 0905123456"
    )
    english = parse_listing(
        "1 bedroom apartment, not a studio, $500 monthly, 0905123456"
    )

    assert vietnamese["fields"]["bedrooms"] == 1.0
    assert english["fields"]["bedrooms"] == 1.0


def test_listing_plain_studio_still_has_zero_bedrooms():
    parsed = parse_listing("Cho thuê studio, 7tr/tháng, 0905123456")

    assert parsed["fields"]["bedrooms"] == 0.0
