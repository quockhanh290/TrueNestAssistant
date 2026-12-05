"""PAYSAFE acceptance (04/12/2026): payment safe mode in the bot, the mini app API and the admin switch.

Spec: _spec_paysafe.md. Written by the coordinator side (Opus) before the code; the coder must not edit it.
Texts are compared with db/paysafe_text.py, never pinned here, so approving new wording does not break tests.
The web page /premium lives in tests/test_paysafe_web.py.

Run:  python -m pytest tests/test_paysafe.py --timeout=120 -q
"""
import _layout  # noqa: F401  reorg: topic dirs on sys.path
import datetime as _dt
import os
import re
import sys
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import test_flows as tf  # noqa: E402,F401  (sets BOT_DB_PATH, imports bot)
from test_flows import LinhFlowTest  # noqa: E402

from core import config  # noqa: E402
import db  # noqa: E402
from db import settings  # noqa: E402
from db import paysafe_text as T  # noqa: E402
from account import feat_premium  # noqa: E402

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "webapp"))
import api_clients_deals as webapi2  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
ADMIN = 999001
BANK = "Vietcombank 0123456789 NGUYEN VAN TEST"
VN = _dt.timezone(_dt.timedelta(hours=7))
# Anything that reveals a price or a way to pay for Premium inside Telegram.
PAY_WORDS = ("149", "k/tháng", "₫", "Chuyển khoản", "chuyển khoản", "NÂNG CẤP", "Nâng cấp", "nâng cấp",
             "Đăng ký Premium", "Tôi đã chuyển khoản", "0123456789")


def _set(key, value):
    with patch.object(config, "ADMIN_TELEGRAM_ID", ADMIN):
        settings.set(key, value, ADMIN)


def _plain(html):
    return re.sub(r"<[^>]+>", "", html)


class PaySafeBase(LinhFlowTest):
    async def asyncSetUp(self):
        await super().asyncSetUp()
        _set("PAYMENT_BANK", BANK)

    def safe(self, on=True):
        _set("PAYMENT_SAFE_MODE", on)

    def assert_no_pay(self, text):
        for w in PAY_WORDS:
            self.assertNotIn(w, text, f"safe mode leaks {w!r}: {text!r}")


# ------------------------------------------------------------------ switch
class TestSwitch(PaySafeBase):
    async def test_registered_in_money_group_default_off(self):
        item = next(i for i in settings.describe() if i["key"] == "PAYMENT_SAFE_MODE")
        self.assertEqual(item["group"], "money")
        self.assertIs(settings.get("PAYMENT_SAFE_MODE"), False)
        self.assertIs(db.gate.payment_safe_mode(), False)
        self.assertEqual(settings.REGISTRY["PAYMENT_SAFE_MODE"].label, T.ADMIN_LABEL_VI)
        self.assertTrue(settings.REGISTRY["PAYMENT_SAFE_MODE"].money)

    async def test_admin_switch_takes_effect_without_restart_both_ways(self):
        self.safe(True)
        self.assertIs(db.gate.payment_safe_mode(), True)
        self.safe(False)
        self.assertIs(db.gate.payment_safe_mode(), False)

    async def test_env_fallback_turns_it_on(self):
        with patch.dict(os.environ, {"PAYMENT_SAFE_MODE": "1"}):
            settings._invalidate(config.DB_PATH)
            self.assertIs(db.gate.payment_safe_mode(), True)
        settings._invalidate(config.DB_PATH)

    async def test_only_gate_reads_the_key(self):
        hits = []
        for p in list(ROOT.glob("*.py")) + [f for d in ("account", "db", "webapp", "broker_clients", "reminders",
                                                         "intake", "renter", "listings", "core")
                                             for f in (ROOT / d).rglob("*.py")]:
            if "PAYMENT_SAFE_MODE" in p.read_text(encoding="utf-8", errors="ignore"):
                hits.append(p.relative_to(ROOT).as_posix())
        self.assertEqual(sorted(hits), ["db/gate.py", "db/settings.py"])

    async def test_admin_page_confirm_texts_match_python(self):
        js = (ROOT / "webapp/static/v3/pages-admin3.js").read_text(encoding="utf-8")
        self.assertIn("PAYMENT_SAFE_MODE", js)
        self.assertIn(T.ADMIN_CONFIRM_ON_VI, js)
        self.assertIn(T.ADMIN_CONFIRM_OFF_VI, js)


# ------------------------------------------------------- off = unchanged
class TestOffUnchanged(PaySafeBase):
    async def test_plans_screen_still_shows_price_and_transfer(self):
        uid = self.broker()
        await self.cb(uid, "premium:plans")
        text = self.last_text("edit")
        self.assertIn("149.000 ₫/tháng", text)
        self.assertIn("Chuyển khoản tới", text)
        self.assertIn(BANK, text)
        self.assertIn("premium:want:premium", [d for _, d in self.buttons("edit")])

    async def test_paid_button_still_creates_request(self):
        uid = self.broker()
        await self.cb(uid, "premium:paid:premium")
        self.assertIsNotNone(db.get_pending_premium_request(uid))

    async def test_gate_still_has_price_and_plans_button(self):
        self.assertIn("149.000 ₫/tháng", feat_premium.premium_gate_text("broadcast"))
        kb = feat_premium.premium_gate_kb()
        self.assertIn("premium:plans", [b.callback_data for row in kb.inline_keyboard for b in row])

    async def test_api_status_off(self):
        uid = self.broker()
        st, code = webapi2.premium_status_api(uid)
        self.assertEqual(code, 200)
        self.assertIs(st["safe_mode"], False)
        prem = next(p for p in st["plans"] if p["tier"] == "premium")
        self.assertEqual(prem["price_vnd"], 149_000)
        self.assertIn(BANK, prem["transfer_info"])

    async def test_api_request_off(self):
        uid = self.broker()
        _, code = webapi2.request_premium_api(uid, "premium")
        self.assertEqual(code, 200)
        self.assertIsNotNone(db.get_pending_premium_request(uid))


# ------------------------------------------------------------ on: bot
class TestOnBot(PaySafeBase):
    async def test_plans_screen_free_broker(self):
        uid = self.broker()
        self.safe(True)
        await self.cb(uid, "premium:plans")
        text = self.last_text("edit")
        self.assert_no_pay(text)
        self.assertIn(_plain(T.R1_BENEFITS_HEAD_VI), _plain(text))
        prem = next(c for c in db.brokers.plan_cards() if c["tier"] == "premium")
        for b in prem["benefits_vi"]:
            self.assertIn(b, text)
        self.assertIn(_plain(T.R1_CODE_VI.format(code=uid)), _plain(text))
        self.assertIn("Free", text)
        datas = [d for _, d in self.buttons("edit")]
        self.assertFalse([d for d in datas if d and d.startswith("premium:want")], datas)
        self.assertIn("menu:back", datas)

    async def test_plans_screen_keeps_trial_button(self):
        uid = self.broker()
        self.safe(True)
        await self.cb(uid, "premium:plans")
        if db.gate.personal_trial_available(uid):
            self.assertIn("premium:trial", [d for _, d in self.buttons("edit")])

    async def test_plans_screen_premium_broker_shows_end_date(self):
        uid = self.broker(tier="premium")
        self.safe(True)
        await self.cb(uid, "premium:plans")
        text = self.last_text("edit")
        self.assert_no_pay(text)
        exp = db.get_broker(uid)["tier_expires_at"]
        self.assertIn(_dt.datetime.fromtimestamp(exp, VN).strftime("%d/%m/%Y"), text)

    async def test_old_want_button_answers_r0_without_transfer(self):
        uid = self.broker()
        self.safe(True)
        await self.cb(uid, "premium:want:premium")
        text = self.last_text("edit")
        self.assertIn(T.R0_VI, text)
        self.assert_no_pay(text)
        self.assertFalse([d for _, d in self.buttons("edit") if d and d.startswith("premium:paid")])

    async def test_old_paid_button_answers_r0_and_records_nothing(self):
        uid = self.broker()
        self.safe(True)
        with patch.object(config, "ADMIN_TELEGRAM_ID", ADMIN), \
                patch.object(feat_premium.admin_notify, "send") as sent:
            await self.cb(uid, "premium:paid:premium")
        self.assertIn(T.R0_VI, self.last_text("edit"))
        self.assertIsNone(db.get_pending_premium_request(uid))
        sent.assert_not_called()

    async def test_gate_text_and_keyboard(self):
        self.safe(True)
        text = feat_premium.premium_gate_text("broadcast")
        self.assert_no_pay(text)
        name = db.gate.FEATURE_NAME_VI.get("broadcast", "Tính năng này")
        self.assertEqual(text, T.R2_VI.format(name=name))
        kb = feat_premium.premium_gate_kb(manual_client_id=7)
        datas = [b.callback_data for row in kb.inline_keyboard for b in row]
        self.assertNotIn("premium:plans", datas)
        self.assertIn("client:manual:7:0", datas)

    async def test_turning_off_restores_the_old_screen(self):
        uid = self.broker()
        self.safe(True)
        self.safe(False)
        await self.cb(uid, "premium:plans")
        self.assertIn("Chuyển khoản tới", self.last_text("edit"))


# ------------------------------------------------------------ on: API
class TestOnApi(PaySafeBase):
    async def test_status_hides_price_transfer_and_note(self):
        uid = self.broker()
        self.safe(True)
        st, code = webapi2.premium_status_api(uid)
        self.assertEqual(code, 200)
        self.assertIs(st["safe_mode"], True)
        self.assertEqual(st["account_code"], str(uid))
        for p in st["plans"]:
            for k in ("price_vnd", "transfer_info", "note_vi"):
                self.assertNotIn(k, p)
            self.assertTrue(p["benefits_vi"])
        self.assertNotIn(BANK, repr(st))

    async def test_request_is_gone(self):
        uid = self.broker()
        self.safe(True)
        body, code = webapi2.request_premium_api(uid, "premium")
        self.assertEqual(code, 410)
        self.assertEqual(body["error"], "gone")
        self.assertEqual(body["error_vi"], T.R0_VI)
        self.assertIsNone(db.get_pending_premium_request(uid))

    async def test_approve_still_works_in_safe_mode(self):
        uid = self.broker()
        self.safe(True)
        db.create_premium_request(uid, tier_requested="premium")
        db.set_tier(uid, "premium", days=30)
        self.assertEqual(db.get_tier(uid), "premium")


# --------------------------------------------------------- mini app JS
class TestMiniAppCopies(PaySafeBase):
    async def test_upgrade_pages_handle_safe_mode_with_same_words(self):
        code_words = _plain(T.R1_CODE_VI.split("{")[0]).strip()
        for rel in ("webapp/static/v3/pages-settings.js", "webapp/static/v2/pages-more.js"):
            js = (ROOT / rel).read_text(encoding="utf-8")
            self.assertIn("safe_mode", js, rel)
            self.assertIn("account_code", js, rel)
            self.assertIn(T.R5_TITLE_VI, js, rel)
            self.assertIn(code_words, js, rel)
