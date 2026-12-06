"""LISTINGHIST bước 2 (06/12/2026): GET /api/admin/listings/{lid}/history, admin only."""
import os
import tempfile
import unittest
from unittest.mock import patch

from core import config
import db
from db import listing_rules
from parity_helpers import web_call

import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "webapp"))
import api_admin  # noqa: E402


class AdminHistoryApiTest(unittest.TestCase):
    ADMIN, OWNER, OTHER = 86201, 86202, 86203

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.old_path, config.DB_PATH = config.DB_PATH, os.path.join(self.tmp.name, "histapi.sqlite")
        db.init_db()
        for uid in (self.ADMIN, self.OWNER, self.OTHER):
            db.get_or_create_broker(uid, "u%d" % uid, "U")
        self.lid = db.create_listing(self.OWNER, status="submitted", photo_file_ids=["p"],
                                     parsed={"price_vnd": 15_000_000, "primary_phone": "0905123456",
                                             "district": "Hải Châu", "property_type": "apartment"})
        listing_rules.edit_listing_field(self.OWNER, self.lid, "price_vnd", 13_000_000, source="bot")
        self.admin_patch = patch.object(config, "ADMIN_TELEGRAM_ID", self.ADMIN)
        self.admin_patch.start()

    def tearDown(self):
        self.admin_patch.stop()
        config.DB_PATH = self.old_path
        self.tmp.cleanup()

    def test_admin_reads_history_and_prices(self):
        body, status = api_admin.get_listing_history_api(self.ADMIN, self.lid)
        self.assertEqual(status, 200)
        self.assertEqual([p["price_vnd"] for p in body["prices"]], [15_000_000, 13_000_000])
        fields = [i["field"] for i in body["items"]]
        self.assertEqual(fields, ["created", "parsed.price_vnd"])
        self.assertEqual(body["items"][1]["source"], "broker_edit")

    def test_owner_and_other_broker_are_refused(self):
        self.assertEqual(api_admin.get_listing_history_api(self.OWNER, self.lid)[1], 403)
        self.assertEqual(api_admin.get_listing_history_api(self.OTHER, self.lid)[1], 403)

    def test_unsigned_demo_is_refused(self):
        self.assertEqual(api_admin.get_listing_history_api(self.ADMIN, self.lid, signed=False)[1], 401)

    def test_unknown_listing_is_404(self):
        self.assertEqual(api_admin.get_listing_history_api(self.ADMIN, "tg:none")[1], 404)

    def test_http_route_is_wired_and_demo_never_reaches_it(self):
        # web_call signs in through ?demo=1: the handler answers 401 even for the admin id, which proves the
        # route exists (a missing route is 404) and the demo shortcut is refused.
        for uid in (self.OWNER, self.ADMIN):
            status, body = web_call("GET", f"/api/admin/listings/{self.lid}/history", None, uid)
            self.assertEqual(status, 401, body)
            self.assertEqual(body.get("error"), "unauthorized")

if __name__ == "__main__":
    unittest.main()
