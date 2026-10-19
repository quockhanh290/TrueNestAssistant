"""Font self-hosting and immutable-cache gates for the v2 Mini App."""
import http.client
import re
import unittest
from pathlib import Path
from unittest.mock import patch

from test_backend_hardening import HTTPCase
import server
from webapp import share


ROOT = Path(__file__).resolve().parents[1]
V2 = ROOT / "webapp" / "static" / "v2"
FONTS = V2 / "fonts"
FONT_CACHE = "public, max-age=31536000, immutable"


def _font_urls(source):
    return re.findall(r"url\((/static/v2/fonts/[^)]+)\)", source)


class TestMiniAppFont(HTTPCase):
    def _get(self, path):
        conn = http.client.HTTPConnection("127.0.0.1", self.port)
        conn.request("GET", path)
        response = conn.getresponse()
        result = response.status, dict(response.getheaders()), response.read()
        conn.close()
        return result

    def test_font_faces_reference_existing_self_hosted_files(self):
        tokens = (V2 / "tokens.css").read_text(encoding="utf-8")
        urls = _font_urls(tokens)
        self.assertEqual(len(urls), 9)
        self.assertEqual(len(_font_urls(share.PAGE_CSS)), 9)
        for url in urls + _font_urls(share.PAGE_CSS):
            self.assertTrue((FONTS / url.rsplit("/", 1)[-1]).is_file(), url)
        self.assertTrue((FONTS / "OFL.txt").is_file())
        self.assertNotRegex(tokens, r"fonts\\.(?:googleapis|gstatic)\\.com")

    def test_webapp_never_uses_google_font_hosts(self):
        for path in (ROOT / "webapp").rglob("*"):
            if path.is_file() and path.suffix in {".py", ".css", ".js", ".html"}:
                self.assertNotRegex(path.read_text(encoding="utf-8"),
                                    r"fonts\\.(?:googleapis|gstatic)\\.com", str(path))

    def test_body_font_starts_with_be_vietnam_pro_and_keeps_fallback(self):
        tokens = (V2 / "tokens.css").read_text(encoding="utf-8")
        body = re.search(r"--f-body:([^;]+);", tokens).group(1)
        self.assertTrue(body.lstrip().startswith('"Be Vietnam Pro"'))
        self.assertIn("-apple-system", body)

    def test_font_response_is_immutable_but_other_static_is_not(self):
        status, headers, _ = self._get("/static/v2/fonts/be-vietnam-pro-400-vietnamese.woff2")
        self.assertEqual(status, 200)
        self.assertEqual(headers["Content-Type"], "font/woff2")
        self.assertEqual(headers["Cache-Control"], FONT_CACHE)
        status, headers, _ = self._get("/static/v2/app2.css")
        self.assertEqual(status, 200)
        self.assertNotIn("Cache-Control", headers)

    def test_share_page_has_be_vietnam_pro_font_family(self):
        self.assertIn('font-family:"Be Vietnam Pro"', share._page("Font", ""))

    def test_cache_header_test_turns_red_when_font_cache_is_dropped(self):
        with patch.object(server, "FONT_CACHE_CONTROL", ""):
            _, headers, _ = self._get("/static/v2/fonts/be-vietnam-pro-400-vietnamese.woff2")
            with self.assertRaises(AssertionError):
                self.assertEqual(headers["Cache-Control"], FONT_CACHE)
