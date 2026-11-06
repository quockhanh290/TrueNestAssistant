"""Static gates for round U1c: hub shortcut to "Bài đăng sẵn", profile prefill of zalo and facebook,
server error_vi shown verbatim for profile and listing-status refusals (v2 Mini App)."""
import re
import unittest
from pathlib import Path

from test_miniapp_u1b2 import _assert_server_sentence_in_dom


ROOT = Path(__file__).resolve().parents[1]
V2 = ROOT / "webapp" / "static" / "v2"
NAV = ROOT / "docs" / "design" / "navigation-2026-10-17.md"


def _src(name):
    return (V2 / name).read_text(encoding="utf-8")


class TestHubShortcut(unittest.TestCase):
    def test_hub_has_posts_row_before_tools(self):
        hub = _src("pages-hub.js")
        listings = _src("pages-listings.js")
        posts = listings.index('data-go="/tools/marketing"')
        # REDESIGN R1 spec §3: the one-tap shortcut's visible label is "Bài đăng".
        self.assertIn("Bài đăng", listings[posts:posts + 200])
        self.assertNotIn("to: '/tools/marketing'", hub)
        self.assertNotIn("bộ marketing", hub)

    def test_nav_doc_rows_38_39_are_two_taps(self):
        doc = NAV.read_text(encoding="utf-8")
        for n in (38, 39):
            row = re.search(rf"(?m)^\| {n} \|.*$", doc).group(0)
            self.assertTrue(row.rstrip().endswith("| 2 |"), row)
            self.assertIn("Trang chính, dòng \"Bài đăng sẵn\"", row)
            self.assertNotIn("ĐANG CHỜ", row)
        self.assertIn("Bài đăng sẵn (U1c, 18/10/2026), Công cụ", doc)
        self.assertIn('cụm 2 có dòng "Bài đăng sẵn"', doc)


class TestProfilePrefill(unittest.TestCase):
    def test_zalo_and_facebook_are_prefilled(self):
        forms = _src("pages-forms.js")
        self.assertIn("zalo: s(p.zalo)", forms)
        self.assertIn("facebook: s(p.facebook)", forms)
        self.assertNotIn("chưa trả zalo", forms)
        self.assertNotIn("để trống, chỉ gửi khi anh nhập", forms)


class TestServerTextVerbatim(unittest.TestCase):
    def test_profile_refusal_uses_server_error_vi_only(self):
        forms = _src("pages-forms.js")
        self.assertNotIn("PROFILE_REASON", forms)
        for gone in ("Số điện thoại chưa đúng, nhập số di động Việt Nam.", "Ô này không để trống được.",
                     "Chọn Anh hoặc Chị.", "Thông tin hồ sơ chưa hợp lệ."):
            self.assertNotIn(gone, forms)
        self.assertIn("error_vi: d.error_vi", forms)

    def test_listing_status_refusal_uses_server_error_vi_only(self):
        listings = _src("pages-listings.js")
        self.assertNotIn("MISSING_NAME", listings)
        self.assertNotIn("Tin còn thiếu thông tin bắt buộc", listings)
        self.assertNotIn("bad_transition", listings)
        body = listings.split("function mutateError")[1].split("function statusSheet")[0]
        # webapp/static/v2/ui2.js:errorText renders the real server sentence into the DOM.
        _assert_server_sentence_in_dom(self, V2 / "ui2.js")
        self.assertNotIn("missing_info", body)


if __name__ == "__main__":
    unittest.main()
