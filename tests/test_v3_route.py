"""V3 route (23/11/2026): /v3 serves the v3 SPA entry; platform.js reads its base path from a meta tag.
v2 must behave exactly as before when the meta is absent."""
import _layout  # reorg: topic dirs on sys.path
import http.client
import json
import re
import shutil
import subprocess
import unittest
from pathlib import Path

from test_backend_hardening import HTTPCase

ROOT = Path(__file__).resolve().parents[1]
PLATFORM = ROOT / "webapp" / "static" / "v2" / "platform.js"

HARNESS = r"""
const fs = require('fs');
const src = fs.readFileSync(process.argv[1], 'utf8');
const cfg = JSON.parse(process.argv[2]);
const store = {}, cloud = {}, cloudCalls = [];
const win = {
  document: { querySelector: (s) => (s === 'meta[name="tn-base"]' && cfg.meta) ? { getAttribute: () => cfg.meta } : null,
              documentElement: { classList: { toggle() {} }, style: { setProperty() {} }, setAttribute() {} }, body: {} },
  location: { pathname: cfg.pathname, search: '', hash: '' },
  history: { state: null, pushState() {}, replaceState() {} },
  localStorage: { getItem: k => (k in store ? store[k] : null), setItem: (k, v) => { store[k] = String(v); } },
};
if (cfg.telegram) {
  Object.assign(cloud, cfg.cloud || {});
  win.Telegram = { WebApp: { initData: 'x', isVersionAtLeast: v => cfg.version >= parseFloat(v),
    CloudStorage: { setItem: (k, v, cb) => { cloudCalls.push(['set', k]); cloud[k] = v; cb && cb(null, true); },
                    getItems: (keys, cb) => { cloudCalls.push(['get', keys.join(',')]); const o = {}; keys.forEach(k => { if (k in cloud) o[k] = cloud[k]; }); cb(null, o); } } } };
}
new Function('window', src)(win);
const P = win.TrueNestPlatform;
const out = { path: P.path(), href: P.href('/listings'), root: P.href('/') };
if (cfg.pref) {
  P.prefSet('tn3.palette', 'clm'); P.prefSet('other_key', 'v');
  out.local = P.prefGet('tn3.palette'); out.cloudCalls = cloudCalls.slice();
  if (cfg.cloud) { delete store['tn3.palette']; Object.assign(cloud, cfg.cloud); }
  if (P.prefLoad) { P.prefLoad(['tn3.palette'], () => {}); out.afterLoad = P.prefGet('tn3.palette'); }
}
console.log(JSON.stringify(out));
"""


def run_platform(**cfg):
    done = subprocess.run(["node", "-e", HARNESS, str(PLATFORM), json.dumps(cfg)],
                          capture_output=True, text=True, timeout=30)
    assert done.returncode == 0, done.stderr
    return json.loads(done.stdout.strip().splitlines()[-1])


@unittest.skipUnless(shutil.which("node"), "node is not installed")
class PlatformBase(unittest.TestCase):
    def test_default_base_is_v2_without_meta(self):
        r = run_platform(pathname="/v2/listings/5")
        self.assertEqual((r["path"], r["href"], r["root"]), ("/listings/5", "/v2/listings", "/v2/"))

    def test_meta_v3_changes_base(self):
        r = run_platform(pathname="/v3/listings/5", meta="/v3")
        self.assertEqual((r["path"], r["href"], r["root"]), ("/listings/5", "/v3/listings", "/v3/"))

    def test_bad_meta_falls_back_to_v2(self):
        for bad in ("", "/evil", "//x", "v3", "/v3/x"):
            r = run_platform(pathname="/v2/listings/5", meta=bad)
            self.assertEqual(r["root"], "/v2/", bad)

    def test_v3_prefs_use_cloud_storage_when_telegram_is_new_enough(self):
        r = run_platform(pathname="/v3/", meta="/v3", telegram=True, version=9.0, pref=True)
        self.assertEqual(r["local"], "clm")                      # localStorage mirror is always written
        self.assertEqual(r["cloudCalls"], [["set", "tn3.palette"]])  # only tn3.* keys go to the cloud

    def test_prefs_fall_back_to_local_storage(self):
        for kw in (dict(telegram=False), dict(telegram=True, version=6.0)):
            r = run_platform(pathname="/v3/", meta="/v3", pref=True, **kw)
            self.assertEqual(r["local"], "clm")
            self.assertEqual(r["cloudCalls"], [])

    def test_pref_load_hydrates_from_cloud(self):
        r = run_platform(pathname="/v3/", meta="/v3", telegram=True, version=9.0, pref=True,
                         cloud={"tn3.palette": "clb"})
        self.assertEqual(r["afterLoad"], "clb")


class V3Serving(HTTPCase):
    def get(self, path):
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=15)
        try:
            conn.request("GET", path)
            r = conn.getresponse()
            return r.status, r.read().decode("utf-8", "replace"), dict(r.getheaders())
        finally:
            conn.close()

    def test_v3_entry_served_for_any_depth(self):
        for path in ("/v3", "/v3/", "/v3/listings/tg:abc", "/v3/clients/new"):
            status, body, headers = self.get(path)
            self.assertEqual(status, 200, path)
            self.assertIn('<meta name="tn-base" content="/v3">', body)
            self.assertIn("tn-districts", body)
            self.assertEqual(headers.get("Cache-Control"), "no-cache")
        self.assertRegex(body, r'/static/v3/tokens\.css\?v=[0-9a-f]{12}')

    def test_v2_unchanged(self):
        status, body, _ = self.get("/v2/listings")
        self.assertEqual(status, 200)
        self.assertNotIn("tn-base", body)

    def test_v3_static_file_and_traversal(self):
        status, body, _ = self.get("/v3/tokens.css")
        self.assertEqual(status, 200)
        self.assertIn("data-palette", body)
        for path in ("/v3/%2e%2e/%2e%2e/broker_bot.db", "/v3/../../broker_bot.db", "/v3/..%5c..%5ctoken.txt"):
            status, body, _ = self.get(path)
            self.assertIn(status, (200, 404), path)   # unknown file: SPA shell (as v2) or 404; never the file
            self.assertNotIn("SQLite format", body)
            self.assertNotIn("TELEGRAM_BOT_TOKEN", body)


if __name__ == "__main__":
    unittest.main()
