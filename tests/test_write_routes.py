"""Round C contracts for the six mini-app write routes."""
import time
from unittest.mock import patch

import db
from core import config
from test_backend_hardening import A, B, HTTPCase, snapshot


class TestWriteRoutes(HTTPCase):
    def _listing_body(self, **extra):
        body = {"fields": {"price_vnd": 12_000_000, "district": "son tra", "bedrooms": 2,
                             "bathrooms": 1, "property_type": "apartment", "furnishing": "full",
                             "available_from": "2026-10-20", "min_lease_months": 1,
                             "deposit_months": 1, "pet_policy": "ask",
                             "photo_urls": ["/media/" + "9" * 32 + ".jpg"]}}
        if "fields" in extra:
            body["fields"].update(extra.pop("fields"))
        body.update(extra)
        return body

    def test_w1_validates_price_uses_phone_and_publishes_uploaded_photo(self):
        # Web upload now supplies the photo before the shared submit workflow.
        db.get_or_create_broker(A, "a", "A")
        db.set_broker_phone(A, "0901234567")
        status, body = self.req("POST", "/api/listings", self._listing_body())
        self.assertEqual(status, 201, body)
        self.assertEqual(body["status"], "submitted")
        self.assertEqual(body["missing_fields"], [])
        row = db.get_listing(body["id"])
        self.assertEqual(row["parsed"]["district"], "Sơn Trà")
        self.assertEqual(row["parsed"]["primary_phone"], "0901234567")
        with patch.object(config, "BOT_USERNAME", "true_nest_bot"):
            status, linked = self.req("GET", "/api/listing/" + body["id"], {})
        self.assertEqual(status, 200, linked)
        self.assertEqual(linked["photos_deep_link"],
                         "https://t.me/true_nest_bot?start=photos_" + body["id"].replace(":", "_"))
        status, body = self.req("POST", "/api/listings",
                                self._listing_body(fields={"price_vnd": 8, "district": "Sơn Trà"}))
        self.assertEqual((status, body["error"], body["field"], body["reason"]),
                         (400, "bad_field", "price_vnd", "price_maybe_millions"))
        self.assertEqual(body["suggested_value"], 8_000_000)
        status, body = self.req("POST", "/api/listings", self._listing_body(
            fields={"price_vnd": "bad", "district": "zzz"}))
        self.assertEqual((status, {x["field"] for x in body["fields"]}),
                         (400, {"price_vnd", "district"}))

    def test_w1_duplicate_link_is_owned_and_is_not_published(self):
        ids = self.world()
        db.set_broker_phone(A, "0901234567")
        status, body = self.req("POST", "/api/listings", self._listing_body(
            duplicate_action="link", duplicate_of=ids[A]["listing"]))
        self.assertEqual(status, 201, body)
        row = db.get_listing(body["id"])
        self.assertEqual((row["duplicate_of"], row["status"]),
                         (ids[A]["listing"], "draft"))
        before = snapshot(self.path)
        status, body = self.req("POST", "/api/listings", self._listing_body(
            duplicate_action="link", duplicate_of=ids[A]["listing"]), broker=B)
        self.assertEqual(status, 404, body)
        self.assertEqual(snapshot(self.path), before)

    def test_w2_only_logs_actual_change_and_description_is_parsed(self):
        ids = self.world()
        lid = ids[A]["listing"]
        conn = self.raw()
        before = conn.execute("SELECT count(*) FROM tg_events WHERE listing_id=?", (lid,)).fetchone()[0]
        conn.close()
        status, body = self.req("PUT", "/api/listing/" + lid,
                                {"fields": {"bedrooms": 2}})
        self.assertEqual((status, body["updated"]), (200, []))
        conn = self.raw()
        after = conn.execute("SELECT count(*) FROM tg_events WHERE listing_id=?", (lid,)).fetchone()[0]
        conn.close()
        self.assertEqual(after, before)
        status, body = self.req("PUT", "/api/listing/" + lid,
                                {"fields": {"description": "Mô tả mới"}})
        self.assertEqual(status, 200, body)
        row = db.get_listing(lid)
        self.assertEqual((row["raw_text"], row["parsed"]["description"]),
                         ("2PN", "Mô tả mới"))

    def test_w3_w4_validate_and_notes_are_append_only(self):
        db.get_or_create_broker(A, "a", "A")  # SEC1 decision 12: only a registered broker may write
        status, body = self.req("POST", "/api/clients",
                                {"name": "A", "budget_max": 15})
        self.assertEqual((status, body["reason"]), (400, "price_maybe_millions"))
        status, body = self.req("POST", "/api/clients", {
            "name": "A", "phone": "0901 234 567", "budget_max": "15tr",
            "district": "son tra", "bedrooms": 2})
        self.assertEqual(status, 201, body)
        cid = body["id"]
        self.assertEqual((body["client"]["phone"], body["client"]["district"]),
                         ("0901234567", "Sơn Trà"))
        status, body = self.req("PUT", "/api/client/" + cid,
                                {"fields": {"notes": "không được"}})
        self.assertEqual((status, body["reason"]), (400, "use_notes_route"))
        status, body = self.req("POST", "/api/client/" + cid + "/notes", {"note": "đã gọi"})
        self.assertEqual(status, 200, body)
        self.assertIn("đã gọi", db.get_client(cid)["notes"])

    def test_w5_and_w6_use_core_side_effects_and_statuses(self):
        ids = self.world()
        cid, lid = ids[A]["client"], ids[A]["listing"]
        before_contact = db.get_client(cid)["last_contact_at"]
        status, body = self.req("POST", "/api/viewings", {
            "client_id": cid, "listing_ids": [lid], "scheduled_at": time.time() + 3600})
        self.assertEqual(status, 201, body)
        self.assertEqual(db.get_viewing(body["id"])["client_name"], "Khach")
        self.assertGreaterEqual(db.get_client(cid)["last_contact_at"], before_contact)
        status, body = self.req("POST", "/api/deals", {
            "client_id": cid, "listing_id": lid, "commission_amount": "15tr"})
        self.assertEqual(status, 409, body)  # world already recorded this pair
        self.assertIn("existing_id", body)
        # DEAL30: only a TrueNest renter's deal owes a fee, so the queued instructions need one.
        from deal30_old_helpers import truenest_client
        with patch.dict(__import__("os").environ, {"TRUENEST_FEE_ENABLED": "true"}):
            other = truenest_client(A, name="Mới")
            status, body = self.req("POST", "/api/deals", {
                "client_id": other, "listing_id": lid, "commission_amount": "15tr"})
        self.assertEqual((status, body["client_status"]), (201, "rented"))
        self.assertEqual(db.get_client(other)["status"], "rented")
        self.assertIsNone(db.get_deal(body["id"])["received_at"])
        self.assertTrue(any(x["ntype"] == "deal_fee_instructions"
                            for x in db.pop_unsent_notifications()))

    def test_w6_profile_name_and_bad_types_are_field_errors(self):
        ids = self.world()
        cid = ids[A]["client"]
        fresh = db.create_client(A, name="Tên hồ sơ")
        status, body = self.req("POST", "/api/deals", {
            "client_id": fresh, "commission_amount": "15tr"})
        self.assertEqual(status, 201, body)
        self.assertEqual(db.get_deal(body["id"])["client_name"], "Tên hồ sơ")
        for path, payload, field in (
            ("/api/clients", {"name": 5}, "name"),
            ("/api/clients", {"name": "A", "phone": 123}, "phone"),
            ("/api/viewings", {"client_name": 5, "scheduled_at": time.time() + 3600}, "client_name"),
            ("/api/deals", {"client_name": 5, "commission_amount": "15tr"}, "client_name"),
        ):
            status, body = self.req("POST", path, payload)
            self.assertEqual((status, body.get("error"), body.get("field")),
                             (400, "bad_field", field), body)
        status, body = self.req("POST", "/api/deals", {
            "client_name": "A", "commission_amount": "15tr", "received": True})
        self.assertEqual((status, body.get("reason")), (400, "unknown_field"), body)

    def test_post_idempotency_replays_without_another_row(self):
        db.get_or_create_broker(A, "a", "A")  # SEC1 decision 12: only a registered broker may write
        key = "same-key"
        body = {"name": "Một khách"}
        first = self.req("POST", "/api/clients", body, key=key)
        second = self.req("POST", "/api/clients", body, key=key)
        self.assertEqual(first, second)
        self.assertEqual(len([c for c in db.list_clients(A) if c["name"] == "Một khách"]), 1)
