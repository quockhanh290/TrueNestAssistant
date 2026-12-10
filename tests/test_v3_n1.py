"""UI v3 nhóm N1 (23/11/2026): test chấp nhận, viết ĐỎ trước khi có code.

Đặc tả: docs/design/v3-n1-spec-2026-11-23.md, docs/design/v3-code-spec-2026-11-23.md mục 3.
Phạm vi N1: v3/pages-hub.js (/, /welcome, /dashboard), v3/pages-settings.js (/settings,
/settings/post, /profile, /profile/notifications, /profile/upgrade, /help), v3/theme.js, v3/v3.css,
v3/index.html.

TỆP CHẤP NHẬN: người code không sửa, đổi tên, skip hay xfail test trong tệp này; sửa code sản phẩm.

Cách chạy trang JS thật (theo tests/acceptance/uistates/uis_harness.py, không jsdom, không package.json):
node nạp api2.js, ui2.js, router.js, forms.js THẬT của v2 rồi các tệp v3; chỉ thay fetch, lớp bọc
nền tảng (platform.js đọc window.Telegram, node không có) và một DOM nhỏ dựng từ chuỗi innerHTML.
fetch giả trả theo bốn chế độ: 'delay' (không bao giờ trả lời), 'network' (fetch bị từ chối),
'401' (máy chủ trả 401), 'data' (câu trả lời viết tay theo đúng hình dữ liệu ghi ở api2.js).

Hợp đồng mà test này chọn (vì đặc tả không ghi tên hàm), ghi ra để người code theo:
  * theme.js tự áp tuỳ chọn đã lưu khi nạp (hoặc trong callback của TrueNestPlatform.prefLoad),
    ghi bằng document.documentElement.setAttribute('data-palette'|'data-list', ...) hoặc dataset.
  * Ở Cài đặt, mỗi lựa chọn bộ màu / kiểu danh sách là một phần tử có một thuộc tính data-* mang đúng
    giá trị mã ('cl', 'clm', 'clo', 'clb' / 'chat', 'dense', 'luoi', 'anh'); bấm phần tử đó (sự kiện
    click nổi bọt, bắt bằng closest(selector đơn giản)) là áp ngay + prefSet('tn3.*') + haptic.select().
"""
import _layout  # noqa: F401  reorg: topic dirs on sys.path
import json
import re
import shutil
import subprocess
import sys
from html.parser import HTMLParser
from pathlib import Path

import pytest

from test_miniapp_cleanup import _uses_browser_location

ROOT = Path(__file__).resolve().parents[1]
V2 = ROOT / "webapp" / "static" / "v2"
V3 = ROOT / "webapp" / "static" / "v3"
CONTRAST = ROOT / "ui" / "mock-v3-hybrid-2026-11-16" / "contrast.py"

N1_FILES = ("pages-hub.js", "pages-settings.js", "theme.js", "v3.css")
HUB_ROUTES = ("/", "/welcome", "/dashboard")
SETTINGS_ROUTES = ("/settings", "/settings/post", "/profile", "/profile/notifications",
                   "/profile/upgrade", "/help")
PALETTES = ("cl", "clm", "clo", "clb")
LIST_KINDS = ("chat", "dense", "luoi", "anh")
# Tệp v2 nạp thật trong node (theo thứ tự index.html), platform.js thay bằng stub.
V2_BASE = ("api2.js", "ui2.js", "router.js", "forms.js")
# Trang v2 của môi giới chạy được trong node (cùng bộ uis_harness dùng).
V2_BROKER_PAGES = ("pages-static.js", "pages-forms.js", "pages-hub.js", "pages-listings.js",
                   "pages-lists.js", "pages-more.js", "pages-tools.js")

needs_node = pytest.mark.skipif(not shutil.which("node"), reason="node is not installed")


def _need(*names):
    missing = [n for n in names if not (V3 / n).is_file()]
    assert not missing, "thiếu tệp webapp/static/v3/: " + ", ".join(missing)


def _v3_scripts():
    """Tệp v3 của N1 theo thứ tự nạp: theme.js, ui3.js (nếu có), hai tệp pages."""
    _need("theme.js", "pages-hub.js", "pages-settings.js")
    names = ["theme.js"] + (["ui3.js"] if (V3 / "ui3.js").is_file() else []) + ["pages-hub.js", "pages-settings.js"]
    return [str(V3 / n) for n in names]


def _v2(*names):
    return [str(V2 / n) for n in names]


# --------------------------------------------------------------------------
# node driver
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
    closest: () => null, matches: () => false,
    getBoundingClientRect: () => ({ top: 0, left: 0, width: 0, height: 0, bottom: 0, right: 0 }),
    appendChild: c => { c.parentNode = e; e.children.push(c); return c; },
    insertBefore: c => { c.parentNode = e; e.children.push(c); return c; },
    removeChild: c => { e.children = e.children.filter(x => x !== c); return c; }, remove: noop,
    insertAdjacentHTML: (pos, html) => { e.innerHTML = pos === 'afterbegin' ? html + e.innerHTML : e.innerHTML + html; },
    focus: noop, blur: noop, scrollIntoView: noop, click: noop
  };
  e._h = h; e.kids = kids; e._attrs = attrs; all.push(e); return e;
}
/* Gom HTML của một phần tử; khối con lấy qua querySelector chỉ tính khi thuộc tính của nó còn trong HTML cha
   (tránh khối cũ của lần vẽ trước). */
function dump(e) {
  let s = e.innerHTML || '';
  Object.keys(e.kids).forEach(k => {
    const m = /data-[\w-]+/.exec(k);
    if (m && s.indexOf(m[0]) < 0) return;
    s += '\n' + dump(e.kids[k]);
  });
  e.children.forEach(c => { s += '\n' + dump(c); });
  return s;
}
global.window = global;
const docEl = el('html');
global.document = { createElement: t => el(t), getElementById: () => null, body: el('body'), head: el('head'),
  documentElement: docEl, addEventListener: noop, removeEventListener: noop, querySelector: () => null,
  querySelectorAll: () => [], activeElement: null };
global.scrollTo = noop; global.scrollBy = noop; global.pageYOffset = 0;
const out = { routes: [], prefSets: [], haptics: [], pushes: [], calls: [], clicks: [], mutated: [], loadErrors: [] };
const prefs = Object.assign({}, a.prefs || {});
const PFbase = {
  authParams: () => ({ broker_id: '7401' }), initData: () => '', authMode: () => 'demo',
  haptic: { tap: () => out.haptics.push('tap'), select: () => out.haptics.push('select'),
            success: () => out.haptics.push('success'), error: () => out.haptics.push('error') },
  confirm: (m, cb) => cb(true), query: () => ({}), path: () => a.path || '/', startParam: () => '',
  push: p => { out.pushes.push(p); }, replace: p => { out.pushes.push(p); }, historyBack: noop,
  setBack: noop, setButtons: noop, hasNativeBack: () => true, inTelegram: () => true, isVersionAtLeast: () => true,
  copyText: () => Promise.resolve(true), openTel: () => true, absUrl: p => 'https://example.test' + p,
  href: p => '/v3' + (p || '/'), botUsername: () => 'truenest_bot',
  prefGet: k => (k in prefs ? prefs[k] : null),
  prefSet: (k, v) => { prefs[k] = String(v); out.prefSets.push([k, String(v)]); },
  prefLoad: (keys, cb) => { setTimeout(() => { try { cb && cb(); } catch (e) { out.loadErrors.push(String(e)); } }, 0); }
};
global.TrueNestPlatform = new Proxy(PFbase, { get: (t, k) => (k in t ? t[k] : noop) });

const EMPTY = a.empty || {};
global.fetch = (url, init) => {
  const method = (init && init.method) || 'GET', p = String(url).split('?')[0].replace(/^https?:\/\/[^/]+/, '');
  out.calls.push(method + ' ' + p);
  if (a.mode === 'delay') return new Promise(noop);
  if (a.mode === 'network') return Promise.reject(new TypeError('Failed to fetch'));
  let status = 200, body;
  if (a.mode === '401') { status = 401; body = { error: 'unauthorized' }; }
  else body = (a.replies || {})[p] || EMPTY[p] || (method === 'GET' ? {} : { ok: true });
  const text = JSON.stringify(body);
  return Promise.resolve({ ok: status >= 200 && status < 300, status: status, text: () => Promise.resolve(text),
    json: () => Promise.resolve(JSON.parse(text)), headers: { get: () => 'application/json' } });
};
const tick = n => new Promise(res => setTimeout(res, n || 40));

/* ---- bấm: phần tử đích dựng lại từ HTML, closest() hiểu selector đơn giản ---- */
function parseAttrs(src) {
  const attrs = {}; const re = /([\w:-]+)(?:\s*=\s*("([^"]*)"|'([^']*)'|([^\s>]+)))?/g; let m;
  while ((m = re.exec(src))) attrs[m[1]] = m[3] !== undefined ? m[3] : m[4] !== undefined ? m[4] : m[5] !== undefined ? m[5] : '';
  return attrs;
}
function matchesSimple(tag, attrs, sel) {
  sel = sel.trim(); if (!sel) return false;
  const m = /^([a-zA-Z]*)((?:\[[^\]]+\]|\.[\w-]+|#[\w-]+)*)$/.exec(sel); if (!m) return false;
  if (m[1] && tag.toUpperCase() !== m[1].toUpperCase()) return false;
  const parts = m[2].match(/\[[^\]]+\]|\.[\w-]+|#[\w-]+/g) || [];
  if (!m[1] && !parts.length) return false;
  return parts.every(function (p) {
    if (p[0] === '.') return (' ' + (attrs['class'] || '') + ' ').indexOf(' ' + p.slice(1) + ' ') >= 0;
    if (p[0] === '#') return attrs.id === p.slice(1);
    const x = /^\[([\w:-]+)(?:([~^$*|]?=)["']?([^"'\]]*)["']?)?\]$/.exec(p); if (!x) return false;
    if (!(x[1] in attrs)) return false;
    if (!x[2]) return true;
    const v = attrs[x[1]];
    return x[2] === '=' ? v === x[3] : x[2] === '*=' ? v.indexOf(x[3]) >= 0 : x[2] === '^=' ? v.indexOf(x[3]) === 0 : v === x[3];
  });
}
function findByDataValue(html, value) {
  const re = /<([a-zA-Z][\w-]*)(\s[^>]*)?>/g; let m;
  while ((m = re.exec(html))) {
    const attrs = parseAttrs(m[2] || '');
    if (Object.keys(attrs).some(k => k.indexOf('data-') === 0 && attrs[k] === value)) return { tag: m[1], attrs: attrs };
  }
  return null;
}
function clickNode(found) {
  let stopped = false;
  const dataset = {};
  Object.keys(found.attrs).forEach(k => { if (k.indexOf('data-') === 0) dataset[k.slice(5).replace(/-(\w)/g, (_, c) => c.toUpperCase())] = found.attrs[k]; });
  const node = { tagName: found.tag.toUpperCase(), dataset: dataset, disabled: false,
    getAttribute: n => (n in found.attrs ? found.attrs[n] : null), hasAttribute: n => n in found.attrs,
    setAttribute: noop, classList: { toggle: noop, add: noop, remove: noop, contains: () => false } };
  const sel = s => String(s).split(',').some(one => matchesSimple(found.tag, found.attrs, one));
  node.closest = s => (sel(s) ? node : null);
  node.matches = s => sel(s);
  const ev = { target: node, currentTarget: node, preventDefault: noop, stopPropagation: () => { stopped = true; },
    stopImmediatePropagation: () => { stopped = true; }, metaKey: false, ctrlKey: false, shiftKey: false, button: 0 };
  for (let i = all.length - 1; i >= 0 && !stopped; i--) {
    const hs = all[i]._h.click || [];
    for (const f of hs) { if (stopped) break; f(ev); }
  }
}
function pageEl() { const ss = all.filter(x => x.tagName === 'SECTION'); return ss[ss.length - 1]; }
function docAttrs() {
  return { palette: docEl.getAttribute('data-palette') || docEl.dataset.palette || null,
           list: docEl.getAttribute('data-list') || docEl.dataset.list || null };
}
function snapshot(names) {
  const s = {};
  names.forEach(n => { const o = n === 'TrueNestPlatform' ? PFbase : global[n]; s[n] = o ? { ref: global[n], props: Object.assign({}, o) } : null; });
  return s;
}
function diff(before) {
  const bad = [];
  Object.keys(before).forEach(n => {
    const was = before[n];
    if (!was) return;
    if (global[n] !== was.ref) bad.push(n + ' (thay ca doi tuong)');
    const o = n === 'TrueNestPlatform' ? PFbase : global[n] || {};
    const keys = new Set(Object.keys(was.props).concat(Object.keys(o)));
    keys.forEach(k => { if (was.props[k] !== o[k]) bad.push(n + '.' + k); });
  });
  return bad;
}
(async () => {
  try {
    let before = null, current = '';
    for (const f of a.scripts) {
      current = path.basename(f) + (f.indexOf(path.sep + 'v3' + path.sep) >= 0 || /[\\/]v3[\\/]/.test(f) ? '@v3' : '@v2');
      if (current.endsWith('@v3') && !before) before = snapshot(['TrueNestUI', 'TrueNestAPI', 'TrueNestPlatform']);
      vm.runInThisContext(fs.readFileSync(f, 'utf8'), { filename: f });
      const App = global.TrueNestApp;
      if (App && !App.__rec) {
        const orig = App.route;
        App.route = function (p) { out.routes.push([current, p]); return orig.apply(this, arguments); };
        App.__rec = true;
      }
    }
    if (before) out.mutated = diff(before);
    await tick(20);
    out.docAfterLoad = docAttrs();
    if (a.path) {
      const host = el('main');
      global.TrueNestApp.start(host);
      await tick(80);
      const s = pageEl(); out.html = s ? dump(s) : '';
      out.afters = [];
      for (const v of (a.clicks || [])) {
        const found = findByDataValue(out.html, v);
        out.clicks.push(found ? found.attrs : null);
        if (found) clickNode(found);
        await tick(40);
        const s2 = pageEl();
        out.afters.push({ value: v, doc: docAttrs(), prefSets: out.prefSets.slice(), haptics: out.haptics.slice(), html: s2 ? dump(s2) : '' });
      }
    }
  } catch (err) { out.error = String(err && err.stack || err); }
  console.log(JSON.stringify(out));
  process.exit(0);
})();
'''

EMPTY_REPLIES = {
    "/api/today": {"registered": True, "date": "2026-11-23", "today_items": [], "open_clients": [],
                   "open_clients_total": 0, "counts": {}, "viewings": [], "followups": [],
                   "stale_listings": {"count": 0}, "status_counts": {}, "listed_count": 0, "month_summary": {}},
    "/api/profile": {"name": "Nguyễn Văn An", "tier": "free", "stats": {}, "is_admin": False},
    "/api/notify/prefs": {"prefs": []},
    "/api/post-settings": {"settings": {}},
    "/api/premium/status": {"tier": "free", "plans": [], "trials": {}},
    "/api/referral": {"invited": 0, "qualified": 0, "needed": 3},
    "/api/viewings": {"viewings": [], "awaiting_feedback": []},
    "/api/listings": {"listings": [], "items": [], "total": 0},
    "/api/help": {"groups": []},
}


def _hub_full():
    # HUBSLIM 10/12: moi o la MOT LOAI viec -> 5 loai khac nhau (truoc day 5 dong cung loai)
    kinds = ["canxem", "pending_viewings", "stale", "missing_info", "xbroker"]
    items = [{"kind": kinds[i - 1], "label": "Việc %d" % i, "sub": "", "count": i, "target": "/listings/t%d" % i} for i in range(1, 6)]
    clients = [{"id": "c%d" % i, "name": "Khách %d" % i, "days_since_update": i, "summary": "2PN Sơn Trà",
                "match_count": 2, "needs_callback": False} for i in range(1, 6)]
    today = dict(EMPTY_REPLIES["/api/today"], today_items=items, open_clients=clients, open_clients_total=5,
                 counts={"listings": 4, "clients": 5, "viewings_upcoming": 1})
    return {"/api/today": today}


def run(tmp_path, scripts, path=None, mode="data", replies=None, prefs=None, clicks=None, name="run"):
    spec = {"scripts": scripts, "path": path, "mode": mode, "replies": replies or {}, "empty": EMPTY_REPLIES,
            "prefs": prefs or {}, "clicks": list(clicks or [])}
    arg = Path(tmp_path) / ("v3n1_%s.json" % re.sub(r"\W+", "_", name))
    arg.write_text(json.dumps(spec, ensure_ascii=False), encoding="utf-8")
    done = subprocess.run(["node", "-e", DRIVER, str(arg)], capture_output=True, text=True,
                          encoding="utf-8", timeout=60)
    try:
        res = json.loads(done.stdout.strip().splitlines()[-1])
    except (ValueError, IndexError):
        raise AssertionError("node driver không in JSON: " + (done.stderr or done.stdout)[-3000:])
    assert not res.get("error"), "lỗi khi chạy trang: " + res["error"][:3000]
    return res


def render(tmp_path, page_path, mode="data", replies=None, prefs=None, clicks=None):
    return run(tmp_path, _v2(*V2_BASE) + _v3_scripts(), path=page_path, mode=mode, replies=replies,
               prefs=prefs, clicks=clicks, name=page_path + "_" + mode)


# --------------------------------------------------------------------------
# đọc HTML theo hành vi, không theo markup cụ thể
# --------------------------------------------------------------------------
class _Scan(HTMLParser):
    """data-go của mọi phần tử kèm chữ bên trong; mọi giá trị thuộc tính data-*."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.goes, self.data_values, self.attrs, self.text = [], [], [], []
        self._open = []   # [tag, depth, go, parts]

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        self.attrs.append((tag, a))
        self.data_values += [(k, v) for k, v in a.items() if k.startswith("data-") and v is not None]
        for o in self._open:
            if o[0] == tag:
                o[1] += 1
        if "data-go" in a:
            self._open.append([tag, 1, a["data-go"], []])

    def handle_endtag(self, tag):
        for o in list(self._open):
            if o[0] == tag:
                o[1] -= 1
                if o[1] == 0:
                    self._open.remove(o)
                    self.goes.append((o[2], " ".join("".join(o[3]).split())))

    def handle_data(self, data):
        self.text.append(data)
        for o in self._open:
            o[3].append(data)


def scan(html):
    s = _Scan()
    s.feed(html or "")
    s.close()
    for o in s._open:  # thẻ chưa đóng
        s.goes.append((o[2], " ".join("".join(o[3]).split())))
    s.alltext = " ".join(" ".join(s.text).split())
    return s


LOADING = re.compile(r'aria-busy="true"|data-skeleton|Đang tải|\bskel|tn-skb')


def is_loading(html):
    return bool(LOADING.search(html or ""))


def has_retry(html):
    return "Thử lại" in (html or "") or "data-retry" in (html or "")


# ==========================================================================
# 1. Tệp và thứ tự nạp
# ==========================================================================
def test_n1_files_exist():
    _need(*N1_FILES)


def _index_scripts():
    index = (V3 / "index.html").read_text(encoding="utf-8")
    return index, re.findall(r'<script[^>]*type="application/x-truenest-script"[^>]*src="([^"?#]+)', index)


def test_index_loads_v3_css_theme_and_pages_before_v2_pages():
    index, srcs = _index_scripts()
    assert re.search(r'<link[^>]+href="/static/v3/v3\.css', index), "index.html v3 chưa nạp /static/v3/v3.css"
    for name in ("theme.js", "pages-hub.js", "pages-settings.js"):
        assert "/static/v3/" + name in srcs, "index.html v3 chưa nạp /static/v3/" + name
    v2_pages = [i for i, s in enumerate(srcs) if re.match(r"/static/v2/pages-[\w-]+\.js$", s)]
    assert v2_pages, "index.html v3 không còn trang v2 nào (route chưa làm phải chạy bằng v2)"
    first_v2_page = min(v2_pages)
    router_at = srcs.index("/static/v2/router.js")
    for name in ("theme.js", "pages-hub.js", "pages-settings.js"):
        at = srcs.index("/static/v3/" + name)
        assert at < first_v2_page, name + " phải nạp TRƯỚC mọi pages-*.js v2"
    for name in ("pages-hub.js", "pages-settings.js"):
        assert srcs.index("/static/v3/" + name) > router_at, name + " cần router.js (App.route) nạp trước"


# ==========================================================================
# 2. Cổng tĩnh trên mọi *.js / *.css của static/v3 (trừ tokens.css)
# ==========================================================================
FONT_FACE_V2 = re.compile(r"""/static/v2/fonts/[\w.-]+""")


def _v3_gate_violations(name, source):
    bad = []
    if re.search(r"#[0-9a-fA-F]{3,8}\b", source):
        bad.append("mã #hex")
    if "window.Telegram" in source:
        bad.append("window.Telegram")
    if name != "i18n-en.js" and _uses_browser_location(source):   # bang chu hien thi (vd. "approximate location"), khong phai ma
        bad.append("location")
    if re.search(r"\bfetch\s*\(", source):
        bad.append("fetch(")
    rest = FONT_FACE_V2.sub("", source) if name in ("v3.css", "share3.css") else source
    if "/v2" in rest:
        bad.append("chuỗi '/v2'")
    return bad


def test_static_gate_on_v3_sources():
    _need(*N1_FILES)
    files = sorted(p for p in V3.iterdir() if p.suffix in (".js", ".css") and p.name != "tokens.css")
    assert set(N1_FILES) <= {p.name for p in files}
    found = {p.name: _v3_gate_violations(p.name, p.read_text(encoding="utf-8")) for p in files}
    assert not {k: v for k, v in found.items() if v}, found

    # Bằng chứng cổng bắt được: một mã hex, một fetch, một '/v2' trong JS đều bị chặn;
    # @font-face trỏ /static/v2/fonts/ trong v3.css được phép.
    assert _v3_gate_violations("x.js", "a.style.color='#fff';") == ["mã #hex"]
    assert _v3_gate_violations("x.js", "fetch('/api/x')") == ["fetch("]
    assert _v3_gate_violations("x.js", "go('/v2/listings')") == ["chuỗi '/v2'"]
    assert _v3_gate_violations("v3.css", "@font-face{src:url('/static/v2/fonts/BeVietnamPro-400.woff2')}") == []
    assert _v3_gate_violations("share3.css", "@font-face{src:url('/static/v2/fonts/BeVietnamPro-400.woff2')}") == []
    assert _v3_gate_violations("share3.css", ".a{background:url(/v2/x.png)}") == ["chuỗi '/v2'"]
    assert _v3_gate_violations("x.js", "window.location.href='x'") == ["location"]


# ==========================================================================
# 3. Route đăng ký (chạy tệp thật trong node, App.route thật được bọc để ghi lại)
# ==========================================================================
@needs_node
def test_v3_files_register_n1_routes(tmp_path):
    r = run(tmp_path, _v2(*V2_BASE) + _v3_scripts(), name="routes")
    by_file = {}
    for f, p in r["routes"]:
        by_file.setdefault(f, []).append(p)
    hub, settings = set(by_file.get("pages-hub.js@v3", [])), set(by_file.get("pages-settings.js@v3", []))
    assert set(HUB_ROUTES) <= hub, sorted(hub)
    assert set(SETTINGS_ROUTES) <= settings, sorted(settings)
    # /profile/edit (form F8) thuộc N4.
    assert "/profile/edit" not in hub | settings


@needs_node
def test_v3_routes_win_over_v2_in_index_order(tmp_path):
    """Nạp đúng thứ tự index.html v3 (trang v2 + v3): /settings dựng bởi v3 (có chọn bộ màu)."""
    _, srcs = _index_scripts()
    scripts = []
    for s in srcs:
        name = s.rsplit("/", 1)[-1]
        if s.startswith("/static/v3/"):
            scripts.append(str(V3 / name))
        elif s.startswith("/static/v2/") and (name in V2_BASE or name in V2_BROKER_PAGES):
            scripts.append(str(V2 / name))
    assert any("v3" in Path(x).parent.name for x in scripts), "index.html v3 chưa nạp tệp v3 nào"
    r = run(tmp_path, scripts, path="/settings", name="index_order_settings")
    values = {v for _k, v in scan(r["html"]).data_values}
    assert set(PALETTES) <= values, "/settings vẫn do v2 dựng (không thấy lựa chọn bộ màu)"


# ==========================================================================
# 4. Bốn trạng thái mỗi màn có dữ liệu
# ==========================================================================
DATA_SCREENS = ("/", "/welcome", "/dashboard", "/settings", "/settings/post", "/profile",
                "/profile/notifications", "/profile/upgrade")


@needs_node
@pytest.mark.parametrize("page", DATA_SCREENS)
def test_loading_state_shows_skeleton(tmp_path, page):
    r = render(tmp_path, page, mode="delay")
    assert r["calls"], page + ": màn không gọi API nào"
    assert is_loading(r["html"]), page + ": đang tải mà không có khung xương"
    assert not has_retry(r["html"]), page + ": đang tải mà hiện Thử lại"


@needs_node
@pytest.mark.parametrize("page", DATA_SCREENS)
def test_network_error_shows_retry(tmp_path, page):
    r = render(tmp_path, page, mode="network")
    assert "Thử lại" in r["html"], page + ": lỗi mạng mà không có nút Thử lại"
    assert re.search(r'role="alert"', r["html"]), page + ": khối lỗi thiếu role=alert"


@needs_node
@pytest.mark.parametrize("page", DATA_SCREENS)
def test_expired_session_has_no_retry_and_says_reopen_from_bot(tmp_path, page):
    r = render(tmp_path, page, mode="401")
    html = r["html"]
    assert not has_retry(html), page + ": 401 không được có Thử lại (initData cố định, gọi lại vẫn 401)"
    assert re.search(r"mở lại", html, re.I), page + ": 401 thiếu hướng dẫn mở lại từ bot"
    assert not is_loading(html), page + ": 401 mà vẫn khung xương"


@needs_node
@pytest.mark.parametrize("page", ("/", "/dashboard", "/profile/notifications"))
def test_empty_data_shows_empty_message(tmp_path, page):
    r = render(tmp_path, page, mode="data")
    html = r["html"]
    assert re.search(r"[Cc]hưa", scan(html).alltext), page + ": dữ liệu rỗng mà không có câu báo rỗng"
    assert not has_retry(html) and not is_loading(html), page


@needs_node
@pytest.mark.parametrize("page", ("/settings", "/settings/post", "/profile", "/profile/upgrade"))
def test_empty_data_renders_page_without_error(tmp_path, page):
    r = render(tmp_path, page, mode="data")
    html = r["html"]
    assert len(scan(html).alltext) > 10, page + ": trang trống trơn"
    assert not has_retry(html) and not is_loading(html), page


@needs_node
def test_help_steps_render_even_when_the_command_list_fails(tmp_path):
    # HELPPAGE 28/11: "Bốn việc thường làm" stays static; only the command groups (GET /api/help)
    # can fail, and that block alone offers "Thử lại".
    r = render(tmp_path, "/help", mode="network")
    s = scan(r["html"])
    # HELPMODES (29/11) replaced the static "Bốn việc thường làm" with the 4 modes from GET /api/help
    assert "Bốn việc thường làm" not in s.alltext
    assert has_retry(r["html"])


# ==========================================================================
# 5. theme.js
# ==========================================================================
def _theme(tmp_path, prefs, name):
    _need("theme.js")
    return run(tmp_path, [str(V3 / "theme.js")], prefs=prefs, name="theme_" + name)["docAfterLoad"]


@needs_node
def test_theme_defaults_to_cl_and_chat(tmp_path):
    assert _theme(tmp_path, {}, "default") == {"palette": "cl", "list": "chat"}


@needs_node
def test_theme_unknown_values_fall_back_to_default(tmp_path):
    for pal, kind in (("bien", "bang"), ("CLM", "Dense"), ("", "")):
        got = _theme(tmp_path, {"tn3.palette": pal, "tn3.list": kind}, "bad_" + pal + kind)
        assert got == {"palette": "cl", "list": "chat"}, (pal, kind, got)


@needs_node
def test_theme_applies_each_of_the_four_saved_values(tmp_path):
    for pal, kind in zip(PALETTES, LIST_KINDS):
        got = _theme(tmp_path, {"tn3.palette": pal, "tn3.list": kind}, pal + kind)
        assert got == {"palette": pal, "list": kind}, (pal, kind, got)


@needs_node
def test_settings_choice_applies_saves_and_haptics(tmp_path):
    r = render(tmp_path, "/settings", mode="data", clicks=["clm", "dense"])
    pal, kind = r["afters"]
    assert r["clicks"][0] and r["clicks"][1], "Cài đặt không có phần tử data-* mang giá trị clm / dense"
    assert pal["doc"]["palette"] == "clm", pal["doc"]
    assert ["tn3.palette", "clm"] in pal["prefSets"]
    assert "select" in pal["haptics"], "chọn bộ màu phải rung selectionChanged (haptic.select)"
    assert kind["doc"] == {"palette": "clm", "list": "dense"}, kind["doc"]
    assert ["tn3.list", "dense"] in kind["prefSets"]
    assert all(k.startswith("tn3.") or k == "address" for k, _v in kind["prefSets"]), kind["prefSets"]


# ==========================================================================
# 6. Trang chính
# ==========================================================================
NAV = {"Dashboard": "/dashboard", "Quản lý căn": "/listings", "Quản lý khách": "/clients",
       "Hồ sơ": "/profile", "Cài đặt": "/settings"}


@needs_node
def test_hub_today_three_tiles_two_clients_and_five_nav_rows(tmp_path):
    r = render(tmp_path, "/", mode="data", replies=_hub_full())
    s = scan(r["html"])
    today = {g for g, _t in s.goes if re.fullmatch(r"/listings/t\d", g)}
    assert len(today) == 3, "Hôm nay phải hiện đúng 3 ô khi có 5 loại việc: %s" % sorted(today)
    assert any(g == "/today" for g, _t in s.goes), "thiếu dòng «Xem tất cả» trỏ /today"
    clients = [g for g, _t in s.goes if re.fullmatch(r"/clients/c\d/matches", g)]
    assert len(set(clients)) == 2, "Khách cần căn phải hiện đúng 2 khách khi có 5 (HUBSLIM 10/12): %s" % clients
    assert set(clients) <= {"/clients/c%d/matches" % i for i in range(1, 6)}
    nav = [(g, t) for g, t in s.goes if g in NAV.values() and any(lb in t for lb in NAV)]
    for label, target in NAV.items():
        rows = [g for g, t in nav if label in t and g == target]
        assert len(rows) == 1, "dòng điều hướng %r -> %s: %d" % (label, target, len(rows))
    assert len(nav) == 5, nav


@needs_node
@pytest.mark.parametrize("page", ("/", "/welcome"))
def test_unregistered_broker_sees_welcome_box_with_open_bot(tmp_path, page):
    replies = {"/api/today": {"registered": False, "bot_link": "https://t.me/truenest_bot"}}
    r = render(tmp_path, page, mode="data", replies=replies)
    s = scan(r["html"])
    bots = [a["data-open-bot"] for _t, a in s.attrs if "data-open-bot" in a]
    assert bots == ["https://t.me/truenest_bot"], bots
    assert not [g for g, _t in s.goes if g in ("/listings", "/clients")], "chưa đăng ký mà vẫn hiện điều hướng"


# ==========================================================================
# 7. Cài đặt: 4 bộ màu, 4 kiểu danh sách, không 'bang'
# ==========================================================================
@needs_node
def test_settings_lists_four_palettes_and_four_list_kinds(tmp_path):
    r = render(tmp_path, "/settings", mode="data")
    s = scan(r["html"])
    values = [v for _k, v in s.data_values]
    for v in PALETTES + LIST_KINDS:
        assert v in values, "Cài đặt thiếu lựa chọn " + v
    assert "bang" not in values, "kiểu 'bang' đã bỏ (Khanh 19/11)"
    assert "Bộ màu" in s.alltext and "Kiểu danh sách" in s.alltext
    # Mỗi lựa chọn đúng một phần tử (không thêm bộ khác ngoài 4 bộ Claude).
    pal_attr = [k for k, v in s.data_values if v == "clm"][0]
    assert sorted(v for k, v in s.data_values if k == pal_attr) == sorted(PALETTES)


# ==========================================================================
# 8. tokens.css và độ tương phản
# ==========================================================================
def test_tokens_have_light_and_dark_for_four_claude_palettes():
    css = (V3 / "tokens.css").read_text(encoding="utf-8")
    for pal in PALETTES:
        assert re.search(r':root\[data-palette="%s"\]\s*[,{]' % pal, css), pal + " thiếu khối sáng"
        assert re.search(r':root\[data-palette="%s"\]\[data-scheme="dark"\]' % pal, css), pal + " thiếu khối tối"
    assert 'data-theme="dark"' not in css, "v3 sáng/tối theo data-scheme (platform.js), không theo data-theme"


def _contrast(script_dir):
    done = subprocess.run([sys.executable, str(script_dir / "contrast.py")], capture_output=True, text=True,
                          encoding="utf-8", timeout=120)
    return done.stdout


def test_contrast_script_on_mock_palettes_has_zero_failures():
    outp = _contrast(CONTRAST.parent)
    assert "TONG SO CAP TRUOT: 0" in outp, outp[-2000:]
    for name in ("Claude kem cam", "Claude kem muc", "Claude olive", "Claude xanh kho"):
        assert outp.count(name) >= 2, name + " thiếu dòng sáng/tối trong kết quả"


def test_contrast_on_v3_tokens_has_zero_failures(tmp_path):
    """Chạy đúng contrast.py trên tokens.css của v3 (data-scheme đổi sang data-theme cho bộ đọc, chỉ 4 bộ Claude)."""
    src = CONTRAST.read_text(encoding="utf-8")
    src, n = re.subn(r"^PALS = \{.*\}$", "PALS = {'cl': 'Claude kem cam', 'clm': 'Claude kem muc', "
                     "'clo': 'Claude olive', 'clb': 'Claude xanh kho'}", src, count=1, flags=re.M)
    assert n == 1
    (tmp_path / "contrast.py").write_text(src, encoding="utf-8")
    css = (V3 / "tokens.css").read_text(encoding="utf-8").replace("data-scheme", "data-theme")
    (tmp_path / "tokens-palettes.css").write_text(css, encoding="utf-8")
    outp = _contrast(tmp_path)
    assert "TONG SO CAP TRUOT: 0" in outp, outp[-3000:]
    for name in ("Claude kem cam", "Claude kem muc", "Claude olive", "Claude xanh kho"):
        assert re.search(name + r"\s+light", outp) and re.search(name + r"\s+dark", outp), name


# ==========================================================================
# 9. Không sửa v2 lúc chạy: v3 không gán lại TrueNestUI / TrueNestAPI / TrueNestPlatform
# ==========================================================================
SHARED = r"(?:window\.)?TrueNest(?:UI|API|Platform)"


def _overrides(source):
    hits = re.findall(SHARED + r"\s*(?:\.\s*\w+|\[[^\]]+\])\s*=(?!=)", source)
    hits += re.findall(r"(?<![\w.])" + SHARED + r"\s*=(?!=)", source)
    hits += re.findall(r"Object\.(?:assign|defineProperty|defineProperties)\(\s*" + SHARED, source)
    aliases = re.findall(r"\b(\w+)\s*=\s*" + SHARED + r"\b(?!\s*\.)", source)
    for al in set(aliases):
        hits += re.findall(r"(?<![\w.])" + re.escape(al) + r"\s*(?:\.\s*\w+|\[[^\]]+\])\s*=(?!=)", source)
        hits += re.findall(r"Object\.(?:assign|defineProperty|defineProperties)\(\s*" + re.escape(al) + r"\b", source)
    return hits


def test_v3_sources_do_not_reassign_shared_v2_objects():
    _need("pages-hub.js", "pages-settings.js", "theme.js")
    found = {p.name: _overrides(p.read_text(encoding="utf-8")) for p in V3.glob("*.js")}
    assert not {k: v for k, v in found.items() if v}, found
    # Bằng chứng cổng bắt được.
    assert _overrides("var UI = window.TrueNestUI; UI.row = function(){};")
    assert _overrides("window.TrueNestAPI.today = null;")
    assert _overrides("Object.assign(TrueNestPlatform, {x:1})")
    assert not _overrides("var UI = window.TrueNestUI; if (UI.row === x) {}")


@needs_node
def test_loading_v3_leaves_shared_v2_objects_untouched(tmp_path):
    r = run(tmp_path, _v2(*V2_BASE) + _v3_scripts(), name="mutation")
    assert r["mutated"] == [], r["mutated"]
