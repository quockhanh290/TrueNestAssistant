"""Public share availability uses the same canonical label as the Mini App."""
from datetime import date, timedelta

from core import config
import db
from listings.listing_codes import availability
from webapp import api, share


BROKER = 991302


def _parsed(available_from=None):
    parsed = {
        "district": "Sơn Trà", "property_type": "apartment",
        "bedrooms": 2, "price_vnd": 12_000_000,
    }
    if available_from is not None:
        parsed["available_from"] = available_from
    return parsed


def test_public_share_and_miniapp_use_the_canonical_availability_labels(tmp_path,
                                                                         monkeypatch):
    """Each label is rendered in its list card, detail row and comparison row."""
    monkeypatch.setattr(config, "DB_PATH", str(tmp_path / "share.sqlite"))
    db.init_db()
    db.get_or_create_broker(BROKER, "share-availability", "Share Availability")
    today = date.today()
    cases = [
        (_parsed((today + timedelta(days=1)).isoformat()), "submitted"),
        (_parsed(date(today.year + 1, 1, 15).isoformat()), "submitted"),
        (_parsed((today - timedelta(days=1)).isoformat()), "submitted"),
        (_parsed(), "uncertain"),
    ]
    ids = [db.create_listing(BROKER, parsed=parsed, status=status)
           for parsed, status in cases]
    token = db.create_share_page(BROKER, ids)
    html, status = share.render_share_page(token)

    assert status == 200
    labels = [availability(parsed, listing_status)["label"] for parsed, listing_status in cases]
    for listing_id, expected in zip(ids, labels):
        row = db.get_listing(listing_id)
        assert api.listing_summary(row)["availability"]["label"] == expected
        # Each listing shows its label in three places: list card, detail row, comparison cell.
        # Two listings may share one label (tomorrow and yesterday are both "Trống ngay"),
        # so the page holds 3 occurrences per listing carrying that label, not 3 per label.
        assert html.count(expected) == 3 * labels.count(expected)
