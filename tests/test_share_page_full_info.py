"""Public client page /s/<token> shows the full listing detail (owner 19/10/2026).

The design is unchanged; the page gains three tile blocks (Vị trí, Điều kiện
thuê, Chi phí hằng tháng) and the comparison table gains the matching rows.
Fields a client must never see stay hidden.

Red-on-old proof without touching the file on disk: run with
SHARE_PAGE_OLD_REV=d41362d and the module under test is loaded from
``git show d41362d:webapp/share.py`` instead of the working copy.
"""
import importlib.util
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WEBAPP = os.path.join(ROOT, "webapp")
sys.path.insert(0, ROOT)
sys.path.insert(0, WEBAPP)

import test_flows  # noqa: E402,F401  (keeps config.DB_PATH import order)
import share_html_helpers as H  # noqa: E402

from core import config  # noqa: E402
import db  # noqa: E402
import share as share_current  # noqa: E402

BROKER = 991301


def _load_share():
    rev = os.environ.get("SHARE_PAGE_OLD_REV")
    old_file = os.environ.get("SHARE_PAGE_OLD_FILE")
    if old_file:
        rev = os.path.basename(old_file)
        with open(old_file, encoding="utf-8") as fh:
            src = fh.read()
    elif not rev:
        return share_current
    else:
        src = subprocess.run(
            ["git", "show", f"{rev}:webapp/share.py"], cwd=ROOT, check=True,
            capture_output=True).stdout.decode("utf-8")
    spec = importlib.util.spec_from_loader("share_old_rev", loader=None)
    mod = importlib.util.module_from_spec(spec)
    mod.__file__ = share_current.__file__
    exec(compile(src, f"{rev}:webapp/share.py", "exec"), mod.__dict__)
    return mod


share = _load_share()

FULL = {
    "bedrooms": 2, "bathrooms": 2, "area_m2": 72, "district": "Sơn Trà",
    "ward": "An Hải", "building_name": "Azura Tower",
    "property_type": "apartment", "price_vnd": 15_500_000,
    "floor_number": 12, "balcony_direction": "southeast",
    "view": "Sông Hàn", "furnishing": "full",
    "available_from": "2099-03-05", "deposit_months": 2,
    "min_lease_months": 6, "pet_friendly": True,
    "electricity_price": 3500, "water_price": 15000,
    "management_fee": 700000,
    "amenities": ["Hồ bơi", "Phòng gym"], "highlights": ["Gần cầu Rồng"],
    "description": "Căn góc tầng cao, nội thất mới.",
}
SECRETS = {
    "unit_number": "UNIT_BIMAT_A1502", "street": "STREET_BIMAT_99",
    "alley_info": "ALLEY_BIMAT", "address": "ADDRESS_BIMAT_77",
    "private_note": "GHICHU_BIMAT", "primary_phone": "0900000001",
    "owner_phone": "0900000001",
}

_PLANTED_KEYS = ("address", "owner_phone", "private_note")
TITLES = ("Vị trí", "Điều kiện thuê", "Chi phí hằng tháng", "Tiện ích",
          "Điểm nổi bật", "Mô tả")


class ShareFullInfoCase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="tn_share_full_")
        self.db_patch = patch.object(config, "DB_PATH",
                                     os.path.join(self.tmp, "test.db"))
        self.db_patch.start()
        db.init_db()
        share._rate_hits.clear()
        db.get_or_create_broker(BROKER, "broker", "Broker Full")
        db.update_broker(BROKER, display_name="Trần Hoàng Nam",
                         phone="0905123456", zalo="0905123456")

    def tearDown(self):
        self.db_patch.stop()
        shutil.rmtree(self.tmp, ignore_errors=True)

    def listing(self, parsed, status="submitted"):
        parsed = dict(parsed)
        # Keys the DB layer refuses (BF2 Task 1) are planted past it, straight
        # into the stored JSON, so the "never leaks" checks still have a real
        # secret on the row.
        planted = {k: parsed.pop(k) for k in _PLANTED_KEYS if k in parsed}
        lid = db.create_listing(BROKER, raw_text="x", status=status,
                                parsed=parsed)
        from db import rawdesc
        rawdesc.mark_broker(lid)  # DESCSRC Khanh 08/11: this fixture text stands for a broker-typed description (confirmed)
        if planted:
            import json
            from contextlib import closing
            with closing(db.connect()) as conn:
                row = conn.execute("SELECT parsed FROM tg_listings WHERE id = ?",
                                   (lid,)).fetchone()
                stored = json.loads(row["parsed"] or "{}")
                stored.update(planted)
                conn.execute("UPDATE tg_listings SET parsed = ? WHERE id = ?",
                             (json.dumps(stored, ensure_ascii=False), lid))
                conn.commit()
        db.update_listing(lid, photo_urls=[f"/media/{lid}-0.jpg"])
        return lid

    def page(self, ids):
        token = db.create_share_page(BROKER, ids)
        html, status = share.render_share_page(token)
        self.assertEqual(status, 200)
        return html

    # 1 ---------------------------------------------------------------------
    def test_full_listing_shows_every_added_value(self):
        html = self.page([self.listing(FULL)])
        view = H.frame_text(html, "v-can-1")
        for title in TITLES:
            self.assertIn(title, view)
        for value in ("An Hải", "Azura Tower", "Căn hộ", "Đông Nam",
                      "Sông Hàn", "05/03/2099",
                      "2 tháng", "6 tháng", "Cho nuôi", "3.500 đ/kWh",
                      "15.000 đ/m³", "700.000 đ/tháng", "Hồ bơi",
                      "Gần cầu Rồng", "Căn góc tầng cao"):
            self.assertIn(value, html, value)
        # ward first: the old district is not shown next to it
        self.assertIn("An Hải", view)
        self.assertNotIn("Sơn Trà", view)
        self.assertIn("Báo tin sai", html)
        self.assertIn("Còn trống", html)

    def test_without_ward_the_old_district_is_shown_once(self):
        parsed = dict(FULL)
        parsed.pop("ward")
        html = self.page([self.listing(parsed)])
        view = H.frame_text(html, "v-can-1")
        self.assertRegex(view, r"Khu vực Sơn Trà(?: |$)")  # label + value
        self.assertIn(view.count("Sơn Trà"), (1, 2))  # not repeated further

    # 2 ---------------------------------------------------------------------
    def test_sparse_listing_has_no_unknown_text_and_no_empty_block(self):
        html = self.page([self.listing({"district": "Sơn Trà"})])
        self.assertNotIn("Không xác định", html)
        # the report reasons ("Tiện ích không đúng thực tế") are not a block
        view = H.frame_text(html, "v-can-1").replace(
            "Tiện ích không đúng thực tế", "")
        for title in ("Chi phí hằng tháng", "Tiện ích",
                      "Điểm nổi bật", "Mô tả"):
            self.assertNotIn(title, view)
        self.assertIn("Điều kiện thuê", view)
        self.assertIn("Trống ngay", html)
        # a title is always followed by content, never by the next title
        for a in TITLES:
            for b in TITLES:
                self.assertNotIn(f"{a} {b}", view)
        # and the location block that has content is there
        self.assertIn("Vị trí", view)

    def test_sparse_comparison_rows_are_dropped(self):
        a = self.listing({"district": "Sơn Trà", "price_vnd": 9_000_000,
                          "deposit_months": 2})
        b = self.listing({"district": "Hải Châu", "price_vnd": 8_000_000})
        html = self.page([a, b])
        self.assertNotIn("Không xác định", html)
        # a row only one listing fills stays, with a dash for the other
        self.assertEqual(H.table_row_cells(html, "Tiền cọc"), ["2 tháng", "—"])
        for label in ("Thuê tối thiểu", "Thú cưng", "Điện",
                      "Nước", "Phí quản lý"):
            self.assertIsNone(H.table_row_cells(html, label), label)
        self.assertIsNotNone(H.table_row_cells(html, "Ngày vào ở"))
        self.assertIn("Trống ngay", html)

    # 3 ---------------------------------------------------------------------
    def test_private_fields_never_appear(self):
        parsed = dict(FULL, **SECRETS)
        lid = self.listing(parsed)
        db.update_listing(lid, private_note="GHICHU_BIMAT")
        lid2 = self.listing(dict(FULL, **SECRETS))
        listing = db.get_listing(lid)
        for ids in ([lid], [lid, lid2]):
            html = self.page(ids)
            # the page must show the new blocks, so this is not vacuous
            self.assertIn("Chi phí hằng tháng", H.text_of(html))
            for secret in ("GHICHU_BIMAT", "UNIT_BIMAT_A1502",
                           "STREET_BIMAT_99", "ALLEY_BIMAT",
                           "ADDRESS_BIMAT_77", "0900000001"):
                self.assertNotIn(secret, html, secret)
            for word in ("Khách hợp", "Không xác định", "Số căn",
                         "Điểm chất lượng", "private_note", "quality"):
                self.assertNotIn(word, html, word)
            for score_key in ("quality_score", "score"):
                val = listing.get(score_key)
                if isinstance(val, (int, float)) and val:
                    self.assertNotIn(f"{val}/100", html)
        # the contact on the page is the broker's, not the owner's
        self.assertIn("tel:0905123456", html)
        self.assertIn("Trần Hoàng Nam", html)

    # 4 ---------------------------------------------------------------------
    def test_text_fields_are_escaped(self):
        """SEC6 1.5: thẻ HTML bị xóa khỏi chữ gửi khách; escape kiểm bằng ký tự đặc biệt không phải thẻ."""
        evil = "<script>alert(1)</script>"
        parsed = dict(FULL, building_name=evil, view=evil,
                      description=evil, amenities=[evil])
        html = self.page([self.listing(parsed)])
        self.assertNotIn(evil, html)
        self.assertNotIn("<script>alert", html)
        # escape: special characters that are not a tag survive and are escaped
        raw = 'Hồ bơi a < b & "c"'
        parsed = dict(FULL, building_name=raw, view=raw,
                      description=raw, amenities=[raw])
        html = self.page([self.listing(parsed)])
        self.assertNotIn(raw, html)
        self.assertNotIn("a < b", html)
        esc = (r"Hồ bơi a &lt; b &amp; (?:&quot;|&#34;|&#x22;)c"
               r"(?:&quot;|&#34;|&#x22;)")
        self.assertRegex(html, r"<h1\b[^>]*>\s*" + esc)
        self.assertRegex(html, r"View(?:<[^>]*>|\s)*" + esc)
        self.assertTrue(H.shows(H.frame(html, "v-can-1"), "Tiện ích", raw))
        self.assertGreaterEqual(len(re.findall(esc, html)), 4)
        # the building tile (shown when it differs from the title) escapes too
        facts = share._facts(db.get_listing(self.listing(parsed)), 1)
        facts["title"] = "Tiêu đề khác"
        self.assertRegex(share._info_blocks(facts), esc)
        self.assertNotIn(raw, share._info_blocks(facts))

    # 5 ---------------------------------------------------------------------
    def test_comparison_page_has_the_new_rows(self):
        other = dict(FULL, building_name="Monarchy", ward="Mỹ An",
                     district="Ngũ Hành Sơn", price_vnd=9_500_000,
                     deposit_months=1, pet_friendly=False,
                     electricity_price="giá nhà nước")
        html = self.page([self.listing(FULL), self.listing(other)])
        self.assertTrue(H.has_frame(html, "v-so-sanh"))
        for label in ("Khu vực", "Loại hình", "Ngày vào ở", "Tiền cọc",
                      "Thuê tối thiểu", "Thú cưng", "Điện", "Nước",
                      "Phí quản lý"):
            self.assertIsNotNone(H.table_row_cells(html, label), label)
        row = " | ".join(H.table_row_cells(html, "Điện"))
        self.assertIn("3.500 đ/kWh", row)
        self.assertIn("Giá nhà nước", row)
        pet = " | ".join(H.table_row_cells(html, "Thú cưng"))
        self.assertIn("Cho nuôi", pet)
        self.assertIn("Không nuôi", pet)
        area = " | ".join(H.table_row_cells(html, "Khu vực"))
        self.assertIn("An Hải", area)
        self.assertNotIn("Không xác định", html)
        # every detail view carries the blocks too
        for k in (1, 2):
            self.assertEqual(
                H.frame_text(html, f"v-can-{k}").count("Chi phí hằng tháng"), 1)

    # round 2 ---------------------------------------------------------------
    def block_icons(self, block_html, labels):
        """{label: icon id} - the icon drawn just before each label."""
        return {label: H.icon_before(block_html, label) for label in labels}

    def test_every_field_has_its_own_icon(self):
        facts = share._facts(db.get_listing(self.listing(FULL)), 1)
        facts["title"] = "Tiêu đề khác"  # so the building tile shows too
        labels = ("Khu vực", "Toà nhà", "Loại hình", "Hướng ban công", "View",
                  "Ngày vào ở", "Tiền cọc", "Thuê tối thiểu", "Thú cưng",
                  "Điện", "Nước", "Phí quản lý")
        icons = self.block_icons(share._info_blocks(facts), labels)
        for label, icon in icons.items():
            self.assertTrue(icon, label)  # every field has an icon
        self.assertEqual(len(set(icons.values())), len(icons))  # its own
        # on the page itself every one of those icons is a defined symbol
        html = self.page([self.listing(FULL)])
        for name in icons.values():
            self.assertIn(f'id="{name}"', html)

    def test_rent_terms_do_not_repeat_the_price(self):
        html = self.page([self.listing(FULL)])
        view = H.frame(html, "v-can-1")
        terms = H.section_text(view, "Điều kiện thuê", TITLES)
        self.assertIsNotNone(terms)
        self.assertNotIn("Giá thuê", terms)
        self.assertNotIn("triệu", terms)
        self.assertIn("Ngày vào ở", terms)
        # the price is still at the top of the page
        text = H.text_of(view)
        self.assertTrue(H.shows(view, "15,5", "triệu"))
        self.assertLess(text.find("triệu"), text.find("Điều kiện thuê"))

    def test_building_tile_only_when_it_is_not_the_title(self):
        html = self.page([self.listing(FULL)])
        self.assertEqual(H.h1_texts(H.frame(html, "v-can-1")), ["Azura Tower"])
        self.assertNotIn("Toà nhà", H.frame_text(html, "v-can-1"))
        facts = share._facts(db.get_listing(self.listing(FULL)), 1)
        self.assertEqual(facts["title"], facts["building"])
        self.assertNotIn("Toà nhà", H.text_of(share._info_blocks(facts)))
        facts["title"] = "Căn góc đẹp"
        self.assertTrue(H.shows(share._info_blocks(facts),
                                "Toà nhà", "Azura Tower"))

    def test_amenity_icons_follow_the_app_rule(self):
        codes = {"pool": "waves", "gym": "dumbbell", "parking": "car",
                 "seaview": "sea", "cityview": "city", "balcony": "door",
                 "pet": "paw", "security": "shield", "laundry": "laundry",
                 "wifi": "wifi", "kitchen": "kitchen", "ac": "snowflake",
                 "cleaning": "cleaning"}
        words = {"Hồ bơi": "waves", "Phòng gym": "dumbbell",
                 "Đậu xe máy": "car", "Đỗ xe": "car", "View biển": "sea",
                 "View thành phố": "city", "Ban công rộng": "door",
                 "Nuôi pet": "paw", "Thú cưng OK": "paw",
                 "Bảo vệ 24/7": "shield", "An ninh tốt": "shield",
                 "Máy giặt": "laundry", "Giặt sấy": "laundry",
                 "Wifi miễn phí": "wifi", "Wi-Fi": "wifi", "Bếp từ": "kitchen",
                 "Điều hoà": "snowflake", "Máy lạnh": "snowflake",
                 "Dọn phòng": "cleaning", "Thang máy": "elevator"}
        for label, icon in {**codes, **words}.items():
            self.assertEqual(share.amenity_icon(label), icon, label)
            self.assertNotEqual(share.amenity_icon(label), "tick", label)
        for label in ("Sân vườn riêng", "Tủ quần áo", "", "  "):
            self.assertEqual(share.amenity_icon(label), "tick", label)
        # on the page: one icon per chip, a free-typed item gets the tick
        parsed = dict(FULL, amenities=["pool", "Thang máy", "Sân vườn riêng"])
        html = self.page([self.listing(parsed)])
        view = H.frame(html, "v-can-1")
        got = [H.icon_before(view[view.find("Tiện ích"):], label)
               for label in ("Hồ bơi", "Thang máy", "Sân vườn riêng")]
        self.assertEqual([g.rsplit("-", 1)[-1] for g in got],
                         ["waves", "elevator", "tick"])


if __name__ == "__main__":
    unittest.main()
