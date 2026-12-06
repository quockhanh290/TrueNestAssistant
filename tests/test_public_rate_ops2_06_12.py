"""OPS2 06/12: three more bot-ops alerts (kho/m cap, non-admin admin commands, wrong deep-link codes). Fake sender."""
import os
import sys
import unittest
from unittest.mock import patch

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "webapp"))

import public_rate  # noqa: E402
import kho_public  # noqa: E402


class Base(unittest.TestCase):
    def setUp(self):
        public_rate.clear()
        self.sent = []
        from webapp import public_rate as pkg_rate   # the bot imports it as webapp.public_rate (own counters)
        self.pkg = pkg_rate
        pkg_rate.clear()
        self.p = patch.object(public_rate, "_send", self.sent.append)
        self.p2 = patch.object(pkg_rate, "_send", self.sent.append)
        self.p.start()
        self.p2.start()

    def tearDown(self):
        self.p.stop()
        self.p2.stop()
        public_rate.clear()
        self.pkg.clear()


class CapKhoM(Base):
    def test_kho_and_m_exact_text_first_hit(self):
        public_rate.note_cap_hit("kho", "203.0.113.45")
        self.assertEqual(self.sent, ["Cảnh báo cào: IP đuôi …1345 chạm giới hạn kho 1 lần trong 10 phút."])
        public_rate.note_cap_hit("m", "198.51.100.7")
        self.assertEqual(self.sent[1], "Cảnh báo cào: IP đuôi …1007 chạm giới hạn m 1 lần trong 10 phút.")

    def test_real_kho_route_over_cap_alerts_and_still_429(self):
        class W:
            def hit(self, *a):
                return False
        with patch.object(kho_public, "_rate", W()), patch("db.settings.get", return_value=60):
            body, status = kho_public.list_stock({}, "203.0.113.45")
        self.assertEqual(status, 429)
        self.assertEqual(len(self.sent), 1)
        self.assertIn("giới hạn kho", self.sent[0])

    def test_m_helper_alerts_kind_m(self):
        class W:
            def hit(self, *a):
                return False
        with patch.object(kho_public, "_rate", W()):
            self.assertFalse(kho_public.rate_hit_plain("203.0.113.45", "m"))
        self.assertIn("giới hạn m ", self.sent[0])

    def test_one_per_hour_per_source_and_global_cap(self):
        public_rate.note_cap_hit("kho", "203.0.113.45")
        public_rate.note_cap_hit("m", "203.0.113.45")
        self.assertEqual(len(self.sent), 1)
        for i in range(30):
            public_rate.note_cap_hit("kho", "10.0.%d.%d" % (i, 50 + i))
        self.assertEqual(len(self.sent), 20)

    def test_send_failure_does_not_break(self):
        with patch.object(public_rate, "record_hit", side_effect=RuntimeError("x")):
            self.assertIsNone(public_rate.note_cap_hit("kho", "1.2.3.4"))


class AdminProbe(Base):
    def test_threshold_third(self):
        uid = 5550001234
        public_rate.note_nonadmin_command(uid)
        public_rate.note_nonadmin_command(uid)
        self.assertEqual(self.sent, [])
        public_rate.note_nonadmin_command(uid)
        self.assertEqual(self.sent, ["Cảnh báo dò lệnh: tài khoản …1234 gõ lệnh quản trị 3 lần trong 10 phút (không phải admin)."])
        self.assertNotIn("5550001234", self.sent[0])

    def test_independent_accounts_and_hourly(self):
        for _ in range(2):
            public_rate.note_nonadmin_command(111111)
            public_rate.note_nonadmin_command(222222)
        self.assertEqual(self.sent, [])
        public_rate.note_nonadmin_command(111111)
        public_rate.note_nonadmin_command(111111)   # same hour: no second message
        self.assertEqual(len(self.sent), 1)
        public_rate.note_nonadmin_command(222222)
        self.assertEqual(len(self.sent), 2)

    def test_window_expiry(self):
        public_rate.record_probe("admin", 9, 3, now=0.0)
        public_rate.record_probe("admin", 9, 3, now=1.0)
        self.assertIsNone(public_rate.record_probe("admin", 9, 3, now=700.0))

    def test_real_command_counts(self):
        import asyncio
        from types import SimpleNamespace
        from account import feat_metrics
        replies = []

        async def reply(t, **k):
            replies.append(t)
        upd = SimpleNamespace(effective_user=SimpleNamespace(id=777003), message=SimpleNamespace(reply_text=reply))
        with patch("core.config.is_admin", return_value=False):
            for _ in range(3):
                asyncio.run(feat_metrics.cmd_deallog(upd, None))
        self.assertEqual(len(replies), 3)
        self.assertEqual(len(self.sent), 1)
        self.assertIn("…7003", self.sent[0])


class CodeProbe(Base):
    def test_threshold_tenth(self):
        uid = 98765432
        for _ in range(9):
            public_rate.note_bad_link_code(uid)
        self.assertEqual(self.sent, [])
        public_rate.note_bad_link_code(uid)
        self.assertEqual(self.sent, ["Cảnh báo dò mã: …5432 đoán sai mã liên kết 10 lần trong 10 phút."])
        self.assertNotIn("98765432", self.sent[0])

    def test_gate_counts_only_bad_codes(self):
        from core import renter_gate
        with patch.object(renter_gate, "broker_link_source", return_value=None), \
                patch.object(renter_gate, "mode", return_value=renter_gate.MODE_OPEN):
            for _ in range(10):
                renter_gate._pre(4242, "m_deadbeef0000")
        self.assertEqual(len(self.sent), 1)
        self.sent.clear()
        public_rate.clear()
        self.pkg.clear()
        with patch.object(renter_gate, "broker_link_source", return_value=None), \
                patch.object(renter_gate, "mode", return_value=renter_gate.MODE_OPEN):
            for _ in range(12):
                renter_gate._pre(4242, "other")
                renter_gate._pre(4242, None)
        self.assertEqual(self.sent, [])


if __name__ == "__main__":
    unittest.main()
