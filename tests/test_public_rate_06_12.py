"""PUBLICRATE 06/12: per-IP limits on /s/{token}, /media/*, booking-status/cancel; neutral Server header."""
import http.client
import os
import sys
import threading
import unittest
from unittest.mock import patch

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "webapp"))

import test_flows  # noqa: E402,F401  (pins the DB path before config is read)
import server  # noqa: E402
import public_rate  # noqa: E402


class PublicRateCase(unittest.TestCase):
    def setUp(self):
        public_rate.clear()
        env = {"PUBLIC_RATE_SHARE_GET": "3", "PUBLIC_RATE_MEDIA": "4", "PUBLIC_RATE_BOOKING": "2"}
        self.env = patch.dict(os.environ, env)
        self.env.start()
        # the test names the caller IP in a header; production keeps using the real _client_ip
        self.ip = patch.object(server.Handler, "_client_ip",
                               lambda h: h.headers.get("X-Test-IP", "9.9.9.9"))
        self.ip.start()
        self.srv = server.Server(("127.0.0.1", 0), server.Handler)
        self.port = self.srv.server_address[1]
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()

    def tearDown(self):
        self.srv.shutdown()
        self.srv.server_close()
        self.ip.stop()
        self.env.stop()
        public_rate.clear()

    def req(self, method, path, ip="1.1.1.1"):
        c = http.client.HTTPConnection("127.0.0.1", self.port, timeout=10)
        try:
            c.request(method, path, body=b"{}" if method == "POST" else None,
                      headers={"X-Test-IP": ip, "Content-Type": "application/json"})
            r = c.getresponse()
            return r.status, r.read(), r

        finally:
            c.close()

    def run_kind(self, method, path, limit):
        for _ in range(limit):
            self.assertNotEqual(self.req(method, path)[0], 429)
        status, body, _ = self.req(method, path)
        self.assertEqual(status, 429)
        self.assertIn(b"rate_limited", body)
        self.assertNotEqual(self.req(method, path, ip="2.2.2.2")[0], 429)   # other IP independent

    def test_share_get(self):
        self.run_kind("GET", "/s/nosuchtoken", 3)

    def test_media(self):
        self.run_kind("GET", "/media/nosuch.jpg", 4)

    def test_booking_status_and_cancel(self):
        self.run_kind("POST", "/s/nosuchtoken/booking-status", 2)
        public_rate.clear()
        self.run_kind("POST", "/s/nosuchtoken/booking-cancel", 2)

    def test_other_paths_untouched(self):
        for _ in range(8):
            self.assertNotEqual(self.req("GET", "/healthz")[0], 429)

    def test_server_header_neutral(self):
        _, _, r = self.req("GET", "/media/nosuch.jpg")
        banner = r.getheader("Server") or ""
        self.assertEqual(banner, "TrueNest")
        self.assertNotIn("Python", banner)
        self.assertNotIn("TrueNestWebApp", banner)


if __name__ == "__main__":
    unittest.main()
