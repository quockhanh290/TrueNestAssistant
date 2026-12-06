"""PUBLICGUARD 06/12: six layers hardening the public scrape surface. Fast (no browser)."""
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
import public_guard  # noqa: E402

BROWSER = "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0) AppleWebKit/605.1.15 Safari/604.1"


class GuardBase(unittest.TestCase):
    ENV = {}

    def setUp(self):
        import db
        db.init_db()
        public_rate.clear()
        public_guard.clear()
        self.env = patch.dict(os.environ, dict({"PUBLIC_UA_BLOCK": "0"}, **self.ENV))
        self.env.start()
        self.ip = patch.object(server.Handler, "_client_ip", lambda h: h.headers.get("X-Test-IP", "9.9.9.9"))
        self.ip.start()
        self.sent = []
        self.snd = patch.object(public_rate, "_send", lambda text: self.sent.append(text))
        self.snd.start()
        self.srv = server.Server(("127.0.0.1", 0), server.Handler)
        self.port = self.srv.server_address[1]
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()

    def tearDown(self):
        self.srv.shutdown()
        self.srv.server_close()
        self.snd.stop()
        self.ip.stop()
        self.env.stop()
        public_rate.clear()
        public_guard.clear()

    def req(self, path, ip="1.1.1.1", method="GET", headers=None):
        h = {"X-Test-IP": ip, "User-Agent": BROWSER}
        h.update(headers or {})
        c = http.client.HTTPConnection("127.0.0.1", self.port, timeout=10)
        try:
            c.request(method, path, body=b"{}" if method == "POST" else None, headers=h)
            r = c.getresponse()
            return r.status, r.read(), r
        finally:
            c.close()


class TrapTest(GuardBase):
    def test_trap_link_in_pages_and_robots(self):
        s, body, _ = self.req("/kho")
        self.assertEqual(s, 200)
        self.assertIn(public_guard.trap_href().encode(), body)
        self.assertIn(b'aria-hidden="true"', body)
        self.assertIn(b"Disallow: /kho/z0-", server.ROBOTS_TXT.encode())

    def test_trap_marks_ip_429_on_scrape_surface_not_share(self):
        s, _, _ = self.req(public_guard.trap_href(), ip="5.5.5.5")
        self.assertEqual(s, 404)
        s, _, _ = self.req("/api/kho/z0-abc", ip="5.5.5.5")
        self.assertEqual(s, 404)
        for p in ("/kho", "/api/kho", "/m/someone", "/api/m/someone/listings", "/media/x.jpg"):
            self.assertEqual(self.req(p, ip="5.5.5.5")[0], 429, p)
        self.assertNotEqual(self.req("/s/nosuchtoken", ip="5.5.5.5")[0], 429)
        self.assertEqual(self.req("/kho", ip="6.6.6.6")[0], 200)      # another IP is fine

    def test_trap_expires(self):
        public_guard.note_trap("5.5.5.5", now=100.0)
        self.assertTrue(public_guard.is_suspect("5.5.5.5", now=100.0 + 86399))
        self.assertFalse(public_guard.is_suspect("5.5.5.5", now=100.0 + 86401))

    def test_loopback_never_blocked(self):
        public_guard.note_trap("127.0.0.1")
        self.assertFalse(public_guard.is_suspect("127.0.0.1"))
        self.assertIsNone(public_guard.pre("GET", "/kho", "127.0.0.1", {}))

    def test_trap_alert_exact_text_once_per_hour_no_full_ip(self):
        self.req(public_guard.trap_href(), ip="5.5.7.8")
        self.req(public_guard.trap_href(), ip="5.5.7.8")
        self.assertEqual(self.sent, ["Cảnh báo cào: IP đuôi …5578 chạm giới hạn bẫy 1 lần trong 10 phút."])
        self.assertNotIn("5.5.7.8", self.sent[0])

    def test_switch_off(self):
        with patch.dict(os.environ, {"PUBLIC_TRAP": "0"}):
            s, body, _ = self.req("/kho")
            self.assertNotIn(b"z0-", body)
            self.assertEqual(self.req("/kho/z0-abc", ip="5.5.5.5")[0], 200)
            self.assertEqual(self.req("/kho", ip="5.5.5.5")[0], 200)


class CookieTest(GuardBase):
    ENV = {"PUBLIC_TIGHT_PER_MIN": "3"}

    def test_page_sets_cookie_and_cookie_user_uses_normal_bucket(self):
        s, _, r = self.req("/kho", ip="21.0.0.1")
        ck = r.getheader("Set-Cookie")
        self.assertTrue(ck.startswith("tn_v="), ck)
        for want in ("SameSite=Lax", "HttpOnly", "Max-Age=43200"):
            self.assertIn(want, ck)
        self.assertNotIn("Secure", ck)
        val = ck.split(";")[0]
        for _ in range(6):
            self.assertNotEqual(self.req("/api/kho/market", ip="21.0.0.1", headers={"Cookie": val})[0], 429)

    def test_no_cookie_or_forged_cookie_gets_tight_bucket_but_is_served(self):
        for i in range(3):
            self.assertNotEqual(self.req("/api/kho/market", ip="21.0.0.2")[0], 429, i)
        self.assertEqual(self.req("/api/kho/market", ip="21.0.0.2")[0], 429)
        for i in range(3):
            self.assertNotEqual(self.req("/api/kho/market", ip="21.0.0.3", headers={"Cookie": "tn_v=1.deadbeef"})[0], 429)
        self.assertEqual(self.req("/api/kho/market", ip="21.0.0.3", headers={"Cookie": "tn_v=1.deadbeef"})[0], 429)

    def test_secure_flag_behind_https_proxy_and_expiry(self):
        _, _, r = self.req("/kho", ip="21.0.0.4", headers={"X-Forwarded-Proto": "https"})
        self.assertIn("Secure", r.getheader("Set-Cookie"))
        old = public_guard._cookie_value(1000)
        self.assertFalse(public_guard.cookie_ok({"Cookie": "tn_v=" + old}))
        self.assertTrue(public_guard.cookie_ok({"Cookie": "tn_v=" + public_guard._cookie_value(int(__import__("time").time()))}))

    def test_switch_off(self):
        with patch.dict(os.environ, {"PUBLIC_COOKIE_TIER": "0"}):
            self.assertIsNone(self.req("/kho", ip="21.0.0.5")[2].getheader("Set-Cookie"))
            for _ in range(6):
                self.assertNotEqual(self.req("/api/kho/market", ip="21.0.0.5")[0], 429)


class DistinctTest(GuardBase):
    ENV = {"PUBLIC_MEDIA_DISTINCT": "2", "PUBLIC_LISTING_DISTINCT": "3"}

    def test_media_distinct_cap(self):
        ip = "31.0.7.7"
        for n in ("a.jpg", "b.jpg", "a.jpg", "a.jpg.thumb.jpg"):
            self.assertNotEqual(self.req("/media/" + n, ip=ip)[0], 429, n)     # repeats and the thumb of a seen id are free
        self.assertEqual(self.req("/media/c.jpg", ip=ip)[0], 429)
        self.assertNotEqual(self.req("/media/a.jpg", ip=ip)[0], 429)           # a seen id still served
        self.assertNotEqual(self.req("/media/c.jpg", ip="31.0.0.2")[0], 429)   # other IP
        self.assertEqual(self.sent, ["Cảnh báo cào: IP đuôi …1077 chạm giới hạn ảnh khác nhau 1 lần trong 10 phút."])

    def test_listing_distinct_cap_kho_and_m(self):
        ip = "31.0.8.8"
        for i in ("x1", "x2", "x3", "x1"):
            self.assertNotEqual(self.req("/api/kho/" + i, ip=ip)[0], 429, i)
        self.assertEqual(self.req("/api/kho/x4", ip=ip)[0], 429)
        self.assertEqual(self.req("/m/slug/other", ip=ip)[0], 429)             # shares the listing counter per kind
        self.assertNotEqual(self.req("/api/kho/market", ip=ip)[0], 429)       # market/event are not listings
        self.assertEqual(self.sent, ["Cảnh báo cào: IP đuôi …1088 chạm giới hạn căn khác nhau 1 lần trong 10 phút."])
        self.assertNotIn("31.0.8.8", self.sent[0])

    def test_under_cap_and_switch_off(self):
        for i in ("y1", "y2"):
            self.assertNotEqual(self.req("/api/kho/" + i, ip="31.0.9.9")[0], 429)
        with patch.dict(os.environ, {"PUBLIC_DISTINCT": "0"}):
            for i in range(6):
                self.assertNotEqual(self.req("/media/z%d.jpg" % i, ip="31.0.9.1")[0], 429)


class GuessTest(GuardBase):
    ENV = {"PUBLIC_GUESS_MAX": "5"}

    def test_many_404_blocks_then_few_do_not(self):
        ip = "41.0.1.2"
        for i in range(4):
            self.assertEqual(self.req("/m/nosuch%d" % i, ip=ip)[0], 404)
        self.assertEqual(self.req("/m/nosuch9", ip=ip)[0], 404)                  # 5th reaches the limit
        for p in ("/m/nosuch10", "/api/m/nosuch/listings", "/api/kho/zzz", "/s/nosuchtoken"):
            self.assertEqual(self.req(p, ip=ip)[0], 429, p)
        self.assertEqual(self.sent, ["Cảnh báo cào: IP đuôi …1012 chạm giới hạn đoán sai 5 lần trong 10 phút."])
        self.assertEqual(self.req("/kho", ip=ip)[0], 429)

    def test_two_typos_are_fine_and_block_ends(self):
        ip = "41.0.2.2"
        self.assertEqual(self.req("/m/typo1", ip=ip)[0], 404)
        self.assertEqual(self.req("/m/typo2", ip=ip)[0], 404)
        self.assertEqual(self.req("/kho", ip=ip)[0], 200)
        public_guard.clear()
        for i in range(5):
            public_guard.note_response("GET", "/m/q%d" % i, 404, ip, now=100.0)
        self.assertTrue(public_guard.is_guess_blocked(ip, now=100.0 + 599))
        self.assertFalse(public_guard.is_guess_blocked(ip, now=100.0 + 601))

    def test_switch_off(self):
        with patch.dict(os.environ, {"PUBLIC_GUESS": "0"}):
            for i in range(8):
                self.assertEqual(self.req("/m/nosuch%d" % i, ip="41.0.3.3")[0], 404)


class CorsTest(GuardBase):
    def acao(self, path, origin, ip):
        h = {"Origin": origin} if origin else {}
        r = self.req(path, ip=ip, headers=h)[2]
        return r.getheader("Access-Control-Allow-Origin"), r.getheader("Vary")

    def test_origins(self):
        self.assertEqual(self.acao("/api/kho/market", "https://evil.example", "51.0.0.1")[0], None)
        self.assertEqual(self.acao("/api/kho/market", "https://truenest.vn", "51.0.0.1"), ("https://truenest.vn", "Origin"))
        self.assertEqual(self.acao("/api/m/x/listings", "https://app.truenest.vn", "51.0.0.1")[0], "https://app.truenest.vn")
        self.assertEqual(self.acao("/api/kho/market", "https://web.telegram.org", "51.0.0.1")[0], "https://web.telegram.org")
        self.assertEqual(self.acao("/api/kho/market", "http://127.0.0.1:%d" % self.port, "51.0.0.1")[0],
                         "http://127.0.0.1:%d" % self.port)                       # the request's own host
        self.assertEqual(self.acao("/api/kho/market", "https://truenest.vn.evil.example", "51.0.0.1")[0], None)
        self.assertIsNone(self.acao("/api/kho/market", None, "51.0.0.1")[0])      # same-origin: no header needed

    def test_other_routes_unchanged_and_switch_off(self):
        self.assertEqual(self.acao("/api/nosuch", "https://evil.example", "51.0.0.2")[0], "*")
        with patch.dict(os.environ, {"PUBLIC_CORS_STRICT": "0"}):
            self.assertEqual(self.acao("/api/kho/market", "https://evil.example", "51.0.0.3")[0], "*")


class UaTest(GuardBase):
    def setUp(self):
        super().setUp()
        self._ua = patch.dict(os.environ, {"PUBLIC_UA_BLOCK": "1"})
        self._ua.start()

    def tearDown(self):
        self._ua.stop()
        super().tearDown()

    def test_scripted_clients_blocked_browser_ok(self):
        for ua in ("python-requests/2.31", "Python-urllib/3.11", "curl/8.4.0", "Go-http-client/2.0", "okhttp/4.9",
                   "Java/17", "Apache-HttpClient/4.5", "node-fetch/1.0", "axios/1.6", "Scrapy/2.0", "Wget/1.21",
                   "aiohttp/3.9", "python-httpx/0.27", "libwww-perl/6"):
            s, body, _ = self.req("/api/kho/market", ip="61.0.0.1", headers={"User-Agent": ua})
            self.assertEqual((s, b"bot_blocked" in body), (403, True), ua)
        self.assertEqual(self.req("/api/kho/market", ip="61.0.0.2", headers={"User-Agent": ""})[0], 403)
        self.assertEqual(self.req("/api/m/x/listings", ip="61.0.0.2", headers={"User-Agent": "curl/8"})[0], 403)
        self.assertNotEqual(self.req("/api/kho/market", ip="61.0.0.3")[0], 403)       # a browser UA

    def test_pages_and_media_not_blocked_even_empty_ua(self):
        for p in ("/kho", "/m/nosuch", "/s/nosuchtoken", "/media/x.jpg"):
            self.assertNotEqual(self.req(p, ip="61.0.0.4", headers={"User-Agent": ""})[0], 403, p)
        self.assertEqual(self.req("/kho", ip="61.0.0.4", headers={"User-Agent": ""})[0], 200)

    def test_switch_off(self):
        with patch.dict(os.environ, {"PUBLIC_UA_BLOCK": "0"}):
            self.assertNotEqual(self.req("/api/kho/market", ip="61.0.0.5", headers={"User-Agent": "curl/8"})[0], 403)


if __name__ == "__main__":
    unittest.main()
