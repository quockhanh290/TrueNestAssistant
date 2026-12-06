"""PUBLICRATE 06/12 (IP source): behind the cloudflared tunnel the peer is 127.0.0.1 and the visitor IP is the
CF-Connecting-IP header. Real _client_ip, real socket (no patch)."""
import http.client
import os
import sys
import threading
import unittest
from unittest.mock import patch

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "webapp"))

import test_flows  # noqa: E402,F401
import server  # noqa: E402
import public_rate  # noqa: E402


class RealIpCase(unittest.TestCase):
    def setUp(self):
        public_rate.clear()
        public_rate._warned_local = False
        self.env = patch.dict(os.environ, {"PUBLIC_RATE_MEDIA": "3"})
        self.env.start()
        self.srv = server.Server(("127.0.0.1", 0), server.Handler)
        self.port = self.srv.server_address[1]
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()

    def tearDown(self):
        self.srv.shutdown()
        self.srv.server_close()
        self.env.stop()
        public_rate.clear()

    def get(self, ip=None):
        c = http.client.HTTPConnection("127.0.0.1", self.port, timeout=10)
        c.request("GET", "/media/" + "0" * 32 + ".jpg", headers={"CF-Connecting-IP": ip} if ip else {})
        status = c.getresponse().status
        c.close()
        return status

    def test_visitors_behind_the_tunnel_have_separate_buckets(self):
        self.assertEqual([self.get("203.0.113.5") for _ in range(3)], [404] * 3)
        self.assertEqual(self.get("203.0.113.5"), 429)
        self.assertEqual(self.get("203.0.113.6"), 404)       # another visitor is not blocked

    def test_missing_header_does_not_block_everyone(self):
        # peer 127.0.0.1 without CF-Connecting-IP: fail open instead of one shared bucket
        self.assertEqual([self.get() for _ in range(8)], [404] * 8)

    def test_header_from_untrusted_peer_is_ignored(self):
        with patch.object(server, "TRUSTED_PROXIES", ()):
            # peer is loopback but not trusted -> still loopback bucket -> fail open; the header cannot pick a bucket
            self.assertEqual([self.get("203.0.113.9") for _ in range(8)], [404] * 8)


if __name__ == "__main__":
    unittest.main()


class HotlinkCase(unittest.TestCase):
    def test_referer_rules(self):
        ok = public_rate.referer_ok
        self.assertTrue(ok("", "staging.truenest.vn"))
        self.assertTrue(ok(None, "x"))
        self.assertTrue(ok("https://staging.truenest.vn/kho", "staging.truenest.vn"))
        self.assertTrue(ok("https://app.truenest.vn/v3/", "other"))
        self.assertTrue(ok("https://web.telegram.org/k/", "x"))
        self.assertFalse(ok("https://evil.example.com/page", "staging.truenest.vn"))
        self.assertFalse(ok("https://truenest.vn.evil.com/", "staging.truenest.vn"))
        with patch.dict(os.environ, {"PUBLIC_HOTLINK": "0"}):
            self.assertTrue(ok("https://evil.example.com/", "x"))
        with patch.dict(os.environ, {"PUBLIC_MEDIA_REFERER_ALLOW": "partner.vn"}):
            self.assertTrue(ok("https://www.partner.vn/", "x"))

    def test_server_blocks_foreign_referer_on_media_only(self):
        public_rate.clear()
        srv = server.Server(("127.0.0.1", 0), server.Handler)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        try:
            def status(path, ref):
                c = http.client.HTTPConnection("127.0.0.1", srv.server_address[1], timeout=10)
                c.request("GET", path, headers={"Referer": ref} if ref else {})
                r = c.getresponse().status
                c.close()
                return r
            m = "/media/" + "0" * 32 + ".jpg"
            self.assertEqual(status(m, "https://evil.example.com/"), 403)
            self.assertEqual(status(m, None), 404)
            self.assertEqual(status("/api/health", "https://evil.example.com/"), 200)
        finally:
            srv.shutdown()
            srv.server_close()
            public_rate.clear()
