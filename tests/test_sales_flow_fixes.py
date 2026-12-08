"""Regression tests for the 17/10 sales-flow review.

Importing test_flows first intentionally reuses its isolated DB and bot mocks.
"""
import os
import http.client
import json
import logging
import sqlite3
import time
import unittest
from unittest.mock import patch
import pytest

import test_flows  # noqa: F401 -- establishes BOT_DB_PATH before imports
from test_flows import LinhFlowTest, MockUpdate

import db
import db.share as share_db
from broker_clients import feat_clients
from broker_clients import feat_sendclient
import webapp.share as public_share
from test_backend_hardening import HTTPCase
import server as web_server


class TestSalesFlowFixes(LinhFlowTest):
    def setUp(self):
        super().setUp()
        public_share._rate_hits.clear()

    def test_httpx_info_logging_is_disabled_to_avoid_bot_token_urls(self):
        self.assertGreaterEqual(logging.getLogger("httpx").getEffectiveLevel(), logging.WARNING)

    async def test_clients_command_releases_stale_listing_step_before_paste(self):
        uid = self.broker()
        ctx = self.ctx(uid)
        ctx.user_data["awaiting"] = {"listing_id": "tg:old", "field": "price_vnd"}
        await feat_clients.cmd_clients(MockUpdate(message=self._msg(uid, "/clients")), ctx)
        self.assertNotIn("awaiting", ctx.user_data)
        await self.cb(uid, "clients:new")
        await self.cb(uid, "clients:addmode:paste")
        await self.text(uid, "Tuan 0901234567 can 2PN duoi 15tr")
        await self.cb(uid, "clients:pasteok")
        self.assertEqual(db.count_clients(uid), 1)

    def test_client_message_never_contains_listing_owner_phone(self):
        owner_phone = "0909123456"
        listing = {"parsed": {"price_vnd": 12_000_000, "bedrooms": 2,
                               "district": "Sơn Trà", "primary_phone": owner_phone,
                               "owner_phone": owner_phone, "contact": owner_phone}}
        msg = feat_sendclient._build_client_message({"name": "Lan"}, [listing], "anh")
        self.assertNotIn(owner_phone, msg)

    async def test_single_listing_builder_strips_owner_phone_fallback(self):
        uid = self.broker()
        client_id = db.create_client(uid, "Lan")
        listing = self.listing(uid)
        owner_phone = "0909123456"
        parsed = dict(listing["parsed"])
        parsed["primary_phone"] = owner_phone
        db.update_listing(listing["id"], parsed=parsed)
        # owner_phone is not a key the DB layer accepts (BF2 Task 1): plant it
        # straight into the stored JSON to keep the fallback path covered.
        import json
        from contextlib import closing
        with closing(db.connect()) as conn:
            stored = json.loads(conn.execute(
                "SELECT parsed FROM tg_listings WHERE id = ?",
                (listing["id"],)).fetchone()["parsed"] or "{}")
            stored["owner_phone"] = owner_phone
            conn.execute("UPDATE tg_listings SET parsed = ? WHERE id = ?",
                         (json.dumps(stored, ensure_ascii=False), listing["id"]))
            conn.commit()
        await self.cb(uid, f"client:send:{client_id}:{listing['id']}")
        self.assertNotIn(owner_phone, self.outbox[-1]["text"])

    def test_booking_and_report_are_rate_limited_by_link_and_ip(self):
        uid = self.broker()
        listing = self.listing(uid)
        token = share_db.create_share_page(uid, [listing["id"]])
        # UX-FIX2 §2: bắt chọn buổi (thêm ngày + buổi hợp lệ để test vẫn kiểm đúng giới hạn tốc độ).
        payload = {"listing_id": listing["id"], "name": "Lan", "phone": "0901111111",
                   "preferred_date": (db.vntime.today() + __import__("datetime").timedelta(days=2)).isoformat(),
                   "band": "morning", "contact_channel": "call", "consent": True}  # UX-FIX2 §2 + VIEWINGTIME 1a: bắt chọn buổi và kênh
        for _ in range(3):
            self.assertEqual(public_share.handle_booking(token, payload, client_ip="203.0.113.1")[1], 200)
        body, code = public_share.handle_booking(token, payload, client_ip="203.0.113.1")
        self.assertEqual(code, 429)
        self.assertEqual(body["error"], "rate_limited")
        for _ in range(3):
            self.assertEqual(public_share.handle_report(token, {"listing_id": listing["id"], "reason": "price_wrong"}, client_ip="203.0.113.2")[1], 200)
        self.assertEqual(public_share.handle_report(token, {"listing_id": listing["id"], "reason": "price_wrong"}, client_ip="203.0.113.2")[1], 429)

    def test_reports_queue_without_automatic_penalty_and_accept_amenity(self):
        uid = self.broker()
        listing = self.listing(uid)
        token = share_db.create_share_page(uid, [listing["id"]])
        self.assertEqual(public_share.handle_report(
            token, {"listing_id": listing["id"], "reason": "rented"},
            client_ip="203.0.113.3")[1], 200)
        self.assertEqual((db.get_broker(uid) or {}).get("false_refresh_reports"), 0)
        self.assertFalse(any(n["ntype"] == "false_refresh_suspect"
                             for n in db.pop_unsent_notifications()))
        self.assertEqual(public_share.handle_report(
            token, {"listing_id": listing["id"], "reason": "amenity_wrong"},
            client_ip="203.0.113.4")[1], 200)
        reasons = [r["reason"] for r in share_db.list_recent_reports()]
        self.assertIn("rented", reasons)
        self.assertIn("amenity_wrong", reasons)
        self.assertTrue(all(r["penalty"] is None for r in share_db.list_recent_reports()))
        notices = db.pop_unsent_notifications()
        self.assertEqual(sum(n["ntype"] == "listing_report" for n in notices), 1)
        self.assertEqual(sum(n["ntype"] == "booking_created" for n in notices), 0)
        rented = next(r for r in share_db.list_recent_reports() if r["reason"] == "rented")
        self.assertIsNotNone(share_db.approve_listing_report_penalty(rented["id"]))
        self.assertEqual((db.get_broker(uid) or {}).get("false_refresh_reports"), 1)


    def test_cancelled_share_is_neutral_and_stranger_bookings_are_purged(self):
        uid = self.broker()
        listing = self.listing(uid)
        token = share_db.create_share_page(uid, [listing["id"]])
        share_db.create_share_booking(token, uid, "Người lạ", "0901111111")
        self.assertTrue(share_db.cancel_share_page(token, uid))
        page, status = public_share.render_share_page(token)
        self.assertEqual(status, 410)
        self.assertIn("Liên kết không còn hiệu lực", page)
        # already-expired public link: its stranger booking becomes eligible.
        conn = db.connect()
        try:
            conn.execute("UPDATE share_pages SET expires_at = ? WHERE token = ?", (time.time() - 91 * 86400, token))
            conn.commit()
        finally:
            conn.close()
        client_id = db.create_client(uid, "Saved")
        saved_token = share_db.create_share_page(uid, [listing["id"]], client_id=client_id)
        share_db.create_share_booking(saved_token, uid, "Saved client", "0902222222")
        conn = db.connect()
        try:
            conn.execute("UPDATE share_pages SET expires_at = ? WHERE token = ?", (time.time() - 91 * 86400, saved_token))
            conn.commit()
        finally:
            conn.close()
        self.assertEqual(share_db.purge_expired_share_bookings(now=time.time()), 1)
        self.assertEqual(len(share_db.list_share_bookings(token=saved_token)), 1)


class TestPublicShareClientIP(HTTPCase):
    """The production HTTP route must forward cloudflared's visitor IP."""

    def setUp(self):
        super().setUp()
        web_server.share._rate_hits.clear()

    def tearDown(self):
        web_server.share._rate_hits.clear()
        super().tearDown()

    def share_post(self, path, body, client_ip):
        """HTTPCase server harness with the cloudflared visitor header."""
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=15)
        try:
            conn.request("POST", path, body=json.dumps(body).encode(), headers={
                "Content-Type": "application/json",
                "CF-Connecting-IP": client_ip,
            })
            response = conn.getresponse()
            return response.status, json.loads(response.read().decode("utf-8"))
        finally:
            conn.close()

    def test_cloudflared_visitors_are_limited_independently_per_link_and_ip(self):
        ids = self.world()
        listing_id = ids[111001]["listing"]
        # UX-FIX2 §2: bắt chọn buổi (thêm ngày + buổi hợp lệ để test vẫn kiểm đúng giới hạn tốc độ).
        payload = {"listing_id": listing_id, "name": "Lan", "phone": "0901111111",
                   "preferred_date": (db.vntime.today() + __import__("datetime").timedelta(days=2)).isoformat(),
                   "band": "morning", "contact_channel": "call", "consent": True}  # UX-FIX2 §2 + VIEWINGTIME 1a: bắt chọn buổi và kênh
        tokens = [db.create_share_page(111001, [listing_id]) for _ in range(4)]
        seq = iter(range(1, 100))

        def fresh():
            # Khanh 24/11: một lịch mở mỗi khách mỗi căn -> mỗi lần đặt dùng một khách khác (tên + số khác),
            # để test vẫn đo giới hạn tốc độ theo link/IP chứ không đụng luật lịch.
            n = next(seq)
            return dict(payload, name=f"Lan {n}", phone=f"09011110{n:02d}")

        for i, token in enumerate(tokens, start=1):
            status, body = self.share_post(
                f"/s/{token}/book", fresh(), f"198.51.100.{i}")
            self.assertEqual((status, body.get("ok")), (200, True))

        token = db.create_share_page(111001, [listing_id])
        for _ in range(3):
            status, body = self.share_post(
                f"/s/{token}/book", fresh(), "203.0.113.99")
            self.assertEqual((status, body.get("ok")), (200, True))
        status, body = self.share_post(f"/s/{token}/book", fresh(), "203.0.113.99")
        self.assertEqual((status, body.get("error")), (429, "rate_limited"))

    @__import__("pytest").mark.real_init_db
    def test_share_migration_is_idempotent_and_keeps_type_trigger(self):
        path = os.environ["BOT_DB_PATH"]
        # init_db is the migration engine called by python -m db.migrate.
        db.init_db(path)
        db.init_db(path)
        conn = sqlite3.connect(path)
        try:
            cols = {row[1] for row in conn.execute("PRAGMA table_info(share_pages)")}
            self.assertIn("cancelled_at", cols)
            self.assertTrue(conn.execute("SELECT 1 FROM sqlite_master WHERE type='trigger' AND name LIKE 'typechk_%'").fetchone())
        finally:
            conn.close()
