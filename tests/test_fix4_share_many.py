"""FIX4-6 (Khanh 30/11): a /s/ page grows when guest mode adds listings to it (db/share.add_listings_to_share_page).
Measured here with the real renderer: a page with many listings still renders every card, the compare table and
the way back to the list, and is not slow or huge."""
import os
import re
import shutil
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "webapp"))

import test_flows  # noqa: E402,F401  (config reads the DB path at import time; same order as the other share suites)
import share_html_helpers as H  # noqa: E402

from core import config  # noqa: E402
import db  # noqa: E402
import share  # noqa: E402

BROKER = 991377
MANY = 15


class ShareManyListingsCase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="tn_share_many_")
        self.db_patch = patch.object(config, "DB_PATH", os.path.join(self.tmp, "test.db"))
        self.db_patch.start()
        db.init_db()
        share._rate_hits.clear()
        db.get_or_create_broker(BROKER, "broker", "Broker Many")
        db.update_broker(BROKER, display_name="Trần Hoàng Nam", phone="0905 123 456", zalo="0905123456")

    def tearDown(self):
        self.db_patch.stop()
        shutil.rmtree(self.tmp, ignore_errors=True)

    def listing(self, i):
        parsed = {"bedrooms": 2, "bathrooms": 2, "area_m2": 70 + i, "district": "Sơn Trà", "building_name": f"Tower{i}",
                  "price_vnd": 9_000_000 + i * 500_000, "property_type": "apartment", "floor_number": 3 + i}
        lid = db.create_listing(BROKER, raw_text=f"Tower{i}", status="submitted", parsed=parsed)
        db.update_listing(lid, photo_urls=[f"/media/{lid}-{k}.jpg" for k in range(2)])
        return lid

    def test_a_page_grown_to_many_listings_renders_all_of_them(self):
        ids = [self.listing(i) for i in range(MANY)]
        token = db.create_share_page(BROKER, ids[:1], prepared=True, lang="")
        _, status = share.render_share_page(token)
        self.assertEqual(status, 200)                                # one listing: the detail view
        for lid in ids[1:]:                                          # the broker keeps sending, one by one
            self.assertTrue(db.share.add_listings_to_share_page(token, BROKER, [lid]))
        self.assertTrue(db.share.add_listings_to_share_page(token, BROKER, ids))      # again: nothing twice
        self.assertEqual(db.get_share_page(token, bump_view=False)["listing_ids"], ids)
        started = time.perf_counter()
        html, status = share.render_share_page(token)
        seconds = time.perf_counter() - started
        self.assertEqual(status, 200)
        self.assertEqual(H.card_numbers(html), list(range(1, MANY + 1)))
        self.assertIn(f"{MANY} căn chọn riêng cho bạn", H.text_of(html))
        self.assertIn(f"So sánh {MANY} căn", H.text_of(html))
        for k in (1, MANY // 2, MANY):
            self.assertTrue(H.has_frame(html, f"v-can-{k}"))
        self.assertEqual(len(H.heading_cells(html)), MANY)
        self.assertEqual(len(H.table_row_cells(html, "Giá thuê")), MANY)
        self.assertIn(f"Căn {MANY}/{MANY}", H.frame_text(html, f"v-can-{MANY}"))
        self.assertIn("Danh sách", H.frame_text(html, f"v-can-{MANY}"))
        print(f"\nshare page with {MANY} listings: {len(html) / 1024:.0f} KB, rendered in {seconds * 1000:.0f} ms, "
              f"{len(re.findall('<img', html))} img tags")
        self.assertLess(seconds, 5)
        self.assertLess(len(html), 4_000_000)


if __name__ == "__main__":
    unittest.main()
