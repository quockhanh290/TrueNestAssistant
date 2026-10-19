"""Cross-broker propose access and batch-listing regression contracts."""
from unittest.mock import patch

from test_backend_hardening import A, B, HTTPCase
import api
import db
import server

C = 333003


class TestProposeAccess(HTTPCase):
    def _request_with_slot(self, eligible=True):
        """A creates an open request; B holds its empty response slot."""
        for broker in (A, B, C):
            db.get_or_create_broker(broker, "u" + str(broker), "Broker " + str(broker))
        client = db.create_client(A, name="Lead", requirements={"max_price": 12_000_000})
        request_id = db.create_match_request(A, client, "2PN Sơn Trà")
        listings = {}
        for broker in (A, B, C):
            listings[broker] = db.create_listing(
                broker, status="submitted",
                parsed={"price_vnd": 10_000_000 if eligible or broker != B else 20_000_000,
                        "bedrooms": 2, "district": "Sơn Trà"},
                photo_file_ids=["photo"])
        db.add_match_response(request_id, B)
        return request_id, listings

    def test_open_request_access_matrix_creator_slot_holder_other_and_unknown(self):
        """The handler, not generic row ownership, owns this access decision."""
        expected = {
            "creator": {"broker": A, "get": 200, "post": 403, "release": (200, False)},
            "slot_holder": {"broker": B, "get": 200, "post": 200, "release": (200, True)},
            "other_no_slot": {"broker": C, "get": 200, "post": 403, "release": (200, False)},
        }
        for name, row in expected.items():
            request_id, listings = self._request_with_slot()
            broker = row["broker"]
            status, data = self.req("GET", "/api/propose/" + request_id, broker=broker)
            self.assertEqual(status, row["get"], (name, data))
            if name == "slot_holder":
                self.assertTrue(data["has_slot"])
            else:
                self.assertFalse(data["has_slot"])

            # Use a fresh request for each write: releasing B's slot would make
            # the subsequent submit legitimately fail with no_slot.
            request_id, listings = self._request_with_slot()
            status, data = self.req("POST", "/api/propose/" + request_id,
                                    {"listing_ids": [listings[broker]]}, broker=broker)
            self.assertEqual(status, row["post"], (name, data))

            request_id, _ = self._request_with_slot(eligible=False)
            if name == "slot_holder":
                for listing in db.list_broker_listings(B, limit=1000):
                    db.set_listing_status(listing["id"], "deleted")
            status, data = self.req("POST", "/api/propose/" + request_id + "/release",
                                    {}, broker=broker)
            self.assertEqual((status, data.get("released")), row["release"], (name, data))

        for method, suffix, body in (("GET", "", None), ("POST", "", {"listing_ids": []}),
                                     ("POST", "/release", {})):
            status, data = self.req(method, "/api/propose/mr:unknown" + suffix,
                                    body, broker=B)
            self.assertEqual(status, 404, (method, suffix, data))

        request_id, _ = self._request_with_slot()
        db.close_match_request(request_id)
        status, data = self.req("GET", "/api/propose/" + request_id, broker=B)
        self.assertEqual((status, data.get("kind"), data.get("error_vi")), (
            410, "closed", db.match.REFUSAL_TEXT_VI["closed"]))

        # Red-before proof: 94a3701's creator-only generic ownership gate
        # makes the slot holder's GET turn red, in this process only.
        request_id, _ = self._request_with_slot()
        with patch.object(server, "OWNED_KINDS", server.OWNED_KINDS + ("request",)):
            with self.assertRaises(AssertionError):
                self.assertEqual(self.req("GET", "/api/propose/" + request_id, broker=B)[0], 200)

    def test_submit_propose_replays_one_answer_and_writes_once(self):
        request_id, listings = self._request_with_slot()
        key = "propose-once"
        real_save = db.save_propose_response
        calls = []

        def saved(*args, **kwargs):
            calls.append(args)
            return real_save(*args, **kwargs)

        with patch.object(db, "save_propose_response", side_effect=saved):
            first = self.req("POST", "/api/propose/" + request_id,
                             {"listing_ids": [listings[B]]}, broker=B, key=key)
            second = self.req("POST", "/api/propose/" + request_id,
                              {"listing_ids": [listings[B]]}, broker=B, key=key)
        self.assertEqual(first, second)
        self.assertEqual(len(calls), 1)

        # Red-before proof: replace only this live route with its old,
        # non-idempotent form; the same one-write assertion then turns red.
        request_id, listings = self._request_with_slot()
        old = next(r for r in server.ROUTES if r.pattern == "/api/propose/{request}" and r.method == "POST")
        replacement = server.Route(old.method, old.pattern, old.fn)
        routes = [replacement if r is old else r for r in server.ROUTES]
        calls = []
        with patch.object(server, "ROUTES", routes), \
             patch.object(db, "save_propose_response", side_effect=saved):
            self.req("POST", "/api/propose/" + request_id,
                     {"listing_ids": [listings[B]]}, broker=B, key="red-propose")
            self.req("POST", "/api/propose/" + request_id,
                     {"listing_ids": [listings[B]]}, broker=B, key="red-propose")
        with self.assertRaises(AssertionError):
            self.assertEqual(len(calls), 1)

    def test_listings_ids_filter_returns_only_owned_requested_rows_and_caps_twenty(self):
        db.get_or_create_broker(A, "a", "A")
        db.get_or_create_broker(B, "b", "B")
        owned = [db.create_listing(A, status="submitted", parsed={"price_vnd": 10_000_000})
                 for _ in range(21)]
        foreign = db.create_listing(B, status="submitted", parsed={"price_vnd": 10_000_000})
        requested = ",".join(owned + [foreign, "tg:unknown"])
        status, data = self.req("GET", "/api/listings?ids=" + requested)
        self.assertEqual(status, 200, data)
        self.assertEqual([item["id"] for item in data["items"]], owned[:20])
        self.assertEqual(data["total"], 20)
        status, data = self.req("GET", "/api/listings?ids=" + ",".join([owned[0], foreign, "tg:unknown"]))
        self.assertEqual((status, [item["id"] for item in data["items"]]), (200, [owned[0]]))

        # Red-before proof: replace the live list route with its old behaviour,
        # which ignored ids and exposed the complete owner inventory.
        old = next(r for r in server.ROUTES if r.pattern == "/api/listings")
        replacement = server.Route("GET", "/api/listings", lambda r: api.get_listings(r.broker))
        with patch.object(server, "ROUTES", [replacement if r is old else r for r in server.ROUTES]):
            old_status, old_data = self.req("GET", "/api/listings?ids=" + requested)
        self.assertEqual(old_status, 200)
        with self.assertRaises(AssertionError):
            self.assertEqual([item["id"] for item in old_data["items"]], owned[:20])
