"""PHOTOINV: the mini app shows a Telegram photo through the server until it is stored.

Owner decision 4/11: while a photo has no web_url, the broker's own API answer
carries a TEMPORARY URL in the existing photo field (photos[].web_url, so
webapp/static/v2/forms.js and pages-forms.js need no change). The server fetches
the bytes from Telegram with the bot token it holds; the token never reaches the
browser; ownership is checked on the server; the public page /s/ never uses it.

The temporary URL is read from the API answer, never built by the test, so the
test does not fix its shape. The browser side is simulated exactly as an
<img src> behaves: a plain GET with no X-Telegram-Init-Data header.

Red on main 0750939: the API answers web_url None for such photos (the form
shows "Ảnh Telegram chưa có URL web"). CONTROL tests are green on main.
"""
import io
import re
import time
from unittest.mock import patch

from pi_harness import BOT_TOKEN, PhotoInvCase, db  # first: sets sys.path
from media import listing_photos  # noqa: E402
from media import photos  # noqa: E402

FULL = {"price_vnd": 12_000_000.0, "bedrooms": 2.0, "bathrooms": 1.0,
        "property_type": "apartment", "furnishing": "full",
        "available_from": "2026-10-20", "min_lease_months": 1,
        "deposit_months": 1, "pet_policy": "ask",
        "district": "Sơn Trà", "primary_phone": "0905123456"}
SECRET = BOT_TOKEN.split(":", 1)[1]


def _find(obj, lid):
    if isinstance(obj, dict):
        if obj.get("id") == lid:
            return obj
        obj = list(obj.values())
    if isinstance(obj, list):
        for item in obj:
            hit = _find(item, lid)
            if hit is not None:
                return hit
    return None


def _flip_signature(url):
    """Change one character inside the longest hard-to-guess run of the URL."""
    runs = re.findall(r"[A-Za-z0-9_-]{16,}", url)
    assert runs, f"temporary URL carries no hard-to-guess part: {url}"
    run = max(runs, key=len)
    mid = len(run) // 2
    repl = "A" if run[mid] != "A" else "B"
    return url.replace(run, run[:mid] + repl + run[mid + 1:], 1)


class WebCase(PhotoInvCase):
    def make_listing(self, uid, file_ids, web_urls=None):
        for fid in file_ids:
            if fid not in self.tg_files:
                self.tg_photo(fid)
        entries = []
        for i, fid in enumerate(file_ids):
            url = (web_urls or [None] * len(file_ids))[i]
            entries = listing_photos.add_entry(entries, telegram_file_id=fid, web_url=url)
        return db.create_listing(uid, raw_text="Cho thuê căn hộ " + "x" * 60,
                                 photos=entries, parsed=dict(FULL),
                                 missing_fields=[], status="submitted")

    async def temp_url(self, uid, lid, index=0):
        """Owner's API answer for a photo that has no stored web_url."""
        entries, text = self.api_photos(lid, uid)
        self.assertNotIn(SECRET, text, "bot token leaked into the API answer")
        stored = self.entries(lid)[index]
        self.assertIsNone(stored.get("web_url"), "fixture: photo must not be stored yet")
        url = entries[index].get("web_url")
        self.assertTrue(url, f"no temporary URL for a Telegram-only photo: {entries}")
        self.assertNotIn(SECRET, url)
        return url


class TestTemporaryTelegramPhoto(WebCase):
    async def test_owner_sees_telegram_photo_through_the_server(self):
        """Red on main: web_url None -> form placeholder 'Ảnh Telegram chưa có URL web'."""
        uid = self.broker(phone="0905123456")
        lid = self.make_listing(uid, ["wt1", "wt2"])
        url = await self.temp_url(uid, lid)
        before = len(self.tg_calls)
        status, ctype, body = self.browser_get(url)
        self.assertEqual(status, 200, body[:200])
        self.assertTrue(ctype.startswith("image/"), ctype)
        from PIL import Image
        with Image.open(io.BytesIO(body)) as img:
            self.assertEqual(img.size, (64, 64))
        self.assertTrue(any(fid == "wt1" for _k, fid in self.tg_calls[before:]),
                        "the server must fetch the bytes from Telegram itself")
        for e in self.entries(lid):            # never persisted as the stored URL
            self.assertTrue(e.get("web_url") is None or photos.is_public_photo_url(e["web_url"]),
                            e)
            self.assertNotEqual(e.get("web_url"), url)
        # The listing list uses the same field for its thumbnails.
        status, data, text = self.api("/api/listings", uid)
        self.assertEqual(status, 200, text[:200])
        self.assertNotIn(SECRET, text)
        card = _find(data, lid)
        self.assertIsNotNone(card, "listing missing from /api/listings")
        self.assertTrue(all(p.get("web_url") for p in card.get("photos") or []),
                        card.get("photos"))

    async def test_other_broker_cannot_get_or_forge_the_temporary_url(self):
        """Red on main (no temporary URL). Fix: another account gets no URL, and a
        changed URL is refused before any Telegram call."""
        owner = self.broker(phone="0905123456")
        other = self.broker(phone="0905999888")
        lid = self.make_listing(owner, ["ow1"])
        lid_other = self.make_listing(other, ["ot1"])
        url = await self.temp_url(owner, lid)
        status, _data, text = self.api(f"/api/listing/{lid}", other)
        self.assertEqual(status, 404, text[:200])
        self.assertNotIn(url, text)
        before = len(self.tg_calls)
        status, _c, _b = self.browser_get(_flip_signature(url))
        self.assertIn(status, (403, 404), "a changed temporary URL must be refused")
        # The other broker's own URL cannot be pointed at the owner's listing.
        url_other = await self.temp_url(other, lid_other)
        for a, b in ((lid_other, lid), (lid_other.replace(":", "%3A"), lid.replace(":", "%3A"))):
            if a in url_other:
                status, _c, _b = self.browser_get(url_other.replace(a, b))
                self.assertIn(status, (403, 404), "re-pointed URL must be refused")
        self.assertEqual(self.tg_calls[before:], [],
                         "refused requests must not reach Telegram")

    async def test_temporary_url_expires(self):
        """Red on main. Fix: the URL is short-lived (spec: at most 24 h, 1 h advised)."""
        uid = self.broker(phone="0905123456")
        lid = self.make_listing(uid, ["ex1"])
        url = await self.temp_url(uid, lid)
        later = time.time() + 25 * 3600
        with patch("time.time", lambda: later):
            status, _c, _b = self.browser_get(url)
        self.assertIn(status, (403, 404, 410))

    async def test_photo_telegram_cannot_serve_fails_cleanly(self):
        """Red on main. Fix: a gone Telegram photo gives a clean error, not a 500,
        and the listing keeps the photo entry."""
        uid = self.broker(phone="0905123456")
        lid = self.make_listing(uid, ["gone1"])
        del self.tg_files["gone1"]
        url = await self.temp_url(uid, lid)
        status, _c, _b = self.browser_get(url)
        self.assertIn(status, (404, 410, 502, 503))
        self.assertEqual([e["telegram_file_id"] for e in self.entries(lid)], ["gone1"])

    async def test_share_page_never_uses_the_temporary_url(self):
        """Red on main (no temporary URL to compare). /s/ is public: no proxy there."""
        import share
        uid = self.broker(phone="0905123456")
        lid = self.make_listing(uid, ["sh1"])
        url = await self.temp_url(uid, lid)
        route = "/".join(url.split("?")[0].split("/")[:3])     # e.g. "/api/xyz"
        token = db.create_share_page(uid, [lid])
        html, status = share.render_share_page(token)
        self.assertEqual(status, 200)
        self.assertNotIn(url, html)
        self.assertNotIn(route + "/", html)
        self.assertNotIn(SECRET, html)


class TestControls(WebCase):
    async def test_CONTROL_stored_photo_keeps_its_own_url(self):
        """CONTROL (green on main): a stored photo is served from its web_url, unchanged."""
        uid = self.broker(phone="0905123456")
        lid = self.make_listing(uid, ["st1"], web_urls=["https://images.example/st1.jpg"])
        entries, text = self.api_photos(lid, uid)
        self.assertEqual(entries[0]["web_url"], "https://images.example/st1.jpg")
        self.assertNotIn(SECRET, text)

    async def test_CONTROL_other_broker_gets_404(self):
        """CONTROL (green on main): ownership of the listing is checked on the server."""
        owner = self.broker(phone="0905123456")
        other = self.broker(phone="0905999888")
        lid = self.make_listing(owner, ["c1"])
        status, _d, text = self.api(f"/api/listing/{lid}", other)
        self.assertEqual(status, 404, text[:200])
        self.assertNotIn(SECRET, text)
