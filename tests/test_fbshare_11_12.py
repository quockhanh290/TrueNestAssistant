"""FBSHARE 11/12 (Khanh giao): nut Chia se cua man Bai dang gui kem anh co ten (bang chia se) va nhom Telegram (anh + chu).

De bai: side-session-notes .../fbshare-de-bai-11-12.md. Cong tac POSTSHARE_BROKERS tat mac dinh.
"""
import os
import re
import unittest
from unittest.mock import patch

import db
from db import postshare, settings
from test_backend_hardening import HTTPCase, A, B
import server  # noqa: E402
from test_namebar_11_12 import _local_photo, TOKEN

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _read(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as fh:
        return fh.read()


class TestSwitch(unittest.TestCase):
    def test_default_off(self):
        self.assertEqual(settings.REGISTRY["POSTSHARE_BROKERS"].default, "")
        self.assertFalse(postshare.enabled_for(A, raw=""))
        self.assertFalse(postshare.enabled_for(A, raw="   "))

    def test_all_and_list(self):
        self.assertTrue(postshare.enabled_for(A, raw="all"))
        self.assertTrue(postshare.enabled_for(A, raw="ALL"))
        self.assertTrue(postshare.enabled_for(A, raw=f"{B}, {A}"))
        self.assertTrue(postshare.enabled_for(A, raw=f"{B};{A}"))
        self.assertFalse(postshare.enabled_for(A, raw=str(B)))
        self.assertFalse(postshare.enabled_for(A, raw="abc,1e5"))
        self.assertFalse(postshare.enabled_for(None, raw=str(A)))


class _PostCase(HTTPCase):
    def setUp(self):
        super().setUp()
        self._tok = patch.object(server, "BOT_TOKEN", TOKEN)
        self._tok.start()
        for uid in (A, B):
            db.get_or_create_broker(uid, f"u{uid}", f"Broker {uid}")
        self.lid = db.create_listing(A, raw_text="2PN", status="submitted", parsed={"price_vnd": 9_000_000})
        db.add_photo_url(self.lid, _local_photo(1200, 1600))
        db.add_photo_url(self.lid, _local_photo(1600, 1200))
        db.save_post(self.lid, "Cho thuê 2PN Sơn Trà\n9 triệu/tháng", lang="vi")
        self.switch = ""
        real_get = settings.get
        self._set = patch.object(settings, "get", lambda k, path=None: self.switch if k == "POSTSHARE_BROKERS" else real_get(k, path))
        self._set.start()
        self.calls = []

        def fake_tg(method, payload):
            self.calls.append((method, payload))
            return {"id": "PREP1", "expiration_date": 0}, None
        self._api = patch("api._telegram_api", side_effect=fake_tg)
        self._api.start()

    def tearDown(self):
        self._api.stop()
        self._set.stop()
        self._tok.stop()
        super().tearDown()


class TestPostFlag(_PostCase):
    def test_get_post_reports_switch(self):
        st, data = self.req("GET", f"/api/post/{self.lid}?lang=vi")
        self.assertEqual(st, 200, data)
        self.assertIs(data["share_files"], False)
        self.switch = str(A)
        st, data = self.req("GET", f"/api/post/{self.lid}?lang=vi")
        self.assertIs(data["share_files"], True)
        st, data = self.req("GET", f"/api/post/{self.lid}?lang=vi")
        self.switch = str(B)
        st, data = self.req("GET", f"/api/post/{self.lid}?lang=vi")
        self.assertIs(data["share_files"], False)


class TestPrepared(_PostCase):
    def test_off_is_403_and_no_telegram_call(self):
        st, data = self.req("POST", f"/api/listing/{self.lid}/post-share-prepared", {"lang": "vi"})
        self.assertEqual(st, 403, data)
        self.assertEqual(self.calls, [])

    def test_photo_with_caption_from_signed_named_cover(self):
        self.switch = "all"
        st, data = self.req("POST", f"/api/listing/{self.lid}/post-share-prepared", {"lang": "vi"})
        self.assertEqual(st, 200, data)
        self.assertEqual(data["id"], "PREP1")
        self.assertEqual(data["kind"], "photo")
        self.assertEqual(data["photos"], 2)
        method, payload = self.calls[0]
        self.assertEqual(method, "savePreparedInlineMessage")
        self.assertEqual(payload["user_id"], A)
        self.assertTrue(payload["allow_group_chats"])
        res = payload["result"]
        self.assertEqual(res["type"], "photo")
        self.assertEqual(res["caption"], "Cho thuê 2PN Sơn Trà\n9 triệu/tháng")
        self.assertRegex(res["photo_url"], r"^https?://[^/]+/api/sharephoto/")

    def test_long_post_goes_as_text(self):
        self.switch = "all"
        db.save_post(self.lid, "Á" * 1025, lang="vi")
        st, data = self.req("POST", f"/api/listing/{self.lid}/post-share-prepared", {"lang": "vi"})
        self.assertEqual(st, 200, data)
        self.assertEqual(data["kind"], "text")
        res = self.calls[0][1]["result"]
        self.assertEqual(res["type"], "article")
        self.assertEqual(res["input_message_content"]["message_text"], "Á" * 1025)

    def test_caption_limit_counts_utf16(self):
        from api import _tg_len
        self.assertEqual(_tg_len("ạ"), 1)
        self.assertEqual(_tg_len("🏠"), 2)

    def test_other_broker_404_and_no_post_400(self):
        self.switch = "all"
        st, _ = self.req("POST", f"/api/listing/{self.lid}/post-share-prepared", {"lang": "vi"}, broker=B)
        self.assertEqual(st, 404)
        st, data = self.req("POST", f"/api/listing/{self.lid}/post-share-prepared", {"lang": "en"})
        self.assertEqual(st, 400, data)
        self.assertEqual(self.calls, [])

    def test_telegram_failure_is_502(self):
        self.switch = "all"
        self._api.stop()
        with patch("api._telegram_api", return_value=(None, "telegram_failed")):
            st, data = self.req("POST", f"/api/listing/{self.lid}/post-share-prepared", {"lang": "vi"})
        self._api.start()
        self.assertEqual(st, 502, data)


class TestShareNotCounted(_PostCase):
    def _get_raw(self, path):
        import http.client
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=15)
        try:
            conn.request("GET", path)
            r = conn.getresponse()
            return r.status, r.read()
        finally:
            conn.close()

    def test_sharephoto_serves_same_signed_photo_without_counting(self):
        from db import namebar
        st, data = self.req("GET", f"/api/listing/{self.lid}/named-photos")
        url = data["items"][0]["url"]
        st, body = self._get_raw(url.replace("/api/namedphoto/", "/api/sharephoto/"))
        self.assertEqual(st, 200)
        self.assertTrue(body[:2] == bytes([0xFF, 0xD8]))
        self.assertEqual(namebar.download_counts(days=30), [])
        st, _ = self._get_raw(url)
        self.assertEqual(st, 200)
        self.assertEqual(sum(r["downloads"] for r in namebar.download_counts(days=30)), 1)

    def test_sharephoto_is_1280_wide_and_lighter_than_download(self):
        import io
        from PIL import Image
        st, data = self.req("GET", f"/api/listing/{self.lid}/named-photos")
        url = data["items"][0]["url"]
        st, share = self._get_raw(url.replace("/api/namedphoto/", "/api/sharephoto/"))
        st, full = self._get_raw(url)
        self.assertEqual(Image.open(io.BytesIO(share)).width, 1280)
        self.assertEqual(Image.open(io.BytesIO(full)).width, 1600)
        self.assertLess(len(share), len(full))

    def test_sharephoto_bad_signature_404(self):
        st, _ = self._get_raw("/api/sharephoto/abc.def")
        self.assertEqual(st, 404)

    def test_prepared_cover_uses_uncounted_path(self):
        self.switch = "all"
        st, data = self.req("POST", f"/api/listing/{self.lid}/post-share-prepared", {"lang": "vi"})
        self.assertIn("/api/sharephoto/", self.calls[0][1]["result"]["photo_url"])


class TestMiniAppWiring(unittest.TestCase):
    def test_platform_owns_navigator_share(self):
        pf = _read("webapp/static/v2/platform.js")
        self.assertIn("canShareFiles", pf)
        self.assertIn("nav.canShare({ files: files })", pf)
        for rel in ("webapp/static/v3/pages-post3.js", "webapp/static/v2/api2.js"):
            src = _read(rel)
            self.assertNotIn("navigator.share", src, rel)
            self.assertNotIn("window.Telegram", src, rel)
        self.assertNotIn("fetch(", _read("webapp/static/v3/pages-post3.js"))

    def test_post_page_gated_by_switch_and_falls_back(self):
        post = _read("webapp/static/v3/pages-post3.js")
        self.assertIn("r.share_files === true", post)
        i = post.index("function share()")
        body = post[i:post.index("function shareTelegram", i)]
        self.assertIn("shareOn && channel === 'telegram'", body)
        self.assertIn("canShareWithFiles()", body)
        self.assertIn("loadShareFiles()", body)
        self.assertIn("PF.canShareFiles(shareFiles)", body)
        # the old copy path is still the last step
        self.assertIn("copyOut(text, T('Đã sao chép, mở {channel} rồi dán bài'", body.split("loadShareFiles()")[1])

    def test_photos_preload_only_after_the_post_shows_and_only_when_sharing_can_use_them(self):
        """Khanh 11/12 «tải ảnh lúc bấm vào bài đăng»: tải ngầm sau khi bài hiện, chỉ khi công tắc bật + máy có bảng chia sẻ kèm tệp."""
        post = _read("webapp/static/v3/pages-post3.js")
        pre = post[post.index("function preloadShareFiles"):post.index("function preloadShareFiles") + 200]
        self.assertIn("text && canShareWithFiles()", pre)
        can = post[post.index("function canShareWithFiles"):post.index("function canShareWithFiles") + 200]
        for k in ("shareOn", "photos.length", "PF.canShareFilesApi()"):
            self.assertIn(k, can)
        self.assertIn("App.refreshChrome(); preloadShareFiles(); }", post)   # onData: sau khi bai da ve
        # nut chi dem anh khi moi gioi dang cho (da cham), khong hien luc tai ngam
        self.assertIn("shareWaiting && shareProgress ? T('Đang tải ảnh {got}/{n}…'", post)
        pf = _read("webapp/static/v2/platform.js")
        self.assertIn("'notallowed'", pf)
        # khong im lang: nut Chia se dem anh trong luc tai
        self.assertIn("T('Đang tải ảnh {got}/{n}…'", post)
        self.assertIn("loading: shareWaiting", post)
        # chep chu xong (dong bo) truoc khi mo bang chia se; chep khong duoc thi bao that
        pf_now = pf[pf.index("function copyTextNow"):pf.index("function copyTextNow") + 900]
        self.assertIn("execCommand('copy')", pf_now)
        self.assertNotIn("clipboard.writeText", pf_now)
        sheet = post[post.index("function openShareSheet"):post.index("function share()")]
        self.assertLess(sheet.index("PF.copyTextNow"), sheet.index("PF.shareFiles("))
        self.assertIn("Chưa sao chép được nội dung", sheet)
        body = post[post.index("function share()"):post.index("function shareTelegram")]
        self.assertLess(body.index("PF.copyTextNow"), body.index("loadShareFiles()"))

    def test_facebook_hint_is_khanh_wording_and_only_for_facebook_with_photos(self):
        post = _read("webapp/static/v3/pages-post3.js")
        self.assertIn("T('Ảnh tự tải lên, bài viết đã sao chép, chỉ cần dán vào ô viết bài.')", post)
        self.assertIn("h.hidden = !(channel === 'facebook' && canShareWithFiles())", post)
        self.assertIn('"Ảnh tự tải lên, bài viết đã sao chép, chỉ cần dán vào ô viết bài."', _read("webapp/static/v3/i18n-en.js"))

    def test_whatsapp_channel(self):
        post = _read("webapp/static/v3/pages-post3.js")
        self.assertIn("['whatsapp', 'WhatsApp']", post)
        body = post[post.index("function share()"):post.index("function shareTelegram")]
        # bang chia se: WhatsApp nhan ca chu (chi Facebook bo chu)
        self.assertIn("channel === 'facebook' ? '' : text", post)
        # khong co bang chia se: mo wa.me voi chu bai, chu van duoc chep
        self.assertIn("PF.openLink('https://wa.me/?text=' + encodeURIComponent(text))", body)

    def test_api_files_capped_and_prepared_keyed(self):
        api = _read("webapp/static/v2/api2.js")
        self.assertIn("namedPhotoFiles", api)
        self.assertIn("slice(0, max || 10)", api)
        self.assertIn("/api/sharephoto/", api)
        self.assertIn("post-share-prepared", api)
        self.assertIn("'Idempotency-Key'", api[api.index("postSharePrepared"):api.index("postSharePrepared") + 400])

    def test_english_strings_and_no_hex(self):
        en = _read("webapp/static/v3/i18n-en.js")
        post = _read("webapp/static/v3/pages-post3.js")
        for vi in re.findall(r"T\('([^']+)'", post[post.index("function share()"):post.index("function paintLangs")]):
            self.assertIn('"' + vi + '"', en, vi)
        self.assertEqual(re.findall(r"#[0-9a-fA-F]{6}\b|#[0-9a-fA-F]{3}\b(?![0-9a-zA-Z-])", post), [])


if __name__ == "__main__":
    unittest.main()
