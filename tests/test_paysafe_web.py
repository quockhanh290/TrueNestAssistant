"""PAYSAFE acceptance (04/12/2026): the always-open web payment page /premium and POST /premium/paid.

Spec: _spec_paysafe.md section 3. Written before the code; the coder must not edit it.
Run:  python -m pytest tests/test_paysafe_web.py --timeout=120 -q
"""
import _layout  # noqa: F401  reorg: topic dirs on sys.path
import json
from html import escape
import re
import sqlite3
from pathlib import Path
from unittest.mock import patch

from test_backend_hardening import HTTPCase

from core import config
import db
from db import settings

ROOT = Path(__file__).resolve().parents[1]
ADMIN = 999001
BANK = "Vietcombank 0123456789 NGUYEN VAN TEST"
MOMO = "0909000111"
BROKER = 7700001


def _set(key, value):
    with patch.object(config, "ADMIN_TELEGRAM_ID", ADMIN):
        settings.set(key, value, ADMIN)


class PremiumWebBase(HTTPCase):
    def setUp(self):
        super().setUp()
        import premium_page
        self.pp = premium_page
        premium_page.reset()
        _set("PAYMENT_BANK", BANK)
        _set("PAYMENT_MOMO", MOMO)
        db.get_or_create_broker(BROKER, "web_broker", "Web Broker")

    def page(self, q=""):
        return self.req("GET", "/premium" + q, auth=False)

    def paid(self, code):
        return self.req("POST", "/premium/paid", body={"code": code}, auth=False)

    def notifications(self):
        con = sqlite3.connect(self.path)
        try:
            return [(t, json.loads(p or "{}")) for t, p in
                    con.execute("SELECT ntype, payload FROM outbox_notifications").fetchall()]
        except sqlite3.OperationalError:
            return []
        finally:
            con.close()


class TestPremiumPage(PremiumWebBase):
    def test_page_is_open_with_price_bank_and_form(self):
        status, html = self.page()
        self.assertEqual(status, 200)
        self.assertIn('<html lang="vi"', html)
        T = self.pp.TEXTS["vi"]
        self.assertIn(T["title"], html)
        self.assertIn("149.000", html)
        self.assertIn(BANK, html)
        self.assertIn(MOMO, html)
        self.assertIn(T["submit"], html)
        self.assertIn('inputmode="numeric"', html)
        self.assertIn('name="robots"', html)
        prem = next(c for c in db.brokers.plan_cards() if c["tier"] == "premium")
        for b in prem["benefits_vi"]:
            self.assertIn(b, html)

    def test_page_stays_open_when_safe_mode_is_on(self):
        _set("PAYMENT_SAFE_MODE", True)
        status, html = self.page()
        self.assertEqual(status, 200)
        self.assertIn(BANK, html)
        self.assertIn("149.000", html)

    def test_english(self):
        status, html = self.page("?lang=en")
        self.assertEqual(status, 200)
        self.assertIn('<html lang="en"', html)
        T = self.pp.TEXTS["en"]
        self.assertIn(T["title"], html)
        per_hour = settings.get("LISTING_RATE_PREMIUM_PER_HOUR")
        for b in T["benefits"]:
            self.assertIn(f"<li>{escape(b.format(n=per_hour))}</li>", html)
        self.assertNotIn("{n}", html)
        prem = next(c for c in db.brokers.plan_cards() if c["tier"] == "premium")
        self.assertEqual(len(T["benefits"]), len(prem["benefits_vi"]))
        self.assertEqual(set(self.pp.TEXTS["vi"]) - {"benefits", "note"}, set(T) - {"benefits", "note"})

    def test_english_fee_sentence_follows_the_switch_like_vietnamese(self):
        from db.deal_source import fee_charging_now
        for enabled in (True, False):
            _set("PILOT_MODE", False)
            _set("TRUENEST_FEE_ENABLED", enabled)
            self.assertEqual(fee_charging_now(), enabled)
            _, en = self.page("?lang=en")
            _, vi = self.page()
            self.assertIn(self.pp.TEXTS["en"]["note"], en)
            self.assertEqual("applies on every plan" in en, enabled)
            self.assertEqual("áp dụng cho mọi gói" in vi, enabled)

    def test_price_follows_setting(self):
        _set("PREMIUM_PRICE_VND", 199_000)
        _, html = self.page()
        self.assertIn("199.000", html)

    def test_no_bank_message(self):
        _set("PAYMENT_BANK", "")
        _set("PAYMENT_MOMO", "")
        _, html = self.page()
        self.assertIn(self.pp.TEXTS["vi"]["no_bank"], html)

    def test_no_external_host_no_iframe(self):
        _, html = self.page()
        hosts = set(re.findall(r'(?:src|href)="https?://([^/"]+)', html))
        self.assertEqual(hosts, set(), hosts)
        self.assertNotIn("<iframe", html.lower())

    def test_static_files_have_no_hex_outside_the_token_block(self):
        js = (ROOT / "webapp/static/premium/premium.js").read_text(encoding="utf-8")
        self.assertEqual(re.findall(r"#[0-9a-fA-F]{3,6}\b", js), [])
        css = (ROOT / "webapp/static/premium/premium.css").read_text(encoding="utf-8")
        self.assertIn("--", css)
        self.assertNotIn("fonts.googleapis", css + js)
        self.assertNotIn("fetch(", (ROOT / "webapp/premium_page.py").read_text(encoding="utf-8"))


class TestPaidEndpoint(PremiumWebBase):
    def test_known_broker_creates_the_same_request_as_the_mini_app(self):
        status, body = self.paid(str(BROKER))
        self.assertEqual((status, body), (200, {"ok": True}))
        req = db.get_pending_premium_request(BROKER)
        self.assertIsNotNone(req)
        self.assertEqual(req["tier_requested"], "premium")
        notes = [p for t, p in self.notifications() if t == "premium_request"]
        self.assertEqual(len(notes), 1)
        self.assertEqual(notes[0]["broker_id"], BROKER)
        self.assertEqual(notes[0]["via"], "web")

    def test_works_while_safe_mode_is_on(self):
        _set("PAYMENT_SAFE_MODE", True)
        status, _ = self.paid(str(BROKER))
        self.assertEqual(status, 200)
        self.assertIsNotNone(db.get_pending_premium_request(BROKER))

    def test_unknown_code_answers_the_same_and_records_nothing(self):
        status, body = self.paid("123456789")
        self.assertEqual((status, body), (200, {"ok": True}))
        self.assertIsNone(db.get_pending_premium_request(123456789))
        self.assertEqual([t for t, _ in self.notifications() if t == "premium_request"], [])

    def test_second_tap_does_not_duplicate(self):
        self.paid(str(BROKER))
        status, body = self.paid(str(BROKER))
        self.assertEqual((status, body), (200, {"ok": True}))
        self.assertEqual(len([t for t, _ in self.notifications() if t == "premium_request"]), 1)

    def test_bad_code(self):
        for bad in ("", "abc", "12", "1" * 16, "12 34"):
            status, body = self.paid(bad)
            self.assertEqual(status, 400, bad)
            self.assertEqual(body["error"], "bad_code")

    def test_rate_limit(self):
        codes = [self.paid("123456789")[0] for _ in range(6)]
        self.assertEqual(codes[:5], [200] * 5)
        self.assertEqual(codes[5], 429)

    def test_bad_shape_codes_count_toward_the_limit(self):
        # SMALLFIX 05/12: limit first, so mistyped codes also burn attempts (5 per window).
        codes = [self.paid("abc")[0] for _ in range(6)]
        self.assertEqual(codes[:5], [400] * 5)
        self.assertEqual(codes[5], 429)
