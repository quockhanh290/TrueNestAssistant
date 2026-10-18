"""Regression gates for the v1-to-v2 Mini App cleanup."""
import http.client
import json
import re
import unittest
from pathlib import Path
from unittest.mock import patch

from test_backend_hardening import A, HTTPCase
import config
import db
import server
import utils


ROOT = Path(__file__).resolve().parents[1]
V2 = ROOT / "webapp" / "static" / "v2"


def _assert_static_gate(sources):
    """Raise when a loaded Mini App source crosses a layer boundary."""
    for name, source in sources.items():
        if name != "tokens.css":
            assert not re.search(r"#[0-9a-fA-F]{3,8}\b", source), name
        if name != "platform.js":
            assert "window.Telegram" not in source and not re.search(r"\blocation\b", source), name
        if name != "api2.js":
            assert not re.search(r"\bfetch\s*\(", source), name


class TestMiniAppCleanup(HTTPCase):
    def _raw_get(self, path):
        conn = http.client.HTTPConnection("127.0.0.1", self.port)
        conn.request("GET", path)
        res = conn.getresponse()
        out = res.status, res.getheader("Location"), res.read()
        conn.close()
        return out

    def test_old_view_urls_redirect_to_v2_and_keep_parameters(self):
        cases = {
            "/": "/v2/",
            "/?view=listing&id=tg%3Aabc&foo=1": "/v2/listings/tg:abc?id=tg%3Aabc&foo=1",
            "/?view=listing&id=tg%3Aabc&tab=post": "/v2/listings/tg:abc/post?id=tg%3Aabc&tab=post",
            "/?view=batch&ids=a%2Cb": "/v2/listings?ids=a%2Cb",
            "/?view=propose&request_id=mr%3Aabc": "/v2/xbroker/mr:abc?request_id=mr%3Aabc",
            "/?view=xbroker": "/v2/xbroker",
            "/?view=shares": "/v2/shares",
            "/?view=intake&return=bot": "/v2/listings/new?return=bot",
        }
        for old, expected in cases.items():
            status, location, _ = self._raw_get(old)
            self.assertEqual((status, location), (302, expected), old)

        # Red-before proof: restore the v1 static response in process.
        with patch.object(server.Handler, "_legacy_v1_redirect", lambda self, query: self._static("index.html")):
            with self.assertRaises(AssertionError):
                self.assertEqual(self._raw_get("/?view=shares")[0], 302)

    def test_bot_links_use_the_single_v2_helper(self):
        with patch.object(config, "WEBAPP_URL", "https://mini.example/"):
            self.assertEqual(utils.webapp_url(), "https://mini.example/v2/")
            self.assertEqual(utils.webapp_url("/listings/tg:abc", ids="x,y"),
                             "https://mini.example/v2/listings/tg:abc?ids=x%2Cy")
        calls = "\n".join(p.read_text(encoding="utf-8") for p in ROOT.glob("feat_*.py"))
        self.assertNotRegex(calls, r"webapp_url\(\s*view\s*=")
        self.assertNotIn('"/v2/"', calls)

        # Red-before proof: an old helper fails the same public contract.
        with patch.object(utils, "webapp_url", lambda *a, **k: "https://mini.example/?view=listing"):
            with self.assertRaises(AssertionError):
                self.assertTrue(utils.webapp_url().endswith("/v2/"))

    def test_note_post_replays_one_result_and_stores_one_note(self):
        cid = db.create_client(A, name="Khách ghi chú")
        key, body = "one-note-key", {"note": "đã gọi"}
        first = self.req("POST", "/api/client/" + cid + "/notes", body, key=key)
        second = self.req("POST", "/api/client/" + cid + "/notes", body, key=key)
        self.assertEqual(first, second)
        self.assertEqual(db.get_client(cid)["notes"].count("đã gọi"), 1)

        # Red-before proof: make this route non-idempotent in process.
        old = next(r for r in server.ROUTES if r.pattern == "/api/client/{client}/notes")
        replacement = server.Route(old.method, old.pattern, old.fn)
        routes = [replacement if r is old else r for r in server.ROUTES]
        other = db.create_client(A, name="Khách kiểm chứng")
        with patch.object(server, "ROUTES", routes):
            self.req("POST", "/api/client/" + other + "/notes", body, key="red-note-key")
            self.req("POST", "/api/client/" + other + "/notes", body, key="red-note-key")
        with self.assertRaises(AssertionError):
            self.assertEqual(db.get_client(other)["notes"].count("đã gọi"), 1)

    def test_loaded_static_files_obey_layer_gate_and_are_served(self):
        index = (V2 / "index.html").read_text(encoding="utf-8")
        refs = re.findall(r'(?:src|href)="/static/v2/([^"?#]+)', index)
        self.assertIn("tokens.css", refs)
        self.assertTrue(refs)
        sources = {name: (V2 / name).read_text(encoding="utf-8") for name in refs if name.endswith((".css", ".js"))}
        _assert_static_gate(sources)
        for name in refs:
            status, _, _ = self._raw_get("/static/v2/" + name)
            self.assertEqual(status, 200, name)

        # Red-before proof: an old direct fetch violates the same in-memory gate.
        broken = dict(sources)
        broken["pages-hub.js"] += "\nfetch('/api/old');\n"
        with self.assertRaises(AssertionError):
            _assert_static_gate(broken)


class TestTemplateScreens(unittest.TestCase):
    """Round 3 of the message-template screens: wiring and layer rules for pages-tools.js."""

    def _tools(self):
        return (V2 / "pages-tools.js").read_text(encoding="utf-8")

    def test_tools_page_script_is_loaded_by_index_and_obeys_layer_gate(self):
        index = (V2 / "index.html").read_text(encoding="utf-8")
        refs = re.findall(r'(?:src|href)="/static/v2/([^"?#]+)', index)
        self.assertIn("pages-tools.js", refs)
        sources = {name: (V2 / name).read_text(encoding="utf-8") for name in refs if name.endswith((".css", ".js"))}
        self.assertIn("pages-tools.js", sources)
        _assert_static_gate(sources)

        # Red-before proof: an in-memory fetch call in the new file turns the layer gate red.
        broken = dict(sources)
        broken["pages-tools.js"] += "\nfetch('/api/templates');\n"
        with self.assertRaises(AssertionError):
            _assert_static_gate(broken)

    def test_route_new_is_registered_before_the_key_route(self):
        tools = self._tools()
        new_at = tools.index("App.route('/tools/templates/new'")
        key_at = tools.index("App.route('/tools/templates/:key'")
        self.assertLess(new_at, key_at)
        # The old placeholder /tools page no longer lives in pages-static.js.
        self.assertNotIn("App.route('/tools'", (V2 / "pages-static.js").read_text(encoding="utf-8"))
        self.assertIn("App.route('/tools'", tools)

        # Red-before proof: the order check fails when the key route comes first.
        swapped = tools.replace("App.route('/tools/templates/new'", "App.route('/tools/templates/zz'", 1)
        swapped += "\nApp.route('/tools/templates/new', function () {});\n"
        with self.assertRaises(AssertionError):
            self.assertLess(swapped.index("App.route('/tools/templates/new'"), swapped.index("App.route('/tools/templates/:key'"))

    def test_detail_page_draws_no_back_button_bottom_bar_or_floating_button(self):
        tools = self._tools()
        detail = tools[tools.index("App.route('/tools/templates/:key'"):]
        banned = ('class="crumb"', "Trang trước", "Quay lại", "actionbar", "position:fixed", "fab")
        for word in banned:
            self.assertNotIn(word, detail, word)
        self.assertIn("text: 'Sao chép tin'", detail)
        self.assertIn("PF.canShareText()", detail)

        # Red-before proof: a self-drawn back button is caught.
        drawn = detail + '\n\'<button class="crumb">Trang trước</button>\'\n'
        with self.assertRaises(AssertionError):
            self.assertNotIn('class="crumb"', drawn)

    def test_startapp_code_t_and_version_checked_share(self):
        self.assertIn("t: '/tools/templates'", (V2 / "router.js").read_text(encoding="utf-8"))
        platform = (V2 / "platform.js").read_text(encoding="utf-8")
        self.assertRegex(platform, r"function canShareText\(\)\s*\{[^}]*since\('6\.1'\)")
