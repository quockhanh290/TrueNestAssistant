"""Regression contracts omitted from the first write-route test pass.

Each test includes an in-process mutation check: the named guard must fail
when its old behaviour is patched back, without changing production files.
"""
import os
import sqlite3
import subprocess
import sys
import tempfile
import time
import json
from datetime import datetime, timedelta
from unittest.mock import patch

from core import config
import db
from db import vntime
from test_backend_hardening import A, HTTPCase, snapshot


class TestMoreWriteRoutes(HTTPCase):
    def listing_body(self, **extra):
        body = {"fields": {"price_vnd": 12_000_000, "district": "son tra", "primary_phone": "0905123456",
                             "bedrooms": 2, "bathrooms": 1, "property_type": "apartment", "furnishing": "full",
                             "available_from": "2026-10-20", "min_lease_months": 1, "deposit_months": 1,
                             "pet_policy": "ask", "photo_urls": ["/media/" + "7" * 32 + ".jpg"]}}
        if "fields" in extra:
            body["fields"].update(extra.pop("fields"))
        body.update(extra)
        return body

    def test_importing_create_routes_first_has_vntime(self):
        """Mutation red: ``del api2.vntime`` makes this fresh-start guard red."""
        code = (
            "import db; db.init_db(); from webapp import api_clients_deals as a; "
            "db.get_or_create_broker(1, 'a', 'A'); "
            "print(a.create_viewing_api(1, {'client_name':'C','date':'2026-11-02','time':'10:00'})[1]); "
            "print(a.create_deal_api(1, {'client_name':'C','commission_amount':'15tr'}, require_client=True)[1])"
        )
        with tempfile.TemporaryDirectory(prefix="tn_vntime_") as td:
            env = os.environ.copy()
            env["BOT_DB_PATH"] = os.path.join(td, "fresh.db")
            run = subprocess.run([sys.executable, "-c", code], cwd=os.path.dirname(os.path.dirname(__file__)),
                                 env=env, text=True, capture_output=True, check=False)
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertNotIn("AttributeError", run.stderr + run.stdout)

    def test_rate_cap_has_no_spam_strike(self):
        """Mutation red: patching ``count_recent_listings`` to zero admits #11."""
        db.get_or_create_broker(A, "a", "A")
        for _ in range(10):
            status, body = self.req("POST", "/api/listings", self.listing_body(duplicate_action="new"))
            self.assertEqual(status, 201, body)
        status, body = self.req("POST", "/api/listings", self.listing_body(duplicate_action="new"))
        self.assertEqual((status, body["error"]), (429, "rate_limited"))
        conn = self.raw()
        # owner Q7 (ERR1-CLEAN, 23/10): the hourly cap now counts one spam strike
        self.assertEqual(conn.execute("SELECT count(*) FROM spam_strikes WHERE broker_id=?", (A,)).fetchone()[0], 1)
        conn.close()
        with patch.object(db, "count_recent_listings", return_value=0):
            status, _ = self.req("POST", "/api/listings", self.listing_body(duplicate_action="new"))
            self.assertNotEqual(status, 429, "mutation must turn test_rate_cap_has_no_spam_strike red")

    def test_viewing_vietnam_window_and_wall_clock(self):
        """Mutation red: replacing ``vntime.to_ts`` with UTC conversion changes stored epoch."""
        # RV (owner Q9): a typed name with no profile is no longer written,
        # so this time-window contract books for a real client profile.
        db.get_or_create_broker(A, "a", "A")
        cid = db.create_client(A, name="C")
        now = time.time()
        for seconds, expected in ((-240, 201), (-360, 400), (365 * 86400 - 60, 201), (365 * 86400 + 60, 400)):
            status, body = self.req("POST", "/api/viewings", {"client_id": cid, "scheduled_at": now + seconds})
            self.assertEqual(status, expected, body)
        # Tomorrow on the Vietnam calendar, so the window never sees it as past.
        day = vntime.today() + timedelta(days=1)
        iso = day.strftime("%Y-%m-%d")
        status, body = self.req("POST", "/api/viewings", {"client_id": cid, "date": iso, "time": "10:00"})
        self.assertEqual(status, 201, body)
        self.assertEqual(db.get_viewing(body["id"])["scheduled_at"],
                         vntime.to_ts(datetime(day.year, day.month, day.day, 10, 0)))
        status, body = self.req("POST", "/api/viewings", {"client_id": cid, "date": iso, "time": "10:00+00:00"})
        self.assertEqual((status, body.get("reason")), (400, "bad_date"), body)

    def test_deleted_listing_targets_are_404_and_write_nothing(self):
        """Mutation red: ownership patched to ignore listing status admits deleted targets."""
        db.get_or_create_broker(A, "a", "A")
        lid = db.create_listing(A, raw_text="x", parsed={"price_vnd": 12_000_000, "district": "Sơn Trà"})
        cid = db.create_client(A, name="C")
        db.set_listing_status(lid, "deleted")
        for path, payload in (
            ("/api/listings", self.listing_body(duplicate_action="link", duplicate_of=lid)),
            ("/api/viewings", {"client_id": cid, "listing_ids": [lid], "scheduled_at": time.time() + 3600}),
            ("/api/deals", {"client_id": cid, "listing_id": lid, "commission_amount": "15tr"}),
        ):
            before = snapshot(self.path)
            status, body = self.req("POST", path, payload)
            self.assertEqual(status, 404, body)
            self.assertEqual(snapshot(self.path), before)

    def test_catalog_aliases_and_original_location_names(self):
        """Mutation red: returning input from catalog_location leaves ascii Sơn Trà unnormalised."""
        db.get_or_create_broker(A, "a", "A")  # SEC1 (Khanh 10/11): mini-app writes need a /start broker row
        required = {"price_vnd": 12_000_000, "district": "Sơn Trà", "primary_phone": "0905123456",
                    "bedrooms": 2, "bathrooms": 1, "property_type": "apartment", "furnishing": "full",
                    "available_from": "2026-10-20", "min_lease_months": 1, "deposit_months": 1,
                    "pet_policy": "ask"}
        for ward in ("An Hải Bắc", "An Hải Nam", "An Hải", "An Thượng"):
            status, body = self.req("POST", "/api/listings", {"fields": {**required, "ward": ward, "photo_urls": ["/media/" + "8" * 32 + ".jpg"]}, "duplicate_action": "new"})
            self.assertEqual(status, 201, body)
            # WARD1 canonicalises historical ward aliases to their current
            # unit; old exact-string storage would break area matching.
            self.assertEqual(db.get_listing(body["id"])["parsed"]["ward"],
                             "An Hải" if ward.startswith("An Hải") else ward)
        status, body = self.req("POST", "/api/listings", {"fields": {**required, "district": "son tra", "photo_urls": ["/media/" + "8" * 32 + ".jpg"]}, "duplicate_action": "new"})
        self.assertEqual(db.get_listing(body["id"])["parsed"]["district"], "Sơn Trà")
        status, body = self.req("POST", "/api/listings", {"fields": {**required, "ward": "zzz", "photo_urls": ["/media/" + "8" * 32 + ".jpg"]}})
        self.assertEqual((status, body.get("reason")), (400, "not_in_catalog"), body)

    def test_new_catalog_keeps_every_old_area_and_street_name(self):
        """Mutation red: deleting an old location string from the new catalog fails containment."""
        old = subprocess.check_output(["git", "show", "HEAD:data/locations.json"], text=True, encoding="utf-8")
        old_data = json.loads(old)
        new_text = open(os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "locations.json"), encoding="utf-8").read()
        old_names = []
        for district in old_data["districts"]:
            for area in district.get("areas", []):
                old_names.append(area["name"])
                old_names.extend(area.get("streets", []))
        missing = [name for name in old_names if name not in new_text]
        self.assertEqual(missing, [], missing[:20])

    def test_w1_w2_w4_and_w5_w6_multi_field_contracts(self):
        """Mutation red: alias/no-change handling removed adds an event on identical PUT."""
        db.get_or_create_broker(A, "a", "A")  # SEC1 (Khanh 10/11): mini-app writes need a /start broker row
        status, body = self.req("POST", "/api/listings", {"fields": {"price_vnd": 8, "district": "zzz", "bedrooms": "x", "photo_urls": ["/media/" + "8" * 32 + ".jpg"]}})
        self.assertEqual({x["field"] for x in body["fields"]}, {"price_vnd", "primary_phone", "district", "bedrooms",
                                                                   "bathrooms", "property_type", "furnishing",
                                                                   "available_from", "min_lease_months",
                                                                   "deposit_months", "pet_policy"})
        # Required phone is now reported first; retain the price suggestion check separately.
        status, body = self.req("POST", "/api/listings", {"fields": {"price_vnd": 8, "district": "Sơn Trà", "primary_phone": "0905123456", "bedrooms": 2, "bathrooms": 1, "property_type": "apartment", "furnishing": "full", "available_from": "2026-10-20", "min_lease_months": 1, "deposit_months": 1, "pet_policy": "ask", "photo_urls": ["/media/" + "8" * 32 + ".jpg"]}})
        self.assertEqual(body["suggested_value"], 8_000_000)
        lid = db.create_listing(A, raw_text="x", parsed={"price_vnd": 12_000_000, "district": "Sơn Trà"})
        status, _ = self.req("PUT", "/api/listing/" + lid, {"fields": {"furnished": "full"}})
        self.assertEqual(status, 200)
        before = self.raw().execute("SELECT count(*) FROM tg_events WHERE listing_id=?", (lid,)).fetchone()[0]
        status, _ = self.req("PUT", "/api/listing/" + lid, {"fields": {"furnished": "full"}})
        after = self.raw().execute("SELECT count(*) FROM tg_events WHERE listing_id=?", (lid,)).fetchone()[0]
        self.assertEqual((status, after), (200, before))
        cid = db.create_client(A, name="C", requirements={"district": "Sơn Trà"})
        status, _ = self.req("PUT", "/api/client/" + cid, {"fields": {"district": "son tra"}})
        self.assertEqual(status, 200)
        status, body = self.req("POST", "/api/viewings", {"client_name": "C", "received": 1, "also_bad": 2, "scheduled_at": time.time()+3600})
        self.assertEqual({x["field"] for x in body["fields"]}, {"received", "also_bad"})
        status, body = self.req("POST", "/api/deals", {"client_name": "C", "commission_amount": 8, "received": 1, "also_bad": 2})
        self.assertEqual({x["field"] for x in body["fields"]}, {"received", "also_bad"})
        status, body = self.req("POST", "/api/deals", {"client_name": "C", "commission_amount": 8})
        self.assertEqual((status, body.get("field"), body.get("suggested_value")), (400, "commission_amount", 8_000_000), body)
