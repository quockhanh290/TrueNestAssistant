"""PUBLICCACHE 06/12: per-visitor public HTML pages must never be stored by a shared cache (Cloudflare, proxy)."""
import unittest

from test_public_guard_06_12 import GuardBase


class PublicCacheTest(GuardBase):
    def _hdr(self, path, **kw):
        s, body, r = self.req(path, ip="71.0.0.%d" % (abs(hash(path)) % 200 + 1), **kw)
        return s, r, body

    def test_kho_pages_private_no_store(self):
        for p in ("/kho", "/kho/nosuchentry", "/m/nosuch", "/m/nosuch/123"):
            s, r, body = self._hdr(p)
            self.assertIn("text/html", r.getheader("Content-Type"), (p, s))
            self.assertEqual(r.getheader("Cache-Control"), "private, no-store", (p, s))
            self.assertIn("Cookie", r.getheader("Vary") or "", (p, s))

    def test_kho_200_sets_cookie_and_is_not_cacheable(self):
        s, r, body = self._hdr("/kho")
        self.assertEqual(s, 200)
        self.assertTrue((r.getheader("Set-Cookie") or "").startswith("tn_v="))
        self.assertEqual(r.getheader("Cache-Control"), "private, no-store")

    def test_share_page_varies_on_language_and_is_private(self):
        s, r, body = self._hdr("/s/nosuchtoken", headers={"Accept-Language": "en"})
        self.assertIn("text/html", r.getheader("Content-Type"))
        self.assertEqual(r.getheader("Cache-Control"), "private, no-store")
        self.assertIn("Accept-Language", r.getheader("Vary") or "")

    def test_other_responses_untouched(self):
        s, r, _ = self._hdr("/api/kho/market")
        self.assertNotEqual(r.getheader("Cache-Control"), "private, no-store")
        s, r, _ = self._hdr("/media/x.jpg")
        self.assertNotEqual(r.getheader("Cache-Control"), "private, no-store")
        s, r, _ = self._hdr("/v3/")
        self.assertNotEqual(r.getheader("Cache-Control"), "private, no-store")


if __name__ == "__main__":
    unittest.main()
