"""Layout of the public client page /s/<token> (owner decisions 18/10/2026).

One listing opens straight on the detail view.  Two or more listings open a
compact list, one detail view per listing and a comparison table.  Every view
lives in the same page; a contact bar is pinned at the bottom.
"""
import datetime as dt
import os
import re
import shutil
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WEBAPP = os.path.join(ROOT, "webapp")
sys.path.insert(0, ROOT)
sys.path.insert(0, WEBAPP)

# config reads BOT_DB_PATH at import time; keep the import order of the other
# share suites so no test can touch the real database.
import test_flows  # noqa: E402,F401
import share_html_helpers as H  # noqa: E402

from core import config  # noqa: E402
import db  # noqa: E402
from db import vntime  # noqa: E402
import share  # noqa: E402

BROKER = 991201
STREET = "12 Nguyễn Văn Linh"
ALLEY = "kiệt 5 rộng 3m"
HEX = H.HEX


def _strip_color_block(css):
    return re.sub(r"/\* COLOR VARIABLES START.*?COLOR VARIABLES END \*/", "",
                  css, flags=re.S)


class SharePageLayoutCase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="tn_share_layout_")
        self.db_patch = patch.object(config, "DB_PATH",
                                     os.path.join(self.tmp, "test.db"))
        self.db_patch.start()
        db.init_db()
        share._rate_hits.clear()
        db.get_or_create_broker(BROKER, "broker", "Broker Layout")
        db.update_broker(BROKER, display_name="Trần Hoàng Nam",
                         phone="0905 123 456", zalo="0905123456")

    def tearDown(self):
        self.db_patch.stop()
        shutil.rmtree(self.tmp, ignore_errors=True)

    def listing(self, name, price=15_500_000, status="submitted", photos=2,
                confirm_description=False, **extra):
        parsed = {"bedrooms": 2, "bathrooms": 2, "area_m2": 72,
                  "district": "Sơn Trà", "building_name": name,
                  "price_vnd": price, "property_type": "apartment",
                  "floor_number": 12, "balcony_direction": "southeast",
                  "view": "Sông Hàn", "furnishing": "full",
                  "amenities": ["Hồ bơi", "Phòng gym"],
                  "highlights": ["Gần cầu Rồng"],
                  "description": "Căn góc tầng cao, nội thất mới."}
        parsed.update(extra)
        lid = db.create_listing(BROKER, raw_text=name, status=status,
                                parsed=parsed)
        if photos:
            db.update_listing(lid, photo_urls=[
                f"/media/{lid}-{i}.jpg" for i in range(photos)])
        if confirm_description:  # DESCSRC: renters see it only once confirmed
            from db import descsrc
            text = parsed["description"]
            result = descsrc.confirm_description(
                BROKER, lid, descsrc.text_hash(text), source="webapp")
            self.assertTrue(result.get("ok"), result)
        return lid

    def page(self, ids, title=""):
        token = db.create_share_page(BROKER, ids, title=title)
        html, status = share.render_share_page(token)
        self.assertEqual(status, 200)
        return token, html

    # --- views -----------------------------------------------------------

    def test_one_listing_renders_detail_view_and_no_list(self):
        _, html = self.page([self.listing("Azura", confirm_description=True)])
        self.assertTrue(H.has_frame(html, "v-can-1"))
        # M-MAUD 11/12 (Khanh duyệt s-2): a hidden list frame (data-bk-one) only carries the home's data for the shared
        # confirm step; the page still opens on the detail and shows no list
        self.assertIn('id="v-list" data-view="list" data-bk-multi data-bk-one hidden', html)
        self.assertFalse(H.has_frame(html, "v-so-sanh"))
        page_text = H.text_of(html)
        self.assertNotIn("So sánh", page_text)
        # the detail itself has no «Danh sách» way back (the hidden list / confirm step / bottom bar carry their own words)
        self.assertNotIn("Danh sách", H.text_of(H.frame(html, "v-can-1")))
        view = H.frame(html, "v-can-1")
        self.assertGreaterEqual(len(re.findall(r"<img\b", view)), 2)  # gallery
        # SREDESIGN 07/12: no «1/N» counter any more; the strip of small photos (one button per photo) replaces it
        self.assertIn('aria-label="Ảnh 1/2"', view)
        self.assertNotIn("1/2", H.text_of(view))
        self.assertTrue(H.shows(view, "15,5", "triệu"))  # price as words
        self.assertIn("Đặt lịch xem", page_text)
        self.assertIn("Báo tin sai", page_text)
        self.assertIn("Xem thêm", page_text)

    def test_unconfirmed_description_shows_no_more_button(self):
        _, html = self.page([self.listing("Azura")])
        page_text = H.text_of(html)
        self.assertNotIn("Xem thêm", page_text)
        self.assertNotIn("Căn góc tầng cao", page_text)

    def test_three_listings_render_cards_compare_button_and_table(self):
        ids = [self.listing("Azura"), self.listing("Monarchy", 9_500_000),
               self.listing("Sang Residence", 18_000_000)]
        _, html = self.page(ids)
        self.assertEqual(H.card_numbers(html), [1, 2, 3])
        page_text = H.text_of(html)
        self.assertIn("3 căn chọn riêng cho bạn", page_text)
        self.assertIn("So sánh 3 căn", page_text)
        self.assertTrue(H.has_frame(html, "v-so-sanh"))
        for k in (1, 2, 3):
            self.assertTrue(H.has_frame(html, f"v-can-{k}"))
            self.assertIn(f'href="#can-{k}"', html)
        self.assertEqual(len(H.heading_cells(html)), 3)  # one per listing
        self.assertEqual(len(H.table_row_cells(html, "Giá thuê")), 3)
        for label in ("Phòng ngủ", "Phòng tắm", "Diện tích", "Tầng", "Hướng",
                      "View", "Nội thất", "Khu vực"):
            self.assertIsNotNone(H.table_row_cells(html, label), label)
        self.assertIn("Đông Nam", H.frame_text(html, "v-so-sanh"))
        self.assertIn("Danh sách", H.frame_text(html, "v-can-2"))  # way back
        self.assertIn("Căn 2/3", H.frame_text(html, "v-can-2"))

    def test_custom_title_is_the_heading_of_the_list(self):
        _, html = self.page([self.listing("A"), self.listing("B")],
                            title="Căn cho chị Lan")
        self.assertIn("Căn cho chị Lan", H.frame_text(html, "v-list"))
        self.assertNotIn("Căn cho chị Lan", H.frame_text(html, "v-can-1"))
        self.assertIn("2 căn chọn riêng cho bạn", H.text_of(html))

    def test_inactive_listings_are_left_out_of_cards_and_table(self):
        ids = [self.listing("Azura"), self.listing("Rented Tower",
                                                    status="rented"),
               self.listing("Monarchy", 9_500_000)]
        _, html = self.page(ids)
        self.assertEqual(H.card_numbers(html), [1, 2, 3])
        tags = H.card_tags(html)
        self.assertIn('data-rented="1"', tags[2])
        self.assertNotIn("data-rented", tags[1] + tags[3])
        self.assertIn("Rented Tower", H.frame_text(html, "v-list"))
        self.assertIn("So sánh 3 căn", H.text_of(html))
        self.assertEqual(len(H.table_row_cells(html, "Giá thuê")), 3)
        self.assertTrue(H.has_frame(html, "v-can-3"))

    def test_uncertain_listing_keeps_its_availability_warning(self):
        _, html = self.page([self.listing("Azura", status="uncertain")])
        self.assertIn("⚠️ Chưa xác nhận còn trống.", html)

    # --- privacy ---------------------------------------------------------

    def test_street_address_never_appears(self):
        lid = self.listing("Nhà phố", property_type="house", street=STREET,
                           alley_info=ALLEY,
                           description=f"Nhà đẹp tại {STREET}, gần chợ.",
                           confirm_description=True)
        lid2 = self.listing("Azura")
        for ids in ([lid], [lid, lid2]):
            _, html = self.page(ids)
            self.assertIn("gần chợ", H.text_of(html))  # description rendered
            self.assertNotIn(STREET, html)
            self.assertNotIn("Nguyễn Văn Linh", html)
            self.assertNotIn(ALLEY, html)
            self.assertIn("Sơn Trà", html)

    # --- contact bar -----------------------------------------------------

    def test_broker_box_has_zalo_and_call_only_when_broker_has_them_and_no_bottom_bar(self):
        """SREDESIGN 07/12: the call way sits in the broker block (round button or its sheet), only when the broker has a
        number. SNOBAR 07/12 (Khanh: "bỏ nút ở đáy đi"): no pinned bar; the in-page form is the only booking way."""
        call = r'<a class="[^"]*" data-contact="phone" data-action="call" href="tel:0905123456"'
        _, html = self.page([self.listing("Azura")])
        self.assertIn("Trần Hoàng Nam", H.text_of(html))
        self.assertIn('href="https://zalo.me/0905123456"', html)
        self.assertRegex(html, call)
        self.assertNotIn("data-actionbar", html)
        self.assertNotIn("data-book-jump", html)
        # M-MAUD 11/12 (Khanh duyệt s-2, thay SNOBAR cho link 1 căn): không còn form trong trang; một nút đáy «Đặt lịch xem»
        # mở bước xác nhận chung. Thanh cũ (data-actionbar / data-book-jump) vẫn không có.
        self.assertNotIn('<form data-form="book"', html)
        self.assertIn("data-bar-book", html)

        db.update_broker(BROKER, zalo=None)
        _, html = self.page([self.listing("Azura")])
        self.assertNotIn("zalo.me", html)
        self.assertRegex(html, call)

        db.update_broker(BROKER, zalo="0905123456", phone=None)
        _, html = self.page([self.listing("Azura")])
        self.assertIn("https://zalo.me/0905123456", html)
        self.assertNotIn('href="tel:', html)
        self.assertNotIn('data-contact="phone"', html)

    def test_contact_bar_respects_the_bottom_safe_area(self):
        _, html = self.page([self.listing("Azura")])
        self.assertIn("env(safe-area-inset-bottom)", H.css_bundle(html))
        self.assertIn("viewport-fit=cover", html)

    # --- colours and addresses ------------------------------------------

    def test_hex_colours_only_inside_the_variable_block(self):
        _, html = self.page([self.listing("A"), self.listing("B")])
        self.assertIsNone(HEX.search(_strip_color_block(html)))
        with open(share.__file__, encoding="utf-8") as fh:
            self.assertIsNone(HEX.search(_strip_color_block(fh.read())))
        # the dark set exists (inline CSS or linked tokens) and the page says so
        self.assertRegex(H.css_bundle(html), r"prefers-color-scheme:\s*dark")
        self.assertIn('<meta name="color-scheme" content="light dark">', html)

    def test_no_http_url_except_zalo(self):
        # Đ2 26/11: trang /s/ nạp telegram-web-app.js để gửi initData khi mở trong mini app bot khách
        # (CLAUDE.md A.15: script ngoài duy nhất được phép). Mọi URL khác vẫn bị chặn.
        _, html = self.page([self.listing("A"), self.listing("B")])
        self.assertEqual(
            sorted(set(re.findall(r"https?://[^\s\"'<>)]+", html))),
            ["https://t.me/broker", "https://telegram.org/js/telegram-web-app.js", "https://zalo.me/0905123456"])

    def test_no_emoji_icons_in_markup(self):
        _, html = self.page([self.listing("A"), self.listing("B")])
        for emoji in ("🏠", "📅", "🚩", "📍", "📞", "💰", "📈", "📊"):
            self.assertNotIn(emoji, html)

    # --- endpoints -------------------------------------------------------

    def test_booking_and_report_accept_a_listing_on_the_page_only(self):
        on_page = self.listing("Azura")
        off_page = self.listing("Elsewhere")
        token, html = self.page([on_page])
        self.assertIn(on_page, html)  # the page knows its listing
        self.assertNotIn(off_page, html)

        # UX-FIX2 §2: bắt chọn buổi (thêm ngày + buổi hợp lệ để test vẫn kiểm đúng chuyện căn trên trang).
        when = {"preferred_date": (vntime.today() + dt.timedelta(days=2)).isoformat(),
                "band": "morning", "contact_channel": "call", "consent": True}
        body, status = share.handle_booking(token, {
            "listing_id": on_page, "name": "Lan", "phone": "0901234567", **when})
        self.assertEqual(status, 200)
        body, status = share.handle_booking(token, {
            "listing_id": off_page, "name": "Lan", "phone": "0901234568", **when})
        self.assertEqual(status, 200)
        stored = {b["phone"]: b.get("listing_id")
                  for b in db.list_share_bookings(token=token)}
        self.assertEqual(stored["0901234567"], on_page)
        self.assertFalse(stored["0901234568"])

        body, status = share.handle_report(token, {
            "listing_id": on_page, "reason": "rented"})
        self.assertEqual(status, 200)
        body, status = share.handle_report(token, {
            "listing_id": off_page, "reason": "rented"})
        self.assertEqual(status, 400)
        self.assertEqual(body["error"], "invalid_listing")

    def test_error_pages_keep_their_status_codes(self):
        html, status = share.render_share_page("does-not-exist")
        self.assertEqual(status, 404)
        self.assertIn("Không tìm thấy trang này", html)
        gone = self.listing("Azura", status="rented")
        token = db.create_share_page(BROKER, [gone])
        html, status = share.render_share_page(token)
        self.assertEqual(status, 200)
        self.assertIn("Đã cho thuê", html)


if __name__ == "__main__":
    unittest.main()
