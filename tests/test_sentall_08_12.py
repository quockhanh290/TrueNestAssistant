"""SENTALL (Khanh 08/12): a client's /s/ link also shows the homes the same broker sent that client through other links.

Real renderer and real handlers (render_share_page, handle_report, handle_contact_click, handle_booking); the only
fakes are the contact-click log and the booking writer, to read which home they were told about."""
import os
import re
import shutil
import sys
import tempfile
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
from db import share as share_db  # noqa: E402
from webapp import share_text  # noqa: E402

BROKER, OTHER_BROKER = 991601, 991602
HEADING = {"vi": "Căn đã gửi trước đó", "en": "Homes sent earlier", "ru": "Ранее отправленные объекты",
           "zh": "之前发送的房源", "ko": "이전에 보낸 매물"}


class SentAllCase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="tn_sentall_")
        self.db_patch = patch.object(config, "DB_PATH", os.path.join(self.tmp, "test.db"))
        self.db_patch.start()
        db.init_db()
        share._rate_hits.clear()
        db.get_or_create_broker(BROKER, "broker", "Broker One")
        db.update_broker(BROKER, display_name="Trần Hoàng Nam", phone="0905 123 456", zalo="0905123456")
        db.get_or_create_broker(OTHER_BROKER, "other", "Broker Two")
        self.lan = db.create_client(BROKER, name="Lan")
        self.mai = db.create_client(BROKER, name="Mai")
        self.n = 0

    def tearDown(self):
        self.db_patch.stop()
        shutil.rmtree(self.tmp, ignore_errors=True)

    def home(self, broker=BROKER, status="submitted"):
        self.n += 1
        parsed = {"bedrooms": 2, "bathrooms": 2, "area_m2": 60 + self.n, "district": "Sơn Trà",
                  "building_name": f"Tower{self.n}", "price_vnd": 9_000_000 + self.n * 500_000,
                  "property_type": "apartment", "floor_number": 2 + self.n}
        lid = db.create_listing(broker, raw_text=f"Tower{self.n}", status=status, parsed=parsed)
        db.update_listing(lid, photo_urls=[f"/media/{lid}-{k}.jpg" for k in range(2)])
        return lid

    def link(self, ids, client=None, age=0, broker=BROKER, **kw):
        token = share_db.create_share_page(broker, ids, client_id=client if client is not None else self.lan, **kw)
        with share_db.connect() as conn:
            conn.execute("UPDATE share_pages SET created_at = created_at - ? WHERE token = ?", (age, token))
        return token

    def homes_in_section(self, html):
        """Titles of the cards under the «sent earlier» heading (empty when there is no section)."""
        m = re.search(r'<section class="s2-earlier">(.*?)</section>', html, re.S)
        return re.findall(r'class="s2-lrow__n">([^<]*)<', m.group(1)) if m else []

    def test_two_older_links_fill_the_section_newest_first_without_repeats(self):
        a, b, c, d, e = (self.home() for _ in range(5))
        self.link([a, b], age=3000)                    # oldest
        self.link([b, c], age=2000)                    # b repeats the oldest link
        self.link([c, d], age=1000)                    # c repeats again
        token = self.link([e, a], age=0)               # this page; a is already sent before AND is on this page
        self.assertEqual(share_db.earlier_listing_ids(share_db.get_share_page(token, bump_view=False)), [c, d, b])
        html, status = share.render_share_page(token)
        self.assertEqual(status, 200)
        self.assertEqual(len(self.homes_in_section(html)), 3)
        self.assertIn("Căn đã gửi trước đó", H.text_of(html))
        for k in (3, 4, 5):                                          # this page has 2 homes, the earlier ones follow
            self.assertTrue(H.has_frame(html, f"v-can-{k}"))
        self.assertFalse(H.has_frame(html, "v-can-6"))
        for lid in (c, d, b):
            self.assertIn(f'data-listing="{lid}"', html)             # each one has its own booking form
        self.assertEqual(H.card_numbers(html)[:2], [1, 2])
        self.assertIn("So sánh 2 căn", H.text_of(html))              # compare stays about this link's homes

    def test_a_home_this_link_already_has_is_not_listed_again(self):
        a, b = self.home(), self.home()
        self.link([a, b], age=100)
        token = self.link([a], age=0)
        html, _ = share.render_share_page(token)
        self.assertEqual(len(self.homes_in_section(html)), 1)

    def test_rented_deposited_hidden_and_deleted_homes_are_left_out(self):
        ok, rented, deposited, hidden, gone = (self.home() for _ in range(5))
        db.update_listing(rented, status="rented")
        db.update_listing(deposited, status="deposited")
        db.update_listing(hidden, status="expired")
        db.update_listing(gone, status="deleted")
        self.link([ok, rented, deposited, hidden, gone], age=500)
        token = self.link([self.home()], age=0)
        html, status = share.render_share_page(token)
        self.assertEqual(status, 200)
        self.assertEqual(len(self.homes_in_section(html)), 1)
        self.assertNotIn(f'data-listing="{rented}"', html)
        self.assertNotIn(f'data-listing="{deposited}"', html)
        self.assertIn(f'data-listing="{ok}"', html)

    def test_uncertain_home_is_shown_like_on_a_normal_page(self):
        u = self.home(status="uncertain")
        self.link([u], age=500)
        html, _ = share.render_share_page(self.link([self.home()]))
        self.assertEqual(len(self.homes_in_section(html)), 1)

    def test_a_link_without_a_client_has_no_section_and_is_unchanged(self):
        a, b = self.home(), self.home()
        self.link([a], age=500)
        token = share_db.create_share_page(BROKER, [b], client_id=None)
        html, status = share.render_share_page(token)
        self.assertEqual(status, 200)
        self.assertNotIn("s2-earlier", html)
        self.assertNotIn("Căn đã gửi trước đó", H.text_of(html))

    def test_a_client_with_one_link_has_no_section(self):
        html, _ = share.render_share_page(self.link([self.home(), self.home()]))
        self.assertNotIn("s2-earlier", html)

    def test_other_client_and_other_broker_never_leak_in(self):
        mine, mais, theirs = self.home(), self.home(), self.home(OTHER_BROKER)
        self.link([mais], client=self.mai, age=500)                  # same broker, another client
        db.get_or_create_broker(OTHER_BROKER, "other", "Broker Two")
        stray = db.create_client(OTHER_BROKER, name="Lan")
        self.link([theirs], client=stray, broker=OTHER_BROKER, age=400)
        html, _ = share.render_share_page(self.link([mine]))
        self.assertNotIn("s2-earlier", html)
        # even if a stranger's home id sits in this client's older link, it is not drawn
        self.link([theirs], age=300)
        html, _ = share.render_share_page(self.link([mine]))
        self.assertNotIn("s2-earlier", html)

    def test_cancelled_and_never_sent_links_do_not_feed_the_section(self):
        a, b = self.home(), self.home()
        gone = self.link([a], age=500)
        share_db.cancel_share_page(gone, BROKER)
        self.link([b], age=400, prepared=True)                       # prepared, the broker never confirmed sending
        html, _ = share.render_share_page(self.link([self.home()]))
        self.assertNotIn("s2-earlier", html)

    def test_an_expired_older_link_still_feeds_the_section(self):
        a = self.home()
        old = self.link([a], age=100)
        with share_db.connect() as conn:
            conn.execute("UPDATE share_pages SET expires_at = ? WHERE token = ?", (1.0, old))
        self.assertEqual(share.render_share_page(old)[1], 410)
        html, _ = share.render_share_page(self.link([self.home()]))
        self.assertEqual(len(self.homes_in_section(html)), 1)

    def test_the_section_shows_at_most_twenty_newest(self):
        ids = [self.home() for _ in range(23)]
        for i, lid in enumerate(ids):
            self.link([lid], age=5000 - i * 10)                      # ids[22] is the newest
        token = self.link([self.home()], age=0)
        page = share_db.get_share_page(token, bump_view=False)
        self.assertEqual(len(share._earlier_rows(page)), 20)
        self.assertEqual(share._earlier_rows(page)[0]["id"], ids[22])

    def test_five_languages_have_the_heading(self):
        a = self.home()
        self.link([a], age=500)
        token = self.link([self.home()], age=0)
        for lang, words in HEADING.items():
            html, status = share.render_share_page(token, requested_lang=lang)
            self.assertEqual(status, 200)
            self.assertIn(words, H.text_of(html), lang)
            self.assertEqual(share_text.text(lang, "earlier_sent"), words)
        self.assertEqual(len({share_text.text(lang, "earlier_sent") for lang in HEADING}), 5)

    def test_a_one_home_link_still_opens_on_its_detail_and_lists_the_section_under_it(self):
        self.link([self.home()], age=500)
        html, _ = share.render_share_page(self.link([self.home()]))
        self.assertTrue(H.has_frame(html, "v-can-1"))
        self.assertTrue(H.has_frame(html, "v-can-2"))
        self.assertIn("Căn đã gửi trước đó", H.frame_text(html, "v-can-1"))
        # M-MAUD 11/12: the hidden list (data-bk-one) carries the homes; a one-home link still opens on its detail.
        self.assertIn("if(vl&&vl.hasAttribute('data-bk-one')){return 'v-can-1';}", html)

    # ---- the renter can act on an earlier home from this link ----
    def test_report_and_contact_tap_on_an_earlier_home_are_accepted_and_foreign_ones_are_not(self):
        old, mine, foreign = self.home(), self.home(), self.home(OTHER_BROKER)
        self.link([old], age=500)
        token = self.link([mine, self.home()])
        payload, status = share.handle_report(token, {"listing_id": old, "reason": "price_wrong"})
        self.assertEqual(status, 200, payload)
        payload, status = share.handle_report(token, {"listing_id": foreign, "reason": "price_wrong"})
        self.assertEqual(status, 400)
        from db import broker_contacts
        with patch.object(broker_contacts, "log_click") as log:
            self.assertEqual(share.handle_contact_click(token, {"channel": "zalo", "listing_id": old}, "10.0.0.1")[1], 200)
            self.assertEqual(share.handle_contact_click(token, {"channel": "zalo", "listing_id": foreign}, "10.0.0.2")[1], 200)
        self.assertEqual(log.call_args_list[0].kwargs["listing_id"], old)
        self.assertEqual(log.call_args_list[0].kwargs["client_id"], self.lan)
        self.assertIsNone(log.call_args_list[1].kwargs["listing_id"])

    def test_booking_an_earlier_home_is_made_for_that_home_and_this_client(self):
        old = self.home()
        self.link([old], age=500)
        token = self.link([self.home(), self.home()])
        created = {"ok": True, "booking_id": "sb:x", "booking_code": "CODE", "pending": {"viewing_id": "v1"}}
        body = {"listing_id": old, "name": "Lan", "phone": "+84938471256", "contact_channel": "zalo", "consent": True,
                "preferred_date": "", "lang": "vi"}
        with patch.object(share_db, "create_share_booking_with_pending", return_value=created) as make, \
                patch.object(share.viewing_bands, "resolve_booking_band", return_value=("", None, None)):
            payload, status = share.handle_booking(token, body, "10.0.0.3")
        self.assertEqual(status, 200, payload)
        self.assertEqual(make.call_args.kwargs["listing_id"], old)
        self.assertEqual(make.call_args.args[0]["client_id"], self.lan)


if __name__ == "__main__":
    unittest.main()
