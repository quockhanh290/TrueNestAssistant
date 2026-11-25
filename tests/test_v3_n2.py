"""UI v3 nhóm N2 (23/11/2026): test chấp nhận, viết ĐỎ trước khi có code.

Đặc tả: docs/design/v3-n2-spec-2026-11-23.md. Mẫu: ui/mock-v3-broker-2026-11-23/ 02, 03, 05-09.
Phạm vi N2: v3/pages-listings.js (/listings 4 kiểu + chế độ Chọn để gửi, /listings/:id),
v3/pages-canxem.js (/canxem, /canxem/:kind/:id cho 5 loại: nháp draft, trùng dup, giữ hold,
ảnh giữ photohold, ảnh lạc stray), phần thêm trong v3/v3.css + v3/ui3.js, v3/index.html.

TỆP CHẤP NHẬN: người code không sửa, đổi tên, skip hay xfail test trong tệp này; sửa code sản phẩm.

Cách chạy: bộ chạy node của tests/test_v3_n1.py (api2.js, ui2.js, router.js, forms.js THẬT của v2, fetch
giả 4 chế độ 'delay' | 'network' | '401' | 'data', nền tảng giả, DOM nhỏ), mở rộng ở đây (không sửa n1):
  * ghi lại URL đầy đủ + thân request, PF.setButtons (nút đáy tự vẽ), PF.setBack (BackButton),
    PF.openTel (Gọi), PF.replaceQuery (query khi App.go), toast của UI.toast;
  * bấm theo bước: 'text:<chữ>' (nút/role đầu tiên chứa chữ), '@<selector đơn>' (vd '@[data-pick="L1"]'),
    hoặc giá trị data-* như n1; phần tử bấm được dựng từ cây HTML thật nên closest()/querySelector()
    đi được lên cha / xuống con; {'press': 'main'|'secondary'|'back'} bấm nút đáy / BackButton.
Mỗi màn chạy CHỈ với tệp v3 (không nạp trang v2 cùng tên) để test không xanh nhờ v2; riêng test thứ tự
index.html nạp cả hai. Nhóm test_harness_* chạy cùng kịch bản trên v2 THẬT để chứng minh bộ chạy và các
mong đợi "như v2" là đúng (nhóm này xanh từ đầu).

HỢP ĐỒNG test chọn (đặc tả không ghi tên), người code theo đúng:
  H1. Màn v3 bọc trong phần tử có class `v3-page` (UI3.page hoặc tự thêm) — dùng để biết route v3 thắng v2.
  H2. Mọi phần tử có data-go mà có href thì href = PF.href(data-go) (bộ chạy: '/v3' + data-go); không có
      href="/v2..." nào trong HTML dựng ra; nguồn JS không viết href="/..." cứng.
  H3. Dòng căn (chế độ thường) là MỘT thẻ <a data-go="/listings/<id>"> chứa ảnh (<img> khi có ảnh, nếu không
      thì ô thay có <svg>), chữ: đường, nhãn phòng ngủ (vd 2PN), khu, giá dạng UI.fmtPrice (vd 12,5tr),
      nhãn trạng thái như UI.listingStatus (Còn trống / Đã thuê / Bổ sung). Không <button> trong dòng.
  H4. Chip lọc là <button> (hoặc role=button/tab) chứa nhãn + số: "Tất cả" + total, "Còn trống" +
      status_group_counts.active, "Đã thuê" + status_group_counts.rented. Bấm chip "Còn trống" gọi lại
      GET /api/listings với status=active (đúng tham số v2).
  H5. Kiểu danh sách chỉ do <html data-list> (theme.js) quyết, CSS ở v3.css: có luật
      `[data-list="luoi"] .X{display:grid; grid-template-columns: 1fr 1fr | repeat(2,...)}` với .X là phần
      tử bao mọi dòng căn; luật `[data-list="anh"] .Y{width:100%; aspect-ratio|height>=140px}` với .Y nằm
      trong mọi dòng (ảnh lớn); luật `[data-list="dense"] .Z{...}` với .Z nằm trong mọi dòng. Không 'bang'.
      Trang không tự ghi đè data-list.
  H6. Chọn để gửi giữ tên thuộc tính v2: nút bật `data-select-start`, nút thoát `data-select-cancel`,
      mỗi dòng có phần tử `data-pick="<id>"` (bấm = chọn/bỏ chọn); dòng không gửi được (không có trong
      GET /api/send/listings) mang aria-disabled="true" hoặc disabled và bấm không chọn. Giới hạn = max_listings
      của máy chủ; vượt thì toast "Tối đa N căn; bỏ chọn một căn trước" + haptic.error (như v2).
      Nút đáy chỉ có khi đã chọn >= 1, chữ nút chính chứa số đã chọn, bấm -> App.go('/send/clients',
      {ids: 'id1,id2'}). BackButton trong chế độ chọn = thoát chế độ, ở lại /listings.
  H7. Chi tiết: số liên hệ là phần tử `data-call="<số>"` (UI.bindCalls -> PF.openTel, đường v2); trong HTML,
      giá đứng trước số liên hệ, số liên hệ đứng trước lưới thông số ("Phòng ngủ"...); mỗi ô thông số có <svg>.
      Có data-go '/listings/<id>/edit' và '/listings/<id>/post'. Nút đáy 1-2 nút (không tertiary).
  H8. Cần xem: dòng là <a data-go="/canxem/<kind>/<id>"> không <button> bên trong; chi tiết có nút đáy CÙNG CHỮ
      và CÙNG lời gọi POST /api/canxem/<kind>/<id>/<action> như v2 (bảng KIND_ACTIONS dưới đây, kiểm trên v2).
Chưa kiểm được ở node (để cổng ảnh 390px): >= 8 căn trong khung đầu, phông Space Grotesk, sáng/tối.

Chạy: python -m pytest tests/test_v3_n2.py -q
"""
import _layout  # noqa: F401  reorg: topic dirs on sys.path
import itertools
import json
import re
import subprocess
import time
from html.parser import HTMLParser
from pathlib import Path

import pytest

import test_v3_n1 as n1  # bộ chạy node + cổng tĩnh của N1; chỉ dùng, không sửa

V2, V3 = n1.V2, n1.V3
N2_FILES = ("pages-listings.js", "pages-canxem.js")
needs_node = n1.needs_node

N2_ROUTES = {"pages-listings.js@v3": {"/listings", "/listings/:id"},
             "pages-canxem.js@v3": {"/canxem", "/canxem/:kind/:id"}}
NOT_N2 = {"/listings/:id/clients", "/listings/new", "/listings/:id/edit", "/listings/:id/post",
          "/send/clients", "/send/review", "/clients", "/clients/:id"}

# --------------------------------------------------------------------------
# Bộ chạy node: n1.DRIVER + ghi thêm + bấm theo bước
# --------------------------------------------------------------------------
HELPERS = r'''
const VOID = { area: 1, base: 1, br: 1, col: 1, embed: 1, hr: 1, img: 1, input: 1, link: 1, meta: 1, source: 1, track: 1, wbr: 1 };
function parseTree(html) {
  const nodes = [], stack = [];
  const re = /<!--[\s\S]*?-->|<\/([a-zA-Z][\w-]*)\s*>|<([a-zA-Z][\w-]*)((?:\s+[^\s=>\/]+(?:\s*=\s*(?:"[^"]*"|'[^']*'|[^\s>]+))?)*)\s*(\/?)>|([^<]+)/g;
  let m;
  while ((m = re.exec(html))) {
    if (m[1]) { const t = m[1].toLowerCase(); for (let i = stack.length - 1; i >= 0; i--) if (stack[i].tag === t) { stack.length = i; break; } }
    else if (m[2]) {
      const n = { tag: m[2].toLowerCase(), attrs: parseAttrs(m[3] || ''), parent: stack.length ? stack[stack.length - 1] : null, text: '', tree: nodes };
      nodes.push(n);
      if (!VOID[n.tag] && !m[4]) stack.push(n);
    } else if (m[5]) { for (const s of stack) s.text += m[5]; }
  }
  return nodes;
}
function makeNode(n) {
  if (!n) return null;
  if (n._node) return n._node;
  const dataset = {};
  Object.keys(n.attrs).forEach(k => { if (k.indexOf('data-') === 0) dataset[k.slice(5).replace(/-(\w)/g, (_, c) => c.toUpperCase())] = n.attrs[k]; });
  const sel = (m, s) => String(s).split(',').some(one => matchesSimple(m.tag, m.attrs, one));
  const desc = () => n.tree.filter(m => { for (let p = m.parent; p; p = p.parent) if (p === n) return true; return false; });
  const node = { tagName: n.tag.toUpperCase(), dataset: dataset, disabled: 'disabled' in n.attrs, value: n.attrs.value || '',
    textContent: n.text, id: n.attrs.id || '', className: n.attrs['class'] || '', type: n.attrs.type || '', style: {},
    getAttribute: k => (k in n.attrs ? n.attrs[k] : null), hasAttribute: k => k in n.attrs, setAttribute: noop, removeAttribute: noop,
    classList: { toggle: noop, add: noop, remove: noop, contains: c => (' ' + (n.attrs['class'] || '') + ' ').indexOf(' ' + c + ' ') >= 0 },
    contains: () => false, focus: noop, blur: noop, scrollIntoView: noop, select: noop,
    getBoundingClientRect: () => ({ top: 0, left: 0, width: 0, height: 0, bottom: 0, right: 0 }) };
  n._node = node;
  node.matches = s => sel(n, s);
  node.closest = s => { for (let m = n; m; m = m.parent) if (sel(m, s)) return makeNode(m); return null; };
  node.querySelector = s => makeNode(desc().find(m => sel(m, s)) || null);
  node.querySelectorAll = s => desc().filter(m => sel(m, s)).map(makeNode);
  Object.defineProperty(node, 'parentNode', { get: () => makeNode(n.parent) });
  Object.defineProperty(node, 'parentElement', { get: () => makeNode(n.parent) });
  return node;
}
function findTarget(html, spec) {
  const nodes = parseTree(html), s = String(spec);
  if (s.indexOf('text:') === 0) {
    const want = s.slice(5), has = n => n.text.replace(/\s+/g, ' ').indexOf(want) >= 0;
    const btn = n => n.tag === 'button' || /^(button|tab|radio|switch|checkbox|option)$/.test(n.attrs.role || '');
    return nodes.find(n => btn(n) && has(n)) || nodes.find(n => n.tag === 'a' && has(n)) || null;
  }
  if (s[0] === '@') return nodes.find(n => matchesSimple(n.tag, n.attrs, s.slice(1))) || null;
  return nodes.find(n => Object.keys(n.attrs).some(k => k.indexOf('data-') === 0 && n.attrs[k] === s)) || null;
}
function clickOn(node) {
  let stopped = false;
  const ev = { type: 'click', target: node, currentTarget: node, preventDefault: noop, stopPropagation: () => { stopped = true; },
    stopImmediatePropagation: () => { stopped = true; }, metaKey: false, ctrlKey: false, shiftKey: false, altKey: false, button: 0 };
  for (let i = all.length - 1; i >= 0 && !stopped; i--) {
    /* Nút do createElement dựng (nút đáy dự phòng của router, crumb) không phải cha của phần tử bấm. */
    if (all[i].tagName === 'BUTTON' || all[i].tagName === 'A') continue;
    const hs = (all[i]._h.click || []).slice();
    for (const f of hs) { if (stopped) break; try { f(ev); } catch (e) { out.clickErrors.push(String(e && e.stack || e).slice(0, 400)); } }
  }
}
function specSummary(sp) {
  const r = {};
  ['main', 'secondary', 'tertiary'].forEach(k => { if (sp && sp[k]) r[k] = { text: String(sp[k].text || ''), disabled: !!sp[k].disabled }; });
  return r;
}
function toasts() { return all.filter(e => e.id === 'toast' || e.className === 'toast').map(e => String(e.textContent || '')); }
(async () => {'''

LOOP_NEW = r'''      out.buttons0 = specSummary(lastSpec);
      let curHtml = out.html;
      for (const st of (a.steps || [])) {
        let hit = null;
        if (st.press === 'back') { if (lastBack) { try { lastBack(); hit = 'back'; } catch (e) { out.clickErrors.push(String(e)); } } }
        else if (st.press) {
          const b = (lastSpec || {})[st.press];
          if (b && b.onClick && !b.disabled) { try { b.onClick(); hit = String(b.text); } catch (e) { out.clickErrors.push(String(e && e.stack || e)); } }
        } else {
          const n = findTarget(curHtml, st.click);
          hit = n ? n.attrs : null;
          if (n) clickOn(makeNode(n));
        }
        await tick(st.wait || 40);
        const s2 = pageEl(); curHtml = s2 ? dump(s2) : '';
        out.afters.push({ step: st, hit: hit, html: curHtml, buttons: specSummary(lastSpec), pushes: out.pushes.slice(),
          queries: out.queries.slice(), urls: out.urls.slice(), tels: out.tels.slice(), haptics: out.haptics.slice(), toasts: toasts() });
      }
      out.buttons = specSummary(lastSpec); out.toasts = toasts(); out.docEnd = docAttrs();'''


def _build_driver():
    d = n1.DRIVER
    reps = [
        ("const out = { routes: [],", "const out = { urls: [], tels: [], queries: [], clickErrors: [], routes: [],"),
        ("const prefs = Object.assign", "let lastSpec = null, lastBack = null;\nconst prefs = Object.assign"),
        ("setBack: noop, setButtons: noop,",
         "setBack: f => { lastBack = f; }, setButtons: s => { lastSpec = s || {}; return { main: false, secondary: false }; }, "
         "replaceQuery: (p, q) => { out.queries.push([p, q || {}]); }, clearQuery: noop,"),
        ("openTel: () => true,", "openTel: p => { out.tels.push(String(p)); return true; },"),
        ("out.calls.push(method + ' ' + p);",
         "out.calls.push(method + ' ' + p); out.urls.push([method, String(url).replace(/^https?:\\/\\/[^/]+/, ''), init && init.body ? String(init.body) : null]);"),
        ("(async () => {", HELPERS),
        ("      await tick(80);\n      const s = pageEl();", "      await tick(50);\n      const s = pageEl();"),
        # Route chưa nạp trong lần chạy (vd /send/clients, '/' khi App.back) dựng trang giả thay vì làm sập node.
        ("      global.TrueNestApp.start(host);",
         "      global.TrueNestApp.notFound(function (ctx) { ctx.el.innerHTML = '<p data-stub-route=\"' + ctx.path + '\">stub</p>'; return {}; });\n"
         "      global.TrueNestApp.start(host);"),
    ]
    for old, new in reps:
        assert d.count(old) == 1, old
        d = d.replace(old, new)
    loop = re.compile(r"      for \(const v of \(a\.clicks \|\| \[\]\)\) \{.*?html: s2 \? dump\(s2\) : '' \}\);\n      \}", re.S)
    d, n = loop.subn(lambda _m: LOOP_NEW, d)
    assert n == 1
    return d


DRIVER = _build_driver()

EMPTY = {
    "/api/listings": {"items": [], "total": 0, "status_group_counts": {}},
    "/api/send/listings": {"items": [], "max_listings": 5},
    "/api/profile": {"tier": "pro", "name": "Kevin Do", "stats": {}},
    "/api/share-bookings": {"items": []},
    "/api/canxem": {"items": [], "count": 0},
}
_seq = itertools.count()


def run(tmp_path, scripts, path, mode="data", replies=None, prefs=None, steps=()):
    spec = {"scripts": scripts, "path": path, "mode": mode, "replies": replies or {}, "empty": EMPTY,
            "prefs": prefs or {}, "steps": list(steps)}
    arg = Path(tmp_path) / ("v3n2_%d.json" % next(_seq))
    arg.write_text(json.dumps(spec, ensure_ascii=False), encoding="utf-8")
    done = subprocess.run(["node", "-e", DRIVER, str(arg)], capture_output=True, text=True, encoding="utf-8", timeout=30)
    try:
        res = json.loads(done.stdout.strip().splitlines()[-1])
    except (ValueError, IndexError):
        raise AssertionError("node driver không in JSON: " + (done.stderr or done.stdout)[-3000:])
    assert not res.get("error"), "lỗi khi chạy trang: " + res["error"][:3000]
    return res


def v3_scripts():
    n1._need(*N2_FILES)
    return n1._v2(*n1.V2_BASE) + [str(V3 / x) for x in ("theme.js", "ui3.js") + N2_FILES]


def v2_scripts():
    return n1._v2(*n1.V2_BASE, *N2_FILES)


def v3(tmp_path, path, **kw):
    return run(tmp_path, v3_scripts(), path, **kw)


def v2(tmp_path, path, **kw):
    return run(tmp_path, v2_scripts(), path, **kw)


# --------------------------------------------------------------------------
# Cây HTML phía Python
# --------------------------------------------------------------------------
VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr"}


class Node:
    def __init__(self, tag, attrs, parent):
        self.tag, self.attrs, self.parent, self.children, self._t = tag, attrs, parent, [], []

    @property
    def text(self):
        return " ".join("".join(self._t).split())

    @property
    def cls(self):
        return set((self.attrs.get("class") or "").split())

    def walk(self):
        for c in self.children:
            yield c
            yield from c.walk()

    def ancestors(self):
        p = self.parent
        while p is not None:
            yield p
            p = p.parent


class _Tree(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.root = Node("#root", {}, None)
        self.stack, self.nodes = [self.root], []

    def _open(self, tag, attrs, push):
        n = Node(tag, {k: (v if v is not None else "") for k, v in attrs}, self.stack[-1])
        self.stack[-1].children.append(n)
        self.nodes.append(n)
        if push and tag not in VOID:
            self.stack.append(n)

    def handle_starttag(self, tag, attrs):
        self._open(tag, attrs, True)

    def handle_startendtag(self, tag, attrs):
        self._open(tag, attrs, False)

    def handle_endtag(self, tag):
        for i in range(len(self.stack) - 1, 0, -1):
            if self.stack[i].tag == tag:
                del self.stack[i:]
                break

    def handle_data(self, data):
        for s in self.stack:
            s._t.append(data)


def tree(html):
    t = _Tree()
    t.feed(html or "")
    t.close()
    return t


def text_of(html):
    return tree(html).root.text


def go_nodes(html, pattern):
    return [n for n in tree(html).nodes if re.fullmatch(pattern, n.attrs.get("data-go", ""))]


def buttonish(html):
    return [n for n in tree(html).nodes
            if n.tag == "button" or n.attrs.get("role") in ("button", "tab", "radio", "switch")]


def assert_v3_links(html, where):
    assert 'href="/v2' not in html, where + ": còn href /v2 trong HTML v3"
    bad = [(n.attrs["data-go"], n.attrs["href"]) for n in tree(html).nodes
           if "data-go" in n.attrs and "href" in n.attrs and n.attrs["href"] != "/v3" + n.attrs["data-go"]]
    assert not bad, where + ": href không đi qua PF.href / U3.href: %s" % bad[:5]


FAB = re.compile(r'class="[^"]*\b(fab|tn-fab|tabbar|tab-bar|bottom-nav|bottomnav)\b')


def is_loading(html):
    return n1.is_loading(html)


def has_retry(html):
    return n1.has_retry(html)


def call_paths(r, method="GET"):
    return [u[1].split("?")[0] for u in r["urls"] if u[0] == method]


# --------------------------------------------------------------------------
# Dữ liệu giả theo đúng hình api2.js / v2
# --------------------------------------------------------------------------
def fmt_price(vnd):
    f = round(vnd / 1e5) / 10
    return ("%g" % f).replace(".", ",") + "tr"


def _listing(i):
    status = "submitted" if i <= 6 else ("draft" if i == 7 else "rented")
    l = {"id": "L%d" % i, "title": "", "price_vnd": 12_500_000 + (i - 1) * 1_000_000, "bedrooms": 2,
         "bedroom_label": "2PN", "bathrooms": 1, "area_m2": 70, "district": "Sơn Trà", "ward": "",
         "street": "Đường Thử %d" % i, "status": status, "photo_count": 1 if i != 9 else 0,
         "photos": [{"thumbnail": "https://img.test/L%d-t.jpg" % i, "web_url": "https://img.test/L%d.jpg" % i}] if i != 9 else [],
         "has_post": True, "created_at": 1763800000 - i * 3600, "updated_at": 1763800000, "quality_score": 80,
         "amenities": [], "highlights": []}
    return l


LISTINGS = [_listing(i) for i in range(1, 10)]
STATUS_TEXT = {"submitted": "Còn trống", "draft": "Bổ sung", "rented": "Đã thuê"}
LIST_REPLY = {
    "/api/listings": {"items": LISTINGS, "total": 9, "status_group_counts": {"active": 6, "waiting": 1, "rented": 2}},
    "/api/send/listings": {"items": [{"id": "L%d" % i} for i in range(1, 7)], "max_listings": 3},
}

DETAIL = {"id": "L1", "status": "submitted", "price_vnd": 17_500_000, "bedrooms": 2, "bedroom_label": "2PN",
          "bathrooms": 1, "area_m2": 70, "labels": {"furnishing": "Đầy đủ"}, "furnishing": "full",
          "street": "An Dương Vương", "address": "12 An Dương Vương", "district": "Ngũ Hành Sơn",
          "landlord_phone": "0905123123", "phone": "0905999888", "photo_count": 1,
          "photos": [{"thumbnail": "https://img.test/d-t.jpg", "web_url": "https://img.test/d.jpg"}],
          "quality_score": 80, "missing_required": [], "post_langs": ["vi"], "amenities": [], "highlights": [],
          "property_type": "apartment", "description": "Căn hộ đẹp"}


def detail_reply(**over):
    d = dict(DETAIL, **over)
    return {"/api/listing/L1": d, "/api/listing/L1/clients": {"items": [], "count": 0}}


NOW = int(time.time())
CX_ITEMS = [
    {"kind": "draft", "id": "d1", "group": "draft", "title": "Nháp 2PN Sơn Trà", "sub": "", "received_at": NOW - 600,
     "expires_at": None, "photo_count": 3, "thumb": "https://img.test/d1.jpg"},
    {"kind": "dup", "id": "u1", "group": "dup", "title": "Tin trùng Mỹ Khê", "sub": "", "received_at": NOW - 1200,
     "expires_at": NOW + 86400 * 2, "photo_count": 0, "thumb": ""},
    {"kind": "hold", "id": "h1", "group": "hold", "title": "Bài chờ ảnh An Thượng", "sub": "", "received_at": NOW - 300,
     "expires_at": NOW + 7200, "photo_count": 1, "thumb": "https://img.test/h1.jpg"},
    {"kind": "photohold", "id": "p1", "group": "photohold", "title": "4 ảnh chờ chữ", "sub": "", "received_at": NOW - 60,
     "expires_at": NOW + 7200, "photo_count": 4, "thumb": "https://img.test/p1.jpg"},
    {"kind": "stray", "id": "s1", "group": "straypick", "title": "Ảnh lạc Hải Châu", "sub": "", "received_at": NOW - 90,
     "expires_at": NOW + 7200, "photo_count": 2, "thumb": "https://img.test/s1.jpg"},
]
GROUP_NAMES = ("Căn nháp", "Tin trùng", "Bài chờ ảnh", "Ảnh chờ chữ", "Ảnh chờ chọn bài")
CX_DETAIL = {
    "draft": {"id": "d1", "kind": "draft", "group": "draft", "title": "Nháp 2PN Sơn Trà", "expires_at": None,
              "missing": [{"field": "price_vnd", "label": "Giá thuê"}], "thumbs": ["https://img.test/d1-1.jpg"],
              "form": "/listings/d1/edit"},
    "dup": {"id": "u1", "kind": "dup", "group": "dup", "title": "Tin trùng Mỹ Khê", "expires_at": NOW + 86400 * 2,
            "new": {"raw_text": "Cho thuê 2PN Mỹ Khê 12tr", "thumbs": [], "photo_count": 0, "date_label": "22/11"},
            "old": {"id": "L5", "kind": "listing"},
            "olds": [{"id": "L5", "kind": "listing", "status_label": "Còn trống", "diff_count": 1, "same_count": 0,
                      "raw_text": "Tin cũ 13tr", "thumbs": [], "photo_count": 0, "date_label": "10/11",
                      "fields": {"price_vnd": 13000000},
                      "rows": [{"key": "price_vnd", "label": "Giá", "new": 12000000, "old": 13000000,
                                "differs": True, "group": "diff"}]}]},
    "hold": {"id": "h1", "kind": "hold", "group": "hold", "title": "Bài chờ ảnh An Thượng", "expires_at": NOW + 7200,
             "raw_text": "Cho thuê căn hộ 2PN An Thượng 12tr", "thumbs": ["https://img.test/h1-1.jpg"],
             "photo_count": 1, "fields": {"price_vnd": 12000000}, "labels": {"price_vnd": "Giá thuê"}},
    "photohold": {"id": "p1", "kind": "photohold", "group": "photohold", "title": "4 ảnh chờ chữ", "expires_at": NOW + 7200,
                  "photo_count": 4, "thumbs": ["https://img.test/p1-%d.jpg" % i for i in range(4)]},
    "stray": {"id": "s1", "kind": "stray", "group": "straypick", "title": "Ảnh lạc Hải Châu", "expires_at": NOW + 7200,
              "photo_count": 2, "thumbs": ["https://img.test/s1-1.jpg", "https://img.test/s1-2.jpg"], "candidates": []},
}
CX_IDS = {"draft": "d1", "dup": "u1", "hold": "h1", "photohold": "p1", "stray": "s1"}
# Chữ trong dữ liệu mỗi loại phải hiện trên màn chi tiết.
CX_TEXT = {"draft": "Giá thuê", "dup": "Cho thuê 2PN Mỹ Khê", "hold": "Cho thuê căn hộ 2PN An Thượng",
           "photohold": "4 ảnh", "stray": "Ảnh lạc Hải Châu"}
# Hành động như v2 (pages-canxem.js 360-408): nút đáy (chính, phụ), nút bấm thử, POST mong đợi.
KIND_ACTIONS = {
    "draft": (("Mở form xác nhận", "Xóa nháp"), "secondary", "/api/canxem/draft/d1/delete"),
    "dup": (("Cập nhật căn cũ", "Vẫn tạo tin mới"), "main", "/api/canxem/dup/u1/update"),
    "hold": (("Ghép thành căn", "Hủy bài này"), "main", "/api/canxem/hold/h1/merge"),
    "photohold": (("Dán chữ mô tả", "Hủy ảnh"), "secondary", "/api/canxem/photohold/p1/cancel"),
    "stray": (("Tạo tin mới", None), "main", "/api/canxem/stray/s1/new"),
}
CX_KINDS = tuple(KIND_ACTIONS)


def cx_detail_reply(kind):
    return {"/api/canxem/%s/%s" % (kind, CX_IDS[kind]): CX_DETAIL[kind]}


def cx_path(kind):
    return "/canxem/%s/%s" % (kind, CX_IDS[kind])


def bottom(spec):
    return tuple((spec.get(k) or {}).get("text") for k in ("main", "secondary"))


# ==========================================================================
# 0. Bộ chạy trên v2 thật (xanh từ đầu): chứng minh bộ chạy + mong đợi "như v2"
# ==========================================================================
@needs_node
def test_harness_v2_listings_rows_and_select_limit(tmp_path):
    steps = [{"click": "@[data-select-start]"}] + [{"click": '@[data-pick="L%d"]' % i} for i in (1, 2, 3, 4)] + [{"press": "main"}]
    r = v2(tmp_path, "/listings", replies=LIST_REPLY, steps=steps)
    assert {n.attrs["data-go"] for n in go_nodes(r["html"], r"/listings/L\d+")} == {"/listings/L%d" % i for i in range(1, 10)}
    start, p1, p2, p3, p4, press = r["afters"]
    assert start["buttons"] == {} and "main" in p1["buttons"] and "3" in p3["buttons"]["main"]["text"]
    assert any("Tối đa 3 căn" in t for t in p4["toasts"]) and p4["buttons"] == p3["buttons"]
    assert "/send/clients" in press["pushes"]
    assert any(p == "/send/clients" and set(q.get("ids", "").split(",")) == {"L1", "L2", "L3"} for p, q in press["queries"])


@needs_node
def test_harness_v2_detail_call_goes_to_open_tel(tmp_path):
    r = v2(tmp_path, "/listings/L1", replies=detail_reply(), steps=[{"click": '@[data-call="0905123123"]'}])
    assert set(r["afters"][0]["tels"]) == {"0905123123"}
    assert go_nodes(r["html"], r"/listings/L1/edit") and go_nodes(r["html"], r"/listings/L1/post")


@needs_node
@pytest.mark.parametrize("kind", CX_KINDS)
def test_harness_v2_canxem_actions_match_table(tmp_path, kind):
    texts, press, post = KIND_ACTIONS[kind]
    r = v2(tmp_path, cx_path(kind), replies=cx_detail_reply(kind), steps=[{"press": press}])
    assert bottom(r["buttons0"]) == texts
    posts = [u[1].split("?")[0] for u in r["afters"][0]["urls"] if u[0] == "POST"]
    assert posts == [post], posts
    assert CX_TEXT[kind] in text_of(r["html"])


# ==========================================================================
# 1. Tệp, thứ tự nạp, cổng tĩnh, route
# ==========================================================================
def test_n2_files_exist():
    n1._need(*N2_FILES)


def test_index_loads_n2_before_v2_pages_of_same_name():
    index, srcs = n1._index_scripts()
    for name in N2_FILES:
        assert "/static/v3/" + name in srcs, "index.html v3 chưa nạp /static/v3/" + name
        at = srcs.index("/static/v3/" + name)
        assert at > srcs.index("/static/v2/router.js"), name + " cần router.js nạp trước"
        assert at < min(i for i, s in enumerate(srcs) if re.match(r"/static/v2/pages-[\w-]+\.js$", s)), \
            name + " phải nạp TRƯỚC mọi pages-*.js v2"
        assert "/static/v2/" + name in srcs, "route chưa làm của " + name + " v2 phải vẫn chạy trong khung v3"
    only = re.search(r"BROKER_ONLY\s*=\s*\[([^\]]*)\]", index)
    assert only and all("'%s'" % n[:-3] in only.group(1) for n in N2_FILES), "BROKER_ONLY thiếu tệp N2"


def test_static_gate_on_n2_sources():
    n1._need(*N2_FILES)
    found = {}
    for name in N2_FILES + ("v3.css", "ui3.js"):
        src = (V3 / name).read_text(encoding="utf-8")
        bad = n1._v3_gate_violations(name, src)
        if name.endswith(".js") and re.search(r"""href=\\?["']\s*/""", src):
            bad.append("href cứng (phải qua U3.href / PF.href)")
        if name.endswith(".js") and re.search(r"\bdocument\.documentElement\.setAttribute\(\s*['\"]data-list", src):
            bad.append("trang tự ghi data-list (chỉ theme.js)")
        found[name] = bad
    assert not {k: v for k, v in found.items() if v}, found


def test_v3_css_has_no_bang_kind():
    css = (V3 / "v3.css").read_text(encoding="utf-8")
    assert 'data-list="bang"' not in css


def test_n2_sources_do_not_reassign_shared_v2_objects():
    n1._need(*N2_FILES)
    found = {n: n1._overrides((V3 / n).read_text(encoding="utf-8")) for n in N2_FILES}
    assert not {k: v for k, v in found.items() if v}, found


@needs_node
def test_v3_registers_n2_routes_only(tmp_path):
    r = run(tmp_path, v3_scripts(), None)
    by = {}
    for f, p in r["routes"]:
        by.setdefault(f, set()).add(p)
    for f, want in N2_ROUTES.items():
        assert want <= by.get(f, set()), (f, sorted(by.get(f, set())))
    mine = by.get("pages-listings.js@v3", set()) | by.get("pages-canxem.js@v3", set())
    assert not mine & NOT_N2, "route thuộc nhóm khác: %s" % sorted(mine & NOT_N2)
    assert not [p for p in mine if p.startswith("/send")], sorted(mine)


@needs_node
@pytest.mark.parametrize("page,replies", [("/listings", LIST_REPLY), ("/listings/L1", detail_reply()),
                                          ("/canxem", {"/api/canxem": {"items": CX_ITEMS}}),
                                          (cx_path("hold"), cx_detail_reply("hold"))])
def test_v3_routes_win_over_v2_in_index_order(tmp_path, page, replies):
    _, srcs = n1._index_scripts()
    allowed = set(n1.V2_BASE) | set(n1.V2_BROKER_PAGES) | {"pages-canxem.js"}
    scripts = []
    for s in srcs:
        name = s.rsplit("/", 1)[-1]
        if s.startswith("/static/v3/"):
            scripts.append(str(V3 / name))
        elif s.startswith("/static/v2/") and name in allowed:
            scripts.append(str(V2 / name))
    assert str(V3 / "pages-listings.js") in scripts and str(V3 / "pages-canxem.js") in scripts
    r = run(tmp_path, scripts, page, replies=replies)
    assert "v3-page" in r["html"], page + " vẫn do v2 dựng (không thấy khung v3-page)"


# ==========================================================================
# 2. /listings
# ==========================================================================
@needs_node
def test_list_uses_same_api_calls_as_v2(tmp_path):
    r3 = v3(tmp_path, "/listings", replies=LIST_REPLY)
    r2 = v2(tmp_path, "/listings", replies=LIST_REPLY)
    assert set(call_paths(r3)) <= set(call_paths(r2)), "v3 gọi endpoint v2 không gọi: %s" % (set(call_paths(r3)) - set(call_paths(r2)))
    first = [u[1] for u in r3["urls"] if u[0] == "GET" and u[1].startswith("/api/listings")]
    assert first and "limit=100" in first[0] and "offset=0" in first[0], first


@needs_node
def test_list_rows_photo_three_lines_price_status_and_no_buttons(tmp_path):
    r = v3(tmp_path, "/listings", replies=LIST_REPLY)
    html = r["html"]
    assert_v3_links(html, "/listings")
    for l in LISTINGS:
        rows = go_nodes(html, "/listings/" + l["id"])
        assert len(rows) == 1, "%s: %d dòng" % (l["id"], len(rows))
        row = rows[0]
        assert row.tag == "a", l["id"] + ": dòng phải là một thẻ <a> chạm cả dòng"
        kids = list(row.walk())
        imgs = [n for n in kids if n.tag == "img"]
        if l["photos"]:
            assert any(n.attrs.get("src") == l["photos"][0]["thumbnail"] for n in imgs), l["id"] + ": thiếu ảnh"
        else:
            assert any(n.tag == "svg" for n in kids), l["id"] + ": không ảnh mà không có ô thay"
        t = row.text
        for want in (l["street"], "2PN", "Sơn Trà", fmt_price(l["price_vnd"]), STATUS_TEXT[l["status"]]):
            assert want in t, "%s: thiếu %r trong dòng: %s" % (l["id"], want, t)
        assert not [n for n in kids if n.tag == "button"], l["id"] + ": dòng không được có hàng nút"


@needs_node
def test_list_filter_chips_show_counts_and_filter_like_v2(tmp_path):
    r = v3(tmp_path, "/listings", replies=LIST_REPLY, steps=[{"click": "text:Còn trống"}])
    chips = [n.text for n in buttonish(r["html"])]
    for label, count in (("Tất cả", "9"), ("Còn trống", "6"), ("Đã thuê", "2")):
        assert any(label in c and re.search(r"\b%s\b" % count, c) for c in chips), "chip %s thiếu số %s: %s" % (label, count, chips)
    after = [u[1] for u in r["afters"][0]["urls"] if u[0] == "GET" and u[1].startswith("/api/listings")]
    assert len(after) >= 2 and "status=active" in after[-1], after


def _css_rules(kind):
    css = re.sub(r"/\*.*?\*/", "", (V3 / "v3.css").read_text(encoding="utf-8"), flags=re.S)
    out = []
    for sel, body in re.findall(r"([^{}]+)\{([^{}]*)\}", css):
        for one in sel.split(","):
            if '[data-list="%s"]' % kind in one:
                last = one.split('[data-list="%s"]' % kind, 1)[1].strip().split()[-1:] or [""]
                out.append((set(re.findall(r"\.([\w-]+)", last[0])), re.sub(r"\s+", "", body)))
    return out


def _rows_tree(tmp_path, kind):
    r = v3(tmp_path, "/listings", replies=LIST_REPLY, prefs={"tn3.list": kind})
    t = tree(r["html"])
    rows = [n for n in t.nodes if re.fullmatch(r"/listings/L\d+", n.attrs.get("data-go", ""))]
    assert len(rows) == 9, "kiểu %s: %d dòng" % (kind, len(rows))
    return r, rows


def _in_every_row(rows, cls):
    return all(cls & n.cls or any(cls & k.cls for k in n.walk()) for n in rows)


@needs_node
def test_list_kind_luoi_is_two_column_grid_around_rows(tmp_path):
    r, rows = _rows_tree(tmp_path, "luoi")
    assert r["docEnd"]["list"] == "luoi", "trang ghi đè data-list"
    ok, per = [], {}
    for cls, body in _css_rules("luoi"):   # mẫu tách display:grid và grid-template-columns ra hai luật
        for c in cls:
            per[c] = per.get(c, "") + ";" + body
    for c, body in per.items():
        cls = {c}
        if "display:grid" in body and re.search(r"grid-template-columns:(1fr1fr|repeat\(2,)", body):
            if all(any(cls & a.cls for a in row.ancestors()) for row in rows):
                ok.append(cls)
    assert ok, "v3.css thiếu luật [data-list=luoi] lưới 2 cột trên phần tử bao các dòng căn"


@needs_node
def test_list_kind_anh_has_full_width_big_photo_in_each_row(tmp_path):
    r, rows = _rows_tree(tmp_path, "anh")
    assert r["docEnd"]["list"] == "anh"
    ok = []
    for cls, body in _css_rules("anh"):
        big = "aspect-ratio:" in body or re.search(r"(?<![-\w])height:(1[4-9]\d|[2-9]\d\d)px", body)
        if cls and "width:100%" in body and big and _in_every_row(rows, cls):
            ok.append(cls)
    assert ok, "v3.css thiếu luật [data-list=anh] ảnh rộng 100% + cao lớn cho phần tử trong mỗi dòng"


@needs_node
def test_list_kind_dense_targets_rows(tmp_path):
    r, rows = _rows_tree(tmp_path, "dense")
    assert r["docEnd"]["list"] == "dense"
    assert any(cls and _in_every_row(rows, cls) for cls, _b in _css_rules("dense")), \
        "v3.css thiếu luật [data-list=dense] nhắm phần tử của dòng căn"


@needs_node
def test_list_default_kind_is_chat(tmp_path):
    r = v3(tmp_path, "/listings", replies=LIST_REPLY)
    assert r["docEnd"]["list"] == "chat" and len(go_nodes(r["html"], r"/listings/L\d+")) == 9


@needs_node
def test_list_add_button_in_content_no_fab_no_bottom_bar(tmp_path):
    r = v3(tmp_path, "/listings", replies=LIST_REPLY)
    assert go_nodes(r["html"], "/listings/new"), "thiếu nút Thêm căn trong nội dung"
    assert r["buttons"] == {}, "trang danh sách không có nút đáy: %s" % r["buttons"]
    assert not FAB.search(r["html"]), "không có FAB / thanh tab"


@needs_node
def test_list_loading_shows_skeleton(tmp_path):
    r = v3(tmp_path, "/listings", mode="delay")
    assert r["calls"] and is_loading(r["html"]) and not has_retry(r["html"])


@needs_node
def test_list_network_error_has_retry(tmp_path):
    r = v3(tmp_path, "/listings", mode="network")
    assert "Thử lại" in r["html"] and 'role="alert"' in r["html"]


@needs_node
def test_list_401_no_retry_says_reopen(tmp_path):
    r = v3(tmp_path, "/listings", mode="401")
    assert not has_retry(r["html"]) and re.search(r"mở lại", r["html"], re.I) and not is_loading(r["html"])


@needs_node
def test_list_empty_says_none_yet_with_add(tmp_path):
    r = v3(tmp_path, "/listings")
    assert re.search(r"Chưa có căn", text_of(r["html"])) and go_nodes(r["html"], "/listings/new")
    assert not has_retry(r["html"]) and not is_loading(r["html"])
    assert_v3_links(r["html"], "/listings rỗng")


# ---------- Chọn để gửi ----------
SELECT = {"click": "@[data-select-start]"}


def pick(i):
    return {"click": '@[data-pick="L%d"]' % i}


@needs_node
def test_select_mode_bottom_button_only_after_first_pick(tmp_path):
    r = v3(tmp_path, "/listings", replies=LIST_REPLY, steps=[SELECT, pick(1), pick(2)])
    start, p1, p2 = r["afters"]
    assert start["hit"], "không có nút data-select-start"
    assert any(n.attrs.get("data-pick") for n in tree(start["html"]).nodes), "chế độ chọn không có data-pick"
    assert start["buttons"] == {}, "chưa chọn mà đã có nút đáy"
    for a, n in ((p1, "1"), (p2, "2")):
        b = a["buttons"]
        assert "main" in b and n in b["main"]["text"], b
        assert "tertiary" not in b and len(b) <= 2
    assert not FAB.search(p2["html"])


@needs_node
def test_select_unsendable_row_cannot_be_picked(tmp_path):
    r = v3(tmp_path, "/listings", replies=LIST_REPLY, steps=[SELECT, pick(8)])
    rows = [n for n in tree(r["afters"][0]["html"]).nodes if n.attrs.get("data-pick") == "L8"]
    assert rows and (rows[0].attrs.get("aria-disabled") == "true" or "disabled" in rows[0].attrs)
    assert r["afters"][1]["buttons"] == {}


@needs_node
def test_select_limit_blocks_with_v2_toast(tmp_path):
    r = v3(tmp_path, "/listings", replies=LIST_REPLY, steps=[SELECT, pick(1), pick(2), pick(3), pick(4)])
    p3, p4 = r["afters"][3], r["afters"][4]
    assert "3" in p3["buttons"]["main"]["text"] and p4["buttons"] == p3["buttons"], "vượt giới hạn mà vẫn chọn"
    assert any("Tối đa 3 căn" in t for t in p4["toasts"]), p4["toasts"]
    assert p4["haptics"][-1] == "error"


@needs_node
def test_select_main_goes_to_send_clients_with_ids(tmp_path):
    r = v3(tmp_path, "/listings", replies=LIST_REPLY, steps=[SELECT, pick(2), pick(5), {"press": "main"}])
    last = r["afters"][-1]
    assert "/send/clients" in last["pushes"], last["pushes"]
    assert any(p == "/send/clients" and set(q.get("ids", "").split(",")) == {"L2", "L5"} for p, q in last["queries"]), last["queries"]


@needs_node
@pytest.mark.parametrize("leave", [{"click": "@[data-select-cancel]"}, {"press": "back"}])
def test_select_leave_returns_to_list(tmp_path, leave):
    r = v3(tmp_path, "/listings", replies=LIST_REPLY, steps=[SELECT, pick(1), leave])
    end = r["afters"][-1]
    assert end["hit"], "không thoát được chế độ chọn"
    assert not any(n.attrs.get("data-pick") for n in tree(end["html"]).nodes), "vẫn còn ô chọn"
    assert end["buttons"] == {} and "/send/clients" not in end["pushes"]
    assert len(go_nodes(end["html"], r"/listings/L\d+")) == 9


# ==========================================================================
# 3. /listings/:id
# ==========================================================================
@needs_node
def test_detail_uses_same_api_calls_as_v2(tmp_path):
    r3 = v3(tmp_path, "/listings/L1", replies=detail_reply())
    r2 = v2(tmp_path, "/listings/L1", replies=detail_reply())
    assert "/api/listing/L1" in call_paths(r3)
    assert set(call_paths(r3)) <= set(call_paths(r2)), set(call_paths(r3)) - set(call_paths(r2))


@needs_node
def test_detail_price_and_contact_before_spec_grid(tmp_path):
    html = v3(tmp_path, "/listings/L1", replies=detail_reply())["html"]
    price, call, grid = html.find("17,5tr"), html.find('data-call="0905123123"'), html.find("Phòng ngủ")
    assert price >= 0 and call >= 0 and grid >= 0, (price, call, grid)
    assert price < call < grid, "thứ tự phải là giá -> liên hệ -> lưới thông số (khung nhìn đầu): %s" % ((price, call, grid),)


@needs_node
def test_detail_spec_grid_cells_have_icons(tmp_path):
    t = tree(v3(tmp_path, "/listings/L1", replies=detail_reply())["html"])
    for label in ("Phòng ngủ", "Phòng tắm", "Diện tích", "Nội thất"):
        holders = [n for n in t.nodes if label in "".join(n._t) and len(n.text) < 40]
        assert holders, "thiếu ô " + label
        cell = holders[-1]
        assert any(any(k.tag == "svg" for k in c.walk()) for c in [cell] + list(cell.ancestors())[:2]), label + ": ô không có icon"


@needs_node
def test_detail_call_uses_open_tel_and_links_are_v3(tmp_path):
    r = v3(tmp_path, "/listings/L1", replies=detail_reply(), steps=[{"click": '@[data-call="0905123123"]'}])
    assert set(r["afters"][0]["tels"]) == {"0905123123"}, "nút Gọi phải đi qua UI.bindCalls -> PF.openTel"
    html = r["html"]
    assert go_nodes(html, "/listings/L1/edit") and go_nodes(html, "/listings/L1/post")
    assert_v3_links(html, "/listings/L1")
    assert "v3-page" in html


@needs_node
def test_detail_bottom_buttons_one_or_two(tmp_path):
    r = v3(tmp_path, "/listings/L1", replies=detail_reply())
    b = r["buttons"]
    assert 1 <= len(b) <= 2 and "tertiary" not in b and "main" in b, b
    if "Gọi" in b["main"]["text"]:
        r2 = v3(tmp_path, "/listings/L1", replies=detail_reply(), steps=[{"press": "main"}])
        assert r2["afters"][0]["tels"], "nút đáy Gọi không gọi PF.openTel"


@needs_node
@pytest.mark.parametrize("status,label", [("rented", "Đã thuê"), ("expired", "Hết hạn")])
def test_detail_rented_or_expired_still_renders(tmp_path, status, label):
    r = v3(tmp_path, "/listings/L1", replies=detail_reply(status=status))
    t = text_of(r["html"])
    assert "17,5tr" in t and label in t and not has_retry(r["html"]), t[:300]


@needs_node
def test_detail_loading(tmp_path):
    r = v3(tmp_path, "/listings/L1", mode="delay")
    assert is_loading(r["html"]) and not has_retry(r["html"])


@needs_node
def test_detail_network_error(tmp_path):
    r = v3(tmp_path, "/listings/L1", mode="network")
    assert "Thử lại" in r["html"] and 'role="alert"' in r["html"]
    assert r["buttons"] == {}, "lỗi thì không có nút đáy"


@needs_node
def test_detail_401(tmp_path):
    r = v3(tmp_path, "/listings/L1", mode="401")
    assert not has_retry(r["html"]) and re.search(r"mở lại", r["html"], re.I) and r["buttons"] == {}


# ==========================================================================
# 4. /canxem và /canxem/:kind/:id
# ==========================================================================
@needs_node
def test_canxem_list_rows_for_five_kinds(tmp_path):
    r = v3(tmp_path, "/canxem", replies={"/api/canxem": {"items": CX_ITEMS, "count": 5}})
    html = r["html"]
    assert_v3_links(html, "/canxem")
    assert "/api/canxem" in call_paths(r) and set(call_paths(r)) <= {"/api/canxem", "/api/profile"}, call_paths(r)
    t = text_of(html)
    for name in GROUP_NAMES:
        assert name in t, "thiếu nhóm " + name
    for it in CX_ITEMS:
        rows = go_nodes(html, "/canxem/%s/%s" % (it["kind"], it["id"]))
        assert len(rows) == 1 and rows[0].tag == "a", it["kind"]
        kids = list(rows[0].walk())
        assert it["title"] in rows[0].text, it["kind"]
        assert any(k.tag in ("img", "svg") for k in kids), it["kind"] + ": dòng thiếu ảnh/icon"
        assert not [k for k in kids if k.tag == "button"], it["kind"] + ": dòng không có nút"


@needs_node
@pytest.mark.parametrize("mode", ["delay", "network", "401", "data"])
def test_canxem_list_four_states(tmp_path, mode):
    r = v3(tmp_path, "/canxem", mode=mode)
    html = r["html"]
    if mode == "delay":
        assert is_loading(html) and not has_retry(html)
    elif mode == "network":
        assert "Thử lại" in html and 'role="alert"' in html
    elif mode == "401":
        assert not has_retry(html) and re.search(r"mở lại", html, re.I)
    else:
        assert re.search(r"Không có gì|Chưa có", text_of(html)) and not has_retry(html) and not is_loading(html)
    assert "v3-page" in html


@needs_node
@pytest.mark.parametrize("kind", CX_KINDS)
def test_canxem_detail_renders_each_kind(tmp_path, kind):
    r = v3(tmp_path, cx_path(kind), replies=cx_detail_reply(kind))
    html = r["html"]
    own = "/api/canxem/%s/%s" % (kind, CX_IDS[kind])
    assert own in call_paths(r) and set(call_paths(r)) <= {own, "/api/profile"}, call_paths(r)  # như v2
    assert CX_TEXT[kind] in text_of(html), kind
    for url in CX_DETAIL[kind].get("thumbs", []):
        assert url in html, kind + ": thiếu ảnh " + url
    assert_v3_links(html, cx_path(kind))
    assert "v3-page" in html
    if kind == "dup":
        assert go_nodes(html, "/listings/L5"), "tin trùng thiếu lối Xem tin cũ"


@needs_node
@pytest.mark.parametrize("kind", CX_KINDS)
def test_canxem_detail_actions_match_v2(tmp_path, kind):
    texts, press, post = KIND_ACTIONS[kind]
    if kind == "stray":
        texts, post = ("Ghép vào bài", None), "/api/canxem/stray/s1/new_post"
    r = v3(tmp_path, cx_path(kind), replies=cx_detail_reply(kind), steps=[{"press": press}])
    assert bottom(r["buttons0"]) == texts, "nút đáy khác v2: %s" % (bottom(r["buttons0"]),)
    assert "tertiary" not in r["buttons0"]
    posts = [u for u in r["afters"][0]["urls"] if u[0] == "POST"]
    if kind == "stray":
        assert posts == [], "chưa chọn bài thì nút Ghép vào bài chưa gửi"
    else:
        assert [u[1].split("?")[0] for u in posts] == [post], posts
    if kind == "dup":
        assert json.loads(posts[0][2] or "{}").get("old_id") == "L5"
    if kind == "photohold":
        assert r["buttons0"]["main"]["disabled"], "chưa dán chữ thì nút chính tắt như v2"


@needs_node
@pytest.mark.parametrize("mode", ["delay", "network", "401"])
@pytest.mark.parametrize("kind", CX_KINDS)
def test_canxem_detail_states(tmp_path, kind, mode):
    r = v3(tmp_path, cx_path(kind), mode=mode)
    html = r["html"]
    if mode == "delay":
        assert is_loading(html) and not has_retry(html)
    elif mode == "network":
        assert "Thử lại" in html and 'role="alert"' in html
    else:
        assert not has_retry(html) and re.search(r"mở lại", html, re.I) and not is_loading(html)
    assert r["buttons"] == {}, "chưa có dữ liệu thì không có nút đáy"
    assert "v3-page" in html
