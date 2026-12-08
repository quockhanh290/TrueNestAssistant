"""SMALL-SHARE: rented listings, R7 validation/rate limits, and R10 thumbs."""
import datetime as dt

from core import config
import db
from db import vntime
from webapp import share


BROKER = 992610


def _setup(monkeypatch, tmp_path, status="submitted"):
    monkeypatch.setattr(config, "DB_PATH", str(tmp_path / "share.sqlite"))
    db.init_db()
    db.get_or_create_broker(BROKER, "small-share", "Small Share")
    lid = db.create_listing(BROKER, status=status, parsed={
        "building_name": "Rented/Azura", "district": "Sơn Trà",
        "bedrooms": 2, "price_vnd": 12_000_000,
    })
    token = db.create_share_page(BROKER, [lid])
    with share._rate_lock:
        share._rate_hits.clear()
        share._invalid_rate_hits.clear()
    return token, lid


def test_rented_listing_stays_public_without_booking_form(monkeypatch, tmp_path):
    token, _ = _setup(monkeypatch, tmp_path, status="rented")
    page, status = share.render_share_page(token)
    assert status == 200  # Decision 26/10: an all-rented page is not 410.
    assert "Đã cho thuê" in page  # webapp/share.py:_status_pill
    assert 'name="phone"' not in page  # no booking form on a rented listing.


def test_english_rented_copy_and_booking_error_use_page_language(monkeypatch, tmp_path):
    token, _ = _setup(monkeypatch, tmp_path, status="rented")
    page, status = share.render_share_page(token, requested_lang="en")
    assert status == 200
    assert "Already rented" in page  # webapp/share_text.py:rented_status
    assert "Contact the agent for another suitable home." in page  # webapp/share_text.py:rented_note
    assert "Đã cho thuê" not in page
    body, status = share.handle_booking(token, {
        "name": "", "phone": "0901234567", "lang": "en", "consent": True})
    assert (status, body["field"], body["message"]) == (
        400, "name", "Please enter your name.")  # webapp/share_text.py:err_name


def test_invalid_fields_are_named_and_do_not_consume_valid_limit(monkeypatch, tmp_path):
    token, lid = _setup(monkeypatch, tmp_path)
    bad_name, code = share._handle_booking_raw(token, {"name": "", "phone": "0901234567", "consent": True})
    assert (code, bad_name["field"]) == (400, "name")  # POST contract: field is the form control.
    bad_phone, code = share._handle_booking_raw(token, {"name": "Lan", "phone": "123", "consent": True})
    assert (code, bad_phone["field"]) == (400, "phone")
    bad_date, code = share._handle_booking_raw(token, {"name": "Lan", "phone": "0901234567", "preferred_date": "2026-02-30", "band": "morning", "contact_channel": "call", "consent": True})
    # UX-FIX2 §2: bắt chọn buổi (ngày sai nay bị luật ngày+buổi bắt: field là band, error invalid_date).
    assert (code, bad_date["field"], bad_date["error"]) == (400, "band", "invalid_date")
    no_band, code = share._handle_booking_raw(token, {"name": "Lan", "phone": "0901234567", "preferred_date": (vntime.today() + dt.timedelta(days=1)).isoformat(), "contact_channel": "call", "consent": True})
    assert (code, no_band["field"], no_band["error"]) == (400, "band", "band_required")

    valid = {"name": "Lan", "phone": "0901234567", "listing_id": lid,
             "preferred_date": (vntime.today() + dt.timedelta(days=1)).isoformat(), "band": "morning",
             "contact_channel": "call", "consent": True}
    assert [share._handle_booking_raw(token, valid)[1] for _ in range(3)] == [200, 200, 200]
    assert share._handle_booking_raw(token, valid)[1] == 429  # R7: 3 valid sends / 10 minutes.


def test_thumbnail_url_falls_back_for_legacy_photo():
    original = "/media/0123456789abcdef0123456789abcdef.jpg"
    assert share.photos_module_thumb_url(original).endswith(".thumb.jpg")
    assert share.photos_module_thumb_url("https://images.example/x.jpg") == "https://images.example/x.jpg"
