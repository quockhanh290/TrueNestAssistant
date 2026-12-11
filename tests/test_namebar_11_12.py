"""NAMEBAR 11/12 (viec H, Khanh giao): dai ten moi gioi tren anh can tai tu man soan bai.

Dac ta: docs/design/namebar-2026-12-11.md. Test chap nhan viet truoc code (Opus).
"""
import base64
import http.client
import io
import json
import os
import time
import unittest
import uuid
from unittest.mock import patch

from PIL import Image, ImageChops

import db
from media import photos
from test_backend_hardening import HTTPCase, DBCase, A, B
import server  # noqa: E402  (webapp/server.py, same object the HTTP tests run)

TOKEN = "123456:TEST-namebar"


def _jpeg(w, h, color=(90, 140, 200)):
    """A photo with a gradient so blur/blend changes are measurable."""
    im = Image.new("RGB", (w, h), color)
    px = im.load()
    for y in range(0, h, 7):
        for x in range(0, w, 7):
            px[x, y] = ((x * 3) % 256, (y * 5) % 256, (x + y) % 256)
    buf = io.BytesIO()
    im.save(buf, "JPEG", quality=95)
    return buf.getvalue()


def _local_photo(w, h):
    name = uuid.uuid4().hex + ".jpg"
    d = photos.get_photo_dir()
    os.makedirs(d, exist_ok=True)
    with open(os.path.join(d, name), "wb") as fh:
        fh.write(_jpeg(w, h))
    return "/media/" + name


def _info(**kw):
    base = {"name": "Nguyễn Thị Ánh Tuyết", "phone": "0905 123 456", "initials": "NT", "avatar": None,
            "link": None, "brand": True, "style": "kem"}
    base.update(kw)
    return base


# ============================================================== 1. pure renderer
class TestRender(unittest.TestCase):
    def setUp(self):
        from webapp import photo_namebar as N
        self.N = N

    def _src(self, w, h):
        return Image.open(io.BytesIO(_jpeg(w, h))).convert("RGB")

    def test_kem_adds_60px_below_and_keeps_photo_untouched_portrait_and_landscape(self):
        for (w, h) in ((1200, 1600), (1600, 1200), (800, 600)):
            src = self._src(w, h)
            out = self.N.render(src, _info(style="kem"))
            exp_h = round(h * 1600 / w)
            self.assertEqual(out.size, (1600, exp_h + 60), (w, h))
            ref = src.resize((1600, exp_h), Image.LANCZOS)
            # the photo part is the resized original (no cover); the band starts at exp_h
            diff = ImageChops.difference(out.crop((0, 0, 1600, exp_h - 1)), ref.crop((0, 0, 1600, exp_h - 1)))
            self.assertLess(max(diff.getextrema(), key=lambda e: e[1])[1], 3)
            # clay line 2px at the top of the band
            from webapp import og_colors as C
            self.assertEqual(out.getpixel((800, exp_h)), C.PRIMARY)
            # band background is SURFACE away from text (right edge)
            self.assertEqual(out.getpixel((1590, exp_h + 30)), C.SURFACE)

    def test_trong_keeps_size_and_changes_only_last_60px(self):
        for (w, h) in ((1200, 1600), (1600, 1200)):
            src = self._src(w, h)
            out = self.N.render(src, _info(style="trong"))
            exp_h = round(h * 1600 / w)
            self.assertEqual(out.size, (1600, exp_h))
            ref = src.resize((1600, exp_h), Image.LANCZOS)
            top = ImageChops.difference(out.crop((0, 0, 1600, exp_h - 61)), ref.crop((0, 0, 1600, exp_h - 61)))
            self.assertLess(max(e[1] for e in top.getextrema()), 3, "anh tren dai bi doi")
            band = ImageChops.difference(out.crop((0, exp_h - 60, 1600, exp_h)), ref.crop((0, exp_h - 60, 1600, exp_h)))
            self.assertGreater(max(e[1] for e in band.getextrema()), 30, "dai trong suot khong doi gi")

    def test_brand_block_present_only_when_brand_true(self):
        src = self._src(1600, 1200)
        on = self.N.render(src, _info(brand=True))
        off = self.N.render(src, _info(brand=False))
        # the brand block adds dark ink (divider, «TrueNest», logo) to the band; without it the band right of
        # the info line stays plain SURFACE
        def ink(im):
            band = im.crop((0, 1202, 1600, 1260)).convert("L")
            return sum(1 for v in band.getdata() if v < 120)
        self.assertGreater(ink(on), ink(off) + 150)
        x_end = 32 + 46 + self.N.info_width(_info())
        tail = off.crop((round(x_end) + 4, 1202, 1600, 1260))
        from webapp import og_colors as C
        self.assertEqual(tail.getcolors(), [(tail.size[0] * tail.size[1], C.SURFACE)])

    def test_link_widens_the_info_line(self):
        src = self._src(1600, 1200)
        self.assertGreater(self.N.info_width(_info(link="app.truenest.vn/m/minhanh")), self.N.info_width(_info(link=None)) + 200)
        out = self.N.render(src, _info(link="app.truenest.vn/m/minhanh"))
        self.assertEqual(out.size, (1600, 1260))

    def test_long_name_is_cut_and_band_never_overflows(self):
        src = self._src(1600, 1200)
        long = _info(name="Nguyễn Thị Ánh Tuyết Hoàng Phương Thảo Minh Châu Bảo Ngọc", link="app.truenest.vn/m/abcdefghijklmnopqrst")
        self.assertLessEqual(self.N.info_width(long), 1600 - 32 - 46 - 360)
        self.N.render(src, long)  # no exception

    def test_empty_name_falls_back(self):
        out = self.N.render(self._src(1600, 1200), _info(name="", phone="", initials=""))
        self.assertEqual(out.size, (1600, 1260))

    def test_vietnamese_has_no_missing_glyphs(self):
        from webapp import og_image as O
        for text, fam in (("Nguyễn Thị Ánh Tuyết Đặng Ưng", "body600"), ("powered by · TrueNest app.truenest.vn/m/x", "body500"),
                          ("0905 123 456", "num700")):
            self.assertEqual(O.missing_glyphs(text, fam), [], text)

    def test_jpeg_bytes(self):
        data = self.N.render_jpeg(self._src(1200, 1600), _info(style="trong"))
        self.assertEqual(data[:3], b"\xff\xd8\xff")
        self.assertEqual(Image.open(io.BytesIO(data)).size, (1600, 2133))

    def test_exif_rotation_is_applied(self):
        im = Image.new("RGB", (1600, 1200), (10, 200, 10))
        exif = Image.Exif(); exif[0x0112] = 6  # rotate 90 CW on display
        buf = io.BytesIO(); im.save(buf, "JPEG", exif=exif)
        out = self.N.render(self.N.open_photo(buf.getvalue()), _info())
        self.assertEqual(out.size, (1600, round(1600 * 1600 / 1200) + 60))


# ============================================================== 2. settings + tokens (DB)
class TestSettingsAndGate(HTTPCase):
    def setUp(self):
        super().setUp()
        for uid in (A, B):
            db.get_or_create_broker(uid, f"u{uid}", f"Broker {uid}")

    def test_defaults_and_validation(self):
        st, data = self.req("GET", "/api/post-settings")
        self.assertEqual(st, 200, data)
        self.assertEqual(data["settings"]["photo_namebar_style"], "kem")
        self.assertIs(data["settings"]["photo_namebar_brand"], True)
        self.assertIn("namebar", data)
        self.assertIs(data["namebar"]["can_hide_brand"], False)
        self.assertIsNone(data["namebar"]["link"])
        st, data = self.req("PUT", "/api/post-settings", {"photo_namebar_style": "bang"})
        self.assertEqual(st, 400, data)
        st, data = self.req("PUT", "/api/post-settings", {"photo_namebar_brand": "no"})
        self.assertEqual(st, 400, data)
        st, data = self.req("PUT", "/api/post-settings", {"photo_namebar_style": "trong"})
        self.assertEqual(st, 200, data)
        self.assertEqual(data["settings"]["photo_namebar_style"], "trong")

    def test_free_cannot_hide_brand_premium_can(self):
        st, data = self.req("PUT", "/api/post-settings", {"photo_namebar_brand": False})
        self.assertEqual(st, 402, data)
        self.assertEqual(data.get("feature"), "namebar_nobrand")
        self.assertIs(db.get_post_settings(A)["photo_namebar_brand"], True)
        db.set_tier(A, "premium")
        st, data = self.req("PUT", "/api/post-settings", {"photo_namebar_brand": False})
        self.assertEqual(st, 200, data)
        self.assertIs(data["settings"]["photo_namebar_brand"], False)
        st, data = self.req("GET", "/api/post-settings")
        self.assertIs(data["namebar"]["can_hide_brand"], True)
        self.assertTrue(data["namebar"]["link"] and "/m/" in data["namebar"]["link"], data)
        self.assertFalse(data["namebar"]["link"].startswith("http"))

    def test_namebar_keys_do_not_change_post_fingerprint(self):
        from listings.post_template import template_fingerprint
        parsed = {"price_vnd": 10_000_000, "bedrooms": 2}
        self.assertEqual(template_fingerprint(parsed, {}),
                         template_fingerprint(parsed, {"photo_namebar_style": "trong", "photo_namebar_brand": False}))

    def test_card_info_by_tier(self):
        from webapp import photo_namebar as N
        db.update_post_settings(A, {"photo_namebar_style": "trong"})
        free = N.card_info(A)
        self.assertEqual(free["style"], "trong")
        self.assertIs(free["brand"], True)
        self.assertIsNone(free["link"])
        self.assertEqual(free["name"], f"Broker {A}")
        db.set_tier(A, "premium")
        db.update_post_settings(A, {"photo_namebar_brand": False})
        prem = N.card_info(A)
        self.assertIs(prem["brand"], False)
        from db import broker_page
        self.assertTrue(prem["link"].endswith("/m/" + broker_page.get_or_create_page(A)["slug"]))
        self.assertFalse(prem["link"].startswith("http"))
        # premium lapsed: saved "off" is ignored, brand comes back, link goes away
        with patch("db.gate.effective_tier", return_value="free"), patch("db.broker_page.page_open", return_value=False):
            lapsed = N.card_info(A)
        self.assertIs(lapsed["brand"], True)
        self.assertIsNone(lapsed["link"])


# ============================================================== 3. download API
class TestDownload(HTTPCase):
    def setUp(self):
        super().setUp()
        self._tok = patch.object(server, "BOT_TOKEN", TOKEN)
        self._tok.start()
        for uid in (A, B):
            db.get_or_create_broker(uid, f"u{uid}", f"Broker {uid}")
        self.lid = db.create_listing(A, raw_text="2PN", status="submitted", parsed={"price_vnd": 9_000_000})
        db.add_photo_url(self.lid, _local_photo(1200, 1600))
        db.add_photo_url(self.lid, _local_photo(1600, 1200))

    def tearDown(self):
        self._tok.stop()
        super().tearDown()

    def _get_raw(self, path):
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=15)
        try:
            conn.request("GET", path)  # no X-Telegram-Init-Data, no demo
            r = conn.getresponse()
            return r.status, dict(r.getheaders()), r.read()
        finally:
            conn.close()

    def test_list_is_owner_only_and_signed(self):
        st, data = self.req("GET", f"/api/listing/{self.lid}/named-photos")
        self.assertEqual(st, 200, data)
        self.assertEqual(len(data["items"]), 2)
        self.assertEqual([i["file_name"] for i in data["items"]],
                         [f"truenest-{self.lid}-1.jpg", f"truenest-{self.lid}-2.jpg"])
        for it in data["items"]:
            self.assertTrue(it["url"].startswith("/api/namedphoto/"), it)
        st, data = self.req("GET", f"/api/listing/{self.lid}/named-photos", broker=B)
        self.assertEqual(st, 404, data)

    def test_download_without_header_portrait_and_landscape_and_counts(self):
        st, data = self.req("GET", f"/api/listing/{self.lid}/named-photos")
        sizes = []
        for it in data["items"]:
            st, headers, body = self._get_raw(it["url"])
            self.assertEqual(st, 200, body[:200])
            self.assertEqual(headers.get("Content-Type"), "image/jpeg")
            self.assertIn(it["file_name"], headers.get("Content-Disposition", ""))
            self.assertIn("attachment", headers.get("Content-Disposition", ""))
            sizes.append(Image.open(io.BytesIO(body)).size)
        self.assertEqual(sizes, [(1600, 2133 + 60), (1600, 1200 + 60)])
        from db import namebar
        rows = {r["tier"]: r for r in namebar.download_counts(days=30)}
        self.assertEqual(rows["free"]["downloads"], 2)
        self.assertEqual(rows["free"]["brokers"], 1)

    def test_trong_style_is_read_at_download_time(self):
        st, data = self.req("GET", f"/api/listing/{self.lid}/named-photos")
        db.update_post_settings(A, {"photo_namebar_style": "trong"})
        st, _, body = self._get_raw(data["items"][1]["url"])
        self.assertEqual(st, 200)
        self.assertEqual(Image.open(io.BytesIO(body)).size, (1600, 1200))

    def test_bad_signature_404_expired_410_owner_change_404(self):
        st, data = self.req("GET", f"/api/listing/{self.lid}/named-photos")
        url = data["items"][0]["url"]
        body, sig = url[len("/api/namedphoto/"):].split(".")
        bad = "/api/namedphoto/" + body + "." + ("0" if sig[0] != "0" else "1") + sig[1:]
        self.assertEqual(self._get_raw(bad)[0], 404)
        # forged payload for B's eyes: same body with u changed, old signature
        raw = json.loads(base64.urlsafe_b64decode(body + "=" * (-len(body) % 4)))
        raw["u"] = B
        forged = base64.urlsafe_b64encode(json.dumps(raw, separators=(",", ":"), sort_keys=True).encode()).decode().rstrip("=")
        self.assertEqual(self._get_raw("/api/namedphoto/" + forged + "." + sig)[0], 404)
        from webapp import photo_namebar as N
        old = N.sign(self.lid, raw["e"], A, TOKEN, now=time.time() - 3600)
        self.assertEqual(self._get_raw(old)[0], 410)
        # listing moved to another owner: the signed URL stops working
        from contextlib import closing
        import sqlite3
        from core import config
        with closing(sqlite3.connect(config.DB_PATH)) as conn, conn:
            conn.execute("UPDATE tg_listings SET broker_id = ? WHERE id = ?", (B, self.lid))
        self.assertEqual(self._get_raw(url)[0], 404)
        from db import namebar
        self.assertEqual(sum(r["downloads"] for r in namebar.download_counts(days=30)), 0)

    def test_signed_url_lives_30_minutes(self):
        from webapp import photo_namebar as N
        now = 1_800_000_000
        url = N.sign(self.lid, "e1", A, TOKEN, now=now)
        payload, reason = N.verify(url[len("/api/namedphoto/"):], TOKEN, now=now + 29 * 60)
        self.assertIsNone(reason)
        self.assertEqual(payload["u"], A)
        self.assertEqual(N.verify(url[len("/api/namedphoto/"):], TOKEN, now=now + 31 * 60)[1], "expired")
        self.assertEqual(N.verify(url[len("/api/namedphoto/"):], "other:token", now=now)[1], "bad_signature")


# ============================================================== 4. counting
class TestCounting(DBCase):
    def test_record_is_per_day_broker_tier_style_brand(self):
        from db import namebar
        namebar.record_download(A, "free", "kem", True)
        namebar.record_download(A, "free", "kem", True)
        namebar.record_download(B, "premium", "trong", False)
        rows = {r["tier"]: r for r in namebar.download_counts(days=30)}
        self.assertEqual((rows["free"]["downloads"], rows["free"]["brokers"]), (2, 1))
        self.assertEqual((rows["premium"]["downloads"], rows["premium"]["brokers"]), (1, 1))

    def test_record_never_raises(self):
        from db import namebar
        with patch("db.namebar.connect", side_effect=RuntimeError("db down")):
            namebar.record_download(A, "free", "kem", True)


# ============================================================== 5. mini app wiring (static checks)
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _read(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as fh:
        return fh.read()


class TestMiniAppWiring(unittest.TestCase):
    def test_platform_download_file_is_version_gated_with_fallback(self):
        src = _read("webapp/static/v2/platform.js")
        self.assertIn("downloadFile", src)
        i = src.index("downloadFile")
        chunk = src[i - 200:i + 1500]
        self.assertIn("since('8.0')", chunk.replace('"', "'"))
        self.assertIn("openLink", chunk)

    def test_api_and_post_page_use_named_photos(self):
        self.assertIn("named-photos", _read("webapp/static/v2/api2.js"))
        post = _read("webapp/static/v3/pages-post3.js")
        self.assertIn("namedPhotos", post)
        self.assertIn("data-named-photo", post)
        self.assertIn("PF.downloadFile", post)
        self.assertNotIn("fetch(", post)
        self.assertNotIn("window.Telegram", post)

    def test_settings_page_has_both_styles_and_brand_switch(self):
        src = _read("webapp/static/v3/pages-settings.js")
        for key in ("photo_namebar_style", "photo_namebar_brand", "Thẻ kem", "Thẻ trong suốt", "can_hide_brand"):
            self.assertIn(key, src)

    def test_no_hex_colours_in_changed_ui_files(self):
        import re
        for rel in ("webapp/static/v3/pages-post3.js", "webapp/static/v3/pages-settings.js"):
            self.assertEqual(re.findall(r"#[0-9a-fA-F]{6}\b|#[0-9a-fA-F]{3}\b(?![0-9a-zA-Z-])", _read(rel)), [], rel)

    def test_english_strings_exist(self):
        en = _read("webapp/static/v3/i18n-en.js")
        for vi in ("Thẻ kem", "Thẻ trong suốt", "Hiện logo TrueNest"):
            self.assertIn(vi, en)


if __name__ == "__main__":
    unittest.main()
