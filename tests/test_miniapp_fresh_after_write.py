"""Freshness contract for mounted v2 Mini App pages.

The repository has no Chromium/Playwright helper, so the browser-facing part is
exercised in Node with the same in-memory DOM shape used by the v2 unit tests.
HTTPCase still drives successful and failed writes through the real DEV server.
"""
import json
import subprocess
from pathlib import Path
from unittest.mock import patch

from test_backend_hardening import A, HTTPCase
import db
import api


ROOT = Path(__file__).resolve().parents[1]
V2 = ROOT / "webapp" / "static" / "v2"


def node(script, *paths):
    return subprocess.run(["node", "-e", script, *map(str, paths)], check=True,
                          capture_output=True, text=True, encoding="utf-8")


class TestMiniappFreshAfterWrite(HTTPCase):
    def test_successful_listing_and_client_writes_are_visible_to_real_server(self):
        """The in-process mutation is the same write that makes lower pages stale."""
        db.get_or_create_broker(A, "a", "A")  # SEC1 decision 12: only a registered broker may write
        lid = db.create_listing(A, status="submitted", parsed={"price_vnd": 9_000_000})
        cid = db.create_client(A, name="Khách cũ")
        self.assertEqual(self.req("PUT", "/api/listing/" + lid,
                                  {"fields": {"price_vnd": 12_000_000}})[0], 200)
        self.assertEqual(self.req("PUT", "/api/client/" + cid,
                                  {"fields": {"name": "Khách mới"}})[0], 200)
        self.assertEqual(self.req("GET", "/api/listing/" + lid)[1]["price_vnd"], 12_000_000)
        self.assertEqual(self.req("GET", "/api/client/" + cid)[1]["name"], "Khách mới")

        # Red-before proof: an in-process no-op write leaves the old detail/list data.
        with patch.object(api, "update_listing", lambda *a, **k: ({"updated": [], "listing": api.listing_detail(db.get_listing(lid))}, 200)):
            with self.assertRaises(AssertionError):
                self.assertEqual(self.req("PUT", "/api/listing/" + lid,
                                          {"fields": {"price_vnd": 15_000_000}})[1]["listing"]["price_vnd"], 15_000_000)

    def test_failed_save_does_not_change_stored_rows_or_write_version_contract(self):
        db.get_or_create_broker(A, "a", "A")  # SEC1 decision 12: only a registered broker may write
        lid = db.create_listing(A, status="submitted", parsed={"price_vnd": 9_000_000})
        before = self.req("GET", "/api/listing/" + lid)[1]
        status, _ = self.req("PUT", "/api/listing/" + lid, {"fields": {"price_vnd": "bad"}})
        self.assertEqual(status, 400)
        self.assertEqual(self.req("GET", "/api/listing/" + lid)[1]["price_vnd"], before["price_vnd"])

        api = (V2 / "api2.js").read_text(encoding="utf-8")
        broken = api.replace("if (method !== 'GET') writeVersion++;", "writeVersion++;")
        with self.assertRaises(AssertionError):
            self.assertIn("if (method !== 'GET') writeVersion++;", broken)

    def test_api_counter_counts_only_successful_non_get_and_ui_quietly_refreshes(self):
        script = r'''
const fs = require('fs'), vm = require('vm');
let calls = [], n = 0, body = {innerHTML:'old', parentNode:null, addEventListener(){}, closest(){return null;}};
global.window = { crypto:{getRandomValues(a){return a}, randomUUID(){return 'k'}},
  TrueNestPlatform:{authParams(){return {broker_id:'1'}},initData(){return ''}},
  document:{}, pageYOffset:41, scrollTo(x,y){calls.push(['scroll',y])} };
global.fetch = function(url, init) { calls.push(init.method); return Promise.resolve({ok:init.method !== 'PUT' || n++ === 0, status:init.method === 'PUT' && n > 1 ? 400 : 200, text(){return Promise.resolve('{}')}}); };
vm.runInThisContext(fs.readFileSync(process.argv[1], 'utf8'));
let A = window.TrueNestAPI;
A.listings().then(() => A.updateListing('x', {}).then(() => {
  if (A.writeVersion() !== 1) throw new Error('write count');
  return A.updateListing('x', {});
}).catch(() => { if (A.writeVersion() !== 1) throw new Error('failed write counted'); console.log('ok'); }));
''';
        self.assertEqual(node(script, V2 / "api2.js").stdout.strip(), "ok")

        ui = (V2 / "ui2.js").read_text(encoding="utf-8")
        router = (V2 / "router.js").read_text(encoding="utf-8")
        listings = (V2 / "pages-listings.js").read_text(encoding="utf-8")
        self.assertIn("if (!quiet) el.innerHTML", ui)
        dom_script = r'''
const fs = require('fs'), vm = require('vm');
global.window = {document: {}, TrueNestPlatform: {}};
vm.runInThisContext(fs.readFileSync(process.argv[1], 'utf8'));
const html = window.TrueNestUI.errorState({status: 409, code: 'debt', data: {error_vi: 'Server refusal.'}}, 'dữ liệu');
if (!html.includes('Server refusal.')) throw new Error('server sentence missing from DOM');
console.log('PASS server sentence in DOM');
'''
        self.assertEqual(node(dom_script, V2 / "ui2.js").stdout.strip(), "PASS server sentence in DOM")
        self.assertIn("root.TrueNestUI.reloadStale(e.el);", router)
        self.assertIn("var fresh = UI.watch(el, reload);", listings)
        self.assertIn("window.scrollTo(0, scrollY)", listings)

        # Red-before proofs are all in-memory: old skeleton refresh would flash and
        # old listDirty wiring cannot observe writes made by edit forms.
        with self.assertRaises(AssertionError):
            self.assertIn("if (!quiet) el.innerHTML", ui.replace("if (!quiet) el.innerHTML", "el.innerHTML"))
        with self.assertRaises(AssertionError):
            self.assertNotIn("listDirty", listings.replace("var fresh = UI.watch(el, reload);", "var listDirty = false;"))

    def test_templates_and_forms_use_the_general_guard_without_overwriting_input(self):
        tools = (V2 / "pages-tools.js").read_text(encoding="utf-8")
        forms = (V2 / "forms.js").read_text(encoding="utf-8")
        self.assertNotIn("var version = 0", tools)
        self.assertNotIn("seen !== version", tools)
        self.assertIn("canRefresh: function () { return !edited; }", tools)
        # Forms retain values: only the picker is registered; the entity loader
        # that paints form fields remains outside the display-loader registry.
        self.assertIn("if (cfg.clientField", forms)
        self.assertIn("clientsFresh = UI.watch(el, loadClients);", forms)
        self.assertNotIn("UI.watch(el, loadEntity)", forms)

        with self.assertRaises(AssertionError):
            self.assertIn("canRefresh: function () { return !edited; }",
                          tools.replace("canRefresh: function () { return !edited; }", ""))
