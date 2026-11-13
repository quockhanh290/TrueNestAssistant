"""Shared harness for the UISTATES acceptance tests (gate round 0, rule G1).

UISTATES = the v2 mini app load states that a 390px screenshot audit (23/10)
found wrong: the cross-broker list's empty state has no next step, the message
template list shows its own network error sentence, and detail/edit screens
opened with an id that does not exist show a retry sentence with no way to
the list.  Spec: _spec_uistates.md at the worktree root.

ACCEPTANCE FILE (rule R21): written by the gate.  Codex must not edit, rename,
skip or xfail anything in this folder; make the tests pass in product code.

Real paths only (rule R7):
  * The server replies are produced by the real HTTP server
    (tests/parity_helpers.web_call, demo broker, fresh temp SQLite file),
    never typed by hand, so a 404 body is exactly what webapp/server.py:169
    (ownership check) or the handler sends.
  * The page is the real v2 code run in node: api2.js (real request() and
    ApiError), ui2.js, router.js (real App.start, route matching and the
    data-go click handler), forms.js and every pages-*.js file, loaded in the
    index.html order (webapp/static/v2/index.html).  Only global fetch, the
    platform layer (platform.js reads window.Telegram, which node lacks) and
    a small hand-written DOM are replaced (owner default 23/10: no jsdom, no
    package.json; same approach as tests/acceptance/r2web/r2w_harness.py and
    the ERR1-CLEAN harness).
  * The platform stub reports a Telegram client with a native BackButton
    (hasNativeBack true), so router.js:68 draws no "Trang trước" crumb and
    any way back to a list must come from the page content.
"""
import json
import os
import subprocess
from pathlib import Path

import pytest

from core import config
import db
from parity_helpers import web_call

ROOT = Path(__file__).resolve().parents[3]
V2 = ROOT / "webapp" / "static" / "v2"
# webapp/static/v2/index.html script order (platform.js replaced by the stub).
SCRIPTS = ["api2.js", "ui2.js", "router.js", "forms.js", "pages-static.js",
           "pages-forms.js", "pages-hub.js", "pages-listings.js",
           "pages-lists.js", "pages-more.js", "pages-tools.js"]

BROKER = 7401          # demo broker, gói Max so no screen stops at a tier wall
MISSING_LISTING = "tg:000000000000"
MISSING_CLIENT = "cli:000000000000"
MISSING_REQUEST = "mr:000000000000"
MISSING_DEAL = "deal:000000000000"
MISSING_TEMPLATE = "tpl:000000000000"
NETWORK = ["network", ""]   # reply: fetch rejects -> ApiError(0, 'network') (api2.js:87-88)

# Detail and edit screens opened with an id the broker does not have, and the
# list each one belongs to (docs/design/navigation-2026-10-17.md:123-151).
NOT_FOUND_SCREENS = [
    ("listing-detail", "/listings/" + MISSING_LISTING, "/listings"),
    ("listing-edit", "/listings/" + MISSING_LISTING + "/edit", "/listings"),
    ("listing-clients", "/listings/" + MISSING_LISTING + "/clients", "/listings"),
    ("listing-post", "/listings/" + MISSING_LISTING + "/post", "/listings"),
    ("client-detail", "/clients/" + MISSING_CLIENT, "/clients"),
    ("client-edit", "/clients/" + MISSING_CLIENT + "/edit", "/clients"),
    ("client-matches", "/clients/" + MISSING_CLIENT + "/matches", "/clients"),
    ("deal-edit", "/deals/" + MISSING_DEAL, "/deals"),
    ("xbroker-detail", "/xbroker/" + MISSING_REQUEST, "/xbroker"),
    ("template-edit", "/tools/templates/" + MISSING_TEMPLATE + "/edit", "/tools/templates"),
    ("template-detail", "/tools/templates/" + MISSING_TEMPLATE, "/tools/templates"),
]


# --------------------------------------------------------------------------
# real server replies
# --------------------------------------------------------------------------
GETS = [
    "/api/profile",
    "/api/listing-codes",
    "/api/area-options",
    "/api/xbroker",
    "/api/templates",
    "/api/deals",
    "/api/today",
    "/api/share-bookings",
    "/api/listing/" + MISSING_LISTING,
    "/api/listing/" + MISSING_LISTING + "/clients",
    "/api/post/" + MISSING_LISTING,
    "/api/client/" + MISSING_CLIENT,
    "/api/client/" + MISSING_CLIENT + "/matches",
    "/api/propose/" + MISSING_REQUEST,
    # MULTI (worktree 47) moves /clients/:id/matches to GET /api/send/listings?client_id=
    # (its _spec_multi.md B5). At af8b7c9 the route does not exist and the server
    # answers 404 not_found (server.py:680-683); after MULTI its handler answers.
    "/api/send/listings?client_id=" + MISSING_CLIENT,
]


@pytest.fixture(scope="module")
def server_replies(tmp_path_factory):
    """GET replies of the real server for one broker with an empty account."""
    mp = pytest.MonkeyPatch()
    tmp = tmp_path_factory.mktemp("uistates_db")
    path = os.path.join(str(tmp), "uistates_acceptance.db")
    mp.setattr(config, "DB_PATH", path)
    mp.setenv("BOT_DB_PATH", path)
    try:
        db.init_db()
        db.get_or_create_broker(BROKER, f"user{BROKER}", f"User {BROKER}")
        db.set_tier(BROKER, "max")
        replies = {}
        for p in GETS:
            status, body = web_call("GET", p, None, BROKER)
            # the driver matches on method + path without the query (DRIVER fetch)
            replies["GET " + p.split("?")[0]] = [status, json.dumps(body, ensure_ascii=False)]
        return replies
    finally:
        mp.undo()


# Owner answer Q5 (23/10): the two empty match screens. One real listing and one
# real client of the same broker that do not match each other, so both match
# lists come back empty from the real server (no reply typed by hand, R7).
EMPTY_MATCH_GETS = [
    "/api/profile",
    "/api/listing-codes",
    "/api/area-options",
    "/api/listing/{lid}",
    "/api/listing/{lid}/clients",
    "/api/client/{cid}",
    "/api/client/{cid}/matches",
    # MULTI (worktree 47) loads /clients/:id/matches from this endpoint instead.
    # At af8b7c9 it does not exist (404); after MULTI merges its real handler
    # answers here, so the harness follows MULTI's endpoint with no edit.
    "/api/send/listings?client_id={cid}",
]


@pytest.fixture(scope="module")
def empty_match_replies(tmp_path_factory):
    """(replies, listing_id, client_id): a listing and a client with no match."""
    mp = pytest.MonkeyPatch()
    tmp = tmp_path_factory.mktemp("uistates_match_db")
    path = os.path.join(str(tmp), "uistates_match.db")
    mp.setattr(config, "DB_PATH", path)
    mp.setenv("BOT_DB_PATH", path)
    try:
        db.init_db()
        db.get_or_create_broker(BROKER, f"user{BROKER}", f"User {BROKER}")
        db.set_tier(BROKER, "max")
        lid = db.create_listing(
            BROKER, status="submitted", photo_file_ids=["ph-UIS-0"],
            raw_text="Cho thue can ho toa UISTOA0, 2 phong ngu, Son Tra",
            parsed={"district": "Sơn Trà", "bedrooms": 2.0, "price_vnd": 9_000_000.0,
                    "building_name": "UISTOA0", "area_m2": 60.0, "furnishing": "full"},
            missing_fields=[])
        cid = db.create_client(
            BROKER, name="Khách thử UIS", status="new",
            requirements_raw="3PN Hải Châu dưới 4tr",
            requirements={"bedrooms": 3.0, "district": "Hải Châu", "max_price": 4_000_000.0})
        replies = {}
        for p in EMPTY_MATCH_GETS:
            p = p.format(lid=lid, cid=cid)
            status, body = web_call("GET", p, None, BROKER)
            replies["GET " + p.split("?")[0]] = [status, json.dumps(body, ensure_ascii=False)]
        return replies, lid, cid
    finally:
        mp.undo()


# --------------------------------------------------------------------------
# node driver: real v2 scripts, fake fetch / platform / DOM
# --------------------------------------------------------------------------
DRIVER = r'''
const fs = require('fs'), vm = require('vm'), path = require('path');
const a = JSON.parse(fs.readFileSync(process.argv[1], 'utf8'));
const noop = () => {};
const all = [];
function el(tag) {
  const h = {}, kids = {}, attrs = {};
  const e = {
    tagName: String(tag || 'div').toUpperCase(), innerHTML: '', textContent: '', hidden: false, disabled: false,
    value: '', className: '', type: '', files: [], style: { cssText: '', setProperty: noop, removeProperty: noop },
    dataset: {}, parentNode: null, children: [], offsetHeight: 0, scrollHeight: 0, clientHeight: 0,
    classList: { toggle: noop, add: noop, remove: noop, contains: () => false },
    addEventListener: (t, f) => { (h[t] = h[t] || []).push(f); }, removeEventListener: noop,
    querySelector: s => { if (!kids[s]) { kids[s] = el(); kids[s].parentNode = e; } return kids[s]; },
    querySelectorAll: () => [],
    setAttribute: (n, v) => { attrs[n] = String(v); }, getAttribute: n => (n in attrs ? attrs[n] : null),
    hasAttribute: n => n in attrs, removeAttribute: n => { delete attrs[n]; },
    closest: () => null,
    appendChild: c => { c.parentNode = e; e.children.push(c); return c; },
    insertBefore: c => { c.parentNode = e; e.children.push(c); return c; },
    removeChild: c => { e.children = e.children.filter(x => x !== c); return c; }, remove: noop,
    insertAdjacentHTML: (pos, html) => { e.innerHTML = pos === 'afterbegin' ? html + e.innerHTML : e.innerHTML + html; },
    focus: noop, blur: noop, scrollIntoView: noop, click: noop
  };
  e._h = h; e.kids = kids; all.push(e); return e;
}
function dump(e) {
  let s = e.innerHTML || '';
  Object.keys(e.kids).forEach(k => { s += '\n' + dump(e.kids[k]); });
  e.children.forEach(c => { s += '\n' + dump(c); });
  return s;
}
global.window = global;
global.document = { createElement: t => el(t), getElementById: () => null, body: el('body'),
  addEventListener: noop, removeEventListener: noop, querySelector: () => null, querySelectorAll: () => [],
  activeElement: null };
global.scrollTo = noop; global.scrollBy = noop; global.pageYOffset = 0;
global.setTimeout = global.setTimeout;
const out = { calls: [], pushes: [], buttons: [] };
const PFbase = {
  authParams: () => ({ broker_id: String(a.broker) }), initData: () => '', authMode: () => 'demo',
  haptic: { tap: noop, select: noop, success: noop, error: noop },
  confirm: (m, cb) => cb(true), query: () => ({}), path: () => a.path, startParam: () => '',
  push: (p) => { out.pushes.push(p); }, replace: (p) => { out.pushes.push(p); }, historyBack: noop,
  setBack: noop, setButtons: (spec) => { out.buttons.push(Object.keys(spec || {}).sort()); },
  hasNativeBack: () => true, inTelegram: () => true, isVersionAtLeast: () => true,
  copyText: () => Promise.resolve(true), openTel: () => true, absUrl: p => 'https://example.test' + p
};
global.TrueNestPlatform = new Proxy(PFbase, { get: (t, k) => (k in t ? t[k] : noop) });
const queue = {};
Object.keys(a.replies).forEach(k => { const r = a.replies[k]; queue[k] = Array.isArray(r[0]) ? r.slice() : [r]; });
global.fetch = (url, init) => {
  const method = (init && init.method) || 'GET', p = String(url).split('?')[0], k = method + ' ' + p;
  out.calls.push(k);
  const q = queue[k];
  const r = q && q.length ? (q.length > 1 ? q.shift() : q[0]) : [599, JSON.stringify({ error: 'driver_no_reply', path: k })];
  if (r === 'network' || r[0] === 'network') return Promise.reject(new TypeError('Failed to fetch'));
  return Promise.resolve({ ok: r[0] >= 200 && r[0] < 300, status: r[0], text: () => Promise.resolve(r[1]) });
};
const tick = n => new Promise(res => setTimeout(res, n || 40));
function click(attr, value) {
  let stopped = false;
  const node = { getAttribute: n => (n === attr ? value : null), hasAttribute: n => n === attr };
  const ev = { target: { closest: s => (s === '[' + attr + ']' ? node : null) }, preventDefault: noop,
    stopPropagation: () => { stopped = true; }, metaKey: false, ctrlKey: false, shiftKey: false, button: 0 };
  for (let i = all.length - 1; i >= 0 && !stopped; i--) {
    const hs = all[i]._h.click || [];
    for (const f of hs) { if (stopped) break; f(ev); }
  }
}
function pageEl() { const ss = all.filter(x => x.tagName === 'SECTION'); return ss[ss.length - 1]; }
function snap() {
  const s = pageEl();
  return { html: s ? dump(s) : '', current: global.TrueNestApp.current() };
}
(async () => {
  try {
    for (const f of a.scripts) vm.runInThisContext(fs.readFileSync(path.join(a.v2, f), 'utf8'), { filename: f });
    const U = global.TrueNestUI;
    out.networkText = U.errorText({ status: 0, code: 'network' });
    out.notFoundOld = U.errorText({ status: 404, code: 'not_found', data: { error: 'not_found' } });
    const host = el('main');
    global.TrueNestApp.start(host);
    await tick(80);
    out.first = snap();
    if (a.click) {
      click(a.click[0], a.click[1]);
      await tick(80);
      out.after = snap();
    }
  } catch (err) { out.error = String(err && err.stack || err); }
  console.log(JSON.stringify(out));
})();
'''


def render(tmp_path, page_path, replies, click=None, v2=None, name="page"):
    """Mount page_path through the real router; optionally click once.

    replies: {"GET /api/x": [status, body_json] or [[s, b], [s, b], ...]}
    (a list is answered in order, the last one repeats; status "network"
    makes fetch reject).  click: (attribute, value) fired from the deepest
    element up, the way a tap bubbles, e.g. ("data-go", "/listings")."""
    spec = {"v2": str(v2 or V2), "scripts": SCRIPTS, "broker": BROKER,
            "path": page_path, "replies": replies,
            "click": list(click) if click else None}
    arg = Path(tmp_path) / f"uis_{name}.json"
    arg.write_text(json.dumps(spec, ensure_ascii=False), encoding="utf-8")
    done = subprocess.run(["node", "-e", DRIVER, str(arg)], capture_output=True,
                          text=True, encoding="utf-8", timeout=60)
    try:
        res = json.loads(done.stdout.strip().splitlines()[-1])
    except (ValueError, IndexError):
        raise RuntimeError("node driver produced no JSON: " + (done.stderr or done.stdout)[-3000:])
    if res.get("error"):
        raise RuntimeError("node driver error: " + res["error"])
    return res


# --------------------------------------------------------------------------
# reading the rendered HTML (behaviour, not exact markup)
# --------------------------------------------------------------------------
from html.parser import HTMLParser  # noqa: E402


class _Scan(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.attrs = []          # (tag, dict(attrs))
        self.text = []
        self.headings = []
        self.paras = []
        self._cur = None

    def handle_starttag(self, tag, attrs):
        self.attrs.append((tag, dict(attrs)))
        if tag in ("h1", "h2", "h3", "p"):
            self._cur = [tag, []]

    def handle_endtag(self, tag):
        if self._cur and tag == self._cur[0]:
            txt = " ".join("".join(self._cur[1]).split())
            if tag == "p":
                self.paras.append(txt)
            elif tag in ("h2", "h3"):
                self.headings.append(txt)
            self._cur = None

    def handle_data(self, data):
        self.text.append(data)
        if self._cur:
            self._cur[1].append(data)


def scan(html):
    s = _Scan()
    s.feed(html or "")
    s.close()
    s.alltext = " ".join(" ".join(s.text).split())
    return s


def go_targets(s):
    """data-go values of every link or button in the page content."""
    return [a["data-go"] for _t, a in s.attrs if "data-go" in a]


def has_attr(s, name):
    return any(name in a for _t, a in s.attrs)
