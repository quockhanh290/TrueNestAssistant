"""BRAND 06/12: logo Rc (Khanh chot) - bo tep thuong hieu dung kich thuoc, favicon + og co mat o landing va /gioi-thieu, /m/, /kho.

Kiem tep that trong repo (webapp/static/brand, ban landing dung tu landing/ - LANDING4 06/12) va HTML that cua may chu, khong kiem chuoi tu dung lai.
"""
import _layout  # noqa: F401  reorg: topic dirs on sys.path
import os
import re
import unittest
from pathlib import Path
from unittest.mock import patch

from PIL import Image

from test_backend_hardening import HTTPCase

ROOT = Path(__file__).resolve().parents[1]
BRAND = ROOT / "webapp" / "static" / "brand"
SIZES = {"apple-touch-icon.png": (180, 180), "icon-192.png": (192, 192), "icon-512.png": (512, 512),
         "telegram-group-640.png": (640, 640), "og-landing.jpg": (1200, 630), "og-landing-en.jpg": (1200, 630)}


class TestBrandFiles(unittest.TestCase):
    def test_raster_sizes(self):
        for name, size in SIZES.items():
            with Image.open(BRAND / name) as im:
                self.assertEqual(im.size, size, name)

    def test_favicon_ico_has_16_32_48(self):
        with Image.open(BRAND / "favicon.ico") as im:
            self.assertEqual(sorted(im.info["sizes"]), [(16, 16), (32, 32), (48, 48)])

    def test_server_og_image_is_the_new_landing_image(self):
        # /gioi-thieu, /m/, /kho doc anh og o duong dan cu; phai trung tep moi xuat
        self.assertEqual((ROOT / "webapp" / "static" / "landing" / "og.jpg").read_bytes(), (BRAND / "og-landing.jpg").read_bytes())
        self.assertEqual((ROOT / "webapp" / "static" / "landing" / "og-en.jpg").read_bytes(), (BRAND / "og-landing-en.jpg").read_bytes())
        self.assertNotEqual((BRAND / "og-landing.jpg").read_bytes(), (BRAND / "og-landing-en.jpg").read_bytes())

    def test_svgs_are_standalone_and_small_mark_has_two_nest_strokes(self):
        for name in ("truenest-mark.svg", "truenest-mark-small.svg", "favicon.svg", "truenest-lockup.svg", "truenest-lockup-dark.svg"):
            text = (BRAND / name).read_text(encoding="utf-8")
            self.assertIn('xmlns="http://www.w3.org/2000/svg"', text, name)
            self.assertNotIn("{fg}", text, name)
        # Khanh chot lai 06/12: ca hai ban mai + 3 net to cung hinh; ban lon mo 100/70/45 %, ban co nho (<= 32 px) mo 100/82/64 %
        big = (BRAND / "truenest-mark.svg").read_text(encoding="utf-8")
        small = (BRAND / "truenest-mark-small.svg").read_text(encoding="utf-8")
        self.assertEqual(big.count("<path"), 4)
        self.assertEqual(small.count("<path"), 4)
        self.assertEqual(re.findall(r'opacity="([\d.]+)"', big), ["0.7", "0.45"])
        self.assertEqual(re.findall(r'opacity="([\d.]+)"', small), ["0.82", "0.64"])
        self.assertEqual(re.sub(r' opacity="[\d.]+"', "", big), re.sub(r' opacity="[\d.]+"', "", small))   # cung hinh
        self.assertIn('stroke-width="5.5"', big)
        self.assertEqual(big.count('stroke-width="4.5"'), 3)
        self.assertEqual((BRAND / "favicon.svg").read_text(encoding="utf-8"), (BRAND / "truenest-mark-small.svg").read_text(encoding="utf-8"))


class TestLandingDeployFiles(unittest.TestCase):
    """LANDING4 06/12: the landing is built from landing/ (one shared head + header); check a fresh build."""

    @classmethod
    def setUpClass(cls):
        import sys
        import tempfile
        sys.path.insert(0, str(ROOT / "landing"))
        import build as landing_build
        cls._tmp = tempfile.TemporaryDirectory()
        cls.web = Path(cls._tmp.name) / "dist"
        landing_build.build(cls.web, "staging")

    @classmethod
    def tearDownClass(cls):
        cls._tmp.cleanup()

    def test_index_head_has_favicon_and_og(self):
        page = (self.web / "index.html").read_text(encoding="utf-8")
        head = page[:page.index("</head>")]
        for tag in ('rel="icon" href="/favicon.ico"', 'rel="apple-touch-icon" href="/apple-touch-icon.png"',
                    'property="og:image" content="https://truenest.vn/og-landing.jpg"', 'property="og:title"',
                    'property="og:description"', 'name="twitter:card" content="summary_large_image"'):
            self.assertIn(tag, head)
        for name in ("favicon.ico", "favicon.svg", "apple-touch-icon.png", "og-landing.jpg", "og-landing-en.jpg"):
            self.assertEqual((self.web / name).read_bytes(), (BRAND / name).read_bytes(), name)

    def test_logo_in_every_header_and_group_gate_scripts_kept(self):
        for name, n in (("index.html", 2), ("TrueNest-dieu-khoan.html", 1), ("TrueNest-hoi-dap.html", 1)):
            page = (self.web / name).read_text(encoding="utf-8")
            self.assertEqual(len(re.findall(r'<a class="brand"[^>]*><svg class="bm"', page)), n, name)
            self.assertIn('rel="icon"', page[:page.index("</head>")], name)
            if name == "index.html":
                self.assertIn("data-gg-join", page, name)  # vá logo khong duoc lam mat cong nhom (GROUPGATE)

    def test_inline_svg_favicon_href_is_not_cut_by_a_quote(self):
        # 06/12: dau " khong ma hoa trong data URI lam dut thuoc tinh href -> trinh duyet nhan favicon hong
        for name in ("index.html", "TrueNest-dieu-khoan.html", "TrueNest-hoi-dap.html"):
            page = (self.web / name).read_text(encoding="utf-8")
            href = re.search(r'<link rel="icon" type="image/svg\+xml" href="(data:[^"]*)"', page).group(1)
            self.assertTrue(href.endswith("%3C/svg%3E"), name)

    def test_logo_colours_only_through_tokens(self):
        for name in ("index.html", "TrueNest-dieu-khoan.html", "TrueNest-hoi-dap.html"):
            page = (self.web / name).read_text(encoding="utf-8")
            for svg in re.findall(r'<svg class="bm".*?</svg>', page):
                self.assertNotRegex(svg, r"#[0-9a-fA-F]{3,6}\b")
        self.assertRegex((self.web / "site.css").read_text(encoding="utf-8"), r"\.bm-bg\{fill:var\(--b-")


class TestServerPages(HTTPCase):
    def _get(self, path):
        # T2RED8 15/12: KHOOFF (Khanh 14/12) turned the public stock off by default, so /kho is only a notice page; these
        # tests are about the /kho page itself and run with the switch on (same as tests/acceptance/kho/conftest.py).
        import dataclasses
        from db import settings
        on = {"RENTER_STOCK_ENABLED": dataclasses.replace(settings.REGISTRY["RENTER_STOCK_ENABLED"], default=True)}
        settings._cache.clear()
        try:
            with patch.dict(settings.REGISTRY, on), patch.dict(os.environ, {"RENTER_BOT_USERNAME": "ember_test_bot"}), patch("core.config.BOT_USERNAME", "daisy_test_bot"):
                return self.req("GET", path, auth=False)
        finally:
            settings._cache.clear()

    def test_gioi_thieu_and_kho_have_favicon(self):
        for path in ("/gioi-thieu", "/kho"):
            status, page = self._get(path)
            self.assertEqual(status, 200, path)
            self.assertIn('href="/static/brand/favicon.ico"', page, path)
            self.assertIn('href="/static/brand/apple-touch-icon.png"', page, path)

    def test_gioi_thieu_og_image_follows_language(self):
        with patch("core.config.WEBAPP_URL", "https://app.example"):
            _, vi = self._get("/gioi-thieu?lang=vi")
            _, en = self._get("/gioi-thieu?lang=en")
        self.assertIn('property="og:image" content="https://app.example/static/landing/og.jpg"', vi)
        self.assertIn('property="og:image" content="https://app.example/static/landing/og-en.jpg"', en)

    def test_kho_og_uses_landing_image(self):
        with patch("db.send_rules.public_base_url", return_value="https://app.example"):
            status, page = self._get("/kho")
        self.assertEqual(status, 200)
        self.assertIn('<meta property="og:image" content="https://app.example/static/landing/og.jpg">', page)


class TestBrokerPageOgFallback(unittest.TestCase):
    def test_no_listing_photo_falls_back_to_landing_image(self):
        import broker_page
        page = {"og_description": "", "og_image_listing_id": None, "cover_url": ""}
        with patch("db.send_rules.public_base_url", return_value="https://app.example"):
            html = broker_page._og(page, {"display_name": "Lan"}, [], [], "vi")
        self.assertIn('content="https://app.example/static/landing/og.jpg"', html)

    def test_listing_photo_still_wins(self):
        import broker_page
        page = {"og_description": "", "og_image_listing_id": "L1", "cover_url": ""}
        items = [{"id": "L1", "photos": ["/media/p1.jpg"], "area": "", "ptype": "", "price": 0}]
        with patch("db.send_rules.public_base_url", return_value="https://app.example"):
            html = broker_page._og(page, {"display_name": "Lan"}, items, [], "vi")
        self.assertIn('content="https://app.example/media/p1.jpg"', html)
        self.assertNotIn("og.jpg", html)


if __name__ == "__main__":
    unittest.main()
