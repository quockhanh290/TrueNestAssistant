"""Regression gates for the v1-to-v2 Mini App cleanup."""
import _layout  # reorg: topic dirs on sys.path
import http.client
import json
import re
import unittest
from pathlib import Path
from unittest.mock import patch

from test_backend_hardening import A, HTTPCase
from core import config
import db
import server
from core import utils


ROOT = Path(__file__).resolve().parents[1]
V2 = ROOT / "webapp" / "static" / "v2"


def _uses_browser_location(source):
    """True when a source touches the browser location object.

    A quoted string 'location' is a data key (the server's field-group name),
    not the browser object, so it is allowed. window['location'] is still caught.
    """
    source = source.replace("/api/location-suggest", "")
    if re.search(r"\[\s*['\"]location['\"]\s*\]", source):
        return True
    source = re.sub(r"(['\"])location\1", "", source)
    return bool(re.search(r"\blocation\b", source))


def _assert_static_gate(sources):
    """Raise when a loaded Mini App source crosses a layer boundary."""
    for name, source in sources.items():
        if name != "tokens.css":
            assert not re.search(r"#[0-9a-fA-F]{3,8}\b", source), name
        if name != "platform.js":
            assert "window.Telegram" not in source and not _uses_browser_location(source), name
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
        # Khanh 27/11: chuyen huong theo cong tac WEBAPP_UI, kiem ca v2 va v3 (docs/design/v3-cutover-plan-2026-11-26.md).
        cases = {
            "/": "/{ui}/",
            "/?view=listing&id=tg%3Aabc&foo=1": "/{ui}/listings/tg:abc?id=tg%3Aabc&foo=1",
            "/?view=listing&id=tg%3Aabc&tab=post": "/{ui}/listings/tg:abc/post?id=tg%3Aabc&tab=post",
            "/?view=batch&ids=a%2Cb": "/{ui}/listings?ids=a%2Cb",
            "/?view=propose&request_id=mr%3Aabc": "/{ui}/xbroker/mr:abc?request_id=mr%3Aabc",
            "/?view=xbroker": "/{ui}/xbroker",
            "/?view=shares": "/{ui}/shares",
            "/?view=intake&return=bot": "/{ui}/listings/new?return=bot",
        }
        for ui in ("v2", "v3"):
            with patch.object(config, "WEBAPP_UI", ui):
                for old, expected in cases.items():
                    status, location, _ = self._raw_get(old)
                    self.assertEqual((status, location), (302, expected.format(ui=ui)), (ui, old))

        # Red-before proof: restore the v1 static response in process.
        with patch.object(server.Handler, "_legacy_v1_redirect", lambda self, query: self._static("index.html")):
            with self.assertRaises(AssertionError):
                self.assertEqual(self._raw_get("/?view=shares")[0], 302)

    def test_bot_links_use_the_single_v2_helper(self):
        # Khanh 27/11: mot ham dung link chung theo cong tac WEBAPP_UI (docs/design/v3-cutover-plan-2026-11-26.md).
        for ui in ("v2", "v3"):
            with patch.object(config, "WEBAPP_URL", "https://mini.example/"), patch.object(config, "WEBAPP_UI", ui):
                self.assertEqual(utils.webapp_url(), f"https://mini.example/{ui}/")
                self.assertEqual(utils.webapp_url("/listings/tg:abc", ids="x,y"),
                                 f"https://mini.example/{ui}/listings/tg:abc?ids=x%2Cy")
        calls = "\n".join(p.read_text(encoding="utf-8") for p in _layout.root_py(ROOT, "feat_*.py"))
        self.assertNotRegex(calls, r"webapp_url\(\s*view\s*=")
        self.assertNotIn('"/v2/"', calls)

        # Red-before proof: an old helper fails the same public contract.
        with patch.object(utils, "webapp_url", lambda *a, **k: "https://mini.example/?view=listing"):
            with self.assertRaises(AssertionError):
                self.assertTrue(utils.webapp_url().endswith("/v2/"))

    def test_note_post_replays_one_result_and_stores_one_note(self):
        db.get_or_create_broker(A, "a", "A")  # SEC1 (Khanh 10/11): mini-app writes need a /start broker row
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


CLIENT_STATUS_CODES = ("new", "sent", "pending_viewing", "scheduled", "viewed", "negotiating",
                       "deposited", "contracted", "rented", "cancelled")


def _has_hardcoded_client_statuses(source):
    """True when a file spells out three or more client status codes as quoted strings."""
    quoted = [code for code in CLIENT_STATUS_CODES if re.search(r"['\"]" + code + r"['\"]", source)]
    return len(quoted) >= 3


class TestClientScreens(unittest.TestCase):
    """Round U1a: client form, detail and notes follow the server (statuses, duplicate ask, cancel)."""

    def _v2_js(self):
        return {p.name: p.read_text(encoding="utf-8") for p in sorted(V2.glob("*.js"))}

    def test_client_form_has_no_hardcoded_status_list(self):
        forms = self._v2_js()["pages-forms.js"]
        self.assertFalse(_has_hardcoded_client_statuses(forms))
        self.assertIn("c.statuses", forms)   # the picker is filled from the server list
        self.assertNotIn("CSTATUS", forms)

        # Red-before proof: put a hard-coded status array back into the text in memory.
        broken = forms + "\nvar CSTATUS = [['new', 'Mới'], ['sent', 'Đã gửi tin'], ['viewing', 'Đang xem'], ['rented', 'Đã thuê']];\n"
        with self.assertRaises(AssertionError):
            self.assertFalse(_has_hardcoded_client_statuses(broken))

    def test_no_mutation_observer_left_in_v2(self):
        sources = self._v2_js()
        # GMAP (6f525b8) uses one observer in pages-listings.js (map follows data-scheme);
        # HEADBRAND (13/12, Khanh chose B) uses exactly one in router.js: pages draw themselves asynchronously
        # with no completion hook, so the shell re-syncs its brand bar from one per-screen childList observer
        # (disconnected in brandStop). Every other file stays observer-free (the old tpl-client row observer must not return).
        for name, text in sources.items():
            if name == "pages-listings.js":
                continue
            if name == "router.js":
                self.assertEqual(text.count("new root.MutationObserver("), 1, name)
                self.assertIn("st.mo.disconnect()", text)   # released with the screen, no leak
                continue
            self.assertNotIn("MutationObserver", text, name)
        self.assertNotIn("data-tpl-client", "".join(sources.values()))
        # The template row is a normal row in the client detail (pages-lists.js).
        lists = sources["pages-lists.js"]
        self.assertIn('data-act="tpl"', lists)
        self.assertIn("F.open('/tools/templates', { client_id: id })", lists)

        # Red-before proof: an observer put back into the text is caught.
        broken = dict(sources)
        broken["pages-more.js"] += "\nnew window.MutationObserver(function () {});\n"
        with self.assertRaises(AssertionError):
            for name, text in broken.items():
                if name == "pages-listings.js":
                    continue
                self.assertNotIn("MutationObserver", text, name)

    def test_client_cancel_goes_through_api2_with_idempotency_key(self):
        sources = self._v2_js()
        api2 = sources["api2.js"]
        m = re.search(r"cancelClient:\s*function[^\n]*", api2)
        self.assertTrue(m)
        self.assertIn("/cancel", m.group(0))
        self.assertIn("'Idempotency-Key'", m.group(0))
        self.assertIn("'POST'", m.group(0))
        for name, text in sources.items():
            if name != "api2.js":
                self.assertNotIn("/cancel'", text, name)   # no raw URL outside the API layer
        lists = sources["pages-lists.js"]
        self.assertIn("API.cancelClient(id, cancelKey)", lists)
        self.assertLess(lists.index("PF.confirm('Hủy khách này?"), lists.index("API.cancelClient("))
        # Ảnh dùng DELETE theo entry ổn định; hủy khách vẫn không được xóa cứng.
        self.assertNotIn("'DELETE'", m.group(0))

        # Red-before proof: a cancel call without the key header is caught.
        broken = api2.replace("null, {}, { 'Idempotency-Key': key || newKey() }); },\n    /** POST /api/viewings", "null, {}); },\n    /** POST /api/viewings", 1)
        self.assertNotEqual(broken, api2)
        m2 = re.search(r"cancelClient:\s*function[^\n]*", broken)
        with self.assertRaises(AssertionError):
            self.assertIn("'Idempotency-Key'", m2.group(0))

    def test_note_sheet_guards_4000_characters_and_shows_server_text(self):
        forms = self._v2_js()["pages-forms.js"]
        self.assertIn("NOTE_MAX = 4000", forms)
        self.assertIn("d.error_vi", forms)
        self.assertIn("tối đa 4.000 ký tự", forms)

        # Red-before proof: dropping the guard turns the check red.
        with self.assertRaises(AssertionError):
            self.assertIn("NOTE_MAX = 4000", forms.replace("NOTE_MAX = 4000", "NOTE_MAX = 9999"))


class TestClientDuplicateKeyRule(HTTPCase):
    def test_create_anyway_reuses_the_same_idempotency_key(self):
        """The mini app resends the same body plus duplicate_action new with the SAME key."""
        db.get_or_create_broker(A, "a", "A")  # SEC1 (Khanh 10/11): mini-app writes need a /start broker row
        first = self.req("POST", "/api/clients", {"name": "Chị Lan", "phone": "0905123456"}, key="dup-first")
        self.assertEqual(first[0], 201)
        key = "dup-second"
        body = {"name": "Chị Lan", "phone": "0905123456"}
        ask = self.req("POST", "/api/clients", body, key=key)
        self.assertEqual(ask[0], 409)
        self.assertEqual(ask[1]["error"], "duplicate_client")
        self.assertEqual([c["id"] for c in ask[1]["candidates"]], [first[1]["id"]])
        again = self.req("POST", "/api/clients", dict(body, duplicate_action="new"), key=key)
        self.assertEqual(again[0], 201)   # the 409 left no claim on the key, so no 422 key_reused
        replay = self.req("POST", "/api/clients", dict(body, duplicate_action="new"), key=key)
        self.assertEqual(replay, again)   # a network retry of "create anyway" does not create a third row

        # Contrast: a different body under a key that already stored a success is refused.
        clash = self.req("POST", "/api/clients", {"name": "Khác", "phone": "0905999888"}, key=key)
        self.assertEqual(clash[0], 422)
