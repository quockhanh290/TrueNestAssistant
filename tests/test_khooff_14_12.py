"""KHOOFF 14/12 (Khanh «Tắt»): the public stock /kho is OFF by default (staging and prod have no DB row) until Ember is
open to renters on their own. Off: /kho, /kho/<id>, /api/kho* show no home; /gioi-thieu has no button or link to /kho.
An admin turning RENTER_STOCK_ENABLED on in Quản trị brings it all back."""
import http.client
import importlib.util
import json
import os
import threading

import pytest

# KHOOFF: load the harness by file path (no sys.path edit, and no `import test_api`: that put kho_public/test_api.py in
# sys.modules and broke collecting acceptance/khoreview/test_api.py together with this file).
_spec = importlib.util.spec_from_file_location(
    "khooff_kho_public_harness",
    os.path.join(os.path.dirname(__file__), "acceptance", "kho_public", "kho_public_harness.py"))
_h = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_h)
A, B, add, db = _h.A, _h.B, _h.add, _h.db


class Web:
    def __init__(self):
        self.srv = server.Server(("127.0.0.1", 0), server.Handler)
        self.srv.daemon_threads = True
        self.port = self.srv.server_address[1]
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()

    def get(self, path):
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=20)
        try:
            conn.request("GET", path)
            res = conn.getresponse()
            raw = res.read().decode("utf-8", "replace")
            try:
                data = json.loads(raw)
            except ValueError:
                data = raw
            return res.status, data, {k.lower(): v for k, v in res.getheaders()}
        finally:
            conn.close()

    def close(self):
        self.srv.shutdown()
        self.srv.server_close()


import webapp.server as server  # noqa: E402
import kho_public  # noqa: E402
from core import config  # noqa: E402
from db import settings  # noqa: E402

ADMIN = 777


@pytest.fixture
def web(db, monkeypatch):
    monkeypatch.setattr(server, "BOT_TOKEN", "123:test")
    monkeypatch.setattr(server, "DEV_MODE", False)
    monkeypatch.setattr(kho_public, "DB_PATH", db)
    monkeypatch.setattr(config, "DB_PATH", db)
    monkeypatch.setattr(config, "is_admin", lambda actor: actor == ADMIN)
    monkeypatch.setenv("RENTER_BOT_USERNAME", "ember_test_bot")
    add(db, "h1", A, price_vnd=13_000_000, district="Hải Châu", bedrooms=2)
    add(db, "h2", B, price_vnd=8_000_000, district="Sơn Trà", bedrooms=1)
    settings._cache.clear()
    kho_public.reset()
    w = Web()
    yield w
    w.close()
    settings._cache.clear()
    kho_public.reset()


def _paths(web):
    status, data, _ = web.get("/api/kho")
    return status, data


def test_default_is_off_in_registry():
    assert settings.REGISTRY["RENTER_STOCK_ENABLED"].default is False


def test_default_no_db_row_shows_no_home(web):
    status, data = _paths(web)
    assert status == 404 and data["error"] == "not_open" and "h1" not in str(data)
    for path in ("/api/kho/market", "/api/kho/tg:aaaaaaaaaaaa"):
        status, data, _ = web.get(path)
        assert status == 404 and data["error"] == "not_open"
    for path in ("/kho", "/kho/tg:aaaaaaaaaaaa"):
        status, html, _ = web.get(path)
        assert status == 200 and "chưa mở" in html and "Hải Châu" not in html


def test_default_landing_has_no_kho_link(web):
    for lang in ("vi", "en"):
        status, html, _ = web.get("/gioi-thieu?lang=" + lang)
        assert status == 200 and "{{" not in html
        assert "/kho" not in html and "Xem kho tin" not in html
        assert "https://t.me/ember_test_bot" in html, "the Ember button stays"


def test_admin_turns_on_then_everything_is_back(web, db):
    settings.set("RENTER_STOCK_ENABLED", True, ADMIN, path=db)
    settings._cache.clear()
    kho_public.reset()
    status, data = _paths(web)
    assert status == 200 and "error" not in data
    status, html, _ = web.get("/gioi-thieu?lang=vi")
    assert 'href="/kho"' in html and "Xem kho tin TrueNest" in html
    status, html, _ = web.get("/kho")
    assert status == 200 and "chưa mở" not in html
    settings.set("RENTER_STOCK_ENABLED", False, ADMIN, path=db)
    settings._cache.clear()
    assert _paths(web)[0] == 404
