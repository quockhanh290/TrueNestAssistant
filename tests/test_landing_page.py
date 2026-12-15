"""Landing /gioi-thieu (29/11): route 200, bilingual, no external host, no hex colours, two closing buttons with right links, og/meta."""
import _layout  # reorg: topic dirs on sys.path
import os
import re
import unittest
from pathlib import Path
from unittest.mock import patch

from test_backend_hardening import HTTPCase

ROOT = Path(__file__).resolve().parents[1]
LANDING = [ROOT / "webapp" / "static" / "landing" / "landing.css", ROOT / "webapp" / "static" / "landing" / "landing.js",
           ROOT / "webapp" / "landing_template.html"]


class TestLandingPage(HTTPCase):
    def get(self, path="/gioi-thieu"):
        with patch.dict(os.environ, {"RENTER_BOT_USERNAME": "ember_test_bot"}), \
                patch("core.config.BOT_USERNAME", "daisy_test_bot"):
            return self.req("GET", path, auth=False)

    def test_route_returns_200_html(self):
        status, page = self.get()
        self.assertEqual(status, 200)
        self.assertIn("<!doctype html>", page.lower())
        self.assertIn("TrueNest · Kết nối môi giới và người thuê", page)

    def test_bilingual_and_meta(self):
        _, vi = self.get("/gioi-thieu?lang=vi")
        _, en = self.get("/gioi-thieu?lang=en")
        self.assertIn('<html lang="vi"', vi)
        self.assertIn('<html lang="en"', en)
        # BRAND 06/12: anh og theo ngon ngu (Khanh duyet ban tieng Anh)
        self.assertIn("/static/landing/og.jpg", vi)
        self.assertIn("/static/landing/og-en.jpg", en)
        for page in (vi, en):
            self.assertIn('name="description"', page)
            self.assertIn('property="og:image"', page)
        self.assertIn("TrueNest · Connecting agents and renters", en)

    def test_closing_cta_has_exactly_two_buttons_with_right_links(self):
        _, page = self.get()
        cta = page[page.index('id="cta"'):]
        cta = cta[:cta.index("</section>")]
        links = re.findall(r'<a [^>]*class="btn[^"]*"[^>]*href="([^"]+)"', cta) or re.findall(r'href="([^"]+)"', cta)
        self.assertEqual(links, ["https://t.me/ember_test_bot"])   # Khanh 14/12 tắt kho (KHOOFF): no /kho button by default

    def test_no_external_resources(self):
        _, page = self.get()
        # only outbound links are the bot buttons (t.me); nothing is loaded from another host
        for attr in re.findall(r'(?:src|href)="(https?://[^"]+)"', page):
            self.assertTrue(attr.startswith("https://t.me/"), attr)
        for f in LANDING:
            text = f.read_text(encoding="utf-8")
            self.assertNotRegex(text, r"https?://(?!t\.me/)", f.name)
            self.assertNotIn("googleapis", text)

    def test_no_hex_colours(self):
        for f in LANDING:
            self.assertNotRegex(f.read_text(encoding="utf-8"), r"#[0-9a-fA-F]{3,8}\b(?![-\w])" if f.suffix != ".html" else r"style=[^>]*#[0-9a-fA-F]{3,8}\b", f.name)

    def test_bot_button_left_out_when_username_missing(self):
        with patch.dict(os.environ, {"RENTER_BOT_USERNAME": ""}), patch("core.config.BOT_USERNAME", ""):
            status, page = self.req("GET", "/gioi-thieu", auth=False)
        self.assertEqual(status, 200)
        self.assertNotIn("{{", page)
        self.assertNotIn('/kho', page)   # Khanh 14/12 tắt kho (KHOOFF)

    def test_static_assets_served(self):
        for path in ("/static/landing/landing.css", "/static/landing/landing.js", "/static/landing/img/chat-b1.jpg", "/static/landing/og.jpg",
                     "/static/landing/og-en.jpg"):
            status, _ = self.req("GET", path, auth=False)
            self.assertEqual(status, 200, path)

    def test_demos_wired_and_valid(self):
        import json
        root = Path(__file__).resolve().parent.parent / "webapp"
        demos = json.loads((root / "static/landing/demos.json").read_text(encoding="utf-8"))
        tpl = (root / "landing_template.html").read_text(encoding="utf-8")
        used = re.findall(r'data-demo="(\w+)"', tpl)
        self.assertEqual(len(used), 19)  # 12 + m1-m5 (khop hai chieu, trung/cap nhat, diem, lien MG) them 01/12
        for d in used:
            steps = demos[d]["steps"]
            self.assertTrue(any(s["k"] == "msg" for s in steps) and (steps[-1]["k"] == "app" or d in ("b2", "b3", "b4", "v2", "e11e", "e13", "e13e", "e14", "e14e")), d)  # b2-b4: bot that khong co nut mo mini app, nen khong co buoc app
            for s in steps:
                if s["k"] == "app":
                    for suf in ("", "-toi") if s["dark"] else ("",):
                        self.assertTrue((root / "static/landing/img" / (s["img"] + suf + ".jpg")).exists(), s["img"])
        status, page = self.req("GET", "/gioi-thieu", auth=False)
        self.assertIn("/static/landing/demo.js", page)
        js = (root / "static/landing/demo.js").read_text(encoding="utf-8")
        self.assertIn("IntersectionObserver", js)
        self.assertIn("prefers-reduced-motion", js)
        self.assertNotRegex(js, r"https?://")

    def test_hand_built_screens_not_screenshots(self):
        """19 buoc app da co man dung tay (src/scr/map.json): demos.json khong duoc tro lai anh chup. Chay sai thu tu build (gen_demos* sau gen_screens) se do."""
        import json
        v4 = ROOT / "ui" / "mock-landing-2026-11-29" / "v4"
        mp = json.loads((v4 / "src/scr/map.json").read_text(encoding="utf-8"))
        demos = json.loads((ROOT / "webapp/static/landing/demos.json").read_text(encoding="utf-8"))
        n = 0
        for did, d in demos.items():
            for s in d["steps"]:
                if s["k"] == "app" and s["img"] in mp:
                    n += 1
                    # buoc co man rieng (gen_restructure: f3/f4, m5 xb-*) giu scr cua no; chi cam roi ve anh chup (khong co scr)
                    self.assertTrue(s.get("scr"), "%s: buoc app %s con la anh chup (chay build.py)" % (did, s["img"]))
        self.assertGreaterEqual(n, 19)


if __name__ == "__main__":
    unittest.main()
