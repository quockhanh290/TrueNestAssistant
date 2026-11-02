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

import config  # noqa: E402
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
        for title in ("Vị trí", "Điều kiện thuê", "Chi phí hằng tháng",
                      "Tiện ích", "Điểm nổi bật", "Mô tả"):
            self.assertIn(f"<h3>{title}</h3>", html)
        for value in ("An Hải", "Azura Tower", "Căn hộ", "Đông Nam",
                      "Sông Hàn", "05/03/2099",
                      "2 tháng", "6 tháng", "Cho nuôi", "3.500 đ/kWh",
                      "15.000 đ/m³", "700.000 đ/tháng", "Hồ bơi",
                      "Gần cầu Rồng", "Căn góc tầng cao"):
            self.assertIn(value, html, value)
        # ward first: the old district is not shown next to it
        loc = re.search(r'<p class="loc">.*?</p>', html, re.S).group(0)
        self.assertIn("An Hải", loc)
        self.assertNotIn("Sơn Trà", loc)
        self.assertIn("Báo tin sai", html)
        self.assertIn("Còn trống", html)

    def test_without_ward_the_old_district_is_shown_once(self):
        parsed = dict(FULL)
        parsed.pop("ward")
        html = self.page([self.listing(parsed)])
        area = re.search(r"Khu vực</span><b class=\"v\">(.*?)</b>", html)
        self.assertIsNotNone(area)
        self.assertEqual(area.group(1), "Sơn Trà")
        self.assertEqual(html.count("Sơn Trà"), 2)  # loc line + tile only

    # 2 ---------------------------------------------------------------------
    def test_sparse_listing_has_no_unknown_text_and_no_empty_block(self):
        html = self.page([self.listing({"district": "Sơn Trà"})])
        self.assertNotIn("Không xác định", html)
        for title in ("Chi phí hằng tháng", "Tiện ích",
                      "Điểm nổi bật", "Mô tả"):
            self.assertNotIn(f"<h3>{title}</h3>", html)
        self.assertIn("<h3>Điều kiện thuê</h3>", html)
        self.assertIn("Trống ngay", html)
        # a title is always followed by content, never by the next title
        for m in re.finditer(r"<h3>([^<]*)</h3>(.{0,24})", html, re.S):
            if m.group(1).startswith("Tin này"):
                continue
            self.assertRegex(m.group(2), r"^<ul|^<p class=\"desc\"")
        # and the location block that has content is there
        self.assertIn("<h3>Vị trí</h3>", html)

    def test_sparse_comparison_rows_are_dropped(self):
        a = self.listing({"district": "Sơn Trà", "price_vnd": 9_000_000,
                          "deposit_months": 2})
        b = self.listing({"district": "Hải Châu", "price_vnd": 8_000_000})
        html = self.page([a, b])
        self.assertNotIn("Không xác định", html)
        # a row only one listing fills stays, with a dash for the other
        row = re.search(r"<tr><th>Tiền cọc</th>(.*?)</tr>", html, re.S)
        self.assertIsNotNone(row)
        self.assertEqual(row.group(1), "<td>2 tháng</td><td>—</td>")
        for label in ("Thuê tối thiểu", "Thú cưng", "Điện",
                      "Nước", "Phí quản lý"):
            self.assertNotIn(f"<th>{label}</th>", html)
        self.assertIn("<th>Ngày vào ở</th>", html)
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
            self.assertIn("<h3>Chi phí hằng tháng</h3>", html)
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
        evil = "<script>alert(1)</script>"
        parsed = dict(FULL, building_name=evil, view=evil,
                      description=evil, amenities=[evil])
        html = self.page([self.listing(parsed)])
        self.assertNotIn(evil, html)
        escaped = "&lt;script&gt;alert(1)&lt;/script&gt;"
        # title, view tile, description and the amenity chip carry it escaped
        self.assertRegex(html, r"<h1>" + re.escape(escaped))
        self.assertRegex(
            html, r"View</span><b class=\"v\">" + re.escape(escaped))
        self.assertRegex(html, r"</svg>" + re.escape(escaped) + "</li>")
        self.assertGreaterEqual(html.count(escaped), 4)
        # the building tile (shown when it differs from the title) escapes too
        facts = share._facts(db.get_listing(self.listing(parsed)), 1)
        facts["title"] = "Tiêu đề khác"
        self.assertIn(escaped, share._info_blocks(facts))
        self.assertNotIn(evil, share._info_blocks(facts))

    # 5 ---------------------------------------------------------------------
    def test_comparison_page_has_the_new_rows(self):
        other = dict(FULL, building_name="Monarchy", ward="Mỹ An",
                     district="Ngũ Hành Sơn", price_vnd=9_500_000,
                     deposit_months=1, pet_friendly=False,
                     electricity_price="giá nhà nước")
        html = self.page([self.listing(FULL), self.listing(other)])
        self.assertIn('id="v-so-sanh"', html)
        table = re.search(r"<tbody>(.*?)</tbody>", html, re.S).group(1)
        for label in ("Khu vực", "Loại hình", "Ngày vào ở", "Tiền cọc",
                      "Thuê tối thiểu", "Thú cưng", "Điện", "Nước",
                      "Phí quản lý"):
            self.assertIn(f"<tr><th>{label}</th>", table, label)
        row = re.search(r"<tr><th>Điện</th>(.*?)</tr>", table, re.S).group(1)
        self.assertIn("3.500 đ/kWh", row)
        self.assertIn("Giá nhà nước", row)
        pet = re.search(r"<tr><th>Thú cưng</th>(.*?)</tr>", table, re.S).group(1)
        self.assertIn("Cho nuôi", pet)
        self.assertIn("Không nuôi", pet)
        area = re.search(r"<tr><th>Khu vực</th>(.*?)</tr>", table, re.S).group(1)
        self.assertIn("An Hải", area)
        self.assertNotIn("Không xác định", html)
        # every detail view carries the blocks too
        self.assertEqual(html.count("<h3>Chi phí hằng tháng</h3>"), 2)

    # round 2 ---------------------------------------------------------------
    def block_icons(self, block_html):
        """{label: icon name} of every tile of the given markup."""
        return dict((label, icon) for icon, label in re.findall(
            r'<li><svg[^>]*><use href="#i-a-([a-z]+)"/></svg>'
            r'<span class="k">([^<]*)</span>', block_html))

    def test_every_field_has_its_own_icon(self):
        facts = share._facts(db.get_listing(self.listing(FULL)), 1)
        facts["title"] = "Tiêu đề khác"  # so the building tile shows too
        icons = self.block_icons(share._info_blocks(facts))
        self.assertEqual(icons, {
            "Khu vực": "map", "Toà nhà": "building", "Loại hình": "home",
            "Hướng ban công": "compass", "View": "eye",
            "Ngày vào ở": "calendar", "Tiền cọc": "lock",
            "Thuê tối thiểu": "clock", "Thú cưng": "paw", "Điện": "bolt",
            "Nước": "droplet", "Phí quản lý": "receipt"})
        self.assertEqual(len(set(icons.values())), len(icons))
        # on the page itself every one of those icons is a defined symbol
        html = self.page([self.listing(FULL)])
        for name in icons.values():
            self.assertIn(f'<symbol id="i-a-{name}"', html)

    def test_rent_terms_do_not_repeat_the_price(self):
        html = self.page([self.listing(FULL)])
        self.assertIn("<h3>Điều kiện thuê</h3>", html)
        terms = html.split("<h3>Điều kiện thuê</h3>")[1].split("</ul>")[0]
        self.assertNotIn("Giá thuê", terms)
        self.assertNotIn("triệu", terms)
        self.assertIn("Ngày vào ở", terms)
        # the price is still at the top of the page
        self.assertIn('class="price"', html)

    def test_building_tile_only_when_it_is_not_the_title(self):
        html = self.page([self.listing(FULL)])
        self.assertIn("<h1>Azura Tower</h1>", html)
        self.assertNotIn("Toà nhà</span>", html)
        facts = share._facts(db.get_listing(self.listing(FULL)), 1)
        self.assertEqual(facts["title"], facts["building"])
        self.assertNotIn("Toà nhà</span>", share._info_blocks(facts))
        facts["title"] = "Căn góc đẹp"
        self.assertIn(
            '<span class="k">Toà nhà</span><b class="v">Azura Tower</b>',
            share._info_blocks(facts))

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
        chips = re.search(r'<ul class="chips chips-check">(.*?)</ul>', html,
                          re.S).group(1)
        self.assertEqual(re.findall(r'#i-a-([a-z]+)"', chips),
                         ["waves", "elevator", "tick"])


if __name__ == "__main__":
    unittest.main()
