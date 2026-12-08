"""Read-route contracts: enrichment, ownership, and no database writes."""
import os
import time
import json
import unittest
from urllib.parse import quote
from unittest.mock import patch

import test_flows
import db
from test_backend_hardening import HTTPCase, A, B, snapshot
import api
import api_clients_deals as api2
import server
from db.core import connect


class TestReadRoutes(HTTPCase):
    def test_profile_home_and_listings_all_exclude_deleted_listing_counts(self):
        self.world()
        for _ in range(3):
            db.create_listing(A, status="deleted", parsed={"price_vnd": 10_000_000})
        status, profile = self.req("GET", "/api/profile")
        self.assertEqual(status, 200, profile)
        status, home = self.req("GET", "/api/today")
        self.assertEqual(status, 200, home)
        status, listings = self.req("GET", "/api/listings?limit=1")
        self.assertEqual(status, 200, listings)
        self.assertEqual(profile["stats"]["total_listings"], listings["total"])
        self.assertEqual(home["counts"]["listings"], listings["total"])
        self.assertEqual(home["status_counts"], listings["status_counts"])

    def test_today_status_counts_equal_listings_status_counts(self):
        self.world()
        db.create_listing(A, status="negotiating", parsed={"price_vnd": 11_000_000})
        db.create_listing(A, status="deleted", parsed={"price_vnd": 12_000_000})
        _, today = self.req("GET", "/api/today")
        _, listings = self.req("GET", "/api/listings?limit=1")
        self.assertEqual(today["status_counts"], listings["status_counts"])

    def test_deals_months_uses_one_summary_and_matches_month_responses(self):
        import datetime as dt
        from db import vntime
        self.world()
        db.update_broker(A, tier="pro")
        now = vntime.now()
        current = dt.datetime(now.year, now.month, 1)
        previous = dt.datetime(now.year if now.month > 1 else now.year - 1,
                               now.month - 1 if now.month > 1 else 12, 10)
        paid = db.create_deal(A, client_name="paid", commission_vnd=2_000_000,
                              closed_at=vntime.to_ts(current))
        db.mark_deal_paid(paid)
        # DEAL30: only a deal whose renter came from TrueNest is owed (fee switch on).
        from deal30_old_helpers import truenest_client
        with patch.dict(os.environ, {"TRUENEST_FEE_ENABLED": "true"}):
            db.create_deal(A, client_id=truenest_client(A, name="owed"), client_name="owed",
                           commission_vnd=3_000_000, closed_at=vntime.to_ts(previous))
        status, data = self.req("GET", "/api/deals?months=2")
        self.assertEqual(status, 200, data)
        self.assertEqual(len(data["by_month"]), 2)
        for row in data["by_month"]:
            status, single = self.req("GET", "/api/deals?month=" + row["month"])
            self.assertEqual(status, 200, single)
            self.assertEqual(row["paid_count"], len(single["closed"]))
            # RD: the headline is every closed deal, not only paid fees.
            self.assertEqual(row["total_commission_vnd"], single["month_total"])
            self.assertEqual(row["paid_commission_vnd"], sum(
                d["commission_vnd"] for d in single["closed"]))
            # DEAL30: an own client's unpaid deal owes nothing, so only the TrueNest "owed" deal is counted.
            owing = [d for d in single["negotiating"] if d["client_name"] == "owed"]
            self.assertEqual(row["owed_count"], len(owing))
            self.assertEqual(row["owed_commission_vnd"], sum(
                d["commission_vnd"] for d in owing))
        for invalid in ("0", "13", "x"):
            status, body = self.req("GET", "/api/deals?months=" + invalid)
            self.assertEqual((status, body["error"]), (400, "bad_field"))

    def test_enriched_reads_and_booking_list_are_owned_and_side_effect_free(self):
        ids = self.world()
        # Set the required tier before the snapshot: an expired Pro tier is
        # deliberately normalised to free by the gate on first access.
        db.update_broker(A, tier="pro")
        db.create_share_booking(ids[A]["share"], A, "Lan", "0901",
                                listing_id=ids[A]["listing"],
                                preferred_date="2026-10-18", note="Buổi chiều")
        # PENDVIEW 23/11: /api/today reads the renter tables, migrated at real startup.
        # H7 07/12: the funnel tables (and share_contact_clicks.listing_id) are created by the first open/click; a
        # fresh test DB has none yet, so create them here (before renter._ensure: DDL bumps the schema cookie its mark keeps) as a migrated server would.
        import sqlite3
        from contextlib import closing
        from db import funnel
        with closing(sqlite3.connect(self.path)) as conn:
            funnel.migrate(conn)
            funnel._ensure_clicks(conn)
            conn.commit()
        from db import renter
        renter._ensure(self.path)
        before = snapshot(self.path)
        calls = [
            ("GET", "/api/today"),
            ("GET", "/api/listings?q=" + quote("Sơn")),
            ("GET", f"/api/listing/{ids[A]['listing']}"),
            ("GET", "/api/clients?q=Khach"),
            ("GET", f"/api/client/{ids[A]['client']}"),
            ("GET", f"/api/shares?client_id={ids[A]['client']}"),
            ("GET", "/api/viewings?scope=all"),
            ("GET", "/api/deals"),
            ("GET", "/api/profile"),
            ("GET", f"/api/share/{ids[A]['share']}"),
            ("GET", "/api/share-bookings"),
            ("GET", f"/api/client/{ids[A]['client']}/matches"),
            ("GET", f"/api/listing/{ids[A]['listing']}/clients"),
            ("POST", "/api/listings/parse"),
            ("POST", "/api/clients/parse"),
            ("GET", "/api/templates"),
            ("GET", "/api/premium/status"),
        ]
        for method, path in calls:
            body = {"text": "2PN Sơn Trà 10tr"} if path.endswith("listings/parse") else (
                {"text": "Lan 0901 cần 2PN 10tr"} if path.endswith("clients/parse") else None)
            status, data = self.req(method, path, body)
            self.assertEqual(status, 200, (method, path, data))
            self.assertEqual(snapshot(self.path), before, (method, path))
        status, data = self.req("GET", "/api/share-bookings")
        self.assertEqual(data["items"][0]["note"], "Buổi chiều")
        self.assertEqual(data["items"][0]["share_view_count"], 0)

    def test_new_owned_read_paths_hide_another_brokers_data(self):
        ids = self.world()
        for path in (f"/api/client/{ids[A]['client']}/matches",
                     f"/api/listing/{ids[A]['listing']}/clients",
                     f"/api/share/{ids[A]['share']}",
                     f"/api/shares?client_id={ids[A]['client']}"):
            before = snapshot(self.path)
            status, data = self.req("GET", path, broker=B)
            self.assertEqual(status, 404, (path, data))
            self.assertEqual(snapshot(self.path), before, path)

    def test_match_scores_are_the_cross_broker_score_and_empty_is_an_empty_list(self):
        ids = self.world()
        db.update_broker(A, tier="pro")  # RX/C7: matching needs Pro
        import db.matching as matching
        row = db.get_listing(ids[A]["listing"])
        client = db.get_client(ids[A]["client"])
        status, data = self.req("GET", f"/api/client/{ids[A]['client']}/matches?include_stale=1")
        self.assertEqual(status, 200, data)
        self.assertEqual(data["items"][0]["match_score"], matching.score(row, client))
        db.update_client(ids[A]["client"], status="cancelled")
        status, data = self.req("GET", f"/api/listing/{ids[A]['listing']}/clients")
        self.assertEqual((status, data["items"]), (200, []))

    def test_form_prefill_read_ids_are_owned_by_current_broker(self):
        ids = self.world()
        # The new-form route may carry these IDs, but the option/read endpoints
        # must never expose another broker's records to the current broker.
        for path in (f"/api/client/{ids[B]['client']}",
                     f"/api/listing/{ids[B]['listing']}"):
            status, data = self.req("GET", path, broker=A)
            self.assertEqual((status, data.get("error")), (404, "not_found"), path)
        status, clients = self.req("GET", "/api/clients", broker=A)
        self.assertEqual(status, 200)
        self.assertNotIn(ids[B]["client"], {row["id"] for row in clients["clients"]})
        status, listings = self.req("GET", "/api/listings", broker=A)
        self.assertEqual(status, 200)
        self.assertNotIn(ids[B]["listing"], {row["id"] for row in listings["items"]})

    def test_unauthenticated_new_reads_stay_json_401(self):
        status, data = self.req("GET", "/api/templates", auth=False)
        self.assertEqual((status, data["error"]), (401, "unauthorized"))

    def test_client_sent_listing_dict_is_enriched_over_http(self):
        ids = self.world()
        db.record_sent_listings(ids[A]["client"], [ids[A]["listing"]], broker_id=A)
        # The pre-fix reader deduplicated the dict itself and the real HTTP
        # handler converted its TypeError into a 500.
        def old_listing_titles(_broker, listing_ids):
            list(dict.fromkeys(x for x in listing_ids if x))
            return {}

        def old_client_api(broker_id, client_id):
            client = db.get_client(client_id)
            db.listing_titles(broker_id, client.get("sent_listings") or [])
            return {}, 200

        with patch.object(db, "listing_titles", side_effect=old_listing_titles), \
             patch.object(api2, "get_client_api", side_effect=old_client_api):
            old_status, _ = self.req("GET", f"/api/client/{ids[A]['client']}")
        self.assertEqual(old_status, 500)
        status, data = self.req("GET", f"/api/client/{ids[A]['client']}")
        self.assertEqual(status, 200, data)
        self.assertEqual(data["sent_listings"][0]["id"], ids[A]["listing"])
        # LISTNAME G2/G10: db/listing_rules.py listing_display_name owns punctuation;
        # this reader test checks that the HTTP payload preserves the listing meaning.
        title = data["sent_listings"][0]["title"]
        self.assertIn("2PN", title)
        self.assertIn("Sơn Trà", title)
        self.assertIn("sent_at", data["sent_listings"][0])

    def test_listings_total_matches_home_count_above_200(self):
        self.world()
        for _ in range(205):
            db.create_listing(A, status="submitted",
                              parsed={"price_vnd": 10_000_000, "bedrooms": 2})
        for _ in range(3):
            db.create_listing(A, status="deleted",
                              parsed={"price_vnd": 10_000_000, "bedrooms": 2})
        status, listings = self.req("GET", "/api/listings?limit=1")
        self.assertEqual(status, 200, listings)
        status, home = self.req("GET", "/api/today")
        self.assertEqual(status, 200, home)
        self.assertEqual(listings["total"], sum(listings["status_counts"].values()))
        self.assertEqual(listings["total"], home["counts"]["listings"])
        status, filtered = self.req("GET", "/api/listings?bedrooms=2&limit=1")
        self.assertEqual(status, 200, filtered)
        self.assertEqual(filtered["total"], listings["total"])
        status, deleted = self.req("GET", "/api/listings?status=deleted")
        self.assertEqual(status, 200, deleted)
        self.assertEqual(deleted["total"], 3)
        self.assertTrue(all(x["status"] == "deleted" for x in deleted["items"]))
        self.assertNotIn("deleted", deleted["status_counts"])

    def test_propose_get_is_read_only_and_release_is_idempotent_and_owned(self):
        self.world()
        # This test exercises read/release mechanics, not the new debt gate.
        with connect() as conn:
            # The read/release contract below is independent of RS7's new
            # upfront debt refusal, so clear both fixture brokers' fees.
            conn.execute("UPDATE deals SET paid = 1 WHERE broker_id IN (?, ?)",
                         (A, B))
            conn.commit()
        client_id = db.create_client(A, name="No eligible listings",
                                     requirements={"max_price": 1_000_000})
        request_id = db.create_match_request(A, client_id, "2PN dưới 1đ")
        db.add_match_response(request_id, A)

        before = snapshot(self.path)
        status, data = self.req("GET", f"/api/propose/{request_id}")
        self.assertEqual(status, 200, data)
        self.assertTrue(data["can_release"])
        self.assertFalse(data["slot_released"])
        self.assertEqual(snapshot(self.path), before)

        before_b = snapshot(self.path)
        status, data = self.req("GET", f"/api/propose/{request_id}", broker=B)
        self.assertEqual(status, 200, data)
        self.assertFalse(data["has_slot"])
        self.assertEqual(snapshot(self.path), before_b)
        status, data = self.req("POST", f"/api/propose/{request_id}/release", {}, broker=B)
        self.assertEqual((status, data), (200, {"released": False}))
        self.assertEqual(snapshot(self.path), before_b)

        status, data = self.req("POST", f"/api/propose/{request_id}/release", {})
        self.assertEqual((status, data), (200, {"released": True}))
        after_release = snapshot(self.path)
        status, data = self.req("POST", f"/api/propose/{request_id}/release", {})
        self.assertEqual((status, data), (200, {"released": False}))
        self.assertEqual(snapshot(self.path), after_release)

    def test_matches_keep_shared_order_and_summarize_only_the_page(self):
        ids = self.world()
        db.update_broker(A, tier="pro")  # RX/C7: matching needs Pro
        for n in range(40):
            db.create_listing(A, status="submitted",
                              parsed={"price_vnd": 8_000_000 + n,
                                      "bedrooms": 2, "district": "Sơn Trà"},
                              photo_file_ids=["photo"])
        client = db.get_client(ids[A]["client"])
        import db.matching as matching
        expected = matching.client_matches(A, client, limit=7)["items"]
        calls = 0
        original = api.listing_summary

        def counted(row):
            nonlocal calls
            calls += 1
            return original(row)

        with patch.object(api, "listing_summary", side_effect=counted):
            status, data = self.req("GET", f"/api/client/{ids[A]['client']}/matches?limit=7")
        self.assertEqual(status, 200, data)
        self.assertEqual([x["id"] for x in data["items"]],
                         [x["listing"]["id"] for x in expected])
        self.assertEqual(calls, 7)
        row = db.get_listing(ids[A]["listing"])
        self.assertEqual(api.listing_summary(row)["has_post"],
                         bool(db.get_saved_post_langs(row["id"])))

    def test_matches_report_total_before_limit(self):
        ids = self.world()
        db.update_broker(A, tier="pro")  # RX/C7: matching needs Pro
        for _ in range(105):
            db.create_listing(A, status="submitted",
                              parsed={"price_vnd": 10_000_000, "bedrooms": 2,
                                      "district": "Sơn Trà"}, photo_file_ids=["photo"])

        status, data = self.req(
            "GET", f"/api/client/{ids[A]['client']}/matches?limit=100")
        self.assertEqual(status, 200, data)
        self.assertEqual(len(data["items"]), 100)
        self.assertEqual(data["total"], 106)

    def test_deleted_listings_are_excluded_from_matches_and_propose_counts(self):
        ids = self.world()
        # Keep the proposal screen reachable for this listing-filter contract;
        # GET /api/propose now correctly refuses an unpaid broker.
        with connect() as conn:
            conn.execute("UPDATE deals SET paid = 1 WHERE broker_id = ?", (A,))
            conn.commit()
        db.update_broker(A, tier="pro")  # RX/C7: matching needs Pro
        deleted_id = db.create_listing(
            A, status="deleted",
            parsed={"price_vnd": 10_000_000, "bedrooms": 2, "district": "Sơn Trà"})

        status, matches = self.req(
            "GET", f"/api/client/{ids[A]['client']}/matches?include_stale=1")
        self.assertEqual(status, 200, matches)
        self.assertNotIn(deleted_id, [item["id"] for item in matches["items"]])
        self.assertNotIn("status", matches["hidden"]["hard"])

        status, propose = self.req("GET", f"/api/propose/{ids[A]['request']}")
        self.assertEqual(status, 200, propose)
        self.assertNotIn(deleted_id, [item["id"] for item in propose["listings"]])
        self.assertNotIn("status", propose["failed_summary"])

    def test_match_and_listing_client_bad_or_nonpositive_limit(self):
        ids = self.world()
        db.update_broker(A, tier="pro")  # RX/C7: matching needs Pro
        for path in (f"/api/client/{ids[A]['client']}/matches?limit=abc",
                     f"/api/listing/{ids[A]['listing']}/clients?limit=abc"):
            status, data = self.req("GET", path)
            self.assertEqual((status, data["error"]), (400, "bad_request"), data)
        status, data = self.req("GET", f"/api/client/{ids[A]['client']}/matches?limit=0")
        self.assertEqual(status, 200, data)
        self.assertLessEqual(len(data["items"]), 30)

    def test_free_broker_gets_tier_required_on_both_matching_reads(self):
        """PLANRULES §2: Free may read both directions of automatic matching."""
        ids = self.world()
        db.update_broker(A, tier="free")
        for path in (f"/api/client/{ids[A]['client']}/matches",
                     f"/api/listing/{ids[A]['listing']}/clients"):
            status, data = self.req("GET", path)
            self.assertEqual(status, 200, (path, data))
            self.assertIsInstance(data.get("items"), list, (path, data))

    def test_every_get_list_route_hides_broker_a_data_and_detects_owner_mutations(self):
        ids = self.world()
        db.update_client(ids[A]["client"], name="Only-A-Client", phone="0900-A")
        db.update_broker(A, display_name="Only-A-Broker")
        db.create_share_booking(ids[A]["share"], A, "Only-A-Booking", "0900-A",
                                listing_id=ids[A]["listing"])
        db.create_template(B, "context", "{client_name} {client_phone}")
        secrets = {str(A), ids[A]["listing"], ids[A]["client"], ids[A]["share"],
                   "Only-A-Client", "Only-A-Broker", "Only-A-Booking", "0900-A"}
        routes = [r for r in server.ROUTES
                  if r.method == "GET" and not r.public and not r.params]
        self.assertTrue(routes, "GET list-route matrix must not be empty")

        def path_for(route):
            if route.pattern == "/api/templates":
                return f"{route.pattern}?client_id={ids[A]['client']}&listing_id={ids[A]['listing']}"
            return route.pattern

        def assert_clean():
            for route in routes:
                status, data = self.req("GET", path_for(route), broker=B)
                self.assertNotEqual(status, 500, (route.pattern, data))
                payload = json.dumps(data, ensure_ascii=False)
                for secret in secrets:
                    self.assertNotIn(secret, payload, (route.pattern, secret, data))

        assert_clean()
        real_bookings = db.broker_share_bookings
        with patch.object(db, "broker_share_bookings", side_effect=lambda _broker: real_bookings(A)):
            with self.assertRaises(AssertionError):
                assert_clean()
        real_shares = db.share_pages_for_client
        with patch.object(db, "share_pages_for_client",
                          side_effect=lambda _broker, client_id=None: real_shares(A, client_id)):
            with self.assertRaises(AssertionError):
                assert_clean()
        a_client = db.get_client(ids[A]["client"])
        real_client = api2.db.get_client

        def unchecked_client(client_id):
            if client_id == ids[A]["client"]:
                return {**a_client, "broker_id": B}
            return real_client(client_id)

        with patch.object(api2.db, "get_client", side_effect=unchecked_client):
            with self.assertRaises(AssertionError):
                assert_clean()
