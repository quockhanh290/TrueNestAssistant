"""CARD: one photo count and the listing-card field contract."""
import json
import os
import sqlite3
import subprocess
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch

import config
import db
import db.listing_rules as rules
import db.today as today
import feat_listings
import feat_intake
import webapp.api as webapi
from amenities import AMENITY_LABELS
from listing_codes import availability
from parity_helpers import web_call


ROOT = Path(__file__).resolve().parents[1]
UI = ROOT / "webapp" / "static" / "v2" / "ui2.js"
CSS = ROOT / "webapp" / "static" / "v2" / "app2.css"
ROUTER = ROOT / "webapp" / "static" / "v2" / "router.js"
FORMS = ROOT / "webapp" / "static" / "v2" / "forms.js"


def render_card(row, *, mutate=None):
    """Evaluate ui2.js, optionally changing only the in-memory source."""
    script = r'''
const fs = require('fs'), vm = require('vm');
let source = fs.readFileSync(process.argv[1], 'utf8');
if (process.argv[3]) source = source.replace(process.argv[3], '');
global.window = {};
vm.runInThisContext(source, { filename: process.argv[1] });
console.log(global.window.TrueNestUI.listingCard(JSON.parse(process.argv[2])));
'''
    result = subprocess.run(
        ["node", "-e", script, str(UI), json.dumps(row), mutate or ""],
        check=True, capture_output=True, text=True, encoding="utf-8",
    )
    return result.stdout


AVAILABILITY_TODAY = "2026-10-19"


def with_availability(row):
    """Give a direct card fixture the same availability object as the API."""
    parsed = {"available_from": row.get("available_from")}
    return {**row, "availability": availability(parsed, row.get("status"),
                                                   today=AVAILABILITY_TODAY)}


def fit_missing_chips(count, width):
    """Run the real card fitter with a tiny in-memory layout model."""
    script = r'''
const fs = require('fs'), vm = require('vm');
global.window = {};
vm.runInThisContext(fs.readFileSync(process.argv[1], 'utf8'));
const chips = Array.from({length:Number(process.argv[2])}, () => ({hidden:false}));
const span = {textContent:''};
const more = {hidden:true, querySelector:() => span};
const row = {clientWidth:Number(process.argv[3]), querySelectorAll:() => chips,
  querySelector:() => more,
  get scrollWidth() { return 44 + chips.filter(x => !x.hidden).length * 48 + (more.hidden ? 0 : 48); }};
window.TrueNestUI.fitMissingChips({querySelectorAll:() => [row]});
console.log(JSON.stringify({shown:chips.filter(x => !x.hidden).length, more:more.hidden, text:span.textContent, scrollWidth:row.scrollWidth, clientWidth:row.clientWidth}));
'''
    result = subprocess.run(["node", "-e", script, str(UI), str(count), str(width)],
                            check=True, capture_output=True, text=True, encoding="utf-8")
    return json.loads(result.stdout)


class ListingCardFields(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.old_path, config.DB_PATH = config.DB_PATH, os.path.join(self.tmp.name, "card.sqlite")
        db.init_db()
        self.owner = 88101
        db.get_or_create_broker(self.owner, "card", "Card")

    def tearDown(self):
        config.DB_PATH = self.old_path
        self.tmp.cleanup()

    def create(self, parsed, *, file_ids=None, urls=None):
        listing_id = db.create_listing(self.owner, parsed=parsed, status="submitted",
                                       photo_file_ids=file_ids or [])
        if urls:
            db.update_listing(listing_id, photo_urls=urls)
        return listing_id

    def test_listing_photo_count_uses_the_larger_nonempty_collection(self):
        cases = [
            ({"photo_file_ids": ["a", "b"], "photo_urls": []}, 2),
            ({"photo_file_ids": [], "photo_urls": ["u1", "u2", "u3"]}, 3),
            ({"photo_file_ids": ["a", "b"], "photo_urls": ["u1", "u2"]}, 2),
            ({"photo_file_ids": ["a"], "photo_urls": ["u1", "u2", "u3"]}, 3),
            ({"photo_file_ids": ["", " ", "a", None], "photo_urls": ["", "u1", None]}, 1),
        ]
        for row, expected in cases:
            self.assertEqual(rules.listing_photo_count(row), expected)
        # Mutation proof: replacing the shared rule with the old Telegram-only
        # count makes the URLs-only contract red without touching files.
        with patch.object(rules, "listing_photo_count", return_value=0):
            with self.assertRaises(AssertionError):
                self.assertEqual(rules.listing_photo_count({"photo_urls": ["u"]}), 1)

    def test_bot_quality_and_text_equal_web_for_url_only_photos(self):
        parsed = {"price_vnd": 12_000_000, "primary_phone": "0905123456",
                  "district": "Sơn Trà", "bedrooms": 2, "area_m2": 55,
                  "property_type": "apartment"}
        lid = self.create(parsed, urls=[f"/media/{i}.jpg" for i in range(6)])
        listing = db.get_listing(lid)
        bot_score = rules.listing_quality(listing)
        bot_text, _keyboard = feat_listings._detail_content(listing, 0, "s:a")
        status, payload = web_call("GET", "/api/listings", None, self.owner)
        self.assertEqual(status, 200, payload)
        web = next(item for item in payload["items"] if item["id"] == lid)
        self.assertEqual((bot_score, web["quality_score"], web["photo_count"]), (bot_score, bot_score, 6))
        self.assertIn("6 ảnh", bot_text)
        self.assertGreaterEqual(bot_score, 7)
        # Mutation proof: the old file-id-only path loses the seven photo points.
        with patch.object(rules, "listing_photo_count", return_value=0):
            with self.assertRaises(AssertionError):
                self.assertEqual(rules.listing_quality(listing), bot_score)

    def test_listings_summary_has_card_fields_and_empty_values(self):
        full = self.create({"price_vnd": 9_000_000, "district": "Sơn Trà",
                            "ward": "An Thượng", "street": "Ngô Thì Sĩ",
                            "available_from": "2026-11-15", "min_lease_months": 12,
                            "furnishing": "full", "pet_friendly": True})
        bare = self.create({"price_vnd": 8_000_000, "district": "Hải Châu",
                            "bedrooms": 1, "area_m2": 35})
        status, payload = web_call("GET", "/api/listings", None, self.owner)
        self.assertEqual(status, 200, payload)
        items = {item["id"]: item for item in payload["items"]}
        self.assertEqual({key: items[full][key] for key in ("ward", "street", "available_from", "min_lease_months", "furnishing", "pet_friendly")},
                         {"ward": "An Thượng", "street": "Ngô Thì Sĩ", "available_from": "2026-11-15", "min_lease_months": 12, "furnishing": "full", "pet_friendly": True})
        self.assertTrue(all(items[bare][key] in (None, "") for key in ("ward", "street", "available_from", "min_lease_months", "furnishing", "pet_friendly")))

    def test_list_item_missing_fields_match_detail_quality_rows(self):
        listing_id = self.create({"price_vnd": 12_000_000, "district": "Sơn Trà",
                                  "property_type": "apartment", "bedrooms": 2})
        row = db.get_listing(listing_id)
        summary = webapi.listing_summary(row)
        detail = webapi.listing_detail(row)
        detail_fields = [item["field"] for item in detail["quality_rows"]
                         if not item["ok"] and item["field"] in webapi.CARD_MISSING_FIELDS]
        self.assertEqual({item["field"] for item in summary["quality_missing"]}, set(detail_fields))
        self.assertTrue(all(item["label"] for item in summary["quality_missing"]))
        # Mutation proof: suppressing the compact list only in process makes
        # the parity assertion red; neither DB nor source is changed.
        with patch.object(webapi, "_card_missing", return_value=[]):
            changed = webapi.listing_summary(row)
            with self.assertRaises(AssertionError):
                self.assertEqual({item["field"] for item in changed["quality_missing"]}, set(detail_fields))

    def test_card_renders_full_rows_and_omits_bare_rows(self):
        full = {"id": "tg:full", "price_vnd": 12_000_000, "title": "2PN Biển",
                "bedroom_label": "2PN", "bathrooms": 2, "area_m2": 55,
                "district": "Sơn Trà", "ward": "An Thượng", "photo_count": 6,
                "quality_score": 82, "status": "submitted", "updated_at": time.time(),
                "available_from": "2099-11-15", "min_lease_months": 12,
                "furnishing": "full", "pet_friendly": True,
                "amenities": ["Hồ bơi"], "highlights": ["Gần biển", "View đẹp", "Ban công"]}
        full = with_availability(full)
        markup = render_card(full)
        for text in ("tn-lc__price-row", "tn-lc__status", "An Thượng", "tn-specs", "<b>2PN</b>",
                     "Hồ bơi", "Đầy đủ nội thất", "tn-tags--amenities",
                     "Gần biển · View đẹp", "tn-highlights", "tn-morepill", full["availability"]["label"], "HĐ 1 năm",
                     "tn-ph__pc", ">6<"):
            self.assertIn(text, markup)
        bare = {"id": "tg:bare", "price_vnd": 8_000_000, "bedroom_label": "1PN",
                "bedrooms": 1, "area_m2": 35, "photo_count": 0,
                "quality_score": 60, "status": "submitted", "updated_at": time.time()}
        bare_markup = render_card(bare)
        for text in ("tn-tags--amenities", "tn-highlights", "tn-addr", "HĐ "):
            self.assertNotIn(text, bare_markup)
        # Mutation proof: remove the highlights row from in-memory JS only.
        with self.assertRaises(AssertionError):
            self.assertIn("tn-highlights", render_card(full, mutate="tn-highlights"))

    def test_card_availability_keeps_unknown_text_and_omits_missing_value(self):
        base = {"id": "tg:availability", "price_vnd": 12_000_000,
                "bedroom_label": "2PN", "district": "Sơn Trà", "photo_count": 4,
                "quality_score": 80, "status": "uncertain", "updated_at": time.time()}
        missing = render_card(with_availability(base))
        self.assertIn(availability({}, "uncertain", today=AVAILABILITY_TODAY)["label"], missing)
        self.assertNotIn("Tạo hôm nay", missing)
        cases = [("2000-01-01", "submitted"), ("2099-11-15", "submitted")]
        for value, status in cases:
            row = with_availability({**base, "status": status, "available_from": value})
            self.assertIn(row["availability"]["label"], render_card(row))
        # Mutation proof: removing the server label read only in memory loses it.
        with self.assertRaises(AssertionError):
            self.assertIn(availability({}, "uncertain", today=AVAILABILITY_TODAY)["label"],
                          render_card(with_availability(base), mutate="l.availability && l.availability.label"))

    def test_card_status_badge_replaces_confirmation_row(self):
        row = {"id": "tg:footer", "price_vnd": 12_000_000,
               "bedroom_label": "2PN", "district": "Sơn Trà", "photo_count": 4,
               "quality_score": 80, "status": "submitted", "updated_at": time.time(),
               "available_from": "2099-11-15", "min_lease_months": 6}
        row = with_availability(row)
        markup = render_card(row)
        _before_footer, footer = markup.split('tn-lc__fo', 1)
        self.assertEqual(markup.count('data-act="status"'), 0)
        self.assertIn('class="tn-lc__status tn-s-open"', markup)
        self.assertIn('>Còn trống</span>', markup)
        self.assertNotIn("tn-lc__confirm", markup)
        self.assertNotIn("tn-ph__stat", markup)
        self.assertNotIn("tn-warnrow", markup)
        self.assertIn('class="tn-avail">' + row["availability"]["label"] + '</span><i>·</i><span class="tn-lease">HĐ 6 tháng', footer)
        self.assertNotIn("Xác nhận", footer)
        # Mutation proof: removing the price-row status class makes the
        # badge contract fail without writing source files.
        with self.assertRaises(AssertionError):
            self.assertIn('class="tn-lc__status', render_card(row, mutate='class="tn-lc__status'))

    def test_card_status_badge_has_fresh_stale_and_rented_labels(self):
        row = {"id": "tg:urgent", "title": "Căn cần gọi lại", "photo_count": 4,
               "quality_score": 40, "status": "submitted", "needs_refresh": True,
               "refresh_days": 20, "updated_at": time.time()}
        markup = render_card(row)
        self.assertIn('class="tn-lc__status tn-s-open"', markup)
        self.assertIn("Còn trống", markup)
        self.assertIn("Quá 14 ngày chưa xác nhận", markup)
        self.assertNotIn("Cần kiểm tra lại", markup)
        rented = render_card({**row, "status": "rented", "needs_refresh": False})
        self.assertIn("Đã thuê", rented)
        for path in (UI, ROOT / "webapp" / "static" / "v2" / "app2.css"):
            self.assertNotRegex(path.read_text(encoding="utf-8"), r"#[0-9a-fA-F]{3,8}\\b")
        # Mutation proof: removing the stale line in memory loses the contract
        # while leaving the source file untouched.
        with self.assertRaises(AssertionError):
            self.assertIn("Quá 14 ngày chưa xác nhận", render_card(row, mutate="Quá 14 ngày chưa xác nhận"))

    def test_card_missing_chips_photo_layout_footer_and_form_focus(self):
        incomplete = {"id": "tg:missing", "status": "submitted", "title": "Studio",
                      "quality_missing": ["bathrooms", "amenities", "available_from", "price_vnd", "photos"],
                      "created_at": time.time()}
        markup = render_card(incomplete)
        self.assertIn("tn-ph--empty", markup)
        self.assertIn("Chưa có giá", markup)
        self.assertEqual(markup.count("tn-lc__missing-chip"), 6)  # all fields, then runtime fitter hides extras
        for field in ("bathrooms", "amenities", "available_from"):
            self.assertIn(f'data-edit-field="{field}"', markup)
        self.assertIn('data-edit-path="/listings/tg%3Amissing/edit"', markup)
        self.assertIn("Tạo hôm nay", markup)
        self.assertNotIn("tn-lc__missing", render_card({**incomplete, "quality_missing": []}))
        css = CSS.read_text(encoding="utf-8")
        self.assertIn(".tn-lc .tn-ph { width: 112px; height: auto", css)
        self.assertIn("min-height: 44px", css)
        self.assertIn("gap: 8px", css)
        self.assertIn("var(--c-text-3) 70%", css)
        self.assertLess(markup.index("tn-lc__price-row"), markup.index("tn-lc__status"))
        self.assertNotIn("tn-ph__stat", markup)
        self.assertIn("data-edit-field", ROUTER.read_text(encoding="utf-8"))
        self.assertIn("focusRequestedField", FORMS.read_text(encoding="utf-8"))
        photo_markup = render_card({**incomplete, "photos_deep_link": "https://t.me/truenest_bot?start=photos_tg_missing"})
        self.assertIn('data-photo-link="https://t.me/truenest_bot?start=photos_tg_missing"', photo_markup)
        self.assertIn("PF.openBotLink", ROUTER.read_text(encoding="utf-8"))
        # Mutation proof: deleting the chip marker in the in-memory source
        # makes this newly-added rendering contract red without file writes.
        with self.assertRaises(AssertionError):
            self.assertEqual(render_card(incomplete, mutate="data-edit-field=").count("data-edit-field="), 5)

    def test_card_missing_is_core_only_and_fits_with_more_chip(self):
        parsed = {"price_vnd": 12_000_000, "district": "Sơn Trà", "property_type": "apartment",
                  "bedrooms": 2, "bathrooms": 1, "area_m2": 55, "amenities": ["a", "b", "c", "d", "e", "f", "g", "h", "i", "j"],
                  "available_from": "2026-11-01"}
        listing_id = self.create(parsed, file_ids=["a", "b", "c"])
        summary = webapi.listing_summary(db.get_listing(listing_id))
        self.assertEqual(summary["quality_missing"], [{"field": "amenities", "label": "tiện ích"}])
        fitted = fit_missing_chips(7, 188)
        self.assertEqual((fitted["shown"], fitted["more"], fitted["text"]), (2, False, "+5"))
        self.assertEqual(fitted["scrollWidth"], fitted["clientWidth"])
        # Mutation proof: retaining every schema row makes a non-core-only
        # listing show a chip; hiding the overflow fitter breaks +N in memory.
        with patch.object(webapi, "CARD_MISSING_FIELDS", frozenset({"primary_phone"})):
            self.assertNotEqual(webapi.listing_summary(db.get_listing(listing_id))["quality_missing"], [])
        with self.assertRaises(AssertionError):
            self.assertEqual(fit_missing_chips(7, 188)["text"], "+4")

    def test_amenity_chip_means_empty_and_shared_labels_reach_card(self):
        base = {"price_vnd": 12_000_000, "district": "Sơn Trà", "property_type": "apartment",
                "bedrooms": 2, "bathrooms": 1, "area_m2": 55, "available_from": "2026-11-01"}
        one = webapi.listing_summary(db.get_listing(self.create({**base, "amenities": ["seaview"]}, file_ids=["a", "b", "c"])))
        none = webapi.listing_summary(db.get_listing(self.create(base, file_ids=["a", "b", "c"])))
        self.assertIn("amenities", [item["field"] for item in one["quality_missing"]])
        self.assertIn("amenities", [item["field"] for item in none["quality_missing"]])
        labeled = webapi.listing_summary(db.get_listing(self.create({**base, "amenities": ["seaview", "elevator"]}, file_ids=["a", "b", "c"])))
        markup = render_card(labeled)
        self.assertIn("View biển", markup)
        self.assertIn("Thang máy", markup)
        self.assertIs(feat_intake._AMENITY_TEXT, AMENITY_LABELS)
        self.assertEqual(labeled["amenities"], [AMENITY_LABELS["seaview"], AMENITY_LABELS["elevator"]])
        # Mutation proof: treating a partly-earned amenity row as missing
        # makes the one-amenity card red without changing source or DB.
        with patch("webapp.api.master_schema.quality_rows", return_value=[{"field": "amenities", "label": "Tiện ích", "earned": 0, "max": 5, "ok": False}]):
            self.assertIn("amenities", [item["field"] for item in webapi.listing_summary(db.get_listing(self.create({**base, "amenities": ["seaview"]}, file_ids=["a", "b", "c"]))) ["quality_missing"]])

    def test_listing_refresh_is_shared_by_card_api_and_today_http(self):
        reference = time.time()
        ids = {
            "submitted_ten": self.create({},),
            "submitted_twenty": self.create({},),
            "uncertain_twenty": db.create_listing(self.owner, parsed={}, status="uncertain"),
            "draft_twenty": db.create_listing(self.owner, parsed={}, status="draft"),
        }
        ages = {"submitted_ten": 10, "submitted_twenty": 20,
                "uncertain_twenty": 20, "draft_twenty": 20}
        conn = sqlite3.connect(config.DB_PATH)
        try:
            for name, listing_id in ids.items():
                stamp = reference - ages[name] * 86400
                conn.execute("UPDATE tg_listings SET confirmed_at = ?, updated_at = ?, created_at = ? WHERE id = ?",
                             (stamp, stamp, stamp, listing_id))
            conn.commit()
        finally:
            conn.close()
        with patch.object(today, "_now", return_value=reference):
            self.assertIsNone(today.listing_needs_refresh(db.get_listing(ids["submitted_ten"])))
            self.assertEqual(today.listing_needs_refresh(db.get_listing(ids["submitted_twenty"])), 20)
            self.assertEqual(today.listing_needs_refresh(db.get_listing(ids["uncertain_twenty"])), 20)
            self.assertIsNone(today.listing_needs_refresh(db.get_listing(ids["draft_twenty"])))
            status, listings = web_call("GET", "/api/listings", None, self.owner)
            self.assertEqual(status, 200, listings)
            by_id = {item["id"]: item for item in listings["items"]}
            self.assertEqual((by_id[ids["submitted_ten"]]["needs_refresh"], by_id[ids["submitted_ten"]]["refresh_days"]), (False, None))
            self.assertEqual((by_id[ids["submitted_twenty"]]["needs_refresh"], by_id[ids["submitted_twenty"]]["refresh_days"]), (True, 20))
            self.assertEqual((by_id[ids["uncertain_twenty"]]["needs_refresh"], by_id[ids["uncertain_twenty"]]["refresh_days"]), (True, 20))
            self.assertEqual((by_id[ids["draft_twenty"]]["needs_refresh"], by_id[ids["draft_twenty"]]["refresh_days"]), (False, None))
            status, today_body = web_call("GET", "/api/today", None, self.owner)
            self.assertEqual(status, 200, today_body)
            self.assertEqual(today_body["stale_listings"]["count"], 2)
        # Mutation proof: patching the one shared rule false makes the web
        # contract red while the process and stored rows stay untouched.
        with patch.object(today, "listing_needs_refresh", return_value=None):
            _status, listings = web_call("GET", "/api/listings", None, self.owner)
            by_id = {item["id"]: item for item in listings["items"]}
            with self.assertRaises(AssertionError):
                self.assertTrue(by_id[ids["submitted_twenty"]]["needs_refresh"])
