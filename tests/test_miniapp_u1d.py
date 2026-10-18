"""Static gates for round U1d (defects from the 390px audit of the v2 Mini App):
L5 deals button only when data loaded, L4 one "Đặt lịch xem" on client detail, L7 templates network error,
L9 one error per screen, L6 Vietnamese date/time hints, L11 bell icon on the notifications row."""
import re
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
V2 = ROOT / "webapp" / "static" / "v2"
NAV = ROOT / "docs" / "design" / "navigation-2026-10-17.md"


def _src(name):
    return (V2 / name).read_text(encoding="utf-8")


def _slice(text, start, length=3000):
    i = text.index(start)
    return text[i:i + length]


class TestDealsButton(unittest.TestCase):
    def test_button_is_inside_render_not_in_page_shell(self):
        lists = _src("pages-lists.js")
        route = _slice(lists, "App.route('/deals', function", 1800)
        shell = route[:route.index("var list =")]
        self.assertNotIn("Ghi nhận hoa hồng", shell)        # not drawn before the data loads
        render = route[route.index("function (data)"):]
        self.assertIn("Ghi nhận hoa hồng</a></p>", render)
        # spacing from the month total card
        self.assertIn('<p style="margin:0 0 16px">', render)
        self.assertLess(render.index("Ghi nhận hoa hồng"), render.index("tn-sum"))


class TestClientDetailOneBookAction(unittest.TestCase):
    def test_no_duplicate_book_row(self):
        lists = _src("pages-lists.js")
        acts = _slice(lists, "var acts = [", 900)
        self.assertNotIn("Đặt lịch xem", acts)
        self.assertNotIn('data-act="viewing"', acts)
        # the bottom (secondary) button stays the single place
        self.assertIn("secondary: { text: 'Đặt lịch xem'", lists)
        self.assertEqual(lists.count("label: 'Đặt lịch xem'"), 0)

    def test_nav_doc_mentions_single_place(self):
        doc = NAV.read_text(encoding="utf-8")
        row = re.search(r"(?m)^\| Chi tiết khách \|.*$", doc).group(0)
        self.assertIn("một nơi duy nhất", row)
        self.assertIn('"Ghi nhận hoa hồng"', row)


class TestTemplatesNetworkError(unittest.TestCase):
    def test_net_error_has_retry_and_says_why(self):
        tools = _src("pages-tools.js")
        route = _slice(tools, "App.route('/tools/templates', function", 4500)
        self.assertIn("UI.failKind(e) === 'net'", route)
        self.assertIn("data-retry", route)
        self.assertIn("đều lấy từ máy chủ", route)


class TestOneErrorPerScreen(unittest.TestCase):
    def test_helpers_exported(self):
        ui = _src("ui2.js")
        self.assertIn("function failKind(e)", ui)
        self.assertIn("function failLink(firstEl, zoneEl)", ui)
        self.assertIn("failKind: failKind, failLink: failLink", ui)

    def test_shares_and_profile_link_their_blocks(self):
        lists = _src("pages-lists.js")
        shares = _slice(lists, "App.route('/shares'", 4000)
        self.assertIn("UI.failLink(list,", shares)
        self.assertIn("link.a(", shares)
        self.assertIn("link.b(", shares)
        prof = _slice(lists, "App.route('/profile'", 4500)
        self.assertIn("UI.failLink(q('me')", prof)
        self.assertIn("link.a(", prof)
        self.assertIn("link.b(", prof)

    def test_hub_merges_errors(self):
        hub = _src("pages-hub.js")
        self.assertIn("function paintErr()", hub)
        self.assertIn("UI.failKind", hub)
        # no block writes its own error any more
        self.assertEqual(hub.count("UI.blockError("), 2)    # both inside paintErr
        self.assertNotIn("zL.innerHTML = UI.sec('Tổng quan') + UI.blockError", hub)


class TestDateTimeHints(unittest.TestCase):
    def test_form_date_time_inputs_have_vietnamese_cover(self):
        forms = _src("forms.js")
        self.assertIn('lang="vi"', forms)
        self.assertIn("Chọn ngày", forms)
        self.assertIn("Chọn giờ", forms)
        self.assertIn("Bấm vào ô để chọn ngày (ngày/tháng/năm)", forms)
        self.assertIn("Bấm vào ô để chọn giờ, ví dụ 14:30", forms)
        css = _src("app2.css")
        self.assertIn(".tn-dt.is-empty:not(:focus)::before", css)
        self.assertIn("attr(data-ph)", css)


class TestNotificationsIcon(unittest.TestCase):
    def test_bell_icon(self):
        ui = _src("ui2.js")
        self.assertIn("bell: '<path", ui)
        row = _slice(_src("pages-lists.js"), "to: '/profile/notifications'", 160)
        self.assertIn("icon: 'bell'", row)
        self.assertNotIn("icon: 'alert'", row)


class TestRules(unittest.TestCase):
    def test_no_hex_outside_tokens(self):
        for p in V2.glob("*"):
            if p.suffix in (".js", ".css", ".html") and p.name != "tokens.css":
                self.assertIsNone(re.search(r"#[0-9a-fA-F]{3,6}\b", p.read_text(encoding="utf-8")), p.name)


if __name__ == "__main__":
    unittest.main()
