"""Font self-hosting and immutable-cache gates for the v2 Mini App."""
import http.client
import re
import unittest
from pathlib import Path
from unittest.mock import patch

from test_backend_hardening import HTTPCase
import server
from webapp import share
import share_html_helpers as H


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
        self.assertEqual(len(urls), 13)
        page_css = H.css_bundle(share._page("Font", ""))
        page_urls = H.font_urls(page_css)
        self.assertTrue(page_urls)
        for url in page_urls:
            self.assertTrue(url.startswith("/static/v2/fonts/"), url)
        for url in urls + page_urls:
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

    def test_number_and_mono_fonts_start_with_the_self_hosted_families(self):
        tokens = (V2 / "tokens.css").read_text(encoding="utf-8")
        number = re.search(r"--f-num:([^;]+);", tokens).group(1)
        mono = re.search(r"--f-mono:([^;]+);", tokens).group(1)
        self.assertTrue(number.lstrip().startswith('"Space Grotesk"'))
        self.assertIn('"Be Vietnam Pro"', number)
        self.assertTrue(mono.lstrip().startswith('"JetBrains Mono"'))
        self.assertIn("monospace", mono)

    def test_number_and_mono_elements_only_request_available_weights(self):
        tokens = (V2 / "tokens.css").read_text(encoding="utf-8")
        app = (V2 / "app2.css").read_text(encoding="utf-8")
        for token, expected in (("--t-score", "500"), ("--t-mono-sm", "500")):
            value = re.search(rf"{token}:([^;]+);", tokens).group(1)
            self.assertRegex(value, rf"^{expected} ")
        self.assertNotIn("--t-price:", tokens)
        self.assertRegex(app, r"\.tn-price\s*\{[^}]*font-size:\s*18px;[^}]*font-weight:\s*700")
        self.assertNotRegex(tokens, r"--t-(?:price|score|mono-sm):(?:400|600|800) ")
        self.assertNotRegex(app, r"font:\s*(?:400|500|600|800) [^;]*var\(--f-(?:num|mono)\)")

    def test_price_uses_number_font_at_its_available_weight(self):
        app = (V2 / "app2.css").read_text(encoding="utf-8")
        rule = re.search(r"\.tn-price\s*\{([^}]*)\}", app).group(1)
        self.assertRegex(rule, r"font-family:\s*var\(--f-num\)")
        self.assertRegex(rule, r"font-weight:\s*700")

    def test_number_and_viewing_time_use_number_font_at_its_available_weight(self):
        app = (V2 / "app2.css").read_text(encoding="utf-8")
        for selector in (".tn-num", ".tn-tm b"):
            rule = re.search(rf"{re.escape(selector)}\s*\{{([^}}]*)\}}", app).group(1)
            self.assertRegex(rule, r"font-family:\s*var\(--f-num\)", selector)
            self.assertRegex(rule, r"font-weight:\s*700", selector)

    def test_each_number_font_rule_uses_only_weight_700(self):
        app = (V2 / "app2.css").read_text(encoding="utf-8")
        for selectors, rule in re.findall(r"([^{}]+)\{([^{}]*)\}", app):
            if "var(--f-num)" not in rule:
                continue
            self.assertRegex(rule, r"(?:font-weight:\s*700|font:\s*700\b)", selectors)

    def test_jetbrains_mono_and_space_grotesk_ofl_notes_are_present(self):
        for filename, family in (("JetBrainsMono-OFL.txt", "JetBrains Mono"),
                                 ("SpaceGrotesk-OFL.txt", "Space Grotesk")):
            note = (FONTS / filename).read_text(encoding="utf-8")
            self.assertIn("SIL Open Font License", note)
            self.assertIn(family, note)

    def test_font_response_is_immutable_but_other_static_is_not(self):
        status, headers, _ = self._get("/static/v2/fonts/be-vietnam-pro-400-vietnamese.woff2")
        self.assertEqual(status, 200)
        self.assertEqual(headers["Content-Type"], "font/woff2")
        self.assertEqual(headers["Cache-Control"], FONT_CACHE)
        status, headers, _ = self._get("/static/v2/app2.css")
        self.assertEqual(status, 200)
        # FASTLOAD 07/11: unversioned CSS is revalidated (no-cache + ETag), never immutable.
        self.assertNotIn("immutable", headers.get("Cache-Control", ""))

    def test_share_page_has_be_vietnam_pro_font_family(self):
        families = {fam for fam, _ in H.font_faces(H.css_bundle(share._page("Font", "")))}
        # the 3-family set (adds JetBrains Mono) is checked by acceptance RENTERUI1
        self.assertIn("Be Vietnam Pro", families)

    def test_cache_header_test_turns_red_when_font_cache_is_dropped(self):
        with patch.object(server, "FONT_CACHE_CONTROL", ""):
            _, headers, _ = self._get("/static/v2/fonts/be-vietnam-pro-400-vietnamese.woff2")
            with self.assertRaises(AssertionError):
                self.assertEqual(headers["Cache-Control"], FONT_CACHE)
