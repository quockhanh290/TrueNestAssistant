"""Mini app KHACH THUE v3 (mau ui/mock-v3-renter-2026-11-28, Khanh duyet 28/11): bon trang thai + cong kiem CLAUDE.md.

Trang JS that chay trong node (cach cua tests/acceptance/uistates/uis_harness.py, khong jsdom): api2.js, renter-fallback.js,
ui2.js, router.js cua v2 roi cac tep v3 khach thue; chi thay fetch, lop boc nen tang va mot DOM nho.
Chu cua trang lay tu renter_text that (cung ham may chu tra o /api/renter/texts/<feature>).
"""
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

from renter import renter_text

ROOT = Path(__file__).resolve().parents[1]
V2 = ROOT / "webapp" / "static" / "v2"
V3 = ROOT / "webapp" / "static" / "v3"
R3_FILES = ("renter3.js", "pages-r3-me.js")          # them tep moi nhom vao day
R3_CSS = "renter3.css"
BASE = [V2 / "api2.js", V2 / "renter-fallback.js", V2 / "ui2.js", V2 / "router.js"]
RID = "rr:aaaaaaaaaaaa"
needs_node = pytest.mark.skipif(not shutil.which("node"), reason="node is not installed")

DRIVER = r'''
const fs = require('fs'), vm = require('vm');
const a = JSON.parse(fs.readFileSync(process.argv[1], 'utf8'));
const noop = () => {};
const all = [];
function el(tag) {
  const h = {}, kids = {}, attrs = {};
  const e = {
    tagName: String(tag || 'div').toUpperCase(), innerHTML: '', textContent: '', hidden: false, disabled: false,
    value: '', className: '', type: '', style: { cssText: '', setProperty: noop, removeProperty: noop },
    dataset: {}, parentNode: null, children: [], classList: { toggle: noop, add: noop, remove: noop, contains: () => false },
    addEventListener: (t, f) => { (h[t] = h[t] || []).push(f); }, removeEventListener: noop,
    querySelector: s => { if (!kids[s]) { kids[s] = el(); kids[s].parentNode = e; } return kids[s]; },
    querySelectorAll: () => [], setAttribute: (n, v) => { attrs[n] = String(v); }, getAttribute: n => (n in attrs ? attrs[n] : null),
    hasAttribute: n => n in attrs, removeAttribute: n => { delete attrs[n]; }, closest: () => null,
    appendChild: c => { c.parentNode = e; e.children.push(c); return c; },
    insertBefore: c => { c.parentNode = e; e.children.push(c); return c; },
    removeChild: c => { e.children = e.children.filter(x => x !== c); return c; }, remove: noop,
    insertAdjacentHTML: (pos, html) => { e.innerHTML = pos === 'afterbegin' ? html + e.innerHTML : e.innerHTML + html; },
    focus: noop, blur: noop, scrollIntoView: noop, click: noop
  };
  e._h = h; e.kids = kids; all.push(e); return e;
}
global.window = global;
global.document = { createElement: t => el(t), getElementById: () => null, body: el('body'), head: el('head'),
  addEventListener: noop, removeEventListener: noop, querySelector: () => null, querySelectorAll: () => [], activeElement: null };
global.scrollTo = noop; global.pageYOffset = 0;
const out = { calls: [], buttons: [] };
const PFbase = {
  authParams: () => ({}), initData: () => '', authMode: () => 'telegram', userLanguage: () => 'vi', chosenLanguage: () => 'vi',
  languages: ['vi', 'en', 'ru', 'zh', 'ko'], prefGet: () => '', prefSet: noop,
  haptic: { tap: noop, select: noop, success: noop, error: noop }, confirm: (m, cb) => cb(true), query: () => ({}),
  path: () => a.path, startParam: () => '', push: noop, replace: noop, setBack: noop,
  setButtons: (spec) => { out.buttons.push(Object.keys(spec || {}).sort()); return { main: false, secondary: false }; },
  hasNativeBack: () => true, inTelegram: () => true, isVersionAtLeast: () => true
};
global.TrueNestPlatform = new Proxy(PFbase, { get: (t, k) => (k in t ? t[k] : noop) });
global.fetch = (url, init) => {
  const method = (init && init.method) || 'GET', p = String(url).split('?')[0], k = method + ' ' + p;
  out.calls.push(k);
  const r = a.replies[k] || [599, JSON.stringify({ error: 'driver_no_reply', path: k })];
  if (r[0] === 'hang') return new Promise(noop);
  if (r[0] === 'network') return Promise.reject(new TypeError('Failed to fetch'));
  return Promise.resolve({ ok: r[0] >= 200 && r[0] < 300, status: r[0], text: () => Promise.resolve(r[1]) });
};
function dump(e) { let s = e.innerHTML || ''; Object.keys(e.kids).forEach(k => { s += '\n' + dump(e.kids[k]); }); e.children.forEach(c => { s += '\n' + dump(c); }); return s; }
(async () => {
  try {
    for (const f of a.scripts) vm.runInThisContext(fs.readFileSync(f, 'utf8'), { filename: f });
    const host = el('main');
    global.TrueNestApp.start(host);
    await new Promise(res => setTimeout(res, 120));
    const ss = all.filter(x => x.tagName === 'SECTION');
    out.html = ss.length ? dump(ss[ss.length - 1]) : '';
  } catch (err) { out.error = String(err && err.stack || err); }
  console.log(JSON.stringify(out));
})();
'''


def _texts(feature):
    return json.dumps({"texts": renter_text.public_miniapp_texts(feature)}, ensure_ascii=False)


def run(tmp_path, path, replies, name="r3"):
    replies = dict(replies)
    for feat in ("hub-vi", "vi", "kho-vi", "debrief-vi"):
        replies.setdefault("GET /api/renter/texts/" + feat, [200, _texts(feat)])
    spec = {"scripts": [str(p) for p in BASE] + [str(V3 / f) for f in R3_FILES], "path": path,
            "replies": {k: (v if isinstance(v[0], str) else [v[0], v[1] if isinstance(v[1], str) else json.dumps(v[1], ensure_ascii=False)])
                        for k, v in replies.items()}}
    arg = Path(tmp_path) / ("%s.json" % name)
    arg.write_text(json.dumps(spec, ensure_ascii=False), encoding="utf-8")
    done = subprocess.run(["node", "-e", DRIVER, str(arg)], capture_output=True, text=True, encoding="utf-8", timeout=60)
    try:
        res = json.loads(done.stdout.strip().splitlines()[-1])
    except (ValueError, IndexError):
        raise RuntimeError("node driver: " + (done.stderr or done.stdout)[-2000:])
    assert not res.get("error"), res["error"]
    return res


HUB = renter_text.public_miniapp_texts("hub-vi")
ME_READY = {
    "lang": "vi", "texts": HUB, "renter_name": "Anna",
    "request": {"id": RID, "summary": "Sơn Trà · 2PN · ≤ 15 triệu"},
    "requests": [{"id": RID, "summary": "Sơn Trà · 2PN · ≤ 15 triệu"}],
    "rows": [{"kind": "offers", "sub": "Căn môi giới gửi", "path": "/offers/" + RID, "count": 4, "new": 1},
             {"kind": "schedule", "sub": "Giờ hẹn", "path": "/schedule/" + RID, "count": 1, "new": 0},
             {"kind": "request", "sub": "Đang tìm", "path": "/request/" + RID, "count": None, "new": 0},
             {"kind": "privacy", "sub": "Liên hệ", "path": "/me/privacy", "count": None, "new": 0}],
    "today": [{"kind": "viewing", "title": "Sắp tới giờ xem", "sub": "2 căn · 29/11 · 09:00", "path": "/booked/" + RID}],
    "privacy": {"contacts": {"open": True, "path": "/contacts/" + RID}, "history": {"path": "/history/" + RID},
                "kept": {"shown": False, "homes": [], "until": None, "ask": False}, "note": "Ghi chú riêng tư"},
    "profile_path": "/me/profile",
}
PROFILE_READY = {"texts": HUB, "profile": {
    "name": "Anna", "need": {"open": True, "areas": ["Sơn Trà"], "pets": True, "bedrooms": [1, 2],
                             "budget_text": "20 triệu", "move_in_text": "12/2026"},
    "kept": {"count": 0, "path": None}, "language_text": "Tiếng Việt",
    "requests": {"open": 1, "closed": 0, "path": "/me"}, "viewings": {"done": 0, "debriefs": 0, "path": None}, "logs": []}}

# (route, api cua du lieu, cau tra loi ready, ten thuoc tinh trang thai, cau tra loi rong)
SCREENS = [
    ("/me", "GET /api/renter/me", ME_READY, "data-me-state", {"lang": "vi", "texts": HUB, "request": None}),
    ("/me/privacy", "GET /api/renter/me", ME_READY, "data-privacy-state", {"lang": "vi", "texts": HUB, "request": None, "privacy": None}),
    ("/me/profile", "GET /api/renter/profile", PROFILE_READY, "data-profile-state", {"texts": HUB, "profile": None}),
]
STATE_REPLY = {"loading": ["hang", ""], "error": ["network", ""], "expired": [401, {"error": "unauthorized"}]}


@needs_node
@pytest.mark.parametrize("route,api,ready,attr,empty", SCREENS, ids=[s[0] for s in SCREENS])
def test_four_states_and_ready(tmp_path, route, api, ready, attr, empty):
    seen = {}
    for kind, reply in [("ready", [200, ready]), ("empty", [200, empty])] + list(STATE_REPLY.items()):
        res = run(tmp_path, route, {api: reply}, name=kind)
        html = res["html"]
        m = re.search(attr + r'="([a-z]+)"', html)
        assert m, (route, kind, html[:300])
        seen[kind] = m.group(1)
        assert "data-r3" in html, (route, kind, "khong ve bang trang v3")
        assert 'data-q="main"' in html, (route, kind, "thieu khoi cau hoi chinh")
        if kind == "error":
            assert "data-retry" in html, (route, "loi mang phai co nut Thu lai")
        if kind == "expired":
            assert "data-open-bot" in html, (route, "het phien phai co nut Mo bot")
        if kind == "loading":
            assert "data-skeleton" in html
    assert seen == {"ready": "ready", "empty": "empty", "loading": "loading", "error": "error", "expired": "expired"}, seen


@needs_node
def test_me_ready_content(tmp_path):
    html = run(tmp_path, "/me", {"GET /api/renter/me": [200, ME_READY]})["html"]
    assert "Anna" in html and "Sơn Trà · 2PN · ≤ 15 triệu" in html
    assert 'data-go="/offers/' + RID + '"' in html and 'data-go="/request/' + RID + '"' in html
    assert "data-today-row" in html and ">09:00<" in html
    assert "data-row-new" in html            # de xuat moi: huy hieu so moi


@needs_node
def test_language_and_profile_actions(tmp_path):
    lang = run(tmp_path, "/me/language", {})
    assert lang["html"].count("data-language-option=") == 5 and 'data-language-state="ready"' in lang["html"]
    prof = run(tmp_path, "/me/profile", {"GET /api/renter/profile": [200, PROFILE_READY]})
    assert ["destructive", "main"] != prof["buttons"][-1] and prof["buttons"][-1] == ["main"]   # mot nut day: Xoa ho so


def test_gates_no_hex_no_telegram_no_fetch():
    for name in R3_FILES + (R3_CSS,):
        text = (V3 / name).read_text(encoding="utf-8")
        assert not re.search(r"#[0-9a-fA-F]{3,8}\b", text), name + ": ma hex ngoai tokens.css"
        if name.endswith(".js"):
            code = re.sub(r"/\*.*?\*/", "", text, flags=re.S)
            for bad in ("window.Telegram", "location.", "fetch(", "localStorage", "data-palette"):
                assert bad not in code, name + ": " + bad
    css = (V3 / R3_CSS).read_text(encoding="utf-8")
    rules = [r.split("{")[0] for r in re.findall(r"[^{}]+\{[^{}]*\}", re.sub(r"/\*.*?\*/", "", css, flags=re.S))]
    loose = [r.strip() for r in rules if not all(part.strip().startswith((".r3", ".view:has(.r3)")) for part in r.split(","))]
    assert not loose, "luat CSS khach thue v3 phai nam duoi .r3: " + ", ".join(loose[:5])
    assert ".tabbar" not in css and ".fab" not in css


def test_index_loads_r3_before_v2_renter_pages():
    html = (V3 / "index.html").read_text(encoding="utf-8")
    srcs = re.findall(r'x-truenest-script" src="(/static/[^"]+)"', html)
    for f in R3_FILES:
        assert "/static/v3/" + f in srcs, f
        assert srcs.index("/static/v3/" + f) < srcs.index("/static/v2/pages-me.js"), f
        assert srcs.index("/static/v3/" + f) > srcs.index("/static/v2/router.js"), f
    broker_only = re.search(r"var BROKER_ONLY = \[([^\]]*)\]", html).group(1)
    for f in R3_FILES:
        assert "'" + f[:-3] + "'" not in broker_only, f + " khong duoc nam trong BROKER_ONLY (khach thue phai tai)"
    assert '/static/v3/renter3.css' in html
