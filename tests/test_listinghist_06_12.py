"""LISTINGHIST (06/12/2026): price history and change log for every listing (tg_listings).

A SQLite trigger writes listing_changes on every UPDATE of a tracked column (one row per
field, one row per key of the parsed JSON), plus one 'created' row on INSERT. The caller's
source is put in listing_change_ctx inside the same transaction; a write without it is
recorded as source='unknown'.
"""
import contextlib
import os
import sqlite3
import tempfile
import unittest

from core import config
import db
from db import listing_history as lh
from db import listing_rules
from db import listing_dupupdate


@contextlib.contextmanager
def raw():
    conn = sqlite3.connect(config.DB_PATH)
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


class ListingHistBase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.old_path, config.DB_PATH = config.DB_PATH, os.path.join(self.tmp.name, "hist.sqlite")
        db.init_db()
        self.owner, self.other = 86101, 86102
        db.get_or_create_broker(self.owner, "owner", "Owner")
        db.get_or_create_broker(self.other, "other", "Other")
        self.lid = db.create_listing(
            self.owner, status="submitted", photo_file_ids=["p1"],
            parsed={"price_vnd": 15_000_000, "primary_phone": "0905123456",
                    "district": "Hải Châu", "property_type": "apartment", "bedrooms": 2})

    def tearDown(self):
        config.DB_PATH = self.old_path
        self.tmp.cleanup()

    def rows(self, lid=None, field=None):
        out = lh.listing_history(lid or self.lid)
        if field:
            out = [r for r in out if r["field"] == field]
        return out


class StorageTest(ListingHistBase):
    def test_created_row_has_starting_price(self):
        created = self.rows(field="created")
        self.assertEqual(len(created), 1)
        self.assertEqual(created[0]["new_value"]["price_vnd"], 15_000_000)
        self.assertEqual(created[0]["new_value"]["status"], "submitted")

    def test_price_15_to_13_gives_two_points(self):
        res = listing_rules.edit_listing_field(self.owner, self.lid, "price_vnd", 13_000_000, source="web")
        self.assertTrue(res["ok"], res)
        pts = lh.price_history(self.lid)
        self.assertEqual([p["price_vnd"] for p in pts], [15_000_000, 13_000_000])
        price_rows = self.rows(field="parsed.price_vnd")
        self.assertEqual(len(price_rows), 1)
        r = price_rows[0]
        self.assertEqual((r["old_value"], r["new_value"]), (15_000_000, 13_000_000))
        self.assertEqual(r["source"], "broker_edit")

    def test_listing_older_than_history_starts_from_replaced_price(self):
        with raw() as conn:
            conn.execute("DELETE FROM listing_changes WHERE listing_id=?", (self.lid,))
        listing_rules.edit_listing_field(self.owner, self.lid, "price_vnd", 13_000_000, source="bot")
        pts = lh.price_history(self.lid)
        self.assertEqual([p["price_vnd"] for p in pts], [15_000_000, 13_000_000])
        self.assertIsNone(pts[0]["at"])

    def test_same_value_writes_nothing(self):
        before = len(self.rows())
        db.update_listing(self.lid, parsed=db.get_listing(self.lid)["parsed"])
        db.set_listing_status(self.lid, "submitted", changed_by="broker")
        self.assertEqual(len(self.rows()), before)

    def test_skipped_columns_write_nothing(self):
        before = len(self.rows())
        db.update_listing(self.lid, missing_fields=["ward"], view_count=7, inquiry_count=3)
        db.touch_listing(self.lid)
        with raw() as conn:
            conn.execute("UPDATE tg_listings SET last_shared_at=1, public_updated_at=2 WHERE id=?", (self.lid,))
        self.assertEqual(len(self.rows()), before)
        for col in ("updated_at", "missing_fields", "view_count", "last_shared_at", "public_updated_at"):
            self.assertIn(col, lh.SKIPPED_COLUMNS)

    def test_one_row_per_parsed_key(self):
        parsed = dict(db.get_listing(self.lid)["parsed"])
        parsed["bedrooms"] = 3
        parsed["area_m2"] = 70
        db.update_listing(self.lid, parsed=parsed)
        fields = sorted(r["field"] for r in self.rows() if r["field"] != "created")
        self.assertEqual(fields, ["parsed.area_m2", "parsed.bedrooms"])
        bed = self.rows(field="parsed.bedrooms")[0]
        self.assertEqual((bed["old_value"], bed["new_value"]), (2, 3))
        area = self.rows(field="parsed.area_m2")[0]
        self.assertIsNone(area["old_value"])

    def test_bare_write_is_unknown_not_invented(self):
        db.update_listing(self.lid, private_note="gọi trước 5h")
        r = self.rows(field="private_note")[0]
        self.assertEqual(r["source"], "unknown")
        self.assertEqual(r["new_value"], "gọi trước 5h")

    def test_context_does_not_leak_to_next_write(self):
        with lh.change_source("dedup_merge", src_listing_id="tg:x", src_broker_id=self.other):
            db.update_listing(self.lid, private_note="a")
        db.update_listing(self.lid, private_note="b")
        notes = self.rows(field="private_note")
        self.assertEqual([r["source"] for r in notes], ["dedup_merge", "unknown"])
        with raw() as conn:
            self.assertEqual(conn.execute("SELECT COUNT(*) FROM listing_change_ctx").fetchone()[0], 0)

    def test_bad_parsed_json_never_blocks_the_write(self):
        with raw() as conn:
            conn.execute("UPDATE tg_listings SET parsed='not json' WHERE id=?", (self.lid,))
            conn.execute("UPDATE tg_listings SET parsed='{\"price_vnd\": 1}' WHERE id=?", (self.lid,))
        whole = self.rows(field="parsed")
        self.assertEqual(len(whole), 2)

    def test_migrate_twice(self):
        db.init_db()
        db.init_db()
        from db import migrate
        self.assertEqual(migrate.main(config.DB_PATH), 0)
        self.assertEqual(migrate.main(config.DB_PATH), 0)
        with raw() as conn:
            trig = [r[0] for r in conn.execute(
                "SELECT name FROM sqlite_master WHERE type='trigger' AND tbl_name='tg_listings'"
                " AND name LIKE 'listing_changes%'")]
            idx = [r[1] for r in conn.execute("PRAGMA index_list(listing_changes)")]
        self.assertEqual(sorted(trig), ["listing_changes_ins", "listing_changes_upd"])
        self.assertTrue(any("listing" in i for i in idx))
        # history still recorded once per change after re-migrating
        db.update_listing(self.lid, private_note="x")
        self.assertEqual(len(self.rows(field="private_note")), 1)

    def test_new_column_is_tracked_after_remigrate(self):
        with raw() as conn:
            conn.execute("ALTER TABLE tg_listings ADD COLUMN extra_label TEXT")
        db.init_db()
        with raw() as conn:
            conn.execute("UPDATE tg_listings SET extra_label='x' WHERE id=?", (self.lid,))
        self.assertEqual(len(self.rows(field="extra_label")), 1)


class SourceTest(ListingHistBase):
    def test_broker_status_change_is_broker_edit(self):
        res = listing_rules.change_listing_status(self.owner, self.lid, "rented", source="bot")
        self.assertTrue(res["ok"], res)
        r = self.rows(field="status")[0]
        self.assertEqual((r["old_value"], r["new_value"], r["source"]), ("submitted", "rented", "broker_edit"))

    def test_admin_status_change_is_admin(self):
        db.set_listing_status(self.lid, "uncertain", changed_by="admin")
        self.assertEqual(self.rows(field="status")[0]["source"], "admin")

    def test_system_status_change_is_system(self):
        db.set_listing_status(self.lid, "expired", changed_by="system")
        self.assertEqual(self.rows(field="status")[0]["source"], "system")

    def test_web_edit_records_broker_and_actor(self):
        from parity_helpers import web_call
        status, body = web_call("PUT", f"/api/listing/{self.lid}", {"fields": {"price_vnd": 14_000_000}},
                                self.owner)
        self.assertEqual(status, 200, body)
        r = self.rows(field="parsed.price_vnd")[0]
        self.assertEqual((r["source"], r["actor_id"]), ("broker_edit", self.owner))

    def test_duplicate_update_is_dedup_merge_not_broker_edit(self):
        new_id = db.create_listing(self.owner, status="draft", parsed={"price_vnd": 13_000_000})
        res = listing_dupupdate.update_listing_from_duplicate(
            self.owner, self.lid, parsed={"price_vnd": 13_000_000, "area_m2": 65},
            raw_text="Căn hộ 2PN giá mới 13tr", source="bot", source_listing_id=new_id,
            accept_fields=listing_dupupdate.ALL_CHANGES)
        self.assertTrue(res["ok"], res)
        changed = [r for r in self.rows() if r["field"] != "created"]
        self.assertTrue(changed)
        fields = {r["field"] for r in changed}
        self.assertIn("parsed.price_vnd", fields)
        self.assertIn("parsed.area_m2", fields)
        self.assertIn("raw_text", fields)
        for r in changed:
            self.assertEqual(r["source"], "dedup_merge", r)
            self.assertNotEqual(r["source"], "broker_edit")
            self.assertEqual(r["src_listing_id"], new_id)
            self.assertEqual(r["src_broker_id"], self.owner)
        gone = [r for r in self.rows(new_id) if r["field"] == "status"]
        self.assertEqual(gone[0]["new_value"], "deleted")
        self.assertEqual(gone[0]["source"], "dedup_merge")

    def test_ai_reread_is_ai_reparse(self):
        changed = listing_rules.apply_reread_amenities(self.lid, ["ac", "wifi"])
        if not changed:
            self.skipTest("amenity codes not known to this build")
        rows = [r for r in self.rows() if r["field"] != "created"]
        self.assertTrue(rows)
        self.assertEqual({r["source"] for r in rows}, {"ai_reparse"})

    def test_kho_merge_shows_in_history_as_dedup_merge(self):
        other_lid = db.create_listing(self.other, status="submitted", parsed={"price_vnd": 14_000_000})
        with raw() as conn:
            conn.execute("INSERT INTO kho_review_merges(a_id, b_id, label_id, shown_id, choices, fingerprints,"
                         " published_by, published_at) VALUES (?,?,?,?,?,?,?,?)",
                         (self.lid, other_lid, 1, self.lid, '{"price_vnd": "%s"}' % other_lid, "{}", 999, 1.0e9))
        merges = self.rows(field="kho_merge")
        self.assertEqual(len(merges), 1)
        self.assertEqual(merges[0]["source"], "dedup_merge")
        self.assertEqual(merges[0]["actor_id"], 999)
        self.assertEqual(merges[0]["new_value"]["choices"], {"price_vnd": other_lid})

    def test_sources_are_a_fixed_list(self):
        self.assertEqual(set(lh.SOURCES),
                         {"broker_edit", "dedup_merge", "ai_reparse", "admin", "system", "unknown"})
        with self.assertRaises(ValueError):
            with lh.change_source("whatever"):
                pass


class RemainingPathsTest(ListingHistBase):
    """Điều phối 06/12 đêm: the paths that wrote 'unknown' now carry their real source."""
    ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

    def test_bot_writes_are_broker_edit_with_owner(self):
        lh.update_as_broker(self.lid, raw_text="Căn 2PN, thêm dòng mới")
        r = self.rows(field="raw_text")[0]
        self.assertEqual((r["source"], r["actor_id"]), ("broker_edit", self.owner))

    def test_bot_helper_keeps_a_declared_source(self):
        with lh.change_source("dedup_merge", src_listing_id="tg:src", src_broker_id=self.other):
            lh.update_as_broker(self.lid, raw_text="gộp")
        r = self.rows(field="raw_text")[0]
        self.assertEqual((r["source"], r["src_listing_id"]), ("dedup_merge", "tg:src"))

    def test_bot_modules_no_longer_write_without_source(self):
        for name in ("intake/feat_intake.py", "listings/feat_listings.py", "intake/defaults_onboard.py",
                     "broker_clients/feat_clients.py"):
            with open(os.path.join(self.ROOT, name), encoding="utf-8") as fh:
                src = fh.read()
            self.assertNotIn("db.update_listing(", src, name)
            self.assertIn("listing_history.update_as_broker(", src, name)

    def test_bundle70_answer_is_broker_edit(self):
        from unittest.mock import patch
        from intake import bundle70

        def fake(broker_id, listing_id, choice, *, source, **_kw):
            db.update_listing(listing_id, private_note="tách 2 tin")
            return {"ok": True}
        with patch.object(bundle70, "_apply", fake):
            bundle70.apply(self.owner, self.lid, "both", source="bot")
        r = self.rows(field="private_note")[0]
        self.assertEqual((r["source"], r["actor_id"]), ("broker_edit", self.owner))

    def test_rawdesc_mark_broker_is_broker_edit(self):
        from db import rawdesc
        self.assertTrue(rawdesc.mark_broker(self.lid))
        r = self.rows(field="description_source")[0]
        self.assertEqual((r["new_value"], r["source"]), ("broker", "broker_edit"))

    def test_highlight_cleanup_script_is_system(self):
        with raw() as conn:
            conn.execute("UPDATE tg_listings SET parsed=? WHERE id=?",
                         ('{"price_vnd": 15000000, "amenities": ["ac"], "highlights": ["Máy lạnh"]}', self.lid))
        listing_rules.dedupe_stored_highlights()
        r = self.rows(field="parsed.highlights")[-1]
        self.assertEqual(r["source"], "system")

    def test_area_level_migration_is_system(self):
        with raw() as conn:
            conn.execute("UPDATE tg_listings SET parsed=? WHERE id=?",
                         ('{"price_vnd": 15000000, "district": "Thạch Thang"}', self.lid))
        db.init_db()
        r = self.rows(field="parsed.ward")[-1]
        self.assertEqual((r["new_value"], r["source"]), ("Hải Châu", "system"))


if __name__ == "__main__":
    unittest.main()
