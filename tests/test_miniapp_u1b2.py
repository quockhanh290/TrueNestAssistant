"""Static gates for round U1b part 2: viewings with confirmation, shares with cancel, send to client errors,
cross-broker slot and refusals, "Bài đăng sẵn" screen and the hub commission figure (v2 Mini App)."""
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


def _assert_server_sentence_in_dom(testcase, path, code="bad_field"):
    script = r'''
const fs = require('fs'), vm = require('vm');
global.window = {document: {}, TrueNestPlatform: {}};
vm.runInThisContext(fs.readFileSync(process.argv[1], 'utf8'));
const html = window.TrueNestUI.errorState({status: 400, code: process.argv[2], data: {error_vi: 'Server refusal.'}}, 'dữ liệu');
if (!html.includes('Server refusal.')) throw new Error('server sentence missing from DOM');
console.log('PASS server sentence in DOM');
'''
    done = subprocess.run(["node", "-e", script, str(path), code], capture_output=True, text=True)
    testcase.assertEqual(done.returncode, 0, done.stderr)
    testcase.assertEqual(done.stdout.strip(), "PASS server sentence in DOM")


class TestLayerGates(unittest.TestCase):
    def test_no_hex_telegram_fetch_or_tab_bar_leaks(self):
        for name, source in _all_sources().items():
            if name != "tokens.css":
                self.assertIsNone(re.search(r"#[0-9a-fA-F]{3,8}\b", source), name)
            if name != "platform.js":
                self.assertNotIn("window.Telegram", source, name)
                self.assertIsNone(re.search(r"\blocation\b", source), name)
            if name != "api2.js":
                self.assertIsNone(re.search(r"\bfetch\s*\(", source), name)
            self.assertIsNone(re.search(r"tab-?bar|\bfab\b|bottom-nav", source, re.I), name)

    @unittest.skipUnless(shutil.which("node"), "node is not installed")
    def test_every_script_parses(self):
        for path in V2.glob("*.js"):
            done = subprocess.run(["node", "--check", str(path)], capture_output=True, text=True)
            self.assertEqual(done.returncode, 0, f"{path.name}: {done.stderr}")


class TestApiLayer(unittest.TestCase):
    def test_new_calls_live_in_api2_and_carry_idempotency_keys(self):
        api = _src("api2.js")
        for needle in ("'/api/viewing/' + seg(id) + '/done'", "'/api/viewing/' + seg(id) + '/cancel'",
                       "'/api/viewing/' + seg(id) + '/confirm'", "'/api/viewing/' + seg(id) + '/reschedule'",
                       "'/api/viewing/' + seg(id) + '/decline'", "'/api/share/' + seg(token) + '/cancel'",
                       "'/api/posts'"):
            self.assertIn(needle, api)
        for name in ("doneViewing", "cancelViewing", "confirmViewing", "rescheduleViewing", "declineViewing",
                     "cancelShare", "createShare"):
            self.assertRegex(api, name + r":[^\n]*Idempotency-Key", name)
        # the share create used to go without a key: the server answers 400 idempotency_key_required
        self.assertNotRegex(api, r"createShare: function \(body\) \{")
        self.assertIn("scope: scope", api)
        self.assertIn("client_id: clientId", api)


class TestViewings(unittest.TestCase):
    def test_list_has_confirmation_actions_and_server_text(self):
        lists = _src("pages-lists.js")
        for needle in ("API.confirmViewing(", "API.declineViewing(", "API.rescheduleViewing(", "API.doneViewing(",
                       "API.cancelViewing(", "Xác nhận", "Đổi giờ", "Từ chối", "Huỷ lịch", "Khách không đến",
                       "Chờ anh xác nhận", "Chưa ghi kết quả", "res.warning_vi", "data.awaiting_feedback"):
            self.assertIn(needle, lists)
        # an overdue pending viewing offers only reschedule and decline
        self.assertRegex(lists, r"kind === 'overdue'\) acts = \[b\('resched'[^\n]*b\('decline'[^\n]*\];")
        self.assertNotRegex(lists, r"overdue'\) acts = \[b\('confirm'")
        # the server sentence is shown as is, not replaced by a made up one
        # webapp/static/v2/ui2.js:errorText and errorState preserve server error_vi in the DOM.
        _assert_server_sentence_in_dom(self, V2 / "ui2.js")
        # the status label comes from the server, the old three-entry table is gone
        self.assertNotIn("VIEW_ST", lists)
        self.assertIn("v.status_label || v.status_vi", lists)

    def test_viewing_form_uses_client_match_prompt_and_server_warning(self):
        forms = _src("pages-forms.js")
        start = forms.index("App.route('/viewings/new'")
        block = forms[start:forms.index("App.route('/deals/new'")]
        for needle in ("client_name", "F.clientMatchPrompt(", "client_match", "client_profile_required", "res.warning_vi"):
            self.assertIn(needle, block)
        # the overlap sentence is the server's; the invented count text is gone
        self.assertNotIn("buổi xem khác trong khoảng 1 giờ", block)

    def test_free_plan_gets_the_server_upgrade_prompt(self):
        ui = _src("ui2.js")
        self.assertIn("function tierPrompt", ui)
        self.assertIn("isTier(e)) return tierPrompt(e)", ui)


class TestShares(unittest.TestCase):
    def test_share_list_labels_and_cancel(self):
        lists = _src("pages-lists.js")
        for needle in ("API.cancelShare(", "'Đã huỷ'", "'Hết hạn'", "Huỷ trang", "s.cancelled", "s.expired",
                       "view_count", "booking_count", "PF.confirm("):
            self.assertIn(needle, lists)

    def test_send_to_client_shows_server_refusal_not_an_invented_one(self):
        more = _src("pages-more.js")
        self.assertNotIn("Đã hết lượt thử gửi cho khách", more)
        self.assertIn("sendKey", more)
        # webapp/static/v2/ui2.js:errorText is the single renderer for server refusals.
        _assert_server_sentence_in_dom(self, V2 / "ui2.js", "debt")
        self.assertIn("UI.tierPrompt(e)", more)
        # no client-side limit of 4: the server decides and says so
        self.assertNotRegex(more, r"(?i)tối đa 4 căn")

    def test_listing_share_shows_tier_prompt(self):
        listings = _src("pages-listings.js")
        self.assertIn("UI.isTier(er)", listings)
        self.assertIn("UI.tierPrompt(er)", listings)

    def test_client_detail_pending_viewing_uses_server_label(self):
        lists = _src("pages-lists.js")
        self.assertIn("pill: vwStatusPill(v)", lists)


class TestCrossBroker(unittest.TestCase):
    def test_propose_reads_slot_and_shows_server_refusals(self):
        more = _src("pages-more.js")
        for needle in ("slot_minutes_left", "slot_expired", "REFUSAL_TITLE", "phút giữ chỗ"):
            self.assertIn(needle, more)
        # webapp/static/v2/ui2.js:errorText renders the server refusal in the DOM.
        _assert_server_sentence_in_dom(self, V2 / "ui2.js", "debt")
        # made up blocking sentences are gone
        for text in ("Hết giờ rồi ạ, yêu cầu này đã đóng.", "do báo sai trạng thái tin 3 lần", "Giữ chỗ trong bot rồi mở lại"):
            self.assertNotIn(text, more)

    def test_list_trial_note_uses_trial_fields(self):
        lists = _src("pages-lists.js")
        self.assertIn("tr.required_tier", lists)
        self.assertIn("tr.remaining", lists)
        self.assertNotIn("Đã hết lượt thử tính năng này", lists)


class TestPostsScreen(unittest.TestCase):
    def test_posts_screen_reads_api_posts_with_four_states(self):
        tools = _src("pages-tools.js")
        self.assertIn("App.route('/tools/marketing'", tools)
        for needle in ("API.posts()", "vi_text", "p.cover", "p.langs", "Sao chép bài tiếng Việt", "Chưa có căn nào để lên bài",
                       "/listings/' + encodeURIComponent(p.listing_id)"):
            self.assertIn(needle, tools)
        self.assertIn("to: '/tools/marketing'", tools)
        self.assertNotIn("Sắp có", tools.split("function toolRows")[1].split("App.route('/tools'")[0])

    def test_the_post_screen_route_still_exists(self):
        self.assertIn("App.route('/listings/:id/post'", _src("pages-more.js"))


class TestHub(unittest.TestCase):
    def test_hub_commission_from_month_summary(self):
        hub = _src("pages-hub.js")
        self.assertIn("month_summary", hub)
        self.assertIn("total_commission_vnd", hub)
        self.assertIn("UI.fmtMoney(ms.total_commission_vnd || 0)", hub)
        self.assertIn("Hoa hồng tháng này", hub)


class TestNavigationDoc(unittest.TestCase):
    def test_new_screens_and_waiting_exceptions_are_recorded(self):
        doc = NAV.read_text(encoding="utf-8")
        for needle in ("/v2/tools/marketing", "Bài đăng sẵn", "Lịch xem (cần Pro)", "Huỷ trang",
                       "Đã quyết (chủ dự án, 18/10/2026; làm ở U1c)"):   # U1c: the two 3-tap waiting exceptions became 2 taps
            self.assertIn(needle, doc)
        self.assertNotIn('hiện dòng "Sắp có", chưa bấm được', doc)
        # the tap table has a row for every new action (33 to 39)
        for n in range(33, 40):
            self.assertRegex(doc, rf"(?m)^\| {n} \|", n)


if __name__ == "__main__":
    unittest.main()
