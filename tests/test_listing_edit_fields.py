"""Contract tests for the complete mini-app listing editor."""
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from core import config
import db
import db.listing_rules as rules
from parity_helpers import web_call


ROOT = Path(__file__).resolve().parents[1]
PAGES = (ROOT / "webapp/static/v2/pages-forms.js").read_text(encoding="utf-8")
FORMS = (ROOT / "webapp/static/v2/forms.js").read_text(encoding="utf-8")


class ListingEditFieldsTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.old_path, config.DB_PATH = config.DB_PATH, os.path.join(self.tmp.name, "edit.sqlite")
        db.init_db()
        self.owner, self.other = 81401, 81402
        db.get_or_create_broker(self.owner, "owner", "Owner")
        db.get_or_create_broker(self.other, "other", "Other")
        self.listing_id = db.create_listing(
            self.owner, status="submitted", photo_file_ids=["photo"],
            parsed={"price_vnd": 12_000_000, "primary_phone": "0905123456",
                    "district": "Hải Châu", "property_type": "apartment"})

    def tearDown(self):
        config.DB_PATH = self.old_path
        self.tmp.cleanup()

    def put(self, fields, broker=None):
        return web_call("PUT", f"/api/listing/{self.listing_id}", {"fields": fields}, broker or self.owner)

    def test_every_editable_field_has_a_form_control(self):
        # location and the two legacy aliases are represented by their canonical controls.
        controls = set(rules.EDITABLE_LISTING_FIELDS) | {"amenities", "highlights"}
        aliases = {"location": ("district", "ward", "street", "building_name"),
                   "pet_friendly": ("pet_policy",),
                   "furnished": ("furnishing",), "deposit": ("deposit_months",)}
        for field in controls:
            names = aliases.get(field, (field,))
            for name in names:
                self.assertIn("name: '" + name + "'", PAGES, name)
        self.assertIn("case 'tag_list':", FORMS)
        self.assertIn("data-tag-remove", FORMS)

    def test_new_fields_save_and_detail_returns_them(self):
        values = {
            "ward": "Hải Châu", "min_lease_months": 6,
            "electricity_price": 3500, "water_price": 15000,
            "management_fee": 1_000_000, "floor_number": 12,
            "view": "Sông Hàn", "unit_number": "A1203",
            "balcony_direction": "northeast", "alley_info": "Hẻm 4 m",
            "house_floors": 3, "private_note": "Chỉ nội bộ",
            "amenities": ["Hồ bơi"], "highlights": ["View sông"],
        }
        for field, value in values.items():
            status, body = self.put({field: value})
            self.assertEqual(status, 200, body)
            status, detail = web_call("GET", f"/api/listing/{self.listing_id}", None, self.owner)
            self.assertEqual(status, 200, detail)
            self.assertEqual(detail[field], value)

    def test_amenities_cleaning_and_non_list_refusal(self):
        status, body = self.put({"amenities": [" Hồ bơi ", "hồ BƠI", "Gym", ""]})
        self.assertEqual(status, 200, body)
        self.assertEqual(body["listing"]["amenities"], ["Hồ bơi", "Gym"])
        status, body = self.put({"amenities": "Hồ bơi"})
        self.assertEqual(status, 400, body)
        self.assertTrue(body["error_vi"])
        status, body = self.put({"highlights": ["x" + str(i) for i in range(21)]})
        self.assertEqual(status, 400, body)
        status, body = self.put({"highlights": ["x" * 41]})
        self.assertEqual(status, 400, body)

    def test_type_specific_controls_follow_schema_rule(self):
        self.assertIn("propertyTypes: ['apartment', 'studio']", PAGES)
        self.assertIn("propertyTypes: ['house', 'villa']", PAGES)
        self.assertIn("f.propertyTypes.indexOf(values.property_type) >= 0", FORMS)
        self.assertNotIn("name: 'unit_number'", self._visible_fields("house"))
        self.assertNotIn("name: 'management_fee'", self._visible_fields("house"))
        self.assertNotIn("name: 'alley_info'", self._visible_fields("apartment"))

    def _visible_fields(self, kind):
        # Static mirror of forms.js's propertyTypes filter.
        import re
        return "\n".join(match.group(0) for match in re.finditer(
            r"\{ name: '[^']+'.*?\}", PAGES) if
            "propertyTypes:" not in match.group(0) or kind in match.group(0))

    def test_other_broker_cannot_edit_listing(self):
        before = db.get_listing(self.listing_id)["parsed"]
        status, body = self.put({"amenities": ["Gym"]}, self.other)
        self.assertEqual((status, body["error"]), (404, "not_found"))
        self.assertEqual(db.get_listing(self.listing_id)["parsed"], before)

    def test_mutation_drop_amenities_from_accepted_fields_turns_red(self):
        accepted = tuple(field for field in rules.EDITABLE_LISTING_FIELDS if field != "amenities")
        with patch.object(rules, "EDITABLE_LISTING_FIELDS", accepted):
            with self.assertRaises(AssertionError):
                status, body = self.put({"amenities": ["Gym"]})
                self.assertEqual(status, 200, body)
