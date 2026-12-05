"""LANDINGPRICE (05/12/2026): GET /api/public/pricing for the static landing, and the landing's markers.

Run:  python -m pytest tests/test_landingprice.py --timeout=120 -q
"""
import _layout  # noqa: F401  reorg: topic dirs on sys.path
import http.client
import json
from pathlib import Path
from unittest.mock import patch

from test_backend_hardening import HTTPCase

from core import config
from db import settings

ROOT = Path(__file__).resolve().parents[1]
WEB = ROOT / "ui" / "mock-landing-2026-11-29" / "v8" / "web"
ADMIN = 999001


def _set(key, value):
    with patch.object(config, "ADMIN_TELEGRAM_ID", ADMIN):
        settings.set(key, value, ADMIN)


class TestPublicPricing(HTTPCase):
    def get(self, origin=None, method="GET"):
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=15)
        try:
            headers = {"Origin": origin} if origin else {}
            conn.request(method, "/api/public/pricing", headers=headers)
            r = conn.getresponse()
            body = r.read().decode()
            return r.status, {k.lower(): v for k, v in r.getheaders()}, body
        finally:
            conn.close()

    def test_returns_price_and_trial_days_after_a_change(self):
        _set("PREMIUM_PRICE_VND", 199000)
        _set("PERSONAL_TRIAL_DAYS", 7)
        status, headers, body = self.get()
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(body), {"premium_price_vnd": 199000, "trial_days": 7})
        self.assertEqual(headers["cache-control"], "public, max-age=300")

    def test_cors_only_for_landing_origins(self):
        for origin in ("https://truenest.vn", "https://www.truenest.vn"):
            _, headers, _ = self.get(origin)
            self.assertEqual(headers.get("access-control-allow-origin"), origin)
        for origin in ("https://evil.example", "http://truenest.vn", "https://truenest.vn.evil.example", None):
            _, headers, _ = self.get(origin)
            self.assertNotIn("access-control-allow-origin", headers, origin)

    def test_preflight_has_no_wildcard(self):
        _, headers, _ = self.get("https://truenest.vn", method="OPTIONS")
        self.assertEqual(headers.get("access-control-allow-origin"), "https://truenest.vn")
        _, headers, _ = self.get("https://evil.example", method="OPTIONS")
        self.assertNotIn("access-control-allow-origin", headers)

    def test_no_other_key_leaks(self):
        _set("PAYMENT_BANK", "Vietcombank 0123456789 SECRET")
        _, _, body = self.get()
        self.assertEqual(set(json.loads(body)), {"premium_price_vnd", "trial_days"})
        self.assertNotIn("SECRET", body)


class TestLandingMarkers:
    def _read(self, name):
        return (WEB / name).read_text(encoding="utf-8")

    def test_index_and_faq_have_markers_and_load_script(self):
        for name in ("index.html", "TrueNest-hoi-dap.html"):
            html = self._read(name)
            assert 'data-price="premium"' in html, name
            assert 'data-price="trial-days"' in html, name
            assert '<script src="price.js" defer></script>' in html, name

    def test_terms_page_stays_static(self):
        html = self._read("TrueNest-dieu-khoan.html")
        assert "data-price" not in html and "price.js" not in html

    def test_script_has_one_base_constant_and_timeout(self):
        js = self._read("price.js")
        code = "\n".join(l for l in js.splitlines() if not l.strip().startswith(("//", "/*")))
        assert code.count("https://") == 1 and "var API_BASE = 'https://staging.truenest.vn'" in js
        assert "TIMEOUT_MS = 3000" in js
        assert "/api/public/pricing" in js
