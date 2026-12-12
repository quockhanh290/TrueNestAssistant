"""PHONEGATE (Khanh 05/12/2026): who sees the broker's number on the public page /s/<token>.

- The broker's own client (added by the broker, or who came through the broker's own link / page) sees the broker's
  name, phone and Zalo at once.
- A client who came through TrueNest (renter bot, shared stock; clients.source = 'renter_bot') sees the phone, Zalo
  and the other contact channels only AFTER a viewing hour is fixed. Before that the page shows the booking button.

The page enters through webapp.share.render_share_page, the function the GET /s/<token> route returns.
"""
import os
import shutil
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WEBAPP = os.path.join(ROOT, "webapp")
sys.path.insert(0, ROOT)
sys.path.insert(0, WEBAPP)

import test_flows  # noqa: E402,F401  (keeps config.DB_PATH import order)

from core import config  # noqa: E402
import db  # noqa: E402
from db import renter as renter_db  # noqa: E402
import share  # noqa: E402

BROKER = 991905
PHONE = "0905 123 456"
ZALO = "0905123456"
# Every visible or hidden form the number could leak in: shown text, tel: href, zalo.me link, aria-label, meta.
# ('tel:' alone also sits in the page script's CSS selector a[href^="tel:"], so the link form is checked.)
LEAKS = ("0905 123 456", "0905123456", "905123456", 'href="tel:', "zalo.me", 'data-contact="phone"',
         'data-contact="zalo"', 'data-contact="telegram"', "t.me/nam_broker")


class PhoneGateCase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="tn_phonegate_")
        self.db_path = os.path.join(self.tmp, "test.db")
        self.db_patch = patch.object(config, "DB_PATH", self.db_path)
        self.db_patch.start()
        db.init_db()
        renter_db.migrate()
        share._rate_hits.clear()
        db.get_or_create_broker(BROKER, "nam_broker", "Broker Gate")
        db.update_broker(BROKER, display_name="Trần Hoàng Nam", phone=PHONE, zalo=ZALO)
        self.lid = db.create_listing(BROKER, raw_text="Azura", status="submitted", parsed={
            "bedrooms": 2, "district": "Sơn Trà", "building_name": "Azura", "price_vnd": 15_500_000,
            "property_type": "apartment"})
        db.update_listing(self.lid, photo_urls=[f"/media/{self.lid}-{i}.jpg" for i in range(2)])

    def tearDown(self):
        self.db_patch.stop()
        shutil.rmtree(self.tmp, ignore_errors=True)

    def _page(self, client_id=None, ids=None):
        token = db.create_share_page(BROKER, ids or [self.lid], client_id=client_id)
        html, status = share.render_share_page(token)
        self.assertEqual(status, 200)
        return html

    def _truenest_client(self):
        # renter/renter_schedule.py:1041-1044 creates the TrueNest client with client_source="renter_bot"
        return db.create_client(BROKER, name="Khách TrueNest", phone="0911222333", client_source="renter_bot")

    def _intent(self, client_id, released):
        with db.connect() as conn:
            conn.execute("INSERT INTO renter_contact_intents(request_id, broker_id, status, created_at, client_id,"
                         " contact_released_at) VALUES (?,?,?,?,?,?)",
                         ("req-gate-1", BROKER, "booked" if released else "pending", time.time(), client_id,
                          time.time() if released else None))
            conn.commit()

    def assert_shows_contact(self, html):
        self.assertIn(PHONE, html)                         # webapp/share.py _broker_card phone_line
        self.assertIn('href="tel:0905123456"', html)       # webapp/share.py _broker_card call link
        self.assertIn("https://zalo.me/0905123456", html)  # webapp/share.py _broker_card Zalo chip

    def assert_hides_contact(self, html):
        for leak in LEAKS:
            self.assertNotIn(leak, html, leak)
        self.assertIn("Trần Hoàng Nam", html)              # the name stays; only the ways to reach the broker go
        # M-MAUD 11/12 (Khanh duyệt s-2): the one-home link has no in-page form any more; the bottom «Đặt lịch xem» (shared
        # confirm step) stands in for the number. The PHONEGATE rule itself is unchanged: no number until the hour is fixed.
        self.assertIn("data-bar-book", html)
        self.assertIn('data-form="bookall"', html)

    # (a) the broker's own clients see the number at once
    def test_own_manual_client_sees_phone(self):
        cid = db.create_client(BROKER, name="Khách của MG", phone="0911000111")
        self.assert_shows_contact(self._page(cid))

    def test_link_not_tied_to_a_client_sees_phone(self):
        # copy-link / inline / Guest links carry no client: the broker spread them himself
        self.assert_shows_contact(self._page(None))

    def test_share_booking_client_sees_phone(self):
        cid = db.create_client(BROKER, name="Khách đặt từ link", phone="0911000222", client_source="share_booking")
        self.assert_shows_contact(self._page(cid))

    # (b) a TrueNest client before a fixed viewing hour sees no number, no Zalo, no channel
    def test_truenest_client_without_intent_hides_contact(self):
        self.assert_hides_contact(self._page(self._truenest_client()))

    def test_truenest_client_with_pending_intent_hides_contact(self):
        cid = self._truenest_client()
        self._intent(cid, released=False)
        self.assert_hides_contact(self._page(cid))

    def test_truenest_client_hides_contact_on_list_and_other_channels(self):
        db.update_broker(BROKER, contact_channels='{"telegram": {"show": true}, "zalo": {"show": true}}')
        other = db.create_listing(BROKER, raw_text="Monarchy", status="submitted", parsed={
            "bedrooms": 1, "district": "Sơn Trà", "building_name": "Monarchy", "price_vnd": 12_000_000,
            "property_type": "apartment"})
        db.update_listing(other, photo_urls=[f"/media/{other}-0.jpg"])
        html = self._page(self._truenest_client(), ids=[self.lid, other])
        for leak in LEAKS:
            self.assertNotIn(leak, html, leak)

    def test_send_to_truenest_client_makes_a_client_bound_link(self):
        # The send flow (db/send_rules.py:394 create_share_page(..., client_id=client_id)) ties the link to the client,
        # and an edited text may only carry that session's link (send_rules.edited_share_link_refusal), so the page
        # always knows it is a TrueNest client.
        from db import send_rules
        cid = self._truenest_client()
        with patch.object(send_rules, "public_base_url", return_value="https://example.test"):
            out = send_rules.prepare_send(BROKER, [self.lid], cid)
        self.assertTrue(out.get("ok"), out)
        self.assertEqual(db.get_share_page(out["token"], bump_view=False)["client_id"], cid)
        html, status = share.render_share_page(out["token"])
        self.assertEqual(status, 200)
        self.assert_hides_contact(html)

    # (c) after the viewing hour is fixed the TrueNest client sees the number
    def test_truenest_client_with_released_intent_sees_phone(self):
        cid = self._truenest_client()
        self._intent(cid, released=True)
        self.assert_shows_contact(self._page(cid))

    def test_truenest_client_with_scheduled_viewing_sees_phone(self):
        cid = self._truenest_client()
        db.create_viewing(BROKER, client_id=cid, listing_id=self.lid, scheduled_at=time.time() + 86400,
                          status="scheduled")
        self.assert_shows_contact(self._page(cid))

    def test_truenest_client_with_only_cancelled_viewing_stays_hidden(self):
        cid = self._truenest_client()
        vid = db.create_viewing(BROKER, client_id=cid, listing_id=self.lid, scheduled_at=time.time() + 86400,
                                status="pending")
        with db.connect() as conn:
            conn.execute("UPDATE viewings SET status='cancelled' WHERE id=?", (vid,))
            conn.commit()
        self.assert_hides_contact(self._page(cid))


class CommissionHintCase(unittest.TestCase):
    def test_commission_hint_states_the_truenest_fee(self):
        from core import hints
        # core/hints.py "deals": wording Khanh approved 05/12/2026, word for word
        want = ("Theo dõi hoa hồng từ các giao dịch đã chốt. Khách do TrueNest giới thiệu có phí 30% trên hoa hồng"
                " thực nhận; giai đoạn thử nghiệm được miễn.")
        for p in ("anh", "chị", None):
            text = hints.get_hint_text("deals", pronoun=p) or ""
            self.assertIn(want, text.split("\n"), p)
            self.assertNotIn("20%", text)


if __name__ == "__main__":
    unittest.main()
