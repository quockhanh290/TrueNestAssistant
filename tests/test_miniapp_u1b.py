"""Static gates for round U1b: the v2 Mini App screens use the shared server rules (RP, RL2, RL3, RD, RC2, RM-B)."""
import re
import shutil
import subprocess
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
V2 = ROOT / "webapp" / "static" / "v2"
NAV = ROOT / "docs" / "design" / "navigation-2026-10-17.md"


def _src(name):
    return (V2 / name).read_text(encoding="utf-8")


def _all_sources():
    return {p.name: p.read_text(encoding="utf-8") for p in V2.iterdir() if p.suffix in {".js", ".css", ".html"}}


class TestLayerGates(unittest.TestCase):
    def test_no_hex_outside_tokens_no_platform_or_fetch_leaks(self):
        for name, source in _all_sources().items():
            if name != "tokens.css":
                self.assertIsNone(re.search(r"#[0-9a-fA-F]{3,8}\b", source), name)
            if name != "platform.js":
                self.assertNotIn("window.Telegram", source, name)
                self.assertIsNone(re.search(r"\blocation\b", source), name)
            if name != "api2.js":
                self.assertIsNone(re.search(r"\bfetch\s*\(", source), name)

    def test_no_bottom_tab_bar_or_fab(self):
        for name, source in _all_sources().items():
            self.assertIsNone(re.search(r"tab-?bar|\bfab\b|bottom-nav", source, re.I), name)

    @unittest.skipUnless(shutil.which("node"), "node is not installed")
    def test_every_script_parses(self):
        for path in V2.glob("*.js"):
            done = subprocess.run(["node", "--check", str(path)], capture_output=True, text=True)
            self.assertEqual(done.returncode, 0, f"{path.name}: {done.stderr}")


class TestApiLayer(unittest.TestCase):
    def test_new_routes_are_in_the_only_api_layer(self):
        api = _src("api2.js")
        for needle in ("'/api/client/' + seg(id) + '/reopen'", "'/api/profile'", "'/api/premium/request'",
                       "'/api/listing/' + seg(id) + '/status'", "'/api/listing/' + seg(id) + '/refresh'",
                       "'/api/post/' + seg(id) + '/generate'"):
            self.assertIn(needle, api)
        # the idempotent POSTs carry a key, the premium request does not need one
        self.assertRegex(api, r"reopenClient:[^\n]*Idempotency-Key")
        self.assertRegex(api, r"generatePost:[^\n]*Idempotency-Key")


class TestScreens(unittest.TestCase):
    def test_profile_edit_screen_and_entry(self):
        forms = _src("pages-forms.js")
        self.assertIn("App.route('/profile/edit'", forms)
        for field in ("'name'", "'phone'", "'zalo'", "'facebook'", "'pronoun'"):
            self.assertIn("name: " + field, forms)
        self.assertIn("API.updateProfile(", forms)
        self.assertIn("to: '/profile/edit'", _src("pages-lists.js"))

    def test_upgrade_reads_server_plan_cards_and_pending(self):
        more = _src("pages-more.js")
        for needle in ("benefits_vi", "transfer_info", "tier_requested", "API.requestPremium(", "function askText(e)", "return UI.errorText(e);"):
            self.assertIn(needle, more)
        # the old read-only note must be gone
        self.assertNotIn("chưa nối", more)

    def test_post_screen_generates_and_saves_through_the_server(self):
        more = _src("pages-more.js")
        self.assertIn("API.generatePost(", more)
        self.assertIn("API.savePost(", more)
        self.assertIn("Tạo bài đăng", more)
        self.assertNotIn("Tạo bài trực tiếp trong ứng dụng này chưa có", more)

    def test_matches_show_server_label_and_closed_client(self):
        more = _src("pages-more.js")
        self.assertIn("warning_label", more)
        self.assertNotIn("Chưa xác nhận còn trống", more)   # the label is the server's, never retyped here
        self.assertIn("Mở lại khách ở trang khách để gửi căn.", more)

    def test_closed_client_reopen_and_status_picker(self):
        lists = _src("pages-lists.js")
        self.assertIn("API.reopenClient(", lists)
        self.assertIn("'Mở lại khách'", lists)
        forms = _src("pages-forms.js")
        # the picker options come from the server list; the placeholder points to the reopen button
        self.assertIn("Dùng Mở lại khách ở trang khách", forms)
        self.assertNotRegex(forms, r"\[\s*'cancelled'\s*,")

    def test_deals_form_has_none_choice_and_one_client_match_component(self):
        forms = _src("pages-forms.js")
        self.assertIn("noneLabel: 'Không gắn căn'", forms)
        self.assertIn("F.clientMatchPrompt(", forms)
        shared = _src("forms.js")
        self.assertEqual(len(re.findall(r"function clientMatchPrompt\(", shared)), 1)
        for code in ("client_match", "client_profile_required"):
            self.assertIn(code, forms)
        self.assertIn("Ngày chốt không được ở tương lai.", forms)

    def test_deals_screen_headline_uses_server_month_summary(self):
        lists = _src("pages-lists.js")
        for needle in ("data.month_total", "data.fee_paid_vnd", "data.fee_owed_vnd", "total_commission_vnd"):
            self.assertIn(needle, lists)

    def test_tier_required_gets_an_upgrade_prompt_everywhere(self):
        ui = _src("ui2.js")
        self.assertIn("function isTier(", ui)
        self.assertIn("function tierPrompt(", ui)
        self.assertIn("/profile/upgrade", ui)
        self.assertIn("isTier(e)", _src("forms.js").replace("UI.isTier(e)", "isTier(e)"))

    def test_listing_filter_uses_server_available_set(self):
        lists = _src("pages-listings.js")
        self.assertIn("'active'", lists)
        self.assertIn("API.setListingStatus(", lists)
        self.assertIn("API.refreshListing(", lists)
        # uncertain is available (still on the market), shown as an unconfirmed label
        self.assertIn("Chưa xác nhận", _src("ui2.js"))


class TestNavigationDoc(unittest.TestCase):
    def test_row_27_is_approved_and_page_map_lists_new_screens(self):
        text = NAV.read_text(encoding="utf-8")
        row = next(line for line in text.splitlines() if line.startswith("| 27 |") and "Huỷ một khách" in line)
        self.assertNotIn("chờ chủ dự án duyệt", row)
        self.assertIn("đã duyệt", row)
        self.assertIn("/v2/profile/edit", text)
        self.assertIn("Mở lại khách", text)


if __name__ == "__main__":
    unittest.main()
