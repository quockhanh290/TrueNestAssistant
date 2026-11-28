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
R3_FILES = ("renter3.js", "pages-r3-me.js", "pages-r3-offers.js", "pages-r3-booked.js", "pages-r3-request.js", "pages-r3-debrief.js")          # them tep moi nhom vao day
R3_CSS = "renter3.css"
BASE = [V2 / "api2.js", V2 / "renter-fallback.js", V2 / "ui2.js", V2 / "forms.js", V2 / "router.js"]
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
    replies.setdefault("GET /api/renter/schedule-texts/vi", [200, json.dumps({"texts": renter_text.public_schedule_texts("vi")}, ensure_ascii=False)])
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


# ---- nhom (b): De xuat + Chi tiet can ----
from renter import renter_offers  # noqa: E402
OT = dict(renter_text.public_miniapp_texts("vi"), **renter_offers._page_texts("vi", True))


def _home(key, title, price, **over):
    h = {"key": key, "title": title, "price_text": price, "price_vnd": 15_000_000, "rooms_text": "2PN", "area_text": "60 m²",
         "area_label": "Sơn Trà", "broker_name": "Linh Trần", "broker_key": "b1", "fit_text": "Khớp 4/5", "fit_reason_text": "",
         "thumb": "/media/" + key + ".jpg", "selectable": True, "skipped": False, "gone": False, "in_shortlist": False,
         "deposit_text": "1 tháng", "furnishing_text": "Đầy đủ", "pet_text": "Có", "available_text": "Trống ngay", "tags": ["pets"],
         "price_position": {"state": "below", "text": "Thấp hơn 5% giá giữa"}, "cheaper_text": "", "cheaper_short": ""}
    h.update(over)
    return h


OFFERS_READY = {"lang": "vi", "texts": OT, "brokers": [{"key": "b1", "name": "Linh Trần"}],
                "homes": [_home("k1", "Căn hộ 2PN · Sơn Trà", "15 triệu", in_shortlist=True),
                          _home("k2", "Nhà 3PN · Ngũ Hành Sơn", "18 triệu", tags=[]),
                          _home("k3", "Studio · Hải Châu", "9 triệu", skipped=True)],
                "summary": {"shown": 2, "homes": 3, "skipped": 1}, "best": {"price": ["k1"], "fit": ["k1"], "area": ["k2"]},
                "filters": {"price_chip": None}, "request": {"read_only": False, "can_request_more": True}}
OFFERS_EMPTY = dict(OFFERS_READY, brokers=[], homes=[], summary={"shown": 0, "homes": 0, "skipped": 0})
HOME_READY = {"texts": OT, "home": dict(_home("k1", "Căn hộ 2PN · Sơn Trà", "15 triệu"), photos=["/media/a.jpg", "/media/b.jpg"],
                                        baths_text="2", floor_text="7", amenities=["Hồ bơi", "Wifi"], contact_note="Số hiện khi chốt lịch")}
OFFER_SCREENS = [
    ("/offers/" + RID, "GET /api/renter/offers/" + RID, OFFERS_READY, OFFERS_EMPTY),
    ("/offers/" + RID + "/home/k1", "GET /api/renter/offers/" + RID + "/home/k1", HOME_READY, None),
]


@needs_node
@pytest.mark.parametrize("route,api,ready,empty", OFFER_SCREENS, ids=["offers", "home"])
def test_offers_four_states(tmp_path, route, api, ready, empty):
    seen = {}
    cases = [("ready", [200, ready])] + ([("empty", [200, empty])] if empty else [("missing", [404, {"error": "not_found"}])])
    for kind, reply in cases + list(STATE_REPLY.items()):
        html = run(tmp_path, route, {api: reply}, name=kind)["html"]
        m = re.search(r'data-offers-state="([a-z]+)"', html)
        assert m and "data-r3" in html and 'data-q="main"' in html, (route, kind, html[:300])
        seen[kind] = m.group(1)
        if kind == "error":
            assert "data-retry" in html
        if kind == "expired":
            assert "data-open-bot" in html
    want = {"ready": "ready", "loading": "loading", "error": "error", "expired": "expired"}
    want.update({"empty": "empty"} if empty else {"missing": "missing"})
    assert seen == want, seen


@needs_node
def test_offers_cards_keep_skip_save_row(tmp_path):
    res = run(tmp_path, "/offers/" + RID, {"GET /api/renter/offers/" + RID: [200, OFFERS_READY]})
    html = res["html"]
    assert html.count("data-offer-card=") == 2                 # can da bo qua khong nam trong danh sach
    assert html.count("data-skip-home=") == 2 and html.count("data-select-home=") == 2   # hang Bo qua / Luu duoi moi can
    assert 'data-select-home="k1" aria-pressed="true"' in html and OT["offer_shortlisted"] in html
    assert "data-offer-rank>#1<" in html and "data-skipped-row" in html and "data-request-more" in html
    assert 'data-price-position="below"' in html
    assert res["buttons"][-1] == ["main", "secondary"]         # Chon gio xem 1 can + So sanh 2


@needs_node
def test_offer_home_detail(tmp_path):
    res = run(tmp_path, "/offers/" + RID + "/home/k1", {"GET /api/renter/offers/" + RID + "/home/k1": [200, HOME_READY]})
    html = res["html"]
    assert "data-gallery-track" in html and ">1/2<" in html and html.count("data-spec>") == 4
    assert "Số hiện khi chốt lịch" in html and "Hồ bơi" in html and 'data-price>15 triệu<' in html
    assert res["buttons"][-1] == ["main"]


def test_index_loads_offers_before_v2_offers():
    srcs = re.findall(r'x-truenest-script" src="(/static/[^"]+)"', (V3 / "index.html").read_text(encoding="utf-8"))
    assert srcs.index("/static/v3/pages-r3-offers.js") < srcs.index("/static/v2/pages-offers.js")


# ---- nhom (d): Lich da dat + Ai co so cua ban ----
ST = renter_text.public_schedule_texts("vi")
SLOT = 1795917600            # 09:00 gio Da Nang
BOOKED_READY = {"lang": "vi", "texts": ST, "request": RID, "ended": False,
                "bookings": [{"key": "b1", "broker_name": "Linh Trần", "broker_phone": "0905123456", "slot_at": SLOT,
                              "homes": [{"key": "k1", "title": "Căn hộ 2PN · Sơn Trà", "price_text": "15 triệu", "thumb": "/media/k1.jpg"}]},
                             {"key": "b2", "broker_name": "Kevin Do", "broker_phone": "0905999888", "slot_at": SLOT + 86400,
                              "homes": [{"key": "k2", "title": "Nhà 3PN", "price_text": "18 triệu", "thumb": None}]}],
                "waiting": [{"key": "b3", "broker_name": "An", "homes_count": 2, "sent_count": 3, "thumb": None}],
                "viewing_tips": {"questions_head": "Nên hỏi:", "questions": ["Q1", "Q2", "Q3", "Q4"], "checks": ["Nước", "Điện"]}}
BOOKED_EMPTY = dict(BOOKED_READY, bookings=[], waiting=[])
CONTACTS_READY = {"lang": "vi", "texts": ST, "request": RID, "count": 2, "ended": False, "contact": "0905000111", "channel": "telegram",
                  "items": [{"key": "b1", "broker_name": "Linh Trần", "homes": [{"title": "Căn hộ 2PN"}], "liked": 1, "slot_at": SLOT,
                             "released_at": SLOT - 3600, "channel": "telegram", "state": "booked", "held": True, "reopen_count": 0},
                            {"key": "b2", "broker_name": "Môi giới B", "homes": [], "liked": 0, "slot_at": None,
                             "released_at": None, "channel": "telegram", "state": "cancelled", "held": False, "reopen_count": 1}]}
CONTACTS_EMPTY = dict(CONTACTS_READY, count=0, items=[])
BOOKED_SCREENS = [
    ("/booked/" + RID, "GET /api/renter/booked/" + RID, BOOKED_READY, BOOKED_EMPTY, "data-booked-state"),
    ("/contacts/" + RID, "GET /api/renter/contacts/" + RID, CONTACTS_READY, CONTACTS_EMPTY, "data-contacts-state"),
]


@needs_node
@pytest.mark.parametrize("route,api,ready,empty,attr", BOOKED_SCREENS, ids=["booked", "contacts"])
def test_booked_contacts_four_states(tmp_path, route, api, ready, empty, attr):
    seen = {}
    for kind, reply in [("ready", [200, ready]), ("empty", [200, empty])] + list(STATE_REPLY.items()):
        html = run(tmp_path, route, {api: reply}, name=kind)["html"]
        m = re.search(attr + r'="([a-z]+)"', html)
        assert m and "data-r3" in html, (route, kind, html[:300])
        seen[kind] = m.group(1)
        if kind != "loading":
            assert 'data-q="main"' in html or kind == "empty", (route, kind)
        if kind == "error":
            assert "data-retry" in html
        if kind == "expired":
            assert "data-open-bot" in html
        if kind == "loading":
            assert "data-skeleton" in html
    assert seen == {"ready": "ready", "empty": "empty", "loading": "loading", "error": "error", "expired": "expired"}, seen


@needs_node
def test_booked_ready_content(tmp_path):
    res = run(tmp_path, "/booked/" + RID, {"GET /api/renter/booked/" + RID: [200, BOOKED_READY]})
    html = res["html"]
    assert html.count("data-booking=") == 2 and "data-booking-time>09:00<" in html
    assert html.count("data-cancel-booking=") == 1 and html.count("data-call=") == 1   # lich dau dung nut day
    assert html.count("data-pack-question") == 4 and html.count("data-pack-question hidden") == 1 and "data-pack-more" in html
    assert 'data-waiting="b3"' in html and "data-photo-empty" in html
    assert res["buttons"][-1] == ["main", "secondary"]          # Goi moi gioi + Khong di duoc
    locked = run(tmp_path, "/booked/" + RID, {"GET /api/renter/booked/" + RID: [200, dict(BOOKED_READY, ended=True)]}, name="lk")
    assert 'data-booked-state="locked"' in locked["html"] and locked["buttons"][-1] == []


@needs_node
def test_contacts_ready_content(tmp_path):
    res = run(tmp_path, "/contacts/" + RID, {"GET /api/renter/contacts/" + RID: [200, CONTACTS_READY]})
    html = res["html"]
    assert "data-contacts-count>2<" in html and "0905000111" in html
    assert 'data-contact-held="yes"' in html and 'data-contact-held="no"' in html and "data-contact-removed" in html
    assert "data-contact-liked" in html and "data-contact-reopen" in html and "data-contacts-booked" in html
    assert res["buttons"][-1] == []


def test_index_loads_booked_before_v2_booked():
    srcs = re.findall(r'x-truenest-script" src="(/static/[^"]+)"', (V3 / "index.html").read_text(encoding="utf-8"))
    for v2 in ("/static/v2/pages-booked.js", "/static/v2/pages-contacts.js"):
        if v2 in srcs:
            assert srcs.index("/static/v3/pages-r3-booked.js") < srcs.index(v2)


# ---- nhom (c): Nhu cau thue + Kho ----
RT = renter_text.public_miniapp_texts("vi")
REQ_SUMMARY = {"price_text": "12 – 20 triệu", "beds_text": "1–2PN", "areas_text": "Sơn Trà", "move_in_text": "01/12",
               "chips": [{"kind": "area", "text": "Sơn Trà"}, {"kind": "pets", "text": "Có thú cưng"}],
               "left_text": "Còn 2 lượt sửa", "dots": {"used": 1, "total": 3}}
REQ_LOCKED = {"texts": RT, "summary": REQ_SUMMARY, "stock": None,
              "request": {"fields": {}, "editable": False, "reason": "limit", "edits_used": 3},
              "options": {"accepted_bedrooms": [], "areas": [], "property_types": []}}
KT = renter_text.public_miniapp_texts("kho-vi")
KHO_READY = {"texts": KT, "read_only": False, "request": {"summary": "1–2PN · Sơn Trà · ≤ 20 triệu"},
             "items": [{"key": "a1", "title": "Lê Văn Duyệt · Sơn Trà", "meta": "2PN · 60 m²", "thumb": "/media/a1.jpg", "price_vnd": 12500000,
                        "price_text": "12,5 triệu", "from_text": "từ 12,5 triệu", "incomplete": False, "price_position": {"state": "below", "text": "-8% so với giá giữa"}},
                       {"key": "a2", "title": "Hồ Nghinh", "meta": "1PN", "thumb": None, "price_vnd": 9000000, "price_text": "9 triệu",
                        "from_text": "", "incomplete": True, "price_position": {"state": "unknown", "text": "Chưa đủ dữ liệu giá"}}]}
REQ_SCREENS = [
    ("/request/" + RID, "GET /api/renter/request/" + RID, "data-request-state",
     {"loading": "edit_loading", "error": "edit_error_network", "expired": "edit_session_expired", "missing": "edit_empty", "locked": "edit_limit_reached"}),
    ("/kho/" + RID, "GET /api/renter/stock/" + RID, "data-kho-state",
     {"loading": "loading", "error": "error", "expired": "expired", "missing": "empty"}),
]


@needs_node
@pytest.mark.parametrize("route,api,attr,want", REQ_SCREENS, ids=["request", "kho"])
def test_request_kho_states(tmp_path, route, api, attr, want):
    replies = dict(STATE_REPLY, missing=[404, {"error": "not_found"}])
    if "locked" in want:
        replies["locked"] = [200, REQ_LOCKED]
    for kind, reply in replies.items():
        html = run(tmp_path, route, {api: reply}, name=kind)["html"]
        m = re.search(attr + r'="([a-z_]+)"', html)
        assert m and "data-r3" in html and 'data-q="main"' in html, (route, kind, html[:300])
        assert m.group(1) == want[kind], (route, kind, m.group(1))
        if kind == "error":
            assert "data-retry" in html
        if kind in ("expired", "locked"):
            assert "data-open-bot" in html
        if kind == "loading":
            assert "data-skeleton" in html


@needs_node
def test_request_locked_shows_readonly_need(tmp_path):
    html = run(tmp_path, "/request/" + RID, {"GET /api/renter/request/" + RID: [200, REQ_LOCKED]})["html"]
    assert "data-request-readonly" in html and "12 – 20 triệu" in html and html.count('class="r3-dot r3-dot--on"') == 3


@needs_node
def test_kho_ready_rows_and_button(tmp_path):
    res = run(tmp_path, "/kho/" + RID, {"GET /api/renter/stock/" + RID: [200, KHO_READY]})
    html = res["html"]
    assert html.count("data-kho-item") == 2 and html.count("data-kho-pick=") == 2 and "data-kho-incomplete-heading" in html
    assert 'data-price-position="below"' in html and "data-photo-empty" in html and "data-kho-request" in html
    assert res["buttons"][-1] == ["main"]


def test_index_loads_request_before_v2():
    srcs = re.findall(r'x-truenest-script" src="(/static/[^"]+)"', (V3 / "index.html").read_text(encoding="utf-8"))
    for v2 in ("/static/v2/pages-request.js", "/static/v2/pages-kho.js"):
        assert srcs.index("/static/v3/pages-r3-request.js") < srcs.index(v2)


# ---------- nhom (e): Hoi sau xem, Can da ung, Lich su, Can cua ban ----------
def _debrief_texts():
    from renter import renter_debrief, broker_review
    out = {k: renter_text._TEXT["vi"][k] for k in renter_text.DEBRIEF_KINDS}
    out.update(renter_debrief._labels("vi"))
    out.update(broker_review.texts("vi"))
    return out


DT = _debrief_texts()
_H1 = {"key": "h1", "title": "Căn hộ 2PN · Sơn Trà", "price_text": "15 triệu", "meta_text": "2PN · 68 m²", "thumb": "/media/a.jpg",
       "verdict": None, "tags": [], "reason": None, "note": None, "slot_at": SLOT, "order": 0, "last": False, "status": "available"}
_H2 = dict(_H1, key="h2", title="Studio · Hải Châu", price_text="9 triệu", thumb=None, order=1, last=True)
DEBRIEF_READY = {"lang": "vi", "texts": DT, "next": {"viewing": "v1", "key": "h1"}, "done": False, "finished": False, "summary": [],
                 "review_due": [], "viewings": [{"key": "v1", "broker_name": "Linh Trần", "slot_at": SLOT, "closed": False, "homes": [_H1, _H2]}]}
DEBRIEF_EMPTY = dict(DEBRIEF_READY, viewings=[], next=None)
DEBRIEF_DONE = dict(DEBRIEF_READY, done=True, next=None,
                    viewings=[{"key": "v1", "broker_name": "Linh Trần", "slot_at": SLOT, "closed": True,
                               "homes": [dict(_H1, verdict="liked"), dict(_H2, verdict="may_close")]}],
                    summary=[{"key": "h1", "verdict": "liked", "text": "x"}, {"key": "h2", "verdict": "may_close", "text": "y"}])
KEPT_READY = {"request": RID, "status": "closed", "choice": None, "lang": "vi", "texts": ST, "until": SLOT + 30 * 86400,
              "homes": [{"title": "Căn hộ 2PN · Sơn Trà", "area_label": "Sơn Trà", "price_text": "15 triệu", "thumb": "/media/a.jpg"},
                        {"title": "Studio · Hải Châu", "area_label": "Hải Châu", "price_text": "9 triệu", "thumb": None, "gone": True}]}
KEPT_EMPTY = dict(KEPT_READY, homes=[])
HT = dict(renter_text.hub_texts("vi"), **{"debrief_verdict_" + v: renter_text.get("debrief_verdict_" + v, "vi")
                                          for v in ("liked", "disliked", "may_close", "not_viewed")})
HISTORY_READY = {"lang": "vi", "texts": HT, "homes": [
    {"key": "h1", "title": "Căn hộ 2PN · Sơn Trà", "viewed_at": SLOT, "verdict": "may_close", "note": "Gần biển"},
    {"key": "h2", "title": "Studio · Hải Châu", "viewed_at": SLOT, "verdict": None, "note": None}]}
HISTORY_EMPTY = dict(HISTORY_READY, homes=[])
DLT = {k: renter_text._TEXT["vi"][k] for k in renter_text.DEAL_CHECK_KINDS}
DEAL_READY = {"lang": "vi", "texts": DLT, "answer": None, "home": dict(_H1)}
STATES5 = {"loading": "loading", "error": "error", "expired": "session", "ready": "ready", "empty": "empty"}
DEBRIEF_SCREENS = [
    ("/debrief/" + RID, "GET /api/renter/debrief/" + RID, DEBRIEF_READY, [200, DEBRIEF_EMPTY], "data-debrief-state", STATES5),
    ("/kept/" + RID, "GET /api/renter/kept/" + RID, KEPT_READY, [200, KEPT_EMPTY], "data-kept-state", STATES5),
    ("/history/" + RID, "GET /api/renter/history/" + RID, HISTORY_READY, [200, HISTORY_EMPTY], "data-history-state",
     dict(STATES5, expired="expired")),
    ("/deal/" + RID + "/h1", "GET /api/renter/deal-check/" + RID + "/h1", DEAL_READY, [404, {"error": "not_found"}],
     "data-deal-state", STATES5),
]
REQ_LANG = {"GET /api/renter/request/" + RID: [200, {"lang": "vi"}]}


@needs_node
@pytest.mark.parametrize("route,api,ready,empty,attr,want", DEBRIEF_SCREENS)
def test_debrief_group_four_states(tmp_path, route, api, ready, empty, attr, want):
    replies = dict(STATE_REPLY, ready=[200, ready], empty=empty)
    for kind, reply in replies.items():
        html = run(tmp_path, route, dict(REQ_LANG, **{api: reply}), name=kind)["html"]
        m = re.search(attr + r'="([a-z_]+)"', html)
        assert m and "data-r3" in html and 'data-q="main"' in html, (route, kind, html[:300])
        assert m.group(1) == want[kind], (route, kind, m.group(1))
        if kind == "error":
            assert "data-retry" in html
        if kind == "expired":
            assert "data-open-bot" in html
        if kind == "loading":
            assert "data-skeleton" in html


@needs_node
def test_debrief_ask_four_answers_and_progress(tmp_path):
    html = run(tmp_path, "/debrief/" + RID, dict(REQ_LANG, **{"GET /api/renter/debrief/" + RID: [200, DEBRIEF_READY]}))["html"]
    assert html.count("data-verdict=") == 4 and "data-debrief-hero" in html and "data-debrief-count" in html
    assert html.count('<i class="r3-on">') == 1 and "Linh Trần" in html


@needs_node
def test_debrief_summary_has_two_buttons(tmp_path):
    res = run(tmp_path, "/debrief/" + RID, dict(REQ_LANG, **{"GET /api/renter/debrief/" + RID: [200, DEBRIEF_DONE]}))
    assert res["html"].count("data-summary-line") == 2
    assert res["buttons"][-1] == ["main", "mainFirst", "secondary"]      # Xem them de xuat dung truoc (nhu v2)


@needs_node
def test_kept_rows_and_buttons(tmp_path):
    res = run(tmp_path, "/kept/" + RID, {"GET /api/renter/kept/" + RID: [200, KEPT_READY]})
    html = res["html"]
    assert html.count("data-kept-home") == 2 and "data-kept-gone" in html and "data-keep-until" in html and "data-photo-empty" in html
    assert sorted(res["buttons"][-1]) == ["main", "secondary"]
    res = run(tmp_path, "/kept/" + RID, {"GET /api/renter/kept/" + RID: [200, dict(KEPT_READY, choice="keep")]}, name="kept2")
    assert res["buttons"][-1] == []


@needs_node
def test_history_tiles_and_rows(tmp_path):
    html = run(tmp_path, "/history/" + RID, {"GET /api/renter/history/" + RID: [200, HISTORY_READY]})["html"]
    assert html.count("data-history-home") == 2 and html.count('class="r3-tile"') == 3 and "Gần biển" in html


@needs_node
def test_deal_three_answers_no_bottom_button(tmp_path):
    res = run(tmp_path, "/deal/" + RID + "/h1", dict(REQ_LANG, **{"GET /api/renter/deal-check/" + RID + "/h1": [200, DEAL_READY]}))
    assert res["html"].count("data-deal-answer=") == 3 and "data-deal-card" in res["html"] and res["buttons"][-1] == []


def test_index_loads_debrief_before_v2():
    srcs = re.findall(r'x-truenest-script" src="(/static/[^"]+)"', (V3 / "index.html").read_text(encoding="utf-8"))
    for v2 in ("/static/v2/pages-debrief.js", "/static/v2/pages-kept.js", "/static/v2/pages-dealcheck.js", "/static/v2/pages-me.js"):
        assert srcs.index("/static/v3/pages-r3-debrief.js") < srcs.index(v2)
