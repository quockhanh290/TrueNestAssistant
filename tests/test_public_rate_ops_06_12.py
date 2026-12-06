"""SCRAPEALERT 06/12: an IP over the public cap -> one bot-ops message (approved wording), throttled."""
import os
import sys
import unittest
from unittest.mock import patch

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "webapp"))

import public_rate  # noqa: E402


class OpsAlertCase(unittest.TestCase):
    def setUp(self):
        public_rate.clear()
        self.sent = []
        self.p = patch.object(public_rate, "_send", self.sent.append)
        self.p.start()

    def tearDown(self):
        self.p.stop()
        public_rate.clear()

    def test_one_hit_one_exact_message(self):
        public_rate.record_hit("media", "203.0.113.45", now=100.0)
        self.assertEqual(self.sent, ["Cảnh báo cào: IP đuôi …1345 chạm giới hạn media 1 lần trong 10 phút."])

    def test_ipv6_tail(self):
        public_rate.record_hit("booking", "2001:db8::abcd", now=1.0)
        self.assertIn("…abcd chạm giới hạn booking", self.sent[0])

    def test_other_ip_independent(self):
        public_rate.record_hit("media", "203.0.113.45", now=1.0)
        public_rate.record_hit("media", "198.51.100.7", now=2.0)
        self.assertEqual(len(self.sent), 2)

    def test_same_ip_once_per_hour_all_kinds(self):
        public_rate.record_hit("media", "203.0.113.45", now=1.0)
        public_rate.record_hit("media", "203.0.113.45", now=2.0)
        public_rate.record_hit("booking", "203.0.113.45", now=3.0)
        self.assertEqual(len(self.sent), 1)
        public_rate.record_hit("media", "203.0.113.45", now=3700.0)
        self.assertEqual(len(self.sent), 2)

    def test_count_in_ten_minutes(self):
        public_rate.record_hit("media", "203.0.113.45", now=1.0)       # sent, n=1
        for t in (2.0, 3.0):
            public_rate.record_hit("media", "203.0.113.45", now=t)
        public_rate.record_hit("media", "203.0.113.45", now=3700.0)    # old hits fell out of 10 min
        self.assertIn("media 1 lần", self.sent[1])
        public_rate.clear()
        self.sent.clear()
        for t in (1.0, 2.0, 3.0):
            public_rate.record_hit("media", "203.0.113.45", now=t)
        public_rate._last_alert.clear()
        public_rate.record_hit("media", "203.0.113.45", now=4.0)
        self.assertIn("media 4 lần", self.sent[-1])

    def test_global_cap_20_per_hour(self):
        for i in range(30):
            public_rate.record_hit("media", f"203.0.113.{i + 1}", now=float(i))
        self.assertEqual(len(self.sent), 20)
        public_rate.record_hit("media", "203.0.113.99", now=3601.0)    # first alerts aged out
        self.assertEqual(len(self.sent), 21)

    def test_no_full_ip_anywhere(self):
        ip = "203.0.113.45"
        public_rate.record_hit("media", ip, now=1.0)
        self.assertNotIn(ip, self.sent[0])
        self.assertNotIn("113.45", self.sent[0])
        blob = repr(public_rate._hits) + repr(public_rate._last_alert)
        self.assertNotIn(ip, blob)

    def test_allowed_false_path_wiring(self):
        with patch.dict(os.environ, {"PUBLIC_RATE_MEDIA": "1"}):
            self.assertTrue(public_rate.allowed("media", "203.0.113.45", now=1.0))
            self.assertFalse(public_rate.allowed("media", "203.0.113.45", now=1.1))
            public_rate.record_hit("media", "203.0.113.45", now=1.1)
        self.assertEqual(len(self.sent), 1)


if __name__ == "__main__":
    unittest.main()
