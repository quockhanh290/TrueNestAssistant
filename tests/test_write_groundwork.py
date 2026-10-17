"""Round A write API groundwork behaviours."""
import os
import sqlite3
import tempfile
import unittest
import http.client
import json
import hashlib
import threading
from unittest.mock import patch

os.environ.setdefault("BOT_DB_PATH", os.path.join(tempfile.gettempdir(), "tn_write_groundwork.db"))
import config
import db
from db.validate import FieldError
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(__file__)), "webapp"))
import server


class TestWriteGroundwork(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = os.path.join(self.tmp.name, "db.sqlite")
        self.old = config.DB_PATH
        config.DB_PATH = self.path
        db.init_db()
        db.get_or_create_broker(1, "broker", "Broker")

    def tearDown(self):
        config.DB_PATH = self.old
        self.tmp.cleanup()

    def test_client_budget_below_unit_suggests_millions(self):
        with self.assertRaises(FieldError) as caught:
            db.create_client(1, name="A", requirements={"max_price": 15})
        self.assertEqual(caught.exception.field, "budget_max")
        self.assertEqual(caught.exception.reason, "price_maybe_millions")
        self.assertEqual(caught.exception.suggested_value, 15_000_000)

    def test_client_budget_range_and_order_are_enforced(self):
        with self.assertRaisesRegex(FieldError, "out_of_range"):
            db.create_client(1, name="A", requirements={"min_price": 999_999})
        with self.assertRaisesRegex(FieldError, "min_gt_max"):
            db.create_client(1, name="A", requirements={"min_price": 20_000_000, "max_price": 15_000_000})

    def test_commission_range_and_below_unit_are_enforced(self):
        with self.assertRaises(FieldError) as caught:
            db.create_deal(1, commission_vnd=15)
        self.assertEqual(caught.exception.reason, "price_maybe_millions")
        self.assertEqual(caught.exception.suggested_value, 15_000_000)
        with self.assertRaisesRegex(FieldError, "out_of_range"):
            db.create_deal(1, commission_vnd=99_999)

    def test_client_notes_and_new_fields_round_trip(self):
        cid = db.create_client(1, name="A", requirements={"move_in_date": "2026-11-01", "pets": "1 mèo", "lease_months": 12})
        self.assertTrue(db.update_client(cid, broker_id=1, notes="ghi chú"))
        row = db.get_client(cid, broker_id=1)
        self.assertEqual((row["notes"], row["move_in_date"], row["pets"], row["lease_months"]), ("ghi chú", "2026-11-01", "1 mèo", 12))

    def test_client_detail_exposes_empty_new_fields_as_null(self):
        from api_clients_deals import get_client_api
        cid = db.create_client(1, name="A")
        data, status = get_client_api(1, cid)
        self.assertEqual(status, 200)
        self.assertEqual((data["move_in_date"], data["pets"], data["lease_months"]),
                         (None, None, None))

    def test_listing_detail_reads_parsed_description_not_raw_text(self):
        from api import listing_detail
        lid = db.create_listing(1, raw_text="raw cũ", parsed={"description": "mô tả đã tách"})
        self.assertEqual(listing_detail(db.get_listing(lid))["description"], "mô tả đã tách")

    def test_zero_budget_is_out_of_range_and_zero_commission_must_be_positive(self):
        with self.assertRaisesRegex(FieldError, "out_of_range"):
            db.create_client(1, name="A", requirements={"max_price": 0})
        with self.assertRaisesRegex(FieldError, "must_be_positive"):
            db.create_deal(1, commission_vnd=0)

    def test_update_client_collects_all_field_errors(self):
        cid = db.create_client(1, name="A")
        with self.assertRaises(FieldError) as caught:
            db.update_client(cid, broker_id=1, budget_max=0, bedrooms="two")
        self.assertEqual({e["field"] for e in caught.exception.fields},
                         {"budget_max", "bedrooms"})

    def test_put_client_clears_new_fields_with_none_or_empty_string(self):
        cid = db.create_client(1, name="A", requirements={
            "move_in_date": "2026-11-01", "pets": "mèo", "lease_months": 12})
        with patch.object(server, "DEV_MODE", True):
            srv = server.Server(("127.0.0.1", 0), server.Handler)
            th = threading.Thread(target=srv.serve_forever, daemon=True); th.start()
            try:
                c = http.client.HTTPConnection("127.0.0.1", srv.server_address[1])
                c.request("PUT", f"/api/client/{cid}?demo=1&broker_id=1",
                          json.dumps({"fields": {"move_in_date": None, "pets": "", "lease_months": None}}),
                          {"Content-Type": "application/json"})
                r = c.getresponse(); self.assertEqual(r.status, 200); r.read(); c.close()
            finally:
                srv.shutdown(); srv.server_close()
        row = db.get_client(cid, broker_id=1)
        self.assertEqual((row["move_in_date"], row["pets"], row["lease_months"]),
                         (None, None, None))

    def test_unknown_client_field_is_not_silently_ignored(self):
        cid = db.create_client(1, name="A")
        with self.assertRaisesRegex(FieldError, "unknown_field"):
            db.update_client(cid, broker_id=1, mystery="x")

    def test_client_update_checks_the_saved_other_budget_bound(self):
        cid = db.create_client(1, name="A", requirements={"min_price": 10_000_000,
                                                             "max_price": 20_000_000})
        with self.assertRaisesRegex(FieldError, "min_gt_max"):
            db.update_client(cid, broker_id=1, budget_min=25_000_000)

    def test_init_db_twice_leaves_schema_and_rows_unchanged(self):
        db.create_client(1, name="A")
        c = sqlite3.connect(self.path)
        try:
            before_schema = c.execute("SELECT type,name,tbl_name,sql FROM sqlite_master ORDER BY type,name").fetchall()
            before_rows = {t: c.execute(f"SELECT count(*) FROM {t}").fetchone()[0] for t in ("clients", "deals", "write_keys")}
        finally:
            c.close()
        db.init_db()
        c = sqlite3.connect(self.path)
        try:
            self.assertEqual(before_schema, c.execute("SELECT type,name,tbl_name,sql FROM sqlite_master ORDER BY type,name").fetchall())
            self.assertEqual(before_rows, {t: c.execute(f"SELECT count(*) FROM {t}").fetchone()[0] for t in ("clients", "deals", "write_keys")})
        finally:
            c.close()

    def test_init_db_migrates_old_client_deal_and_listing_rows_without_data_loss(self):
        c = sqlite3.connect(self.path)
        try:
            c.executescript("""
                DROP TABLE clients; DROP TABLE deals; DROP TABLE tg_listings;
                CREATE TABLE clients (id TEXT PRIMARY KEY, broker_id INTEGER, name TEXT, phone TEXT,
                  budget_min REAL, budget_max REAL, bedrooms REAL, district TEXT, property_type TEXT,
                  requirements_raw TEXT, status TEXT, notes TEXT, viewed_listings TEXT,
                  created_at REAL, updated_at REAL);
                CREATE TABLE deals (id TEXT PRIMARY KEY, broker_id INTEGER, client_id TEXT,
                  client_name TEXT, listing_id TEXT, commission_vnd REAL, paid INTEGER,
                  closed_at REAL, notes TEXT, created_at REAL, updated_at REAL);
                CREATE TABLE tg_listings (id TEXT PRIMARY KEY, broker_id INTEGER, raw_text TEXT,
                  photo_file_ids TEXT, parsed TEXT, missing_fields TEXT, status TEXT, view_count INTEGER,
                  inquiry_count INTEGER, duplicate_of TEXT, created_at REAL, updated_at REAL);
                INSERT INTO clients VALUES ('old-client', 1, 'Giữ nguyên', '', 1, 2, NULL, '', '', '', 'new', '', '[]', 10, 11);
                INSERT INTO deals VALUES ('old-deal', 1, NULL, '', NULL, 123, 0, 12, '', 13, 14);
                INSERT INTO tg_listings VALUES ('old-listing', 1, 'raw giữ nguyên', '[]', '{}', '[]', 'draft', 0, 0, NULL, 15, 16);
            """)
            c.commit()
        finally:
            c.close()
        db.init_db(); db.init_db()
        c = sqlite3.connect(self.path)
        try:
            self.assertTrue({"move_in_date", "pets", "lease_months"} <= {r[1] for r in c.execute("PRAGMA table_info(clients)")})
            self.assertIn("received_at", {r[1] for r in c.execute("PRAGMA table_info(deals)")})
            self.assertIn("private_note", {r[1] for r in c.execute("PRAGMA table_info(tg_listings)")})
            self.assertEqual(c.execute("SELECT name FROM clients WHERE id = 'old-client'").fetchone()[0], "Giữ nguyên")
            self.assertEqual(c.execute("SELECT commission_vnd FROM deals WHERE id = 'old-deal'").fetchone()[0], 123)
            self.assertEqual(c.execute("SELECT raw_text FROM tg_listings WHERE id = 'old-listing'").fetchone()[0], "raw giữ nguyên")
        finally:
            c.close()

    def test_deal_starts_waiting_for_commission(self):
        did = db.create_deal(1, commission_vnd=100_000)
        self.assertIsNone(db.get_deal(did)["received_at"])

    def test_idempotency_key_replays_same_body_without_running_handler_twice(self):
        calls = []
        route = server.Route("POST", "/api/test-idempotent", lambda r: (calls.append(r.body) or {"ok": True}, 201), idempotent=True)
        with patch.object(server, "DEV_MODE", True), patch.object(server, "ROUTES", server.ROUTES + [route]):
            srv = server.Server(("127.0.0.1", 0), server.Handler)
            th = threading.Thread(target=srv.serve_forever, daemon=True); th.start()
            try:
                def post(body):
                    c = http.client.HTTPConnection("127.0.0.1", srv.server_address[1])
                    c.request("POST", "/api/test-idempotent?demo=1&broker_id=1", json.dumps(body), {"Content-Type": "application/json", "Idempotency-Key": "k"})
                    r = c.getresponse(); result = (r.status, json.loads(r.read()), r.getheader("Idempotent-Replay")); c.close(); return result
                self.assertEqual(post({"x": 1}), (201, {"ok": True}, None))
                self.assertEqual(post({"x": 1}), (201, {"ok": True}, "true"))
                self.assertEqual(post({"x": 2})[0], 422)
                self.assertEqual(calls, [{"x": 1}])
            finally:
                srv.shutdown(); srv.server_close()

    def test_idempotency_concurrent_claim_never_turns_integrity_error_into_500(self):
        entered, release, calls = threading.Event(), threading.Event(), []
        def handler(r):
            calls.append(1); entered.set(); release.wait(2); return {"ok": True}, 201
        route = server.Route("POST", "/api/test-idempotent-race", handler, idempotent=True)
        with patch.object(server, "DEV_MODE", True), patch.object(server, "ROUTES", server.ROUTES + [route]):
            srv = server.Server(("127.0.0.1", 0), server.Handler)
            th = threading.Thread(target=srv.serve_forever, daemon=True); th.start()
            try:
                def post():
                    c = http.client.HTTPConnection("127.0.0.1", srv.server_address[1])
                    c.request("POST", "/api/test-idempotent-race?demo=1&broker_id=1", "{}", {"Content-Type": "application/json", "Idempotency-Key": "race"})
                    r = c.getresponse(); out = r.status; r.read(); c.close(); return out
                first = threading.Thread(target=lambda: results.append(post()))
                results = []; first.start(); self.assertTrue(entered.wait(1))
                second = threading.Thread(target=lambda: results.append(post())); second.start()
                second.join(2); release.set(); first.join(2)
                self.assertEqual(calls, [1]); self.assertTrue(set(results) <= {201, 409})
            finally:
                srv.shutdown(); srv.server_close()

    def test_idempotency_400_and_stale_placeholder_can_be_retried(self):
        calls = []
        route = server.Route("POST", "/api/test-idempotent-retry", lambda r: (calls.append(1) and ({"error": "bad"}, 400)) or ({"error": "bad"}, 400), idempotent=True)
        with patch.object(server, "DEV_MODE", True), patch.object(server, "ROUTES", server.ROUTES + [route]):
            srv = server.Server(("127.0.0.1", 0), server.Handler); th = threading.Thread(target=srv.serve_forever, daemon=True); th.start()
            try:
                def post(key):
                    c = http.client.HTTPConnection("127.0.0.1", srv.server_address[1]); c.request("POST", "/api/test-idempotent-retry?demo=1&broker_id=1", "{}", {"Content-Type": "application/json", "Idempotency-Key": key}); r = c.getresponse(); code = r.status; r.read(); c.close(); return code
                self.assertEqual(post("retry"), 400); self.assertEqual(post("retry"), 400); self.assertEqual(calls, [1, 1])
                conn = db.connect()
                try:
                    conn.execute("INSERT INTO write_keys (broker_id,key,route,body_hash,created_at) VALUES (?,?,?,?,?)", (1, "stale", route.pattern, hashlib.sha256(b"{}").hexdigest(), __import__("time").time() - 121)); conn.commit()
                finally:
                    conn.close()
                self.assertEqual(post("stale"), 400); self.assertEqual(calls, [1, 1, 1])
            finally:
                srv.shutdown(); srv.server_close()

    def test_no_production_route_is_idempotent_in_round_a(self):
        self.assertFalse(any(route.idempotent for route in server.ROUTES))

    def test_too_large_json_body_is_413_before_the_handler(self):
        calls = []
        route = server.Route("POST", "/api/test-body-limit",
                             lambda r: (calls.append(r.body) or {"ok": True}, 200),
                             public=True)
        with patch.object(server, "ROUTES", server.ROUTES + [route]):
            srv = server.Server(("127.0.0.1", 0), server.Handler)
            th = threading.Thread(target=srv.serve_forever, daemon=True); th.start()
            try:
                c = http.client.HTTPConnection("127.0.0.1", srv.server_address[1])
                c.request("POST", "/api/test-body-limit", json.dumps({"x": "z" * (65 * 1024)}),
                          {"Content-Type": "application/json"})
                r = c.getresponse()
                self.assertEqual((r.status, json.loads(r.read())), (413, {"error": "too_large"}))
                self.assertEqual(calls, [])
                c.close()
            finally:
                srv.shutdown(); srv.server_close()

    def test_init_data_header_authenticates_but_same_query_value_does_not(self):
        with patch.object(server, "DEV_MODE", False), patch.object(
                server, "validate_init_data",
                side_effect=lambda value, token: {"id": 1} if value == "header" else None):
            srv = server.Server(("127.0.0.1", 0), server.Handler)
            th = threading.Thread(target=srv.serve_forever, daemon=True); th.start()
            try:
                c = http.client.HTTPConnection("127.0.0.1", srv.server_address[1])
                c.request("GET", "/api/clients?init_data=header")
                r = c.getresponse()
                self.assertEqual((r.status, json.loads(r.read())), (401, {"error": "unauthorized"}))
                c.close()
                c = http.client.HTTPConnection("127.0.0.1", srv.server_address[1])
                c.request("GET", "/api/clients?init_data=header", headers={"X-Telegram-Init-Data": "header"})
                r = c.getresponse(); self.assertEqual(r.status, 200); r.read(); c.close()
            finally:
                srv.shutdown(); srv.server_close()

    def test_private_listing_note_never_appears_on_public_share_page(self):
        lid = db.create_listing(1, raw_text="public", parsed={"price_vnd": 10_000_000}, status="submitted")
        db.update_listing_field(lid, "private_note", "SECRET PRIVATE NOTE")
        token = db.create_share_page(1, [lid])
        import share
        html, status = share.render_share_page(token)
        self.assertEqual(status, 200)
        self.assertNotIn("SECRET PRIVATE NOTE", html)
