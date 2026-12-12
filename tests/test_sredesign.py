"""SREDESIGN 07/12: the public page /s/<token> redrawn after the approved mock (detail D, many-homes C).

Rules locked here (not looks): the contact button rule (0 / 1 / >1 ways), every way keeps data-contact so the click is logged,
the dated chip, the count box hidden when the link never expires, the 4-cell spec bar, and no hex colour outside tokens.css.
"""
import os
import re
import shutil
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "webapp"))

import test_flows  # noqa: E402,F401  (keeps config.DB_PATH import order)

from core import config  # noqa: E402
import db  # noqa: E402
from db import renter as renter_db  # noqa: E402
import share  # noqa: E402

BROKER = 991907
PHONE = "0905 123 456"


class SRedesignCase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="tn_sredesign_")
        self.db_patch = patch.object(config, "DB_PATH", os.path.join(self.tmp, "test.db"))
        self.db_patch.start()
        db.init_db()
        renter_db.migrate()
        share._rate_hits.clear()
        self.lid = self._listing("Azura", 15_500_000, bedrooms=2, bathrooms=2, area_m2=72, furnishing="full")

    def tearDown(self):
        self.db_patch.stop()
        shutil.rmtree(self.tmp, ignore_errors=True)

    def _broker(self, phone=PHONE, zalo="", username="nam_broker"):
        db.get_or_create_broker(BROKER, username or "x", "Broker")
        db.update_broker(BROKER, display_name="Trần Hoàng Nam", phone=phone, zalo=zalo, username=username or "")

    def _listing(self, name, price, **parsed):
        p = {"district": "Sơn Trà", "building_name": name, "price_vnd": price, "property_type": "apartment"}
        p.update(parsed)
        lid = db.create_listing(BROKER if db.get_broker(BROKER) else self._mk(), raw_text=name, status="submitted", parsed=p)
        db.update_listing(lid, photo_urls=[f"/media/{lid}-{i}.jpg" for i in range(3)])
        return lid

    def _mk(self):
        self._broker()
        return BROKER

    def _page(self, ids=None, client=None):
        token = db.create_share_page(BROKER, ids or [self.lid], client_id=client)
        html, status = share.render_share_page(token)
        self.assertEqual(status, 200)
        return token, html

    @staticmethod
    def _card(html):
        return re.search(r'<section class="s2-broker".*?</section>', html, re.S).group(0)

    # ---- contact button rule -------------------------------------------------------------------------------
    def test_many_ways_one_contact_button_opens_a_sheet_listing_each_way(self):
        self._broker(zalo="0905123456")                       # phone + Zalo + Telegram (username)
        _, html = self._page()
        card = self._card(html)
        self.assertEqual(card.count("data-sheet-open"), 1)
        sheet = re.search(r'<div class="s2-sheet".*?</div>\s*</section>|<div class="s2-sheet".*', card, re.S).group(0)
        for ch in ("phone", "telegram", "zalo"):
            self.assertIn(f'data-contact="{ch}"', sheet, ch)
        self.assertIn('href="tel:0905123456"', sheet)
        self.assertIn(PHONE, sheet)                           # «Gọi <số>»
        self.assertNotIn('class="s2-rb" data-contact', card)  # the round button itself is not a way

    def test_one_way_is_a_direct_round_button(self):
        self._broker(username=None)                           # phone only
        _, html = self._page()
        card = self._card(html)
        self.assertNotIn("data-sheet", card)
        self.assertEqual(card.count('class="s2-rb"'), 1)
        self.assertIn('class="s2-rb" data-contact="phone" data-action="call" href="tel:0905123456"', card)
        self._broker(phone="", username="nam_broker")         # Telegram only
        _, html = self._page()
        card = self._card(html)
        self.assertNotIn("data-sheet", card)
        self.assertIn('data-contact="telegram"', card)
        self.assertIn("https://t.me/nam_broker", card)

    def test_no_way_phonegate_shows_only_the_name(self):
        self._broker(zalo="0905123456")
        client = db.create_client(BROKER, name="Khách TN", phone="0911222333", client_source="renter_bot")
        _, html = self._page(client=client)
        card = self._card(html)
        self.assertIn("Trần Hoàng Nam", card)
        for leak in ("s2-rb", "data-sheet", "tel:", "zalo.me", "t.me/", "0905"):
            self.assertNotIn(leak, card)
        self.assertNotIn('href="tel:', html)
        self.assertNotIn("data-contact=\"", html)

    def test_every_tap_is_still_logged(self):
        self._broker(zalo="0905123456")
        token, _ = self._page()
        for ch in ("phone", "telegram", "zalo"):
            body, status = share.handle_contact_click(token, {"channel": ch}, "1.2.3.4")
            self.assertEqual(status, 200, ch)
        from db import broker_contacts
        self.assertGreaterEqual(sum(broker_contacts.click_counts(BROKER).values()), 3)

    # ---- chip, count box, spec bar --------------------------------------------------------------------------
    def test_dated_chip_and_plain_chip(self):
        self._broker()
        future = self._listing("The Monarchy", 9_500_000, bedrooms=1, available_from="2099-12-15")
        _, html = self._page([future])
        self.assertIn('data-avail="dated"', html)
        self.assertRegex(html, r'chip chip--open" data-status="open" data-avail="dated">Từ 15/12/2099<')
        _, html = self._page([self.lid])
        self.assertNotIn('data-avail="dated"', html)
        self.assertIn(">Còn trống<", html)

    def test_many_homes_count_box_only_when_the_link_expires(self):
        self._broker()
        other = self._listing("Sang", 18_000_000, bedrooms=3)
        token, html = self._page([self.lid, other])
        self.assertIn('class="s2-mb__cnt" data-expires', html)
        self.assertIn("ngày còn lại", html)
        self.assertNotIn("còn 30 ngày", html)                  # the old chip is gone
        with db.connect() as conn:
            conn.execute("UPDATE share_pages SET expires_at=0 WHERE token=?", (token,))
            conn.commit()
        html, status = share.render_share_page(token)
        self.assertEqual(status, 200)
        self.assertNotIn("s2-mb__cnt", html)
        self.assertNotIn("ngày còn lại", html)

    def test_detail_spec_bar_always_has_four_cells(self):
        self._broker()
        bare = self._listing("Trống thông số", 12_000_000)
        _, html = self._page([bare])
        bar = re.search(r'<section class="s2-specs">.*?</section>', html, re.S).group(0)
        self.assertEqual(bar.count('<div class="spec">'), 4)
        self.assertEqual(bar.count('spec__v">-</span>'), 4)

    def test_price_has_vnd_mark_and_head_has_logo_favicon(self):
        self._broker()
        _, html = self._page()
        self.assertIn('<i class="cur">VND</i>15,5', html)
        self.assertIn("truenest-mark-small.svg", html)
        self.assertIn("truenest-mark-small-dark.svg", html)
        self.assertIn("/static/brand/favicon.svg", html)
        self.assertIn("Kết nối môi giới và người thuê tại Đà Nẵng", html)

    # ---- SWIDE 07/12: wide (>= 900px) layout of the new page ---------------------------------------------------
    def _wide_page(self, pw, ids, width=1024, height=800):
        token, html = self._page(ids)
        url = "http://wide.test/s/" + token
        static = os.path.join(ROOT, "webapp", "static")
        browser = pw.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": width, "height": height})

        def route(r):
            u = r.request.url
            if u == url:
                return r.fulfill(status=200, content_type="text/html; charset=utf-8", body=html)
            if u.startswith("http://wide.test/static/"):
                f = os.path.join(static, u.split("/static/", 1)[1].split("?")[0])
                if os.path.isfile(f):
                    return r.fulfill(path=f)
            return r.abort()
        page.route("**/*", route)
        page.goto(url)
        return browser, page

    def test_wide_many_homes_compare_button_shares_the_list_column(self):
        from playwright.sync_api import sync_playwright
        self._broker()
        other = self._listing("Sang", 18_000_000, bedrooms=3)
        with sync_playwright() as pw:
            browser, page = self._wide_page(pw, [self.lid, other])
            try:
                box = lambda sel: page.locator(sel).first.bounding_box()
                rows, btn = box(".s2-rows"), box(".cmpbtn")
                self.assertLessEqual(rows["width"], 720)
                self.assertAlmostEqual(btn["x"], rows["x"], delta=24)
                self.assertLessEqual(btn["x"] + btn["width"], rows["x"] + rows["width"] + 24)
            finally:
                browser.close()

    def test_no_bottom_bar_at_390_or_1024_the_form_is_the_only_booking_way(self):
        """SNOBAR 07/12 (Khanh: "Sao có 2 nút vậy? Vậy bỏ nút ở đáy đi"): no pinned «Đặt lịch xem» bar at any width."""
        from playwright.sync_api import sync_playwright
        self._broker()
        with sync_playwright() as pw:
            for w, hgt in ((1024, 800), (390, 844)):
                browser, page = self._wide_page(pw, [self.lid], width=w, height=hgt)
                try:
                    # M-MAUD 11/12: no in-page form; the one «Đặt lịch xem» button (data-bar-book) opens the shared confirm step.
                    self.assertEqual(page.locator('[data-form="book"]').count(), 0, w)
                    self.assertTrue(page.locator("[data-bar-book]").is_visible(), w)
                    self.assertEqual(page.locator("[data-actionbar]").count(), 0, w)
                    self.assertEqual(page.locator("[data-book-jump]").count(), 0, w)
                    self.assertEqual(page.locator('.actionbar, [data-action="book"]').count(), 0, w)
                finally:
                    browser.close()

    def test_one_and_many_home_pages_ship_no_bottom_bar(self):
        """SNOBAR 07/12 lock: neither the one-home nor the many-home /s/ markup carries [data-actionbar]."""
        self._broker()
        other = self._listing("Sang", 18_000_000, bedrooms=3)
        for ids in ([self.lid], [self.lid, other]):
            _, html = self._page(ids)
            if len(ids) == 1:
                self.assertNotIn('<form data-form="book"', html)   # M-MAUD 11/12: one shared booking form (bookall) for 1 and many homes
                self.assertIn('data-form="bookall"', html)
            self.assertNotRegex(html, r"<(?:div|nav|footer)\b[^>]*\bdata-actionbar")
            self.assertNotIn("data-book-jump", html)
            self.assertNotIn("has-bar", html)


    # ---- no hex outside tokens.css ---------------------------------------------------------------------------
    def test_no_hex_colour_in_the_page_files(self):
        hexre = re.compile(r"#[0-9a-fA-F]{3,8}\b")
        css = open(os.path.join(ROOT, "webapp", "static", "v2", "renter.css"), encoding="utf8").read()
        self.assertEqual(hexre.findall(css), [])
        page_css = share.PAGE_CSS
        self.assertEqual(hexre.findall(page_css), [])


if __name__ == "__main__":
    unittest.main()
