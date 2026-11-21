"""FORMFAST 21/11: form sua can goi song song; log truy cap ghi ms xu ly."""
import http.client
import os
import re
import sys
import threading
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import webapp.server as server  # noqa: E402


class TestEditFormParallel(unittest.TestCase):
    def test_listing_fetch_in_same_promise_all(self):
        src = open(os.path.join(ROOT, "webapp", "static", "v2", "pages-forms.js"), encoding="utf-8").read()
        m = re.search(r"Promise\.all\(\[([^\]]*API\.listing\(id\)[^\]]*)\]\)", src)
        self.assertIsNotNone(m, "API.listing(id) phai nam trong Promise.all")
        inner = m.group(1)
        self.assertIn("loadListingCodes()", inner)
        self.assertIn("loadAreaOptionsForForm()", inner)
        # khong con kieu noi tiep: .then(function () { return API.listing(id)
        self.assertIsNone(re.search(r"\.then\(function \(\) \{\s*return API\.listing\(id\)", src))


class TestAccessLogMs(unittest.TestCase):
    def test_access_log_has_ms_and_no_init_data(self):
        srv = server.Server(("127.0.0.1", 0), server.Handler)
        port = srv.server_address[1]
        th = threading.Thread(target=srv.serve_forever, daemon=True)
        th.start()
        secret = "query_id=SECRETINITDATA&hash=abc123"
        try:
            with self.assertLogs("webapp.access", level="INFO") as lg:
                conn = http.client.HTTPConnection("127.0.0.1", port, timeout=15)
                conn.request("GET", "/api/health?x=" + secret,
                             headers={"X-Telegram-Init-Data": secret})
                conn.getresponse().read()
                conn.close()
        finally:
            srv.shutdown()
            srv.server_close()
        text = "\n".join(lg.output)
        self.assertRegex(text, r"GET /api/health \d{3} \d+ms")
        self.assertNotIn("SECRETINITDATA", text)
        self.assertNotIn("abc123", text)


if __name__ == "__main__":
    unittest.main()
