"""Round WIRE-B contracts for the Mini App wiring (19/10/2026)."""
import http.client
import sqlite3
import threading
import time

from core import config
import db
import db.today as today
from db import vntime
from media import photo_rules
from media import photos
from webapp import api, server


BROKER = 719010


def _db(monkeypatch, tmp_path):
    path = str(tmp_path / "wire-b.db")
    monkeypatch.setenv("BOT_DB_PATH", path)
    monkeypatch.setattr(config, "DB_PATH", path)
    db.init_db()
    db.get_or_create_broker(BROKER, "wire", "Wire Broker")
    return path


def _media_get(port, path):
    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
    try:
        conn.request("GET", path)
        response = conn.getresponse()
        return response.status, response.read()
    finally:
        conn.close()


def test_media_serves_only_safe_thumbnail_names(tmp_path, monkeypatch):
    folder = tmp_path / "photos"
    folder.mkdir()
    name = "a" * 32 + ".jpg"
    (folder / (name + ".thumb.jpg")).write_bytes(b"thumbnail")
    monkeypatch.setenv("PHOTO_DIR", str(folder))
    srv = server.Server(("127.0.0.1", 0), server.Handler)
    thread = threading.Thread(target=srv.serve_forever, daemon=True)
    thread.start()
    try:
        assert _media_get(srv.server_address[1], "/media/" + name + ".thumb.jpg") == (200, b"thumbnail")
        assert _media_get(srv.server_address[1], "/media/..%2Fbroker_bot.db.thumb.jpg")[0] == 404
        assert _media_get(srv.server_address[1], "/media/not-a-photo.txt.thumb.jpg")[0] == 404
    finally:
        srv.shutdown()
        srv.server_close()
        thread.join(timeout=5)


def test_summary_exposes_local_thumbnail_but_not_data_url(monkeypatch, tmp_path):
    _db(monkeypatch, tmp_path)
    local = "/media/" + "b" * 32 + ".jpg"
    lid = db.create_listing(BROKER, status="submitted")
    db.update_listing(lid, photo_urls=[local, "data:image/jpeg;base64,AA"])

    summary = api.listing_summary(db.get_listing(lid))

    assert summary["photo_thumb_urls"] == [photos.thumb_url(local), None]


def test_web_photo_set_uses_shared_limit_and_last_delete_keeps_status(monkeypatch, tmp_path):
    _db(monkeypatch, tmp_path)
    lid = db.create_listing(BROKER, status="submitted")
    urls = ["/media/" + (f"{n:032x}") + ".jpg" for n in range(21)]

    body, status = api.update_listing(BROKER, lid, {"photo_urls": urls[:20]})
    assert status == 200, body
    refused, status = api.update_listing(BROKER, lid, {"photo_urls": urls})
    assert (status, refused["reason"], refused["error_vi"]) == (
        400, "too_many", photo_rules.REASON_MESSAGES["too_many"])
    body, status = api.update_listing(BROKER, lid, {"photo_urls": []})
    assert status == 200, body
    assert db.get_listing(lid)["status"] == "submitted"


def test_web_create_refuses_zero_photo_and_card_uses_photo_badge(monkeypatch, tmp_path):
    _db(monkeypatch, tmp_path)
    body, status = api.create_listing(BROKER, {"fields": {
        "price_vnd": 8_000_000, "district": "Hải Châu", "primary_phone": "0905123456",
        "bedrooms": 2, "bathrooms": 1, "property_type": "apartment", "furnishing": "full",
        "available_from": "2026-10-20", "min_lease_months": 1, "deposit_months": 1,
        "pet_policy": "ask",
    }})

    assert (status, body["reason"], body["error_vi"]) == (400, "no_photo", photo_rules.REASON_MESSAGES["no_photo"])
    sendable_without_photos = db.create_listing(BROKER, status="submitted")
    assert api.listing_summary(db.get_listing(sendable_without_photos))["photo_badge"] == "Nháp · thiếu ảnh"
    ui = open("webapp/static/v2/ui2.js", encoding="utf-8").read()
    assert "photo_badge" in ui
    assert "data-edit-field" in ui and "data-photo-link" not in ui.split('function listingRow')[1].split('function rowSkeleton')[0]  # MISSFIX 08/11: photo gap opens the form, not the bot link


def test_web_send_path_returns_photo_rule_refusal(monkeypatch, tmp_path):
    _db(monkeypatch, tmp_path)
    lid = db.create_listing(BROKER, status="submitted")
    import db.send_rules as send_rules
    refusal = {"kind": "no_photo", "text_vi": photo_rules.REASON_MESSAGES["no_photo"]}
    monkeypatch.setattr(send_rules, "send_refusal", lambda *_: refusal)

    body, status = api.create_share(BROKER, [lid])

    assert (status, body["error"], body["error_vi"]) == (400, "no_photo", refusal["text_vi"])


def test_today_api_returns_the_shared_today_items(monkeypatch, tmp_path):
    _db(monkeypatch, tmp_path)
    now = vntime.now().replace(hour=9, minute=0, second=0, microsecond=0)
    db.create_viewing(BROKER, client_name="Khách xem", scheduled_at=vntime.to_ts(now.replace(hour=10)))
    monkeypatch.setattr(vntime, "now", lambda: now)

    body, status = api.get_today(BROKER)

    assert status == 200
    assert body["today_items"] == today.today_items(BROKER)
    hub = open("webapp/static/v2/pages-hub.js", encoding="utf-8").read()
    assert "d.today_items" in hub and "icons[item.kind]" in hub


def test_cards_have_no_client_side_availability_fallback_and_use_thumb_fallback():
    ui = open("webapp/static/v2/ui2.js", encoding="utf-8").read()
    assert "listingAvailability" not in ui
    assert "firstEntry.thumbnail || first" in ui
    assert "data-full" in ui
