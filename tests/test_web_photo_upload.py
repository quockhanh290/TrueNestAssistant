"""PHOTO2 contracts for the authenticated Mini App image upload."""
import http.client
import json
import threading
from io import BytesIO
from pathlib import Path

import pytest
from playwright.sync_api import sync_playwright
from core import config
import db
from media import photo_rules
from media import photos
from webapp import api, server


BROKER = 881901


def _db(monkeypatch, tmp_path):
    path = str(tmp_path / "photo2.db")
    monkeypatch.setenv("BOT_DB_PATH", path)
    monkeypatch.setattr(config, "DB_PATH", path)
    db.init_db(); db.get_or_create_broker(BROKER, "photo", "Photo Broker")


def _server(monkeypatch):
    monkeypatch.setattr(server, "validate_init_data", lambda value, token: {"id": BROKER} if value == "good" else None)
    srv = server.Server(("127.0.0.1", 0), server.Handler)
    thread = threading.Thread(target=srv.serve_forever, daemon=True); thread.start()
    return srv, thread


def _post(srv, data, content_type, auth="good"):
    c = http.client.HTTPConnection("127.0.0.1", srv.server_address[1], timeout=5)
    headers = {"Content-Type": content_type}
    if auth: headers["X-Telegram-Init-Data"] = auth
    c.request("POST", "/api/photos", data, headers)
    r = c.getresponse(); body = json.loads(r.read() or b"{}")
    c.close(); return r.status, body


def _jpeg():
    from PIL import Image
    out = BytesIO(); Image.new("RGB", (20, 20), "red").save(out, "JPEG")
    return out.getvalue()


def test_upload_rejects_bad_auth_and_non_image(monkeypatch, tmp_path):
    _db(monkeypatch, tmp_path); srv, thread = _server(monkeypatch)
    try:
        assert _post(srv, _jpeg(), "image/jpeg", auth="bad")[0] == 401
        assert _post(srv, b"not an image", "text/plain")[0] == 415
    finally:
        srv.shutdown(); srv.server_close(); thread.join(timeout=2)


def test_eleven_mb_is_refused_before_handler_reads_body(monkeypatch):
    """A counting rfile proves the size guard runs before any read()."""
    class Unreadable:
        called = False
        def read(self, _):
            self.called = True
            raise AssertionError("body must not be read")
    h = server.Handler.__new__(server.Handler)
    h.headers = {"Content-Type": "image/jpeg", "Content-Length": str(11 * 1024 * 1024)}
    h.rfile = Unreadable()
    h._auth = lambda _: BROKER
    got = {}
    h._json = lambda status, body: got.update(status=status, body=body)
    with pytest.raises(server.BadRequest) as exc:
        h._upload_photo({})
    assert exc.value.status == 413 and exc.value.payload == {"error": "too_large"}
    assert not h.rfile.called


def test_upload_jpeg_stores_local_and_returns_thumb(monkeypatch, tmp_path):
    _db(monkeypatch, tmp_path); monkeypatch.setenv("PHOTO_DIR", str(tmp_path / "media")); monkeypatch.setattr(photos, "R2_ENABLED", False)
    srv, thread = _server(monkeypatch)
    try:
        status, body = _post(srv, _jpeg(), "image/jpeg")
        assert status == 201 and body["url"].startswith("/media/")
        assert body["thumbnail_url"] == photos.thumb_url(body["url"])
    finally:
        srv.shutdown(); srv.server_close(); thread.join(timeout=2)


def test_create_requires_photo_and_edit_can_delete_all(monkeypatch, tmp_path):
    _db(monkeypatch, tmp_path)
    fields = {"price_vnd": 8_000_000, "district": "Hải Châu", "primary_phone": "0905123456",
              "bedrooms": 2, "bathrooms": 1, "property_type": "apartment", "furnishing": "full",
              "available_from": "2026-10-20", "min_lease_months": 1, "deposit_months": 1,
              "pet_policy": "ask"}
    body, status = api.create_listing(BROKER, {"fields": fields})
    assert (status, body["reason"], body["error_vi"]) == (400, "no_photo", photo_rules.REASON_MESSAGES["no_photo"])
    one = "/media/" + "a" * 32 + ".jpg"
    body, status = api.create_listing(BROKER, {"fields": dict(fields, photo_urls=[one])})
    assert status == 201
    lid = body["id"]
    many = ["/media/" + f"{n:032x}" + ".jpg" for n in range(21)]
    refused, status = api.create_listing(BROKER, {"fields": dict(fields, photo_urls=many)})
    assert (status, refused["reason"], refused["error_vi"]) == (400, "too_many", photo_rules.REASON_MESSAGES["too_many"])
    refused, status = api.update_listing(BROKER, lid, {"photo_urls": many})
    assert (status, refused["reason"]) == (400, "too_many")
    db.update_listing(lid, status="submitted")
    body, status = api.update_listing(BROKER, lid, {"photo_urls": []})
    assert status == 200 and db.get_listing(lid)["status"] == "submitted"


def _web_server(monkeypatch, tmp_path):
    _db(monkeypatch, tmp_path)
    monkeypatch.setattr(server, "DEV_MODE", True)
    srv = server.Server(("127.0.0.1", 0), server.Handler)
    thread = threading.Thread(target=srv.serve_forever, daemon=True); thread.start()
    return srv, thread, "http://127.0.0.1:%s" % srv.server_address[1]


def _save_disabled(page):
    return page.locator(".actionbar__btn--main").is_disabled()


def test_form_render_keeps_luu_disabled_empty_and_while_uploading(monkeypatch, tmp_path):
    srv, thread, base = _web_server(monkeypatch, tmp_path)
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            page = browser.new_page(viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True)
            page.goto(base + "/v2/listings/new?demo=1&broker_id=" + str(BROKER), wait_until="networkidle")
            assert _save_disabled(page)
            page.evaluate("""() => { window.__photoDone = null; TrueNestAPI.uploadPhoto = () => new Promise(resolve => { window.__photoDone = resolve; }); }""")
            page.locator(".tn-photo-picker__input").set_input_files({"name": "one.jpg", "mimeType": "image/jpeg", "buffer": _jpeg()})
            page.wait_for_function("document.querySelector('[data-photo-state]').dataset.photoState === 'uploading'")
            assert _save_disabled(page)
            page.evaluate("window.__photoDone({url:'/media/aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa.jpg',thumbnail_url:'/media/aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa.jpg.thumb.jpg'})")
            page.wait_for_function("document.querySelector('[data-photo-state]').dataset.photoState === 'ready'")
            assert not _save_disabled(page)
            browser.close()
    finally:
        srv.shutdown(); srv.server_close(); thread.join(timeout=2)


def test_no_fetch_outside_api2_js():
    root = Path("webapp/static/v2")
    offenders = [p.name for p in root.glob("*.js") if p.name != "api2.js" and "fetch(" in p.read_text(encoding="utf-8")]
    assert offenders == []


def test_listing_codes_late_then_failure_has_chips_and_retry(monkeypatch, tmp_path):
    """Forms must not freeze with empty code chips while catalog is in flight."""
    _db(monkeypatch, tmp_path)
    release = threading.Event()
    calls = []
    original = next(r for r in server.ROUTES if r.pattern == "/api/listing-codes")
    def delayed_or_fail(_):
        calls.append(1)
        if len(calls) == 1:
            release.wait(3)
            return original.fn(_)
        if len(calls) == 2:
            return {"error": "server_error"}, 500
        if len(calls) == 4:
            return {"error": "unauthorized"}, 401
        return original.fn(_)
    replacement = server.Route("GET", "/api/listing-codes", delayed_or_fail)
    monkeypatch.setattr(server, "ROUTES", [r for r in server.ROUTES if r.pattern != "/api/listing-codes"] + [replacement])
    monkeypatch.setattr(server, "DEV_MODE", True)
    srv = server.Server(("127.0.0.1", 0), server.Handler)
    thread = threading.Thread(target=srv.serve_forever, daemon=True); thread.start()
    base = "http://127.0.0.1:%s" % srv.server_address[1]
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            page = browser.new_page(viewport={"width": 390, "height": 844})
            page.goto(base + "/v2/listings/new?demo=1&broker_id=" + str(BROKER), wait_until="domcontentloaded")
            # The form renders 35–530 ms after DCL while ~25 JS files load; appearing within 2 s while codes wait 3 s proves it is not blocked on the catalog.
            page.locator(".tn-form").wait_for(timeout=2000)
            release.set()
            page.locator("[data-chips='property_type'] button").first.wait_for()
            assert page.locator("[data-chips='pet_policy'] button").count() > 0
            failed = browser.new_page(viewport={"width": 390, "height": 844})
            failed.goto(base + "/v2/clients/new?demo=1&broker_id=" + str(BROKER), wait_until="domcontentloaded")
            failed.locator("[data-retry]").wait_for()
            assert "Không tải được" in failed.locator(".tn-page").inner_text()
            failed.locator("[data-retry]").click()
            failed.locator("[data-chips='property_type'] button").first.wait_for()
            expired = browser.new_page(viewport={"width": 390, "height": 844})
            expired.goto(base + "/v2/clients/new?demo=1&broker_id=" + str(BROKER), wait_until="domcontentloaded")
            expired.locator(".tn-page").wait_for()
            assert "Phiên đã hết hạn" in expired.locator(".tn-page").inner_text()
            browser.close()
    finally:
        srv.shutdown(); srv.server_close(); thread.join(timeout=2)


def test_keyboard_viewport_keeps_focused_price_above_luu(monkeypatch, tmp_path):
    srv, thread, base = _web_server(monkeypatch, tmp_path)
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            page = browser.new_page(viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True)
            url = base + "/v2/listings/new?demo=1&broker_id=" + str(BROKER)
            page.goto(url, wait_until="networkidle")
            # Same signal platform.js consumes from Telegram when its keyboard
            # changes the usable stable viewport.
            page.set_viewport_size({"width": 390, "height": 470})
            page.evaluate("document.documentElement.style.setProperty('--tg-viewport-stable-height', '470px')")
            page.locator("input[name='price_vnd']").focus()
            page.wait_for_timeout(20)
            page.locator("input[name='price_vnd']").scroll_into_view_if_needed()
            # Owner decision 07/11: focus hides the bar only while the keyboard
            # has actually shrunk the visual viewport.
            assert page.locator(".actionbar").is_hidden()
            page.locator("input[name='price_vnd']").blur()
            page.wait_for_timeout(50)
            assert page.locator(".actionbar").is_visible()
            assert _save_disabled(page)
            browser.close()
    finally:
        srv.shutdown(); srv.server_close(); thread.join(timeout=2)
