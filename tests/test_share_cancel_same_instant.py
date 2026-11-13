"""Cancelled and boundary-expired public share links are never usable."""
from unittest.mock import patch

from core import config
import db
import db.share as share_db
from webapp import api, share as public_share


NOW = 1_700_000_000.0
BROKER = 991401


def _share(tmp_path, monkeypatch):
    """Create one isolated public share link, with a real temporary DB."""
    path = tmp_path / "share-cancel.sqlite"
    monkeypatch.setenv("BOT_DB_PATH", str(path))
    monkeypatch.setattr(config, "DB_PATH", str(path))
    db.init_db()
    db.get_or_create_broker(BROKER, "share-boundary", "Share Boundary")
    listing_id = db.create_listing(
        BROKER, status="submitted",
        parsed={"building_name": "Azura", "bedrooms": 2,
                "price_vnd": 15_000_000},
    )
    return share_db.create_share_page(BROKER, [listing_id]), listing_id


def test_cancelled_share_is_refused_in_the_same_clock_instant(tmp_path, monkeypatch):
    token, listing_id = _share(tmp_path, monkeypatch)
    with patch.object(share_db, "_now", return_value=NOW):
        assert share_db.cancel_share_page(token, BROKER)
        assert share_db.get_share_page(token, bump_view=False) is None
        _, status = public_share.render_share_page(token)
        assert status == 410
        booking, booking_status = public_share.handle_booking(
            token, {"listing_id": listing_id, "name": "Lan", "phone": "0901111111"})
        report, report_status = public_share.handle_report(
            token, {"listing_id": listing_id, "reason": "price_wrong"})

    assert (booking_status, booking["error"]) == (404, "invalid_token")
    assert (report_status, report["error"]) == (404, "invalid_token")


def test_share_expiring_exactly_now_is_inactive_everywhere(tmp_path, monkeypatch):
    token, _ = _share(tmp_path, monkeypatch)
    with patch.object(share_db, "_now", return_value=NOW):
        conn = db.connect()
        try:
            conn.execute("UPDATE share_pages SET expires_at = ? WHERE token = ?", (NOW, token))
            conn.commit()
        finally:
            conn.close()
        assert share_db.get_share_page(token, bump_view=False) is None
        with patch("time.time", return_value=NOW):
            summary, status = api.get_share(BROKER, token)

    assert status == 200
    assert summary["active"] is False
