"""UI v3 nhóm N4 lượt A (23/11/2026): test chấp nhận, viết ĐỎ trước khi có code.

Đặc tả: docs/design/v3-n4-spec-2026-11-23.md, mục "QUYẾT ĐỊNH CỦA KHANH" cuối tệp được ưu tiên hơn phần trên.
Lượt A = v3/forms3.js (lớp form dùng chung) + form ngắn:
  F4 /clients/new, F5 /clients/:id/edit                 -> v3/pages-forms-client.js
  F6 /viewings/new, F7 /deals/new, F8 /profile/edit     -> v3/pages-forms-more.js
  F9 /tools/templates/new, /tools/templates/:id/edit    -> v3/pages-forms-tools.js
KHÔNG thuộc lượt A: F1/F2/F3 /listings/new, /listings/:id/edit (lượt B), màn N5 (/viewings, /deals, /send/review,
/tools/templates/:key, /dupupdate/form) — link tới chúng giữ nguyên.
Quyết định Khanh áp dụng: giữ y v2 dữ liệu và luật (ô SĐT, ngân sách tùy chọn, thú cưng ô chữ, ô "Dán tin khách",
F6 ô ngày + ô giờ như v2 (không lưới giờ), F7 hoa hồng + ngày chốt, F8 xưng hô + Facebook, F9 tên biến v2, không loại
mẫu); không nút "Lưu nháp"; không nút "Huỷ" ở form sửa (BackButton đã có). Stepper PN/WC chỉ ở F1/F3 (lượt B):
F4 phòng ngủ là chip nhiều chọn nên lượt A không có stepper.

TỆP CHẤP NHẬN: người code không sửa, đổi tên, skip hay xfail test trong tệp này; sửa code sản phẩm.

Cách chạy: bộ chạy node của tests/test_v3_n2.py (api2.js, ui2.js, router.js, forms.js THẬT của v2; fetch, nền tảng,
DOM giả), mở rộng ở đây (không sửa n1/n2):
  * trả lời giả theo "METHOD /path" trước rồi "/path"; danh sách = trả lần lượt; {"__status": N, "__body": {...}} trả
    mã lỗi; {"__network": true} lỗi mạng chỉ cho lần gọi đó; ghi thân + Idempotency-Key mỗi lần gọi;
  * bước {'type': [name|'@selector', giá trị]}: đặt value cho ô có name đó (và mọi phần tử querySelector khớp) rồi
    phát 'input' + 'change' như người gõ; {'chip': [trường, giá trị]}: bấm <button data-v> trong khối
    data-field|data-chips của trường; {'kbd': 'open'|'close'}: ô nhập focus + khung nhìn thấp 400px / blur;
  * PF.confirm (showConfirm) ghi câu hỏi, trả lời theo tham số confirm; PF.setClosingConfirm ghi lại; PF.query đọc
    query của đường dẫn; phần tử có onclick cũng nhận bấm (hộp chọn hồ sơ F.clientMatchPrompt của v2).
Mỗi màn v3 chạy với tệp v3 nạp TRƯỚC pages-forms.js + pages-tools.js v2 (đúng thứ tự index.html; route v3 đăng ký
trước thì thắng, v2 vẫn cấp F.noteSheet / F.clientMatchPrompt / màn N5). Mọi lần chạy v3 kiểm khung `v3-page`, nên
route rơi về v2 thì đỏ. Nhóm test_harness_* chạy cùng kịch bản trên v2 THẬT để chứng minh bộ chạy và các mong đợi
"như v2" (nhóm này xanh từ đầu); nhóm test_*_same_as_v2 chạy cả hai và so từng lệnh ghi.

HỢP ĐỒNG (đặc tả không ghi tên; người code theo đúng). H1, H2 của test_v3_n2.py áp dụng nguyên:
  H1. Màn v3 bọc trong phần tử class `v3-page` (cả màn tải, lỗi, hết phiên, xong).  H2. href của data-go = PF.href.
  K1. Mỗi ô là <input|select|textarea name="<tên trường v2>"> (cùng tên trường như v2: name, phone, budget_min,
      budget_max, district, ward, move_in_date, pets, lease_months, requirements_raw, status, client_id, client_name,
      date, time, notes, commission_amount, closed_date, zalo, facebook, content...). Giá trị đọc qua sự kiện
      'input'/'change' ủy quyền ở khung trang (e.target.name / e.target.value) như forms.js v2. Ô tiền có
      `data-money` + inputmode="decimal"; ô tel inputmode="tel"; ngày type="date" (min/max như v2), giờ type="time"
      step="60". Luật tiền dùng TrueNestForms.moneyParse/moneyCommit của v2 (14tr -> 14000000).
  K2. Chip là <button data-v="<giá trị>"> nằm trong phần tử mang data-field="<trường>" hoặc data-chips="<trường>"
      (như v2; phòng ngủ khách: data-field="accepted_bedrooms").
  K3. Lỗi một ô hiện trong phần tử data-err="<trường>" (không hidden). Lỗi kiểm ở máy khách: banner role="alert"
      "Còn N chỗ cần điền" (mẫu 14), không gọi API. Lỗi máy chủ 400 bad_field: chữ trong data-err + banner role=alert.
  K4. Nút đáy chỉ qua page.buttons() -> router -> PF.setButtons (router v2 ẩn thanh khi ô nhập focus VÀ bàn phím mở);
      tối đa main + secondary, không tertiary; không nút "Lưu nháp", không nút "Huỷ/Hủy" (nút đáy hay trong nội dung).
      Chữ nút chính: bảng MAIN dưới đây. Form sửa (F5, F8, F9 sửa): nút chính tắt khi chưa đổi gì.
  K5. Dirty: đổi một ô -> PF.setClosingConfirm(true); BackButton khi dirty -> PF.confirm("Bỏ những thay đổi chưa
      lưu?"), trả lời Không thì ở lại; chưa đổi thì không hỏi; lưu xong -> setClosingConfirm(false). Form sửa hiện dòng
      "Có thay đổi chưa lưu. Đóng app sẽ hỏi lại." chỉ khi dirty (mẫu 15).
  K6. Lệnh ghi (method, đường dẫn, thân JSON) GIỐNG v2 cho cùng thao tác; lần gửi lại sau lỗi mạng gửi đúng thân cũ;
      "Vẫn tạo khách mới" gửi lại thân + duplicate_action:'new' với CÙNG Idempotency-Key.
  K7. Khách điền sẵn (F6/F7) qua query client_id/listing_id như v2 (GET /api/client/<id>, /api/listing/<id>); gõ tên
      khách = ô name="client_name"; 409 client_match dùng hộp F.clientMatchPrompt của v2 (data-cm-pick).
  K8. F4 ô "Dán tin khách" = <textarea data-paste-text> + nút chữ "Đọc tin" (POST /api/clients/parse như v2).
      F9 chip chèn biến = phần tử data-ins="{client_name}"... đủ 7 biến v2, bấm chèn vào ô content.
  K9. Form sửa điền sẵn giá trị vào HTML (value="..." / <option selected> / nội dung <textarea>) như forms.js v2.
  K10. Banner lỗi máy khách ghi "Còn N chỗ cần điền" (mẫu 14; test nhận cả câu v2 "Còn N ô chưa điền"), N = số ô lỗi.
       Lỗi mạng khi lưu: banner role="alert" chứa "Chưa lưu được", nút chính vẫn bật, bấm lại gửi đúng thân cũ.
       Hết phiên (401) lúc tải hay lúc lưu: câu có "mở lại", không Thử lại, không nút đáy, tắt xác nhận đóng app.
  K11. Chữ nút chính F6 = "Đặt lịch xem" (mẫu 18; v2 "Đặt lịch"). F7 giữ "Lưu hoa hồng" vì dữ liệu giữ y v2.
Chỗ đặc tả mơ hồ, viết theo v2 THẬT (đã chạy trên v2 để kiểm):
  * F7 tiền gửi dạng chuỗi số "14000000" (F.moneyParse().value), không phải số. v2 có khách điền sẵn thì load() ghi đè
    values nên KHÔNG gửi closed_date (máy chủ lấy ngày ghi nhận); v3 gửi thêm closed_date = hôm nay (VN) cũng đạt.
  * F5 lưu xong có ask_commission: trong Telegram hỏi showConfirm "Ghi hoa hồng cho khách này?", Có -> /deals/new; Không ->
    ở lại màn xong "Đã cập nhật N mục" + nút "Xong".
  * F9 mẫu có sẵn (builtin) hoặc không còn -> khung 404 "Không tìm thấy mẫu này" (câu "Mẫu này không còn nữa." bị thay).
  * F9 mới cũng requireChange (nút chính tắt tới khi gõ), như v2.
  * Bộ chạy: phần tử lấy qua querySelector chỉ nhận click khi phần tử bấm nằm trong nó (trước đây nút "Đọc tin" chạy lại
    ở mọi lần bấm); phần tử chỉ có textContent hiện trong HTML dump. Kịch bản bảng chạy song song (fixture warm).
Chưa kiểm được ở node (để cổng ảnh 390px + Telegram thật): khớp mẫu 16–21, sáng/tối, bàn phím thật che ô, hậu tố
"đ/tháng", hiển thị dd/mm/yyyy.

Chạy: python -m pytest tests/test_v3_n4a.py -q
"""
import _layout  # noqa: F401  reorg: topic dirs on sys.path
import itertools
import json
import re
import subprocess
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

import test_v3_n1 as n1  # bộ chạy node + cổng tĩnh N1; chỉ dùng, không sửa
import test_v3_n2 as n2  # bộ chạy bấm theo bước + cây HTML N2; chỉ dùng, không sửa

V2, V3 = n1.V2, n1.V3
N4A_FILES = ("forms3.js", "pages-forms-client.js", "pages-forms-more.js", "pages-forms-tools.js")
N4A_PAGES = N4A_FILES[1:]
needs_node = n1.needs_node
tree, text_of, go_nodes = n2.tree, n2.text_of, n2.go_nodes
is_loading, has_retry, assert_v3_links, FAB = n2.is_loading, n2.has_retry, n2.assert_v3_links, n2.FAB

N4A_ROUTES = {"pages-forms-client.js@v3": {"/clients/new", "/clients/:id/edit"},
              "pages-forms-more.js@v3": {"/viewings/new", "/deals/new", "/profile/edit"},
              "pages-forms-tools.js@v3": {"/tools/templates/new", "/tools/templates/:id/edit"}}
NOT_N4A = {"/", "/welcome", "/dashboard", "/settings", "/profile", "/help", "/listings", "/listings/:id", "/canxem",
           "/canxem/:kind/:id", "/clients", "/clients/:id", "/clients/:id/matches", "/listings/:id/clients",
           "/send/clients", "/listings/new", "/listings/:id/edit", "/listings/:id/post", "/send/review", "/viewings",
           "/deals", "/tools/templates/:key", "/tools/templates", "/dupupdate/form"}
DISCARD = "Bỏ những thay đổi chưa lưu?"
DIRTY_LINE = "Có thay đổi chưa lưu. Đóng app sẽ hỏi lại."

# --------------------------------------------------------------------------
# Bộ chạy: n2.DRIVER + trả lời theo lần gọi + gõ / chip / bàn phím / showConfirm
# --------------------------------------------------------------------------
JS_EXTRA = r'''
function qsOf(p) {
  const o = {}, s = String(p || ''), i = s.indexOf('?'); if (i < 0) return o;
  s.slice(i + 1).split('&').forEach(kv => { if (!kv) return; const j = kv.indexOf('=');
    o[decodeURIComponent(j < 0 ? kv : kv.slice(0, j))] = j < 0 ? '' : decodeURIComponent(kv.slice(j + 1).replace(/\+/g, ' ')); });
  return o;
}
function decorateKid(k, s) {
  const m = /^([a-zA-Z]*)((?:\[[^\]]+\])*)$/.exec(String(s).trim()); if (!m || (!m[1] && !m[2])) return;
  const at = {};
  (m[2].match(/\[[^\]]+\]/g) || []).forEach(p => { const x = /^\[([\w:-]+)(?:=["']?([^"'\]]*)["']?)?\]$/.exec(p); if (x) at[x[1]] = x[2] === undefined ? '' : x[2]; });
  const tag = (m[1] || 'div').toLowerCase();
  if (m[1]) k.tagName = tag.toUpperCase();
  if (at.name) k.name = at.name;
  k.matches = q => String(q).split(',').some(one => matchesSimple(tag, at, one));
}
function kidHas(k, t) {
  if (!t || !t.closest) return false;
  try { if (t.closest(k._kidSel)) return true; } catch (e) { return true; }
  /* Nội dung chèn vào phần tử con (innerHTML của nó) được dump ra sau trang, ngoài cây cha: so theo thuộc tính. */
  const n = t._n, h = String(k.innerHTML || '');
  if (!n || !h) return false;
  const ks = Object.keys(n.attrs || {});
  return ks.length > 0 && ks.every(x => h.indexOf(x + (n.attrs[x] === '' ? '' : '="' + n.attrs[x] + '"')) >= 0);
}
function fireAll(type, target) {
  let stopped = false;
  const ev = { type: type, target: target, currentTarget: target, preventDefault: noop, stopPropagation: () => { stopped = true; },
    stopImmediatePropagation: () => { stopped = true; }, key: '', bubbles: true };
  for (let i = all.length - 1; i >= 0 && !stopped; i--) {
    if (all[i].tagName === 'BUTTON' || all[i].tagName === 'A') continue;
    if (all[i]._kidSel && !kidHas(all[i], target)) continue;
    const hs = (all[i]._h[type] || []).slice();
    for (const f of hs) { if (stopped) break; try { f(ev); } catch (e) { out.clickErrors.push(String(e && e.stack || e).slice(0, 400)); } }
  }
}
const docH = {}, vvH = [];
let confirmAnswer = a.confirm === undefined ? true : !!a.confirm;
global.visualViewport = { height: 800, width: 390, addEventListener: (t, f) => { vvH.push(f); }, removeEventListener: noop };
global.innerHeight = 800;
const seqIdx = {};
'''

STEPS_EXTRA = r'''        } else if (st.type) {
          const want = String(st.type[0]), val = String(st.type[1]), nodes = parseTree(curHtml);
          const n = want[0] === '@' ? nodes.find(x => matchesSimple(x.tag, x.attrs, want.slice(1)))
            : nodes.find(x => /^(input|textarea|select)$/.test(x.tag) && x.attrs.name === want);
          hit = n ? n.attrs : null;
          if (n) {
            const node = makeNode(n); node.value = val; node.name = n.attrs.name || '';
            if (n.tag === 'select') { const o = nodes.find(x => x.tag === 'option' && x.parent === n && x.attrs.value === val); node.selectedOptions = o ? [{ text: o.text, value: val }] : []; }
            all.forEach(x => Object.keys(x.kids || {}).forEach(k => {
              if (String(k).split(',').some(one => matchesSimple(n.tag, n.attrs, one))) { x.kids[k].value = val; x.kids[k].selectionStart = x.kids[k].selectionEnd = val.length; if (node.selectedOptions) x.kids[k].selectedOptions = node.selectedOptions; }
            }));
            fireAll('input', node); fireAll('change', node);
          }
        } else if (st.chip) {
          const nodes = parseTree(curHtml), f = String(st.chip[0]), v = String(st.chip[1]);
          const inField = x => { for (let p = x.parent; p; p = p.parent) if (p.attrs['data-field'] === f || p.attrs['data-chips'] === f) return true; return false; };
          const n = nodes.find(x => x.tag === 'button' && x.attrs['data-v'] === v && inField(x));
          hit = n ? n.attrs : null; if (n) clickOn(makeNode(n));
        } else if (st.kbd) {
          const pg = pageEl();
          if (st.kbd === 'open') {
            const inp = el('input'); inp.getAttribute = k => (k === 'type' ? 'text' : null); inp.type = 'text';
            all.filter(x => x.tagName === 'SECTION').forEach(x => { x.contains = y => y === inp; });
            global.document.activeElement = inp; global.visualViewport.height = 400;
            (docH.focusin || []).forEach(f => f({ type: 'focusin', target: inp })); vvH.forEach(f => f({ type: 'resize' }));
          } else {
            global.document.activeElement = null; global.visualViewport.height = 800;
            (docH.focusout || []).forEach(f => f({ type: 'focusout', target: null })); vvH.forEach(f => f({ type: 'resize' }));
          }
          hit = pg ? 'kbd' : null;
        } else {'''


def _errs_js():
    return r'''
function errsOf(html) {
  const r = {};
  parseTree(html).forEach(n => { if (n.attrs['data-err'] && !('hidden' in n.attrs) && n.text.trim()) r[n.attrs['data-err']] = n.text.replace(/\s+/g, ' ').trim(); });
  const strip = s => String(s || '').replace(/<[^>]*>/g, ' ').replace(/\s+/g, ' ').trim();
  const walk = x => Object.keys(x.kids || {}).forEach(k => {
    const m = /^\[data-err="([^"]+)"\]$/.exec(k), kid = x.kids[k];
    if (m && !kid.hidden && strip(kid.innerHTML || kid.textContent)) r[m[1]] = strip(kid.innerHTML || kid.textContent);
    walk(kid);
  });
  const pg = pageEl(); if (pg) walk(pg);
  return r;
}
function barState() {
  const pg = pageEl(), b = pg && pg.kids['.actionbar[data-chrome]'];
  return b ? { hidden: !!b.hidden } : null;
}
'''


def _build_driver():
    d = n2.DRIVER
    reps = [
        # closest()/matches() của nút giả hiểu thêm bộ chọn con cháu "A B" (v2: closest('[data-chips] button')).
        ("const sel = (m, s) => String(s).split(',').some(one => matchesSimple(m.tag, m.attrs, one));",
         "const sel = (m, s) => String(s).split(',').some(one => { const ps = one.trim().split(/\\s+/);"
         " if (ps.length === 1) return matchesSimple(m.tag, m.attrs, ps[0]);"
         " if (!matchesSimple(m.tag, m.attrs, ps[ps.length - 1])) return false;"
         " let q = ps.length - 2; for (let p = m.parent; p && q >= 0; p = p.parent) if (matchesSimple(p.tag, p.attrs, ps[q])) q--; return q < 0; });"),
        ("global.window = global;", "global.window = global;\n" + JS_EXTRA + _errs_js()),
        ("  n._node = node;", "  n._node = node; node._n = n;"),
        # Phần tử chỉ được đặt textContent (câu trạng thái, bộ đếm) cũng hiện trong HTML dump như trình duyệt.
        ("  let s = e.innerHTML || '';",
         "  let s = e.innerHTML || (e.textContent != null && e.textContent !== '' ? String(e.textContent).replace(/</g, '&lt;') : '');"),
        ("const out = { urls: [],", "const out = { confirms: [], closing: [], urls: [],"),
        ("  confirm: (m, cb) => cb(true), query: () => ({}),",
         "  confirm: (m, cb) => { out.confirms.push(String(m)); cb(confirmAnswer); }, setClosingConfirm: v => { out.closing.push(!!v); },"
         " query: () => qsOf(a.path),"),
        ("documentElement: docEl, addEventListener: noop,",
         "documentElement: docEl, addEventListener: (t, f) => { (docH[t] = docH[t] || []).push(f); },"),
        ("value: '', className: '', type: '', files: [],",
         "value: '', className: '', type: '', files: [], selectedOptions: [], options: [], dispatchEvent: ev => { fireAll(ev && ev.type, e); return true; },"),
        # Bộ chọn chỉ-thuộc-tính ("[data-x]") mà HTML của phần tử chưa có thì trả null như trình duyệt (v2 hỏi
        # ctx.el.querySelector('[data-paste-text]') trước khi chèn ô Dán tin khách).
        ("querySelector: s => { if (!kids[s]) { kids[s] = el(); kids[s].parentNode = e; } return kids[s]; },",
         r"querySelector: s => { if (/^\[[\w-]+(?:=[^\]]*)?\]$/.test(String(s)) && !kids[s] && dump(e).indexOf(String(s).slice(1).split(/[=\]]/)[0]) < 0) return null;"
         " if (!kids[s]) { kids[s] = el(); kids[s].parentNode = e; kids[s]._kidSel = String(s); decorateKid(kids[s], s); } return kids[s]; },"),
        # Phần tử con lấy qua querySelector chỉ nhận click/input khi phần tử bấm nằm trong nó (trình duyệt thật): nếu không,
        # nút "Đọc tin" của v2 chạy lại ở mọi lần bấm chip và ghi đè giá trị.
        ("    if (all[i].tagName === 'BUTTON' || all[i].tagName === 'A') continue;\n    const hs = (all[i]._h.click || []).slice();",
         "    if (all[i].tagName === 'BUTTON' || all[i].tagName === 'A') continue;\n"
         "    if (all[i]._kidSel && !kidHas(all[i], node)) continue;\n    const hs = (all[i]._h.click || []).slice();"),
        ("  else body = (a.replies || {})[p] || EMPTY[p] || (method === 'GET' ? {} : { ok: true });",
         "  else {\n"
         "    const R = a.replies || {}, key = (method + ' ' + p) in R ? method + ' ' + p : (p in R ? p : null);\n"
         "    let rep = key ? R[key] : undefined;\n"
         "    if (Array.isArray(rep)) { const i = Math.min(seqIdx[key] || 0, rep.length - 1); seqIdx[key] = (seqIdx[key] || 0) + 1; rep = rep[i]; }\n"
         "    if (rep && rep.__network) return Promise.reject(new TypeError('Failed to fetch'));\n"
         "    if (rep && rep.__delay) return new Promise(noop);\n"
         "    if (rep && rep.__status) { status = rep.__status; body = rep.__body || { error: 'not_found' }; }\n"
         "    else body = rep !== undefined ? rep : (EMPTY[p] || (method === 'GET' ? {} : { ok: true }));\n"
         "  }"),
        ("init && init.body ? String(init.body) : null]);",
         "init && init.body ? String(init.body) : null, (init && init.headers && init.headers['Idempotency-Key']) || null]);"),
        ("const hs = (all[i]._h.click || []).slice();",
         "const hs = (all[i]._h.click || []).slice(); if (typeof all[i].onclick === 'function') hs.push(all[i].onclick);"),
        ("        } else {\n          const n = findTarget(curHtml, st.click);", STEPS_EXTRA + "\n          const n = findTarget(curHtml, st.click);"),
        ("toasts: toasts() });",
         "toasts: toasts(), confirms: out.confirms.slice(), closing: out.closing.slice(), errs: errsOf(curHtml), bar: barState() });"),
        ("      out.buttons = specSummary(lastSpec);",
         "      out.errs0 = errsOf(out.html); out.bar0 = barState();\n      out.buttons = specSummary(lastSpec);"),
    ]
    for old, new in reps:
        assert d.count(old) == 1, old
        d = d.replace(old, new)
    return d


DRIVER = _build_driver()
_seq = itertools.count()


_CACHE = {}


def _spec(scripts, path, mode="data", replies=None, steps=(), confirm=True):
    return {"scripts": scripts, "path": path, "mode": mode, "replies": replies or {}, "empty": EMPTY,
            "prefs": {}, "steps": list(steps), "confirm": confirm}


def _key(spec):
    return json.dumps(spec, sort_keys=True, ensure_ascii=False)


def _exec(tmp_path, spec):
    arg = Path(tmp_path) / ("v3n4a_%d.json" % next(_seq))
    arg.write_text(json.dumps(spec, ensure_ascii=False), encoding="utf-8")
    done = subprocess.run(["node", "-e", DRIVER, str(arg)], capture_output=True, text=True, encoding="utf-8", timeout=30)
    try:
        return json.loads(done.stdout.strip().splitlines()[-1])
    except (ValueError, IndexError):
        return {"error": "node driver không in JSON: " + (done.stderr or done.stdout)[-3000:]}


def run(tmp_path, scripts, path, **kw):
    """Một lần chạy node; kết quả đã chạy sẵn (fixture `warm`, chạy song song) thì lấy lại, không chạy lần hai."""
    spec = _spec(scripts, path, **kw)
    key = _key(spec)
    res = _CACHE.get(key)
    if res is None:
        res = _CACHE[key] = _exec(tmp_path, spec)
    assert not res.get("error"), "lỗi khi chạy trang: " + res["error"][:3000]
    return res


def prefetch(tmp_path, calls, workers=8):
    """Chạy trước nhiều lần node song song (mỗi lần một tiến trình độc lập) cho cả tệp chạy dưới 30 giây."""
    from concurrent.futures import ThreadPoolExecutor
    todo = {}
    for scripts, path, kw in calls:
        spec = _spec(scripts, path, **kw)
        k = _key(spec)
        if k not in _CACHE:
            todo[k] = spec
    with ThreadPoolExecutor(max_workers=workers) as ex:
        for k, res in zip(todo, ex.map(lambda s: _exec(tmp_path, s), todo.values())):
            _CACHE[k] = res


def v3_scripts():
    n1._need(*N4A_FILES)
    return (n1._v2(*n1.V2_BASE) + [str(V3 / x) for x in ("theme.js", "ui3.js") + N4A_FILES]
            + n1._v2("pages-forms.js", "pages-tools.js"))


def v2_scripts():
    return n1._v2(*n1.V2_BASE, "pages-forms.js", "pages-tools.js")


def v3(tmp_path, path, **kw):
    r = run(tmp_path, v3_scripts(), path, **kw)
    assert "v3-page" in r["html"], path + ": màn không do v3 dựng (không thấy khung v3-page; route rơi về v2?)"
    return r


def v2(tmp_path, path, **kw):
    return run(tmp_path, v2_scripts(), path, **kw)


def writes(r):
    """Lệnh ghi theo thứ tự: (method, đường dẫn không query, thân JSON, Idempotency-Key)."""
    out = []
    for u in r["urls"]:
        if u[0] != "GET":
            out.append((u[0], u[1].split("?")[0], json.loads(u[2]) if u[2] else None, u[3] if len(u) > 3 else None))
    return out


def writes_to(r, method, path):
    return [w for w in writes(r) if w[0] == method and w[1] == path]


def last(r):
    """HTML sau bước cuối (r["html"] là HTML lúc mở màn)."""
    return r["afters"][-1]["html"] if r.get("afters") else r["html"]


def gets(r, prefix):
    return [u[1] for u in r["urls"] if u[0] == "GET" and u[1].startswith(prefix)]


def html_buttons(html):
    return [n.text for n in tree(html).nodes if n.tag == "button" or n.attrs.get("role") == "button"]


def assert_no_draft_or_cancel(spec, html, where):
    names = [b["text"] for b in spec.values()] + html_buttons(html)
    bad = [t for t in names if re.search(r"Lưu nháp|^\s*Hu[ỷy]\s*$", t)]
    assert not bad, where + ": không được có nút Lưu nháp / Huỷ (Khanh 23/11): %s" % bad


def vn_day(delta=0):
    return (datetime.now(timezone(timedelta(hours=7))) + timedelta(days=delta)).strftime("%Y-%m-%d")


# --------------------------------------------------------------------------
# Dữ liệu giả theo hình máy chủ (webapp/api_clients_deals.py, api.py) và v2
# --------------------------------------------------------------------------
CODES = {"/api/listing-codes": {"fields": {
    "property_type": {"apartment": {"vi": "Căn hộ"}, "house": {"vi": "Nhà phố"}},
    "lease_type": {"long_term": {"vi": "Dài hạn"}}, "amenities": {"pool": {"vi": "Hồ bơi"}}, "view": {"sea": {"vi": "Biển"}}}}}
AREA = {"/api/area-options": {"districts": ["Sơn Trà", "Ngũ Hành Sơn"], "wards": [{"name": "An Hải Bắc", "districts": ["Sơn Trà"]}]}}
CLIENTS = {"/api/clients": {"clients": [{"id": "c1", "name": "Chị Lan", "phone": "0905111222"},
                                        {"id": "c2", "name": "Anh Minh", "phone": ""}]}}
CLIENT = {"id": "c1", "name": "Chị Lan", "phone": "0905111222", "budget_min": None, "budget_max": 18_000_000,
          "accepted_bedrooms": [2], "district": "Ngũ Hành Sơn", "ward": "", "property_type": "apartment",
          "move_in_date": "2026-12-01", "pets": "", "lease_months": 12, "urgency": "normal", "status": "searching",
          "status_vi": "Đang tìm", "closed": False, "notes_list": ["Khách thích tầng cao"],
          "statuses": [{"status": "searching", "label": "Đang tìm"}, {"status": "viewing", "label": "Đang đi xem"}]}
LISTING = {"/api/listing/L1": {"id": "L1", "title_plain": "2PN Hoàng Sa", "bedrooms": 2, "district": "Sơn Trà",
                               "price_vnd": 17_500_000, "status": "submitted"}}
PROFILE = {"/api/profile": {"name": "Kevin Do", "phone": "0905123123", "zalo": "", "facebook": "", "pronoun": "anh",
                            "tier": "pro", "stats": {}}}
TEMPLATES = {"/api/templates": {"items": [
    {"key": "t5", "name": "Nhắc xem", "title": "Nhắc xem", "content": "Chào {client_name}", "builtin": False},
    {"key": "b1", "name": "Gửi căn", "title": "Gửi căn", "content": "Gửi {client_name}", "builtin": True}]}}
EMPTY = {}
for _p in (n2.EMPTY, n1.EMPTY_REPLIES, CODES, AREA, {"/api/clients": {"clients": []}}):
    EMPTY.update(_p)


def client_reply(**over):
    return {"/api/client/c1": dict(CLIENT, **over)}


def merged(*parts):
    out = {}
    for p in parts:
        out.update(p)
    return out


R4 = merged(CODES, AREA, {"POST /api/clients": {"id": "c9", "client": {"id": "c9", "name": "Chị Lan"}}})
R5 = merged(CODES, AREA, client_reply(), {"PUT /api/client/c1": {"updated": ["phone"], "client": {"name": "Chị Lan"}}})
R6 = merged(CLIENTS, LISTING, client_reply(), {"POST /api/viewings": {"id": "v1"}})
R7 = merged(CLIENTS, LISTING, client_reply(), {"POST /api/deals": {"id": "d1", "commission_vnd": 14_000_000}})
R8 = merged(PROFILE, {"PUT /api/profile": {"ok": True}})
R9 = merged(TEMPLATES, {"POST /api/templates": {"item": {"key": "t9", "title": "Nhắc lịch"}},
                        "PUT /api/template/t5": {"item": {"key": "t5", "title": "Nhắc xem"}}})
F6_PATH = "/viewings/new?client_id=c1&listing_id=L1"
F7_PATH = "/deals/new?client_id=c1"

# Chữ nút chính v3 (đặc tả N4 + quyết định Khanh). F7: dữ liệu giữ y v2 (hoa hồng + ngày chốt) nên chữ v2.
MAIN = {"F4": "Lưu khách", "F5": "Lưu thay đổi", "F6": "Đặt lịch xem", "F7": "Lưu giao dịch", "F8": "Lưu hồ sơ",
        "F9n": "Lưu mẫu", "F9e": "Lưu mẫu"}
# (đường dẫn, trả lời, bước điền hợp lệ, lệnh ghi, form sửa?)
FORMS = {
    "F4": ("/clients/new", R4, [{"type": ["name", "Chị Lan"]}], ("POST", "/api/clients"), False),
    "F5": ("/clients/c1/edit", R5, [{"type": ["phone", "0905999888"]}], ("PUT", "/api/client/c1"), True),
    "F6": (F6_PATH, R6, [{"type": ["date", vn_day(1)]}, {"type": ["time", "15:30"]}], ("POST", "/api/viewings"), False),
    "F7": (F7_PATH, R7, [{"type": ["commission_amount", "14tr"]}], ("POST", "/api/deals"), False),
    "F8": ("/profile/edit", R8, [{"type": ["facebook", "facebook.com/kevin"]}], ("PUT", "/api/profile"), True),
    "F9n": ("/tools/templates/new", R9, [{"type": ["name", "Nhắc lịch"]}, {"type": ["content", "Chào {client_name}"]}],
            ("POST", "/api/templates"), False),
    "F9e": ("/tools/templates/t5/edit", R9, [{"type": ["content", "Chào {client_name}, hẹn {time}"]}],
            ("PUT", "/api/template/t5"), True),
}
IDS = list(FORMS)
PRESS = {"press": "main"}
BACK = {"press": "back"}


def with_reply(replies, key, value):
    out = dict(replies)
    out[key] = value
    return out


# ==========================================================================
# 0. Bộ chạy trên v2 thật (xanh từ đầu)
# ==========================================================================
@needs_node
def test_harness_v2_client_new_payload_paste_and_done(tmp_path):
    parse = {"fields": {"name": "Chị Hoa", "phone": "0905777888",
                        "requirements": {"max_price": 12_000_000, "accepted_bedrooms": [2], "district": "Sơn Trà"}}}
    steps = [{"type": ["@[data-paste-text]", "Chị Hoa 0905777888 cần 2PN Sơn Trà 12tr"]}, {"click": "text:Đọc tin"},
             {"type": ["pets", "1 mèo"]}, {"chip": ["accepted_bedrooms", "3"]}, PRESS]
    r = v2(tmp_path, "/clients/new", replies=dict(R4, **{"POST /api/clients/parse": parse}), steps=steps)
    assert writes_to(r, "POST", "/api/clients/parse")[0][2] == {"kind": "client", "text": "Chị Hoa 0905777888 cần 2PN Sơn Trà 12tr"}
    body = writes_to(r, "POST", "/api/clients")[0][2]
    assert body["name"] == "Chị Hoa" and body["phone"] == "0905777888" and body["pets"] == "1 mèo"
    assert body["accepted_bedrooms"] == [2, 3] and str(body["budget_max"]) == "12000000" and body["urgency"] == "normal"
    assert n2.bottom(r["buttons"]) == ("Xem khách", "Thêm khách khác") and "Đã lưu khách" in text_of(last(r))
    assert r["afters"][2]["closing"][-1] is True and r["closing"][-1] is False


@needs_node
def test_harness_v2_client_new_name_required_and_dirty_back(tmp_path):
    r = v2(tmp_path, "/clients/new", replies=R4, steps=[PRESS, {"type": ["phone", "0905"]}, BACK], confirm=False)
    p, t, b = r["afters"]
    assert p["errs"].get("name") == "Bắt buộc nhập" and not writes(p) and "Còn 1 ô chưa điền" in text_of(p["html"])
    assert "error" in p["haptics"] and t["closing"][-1] is True and b["confirms"] == [DISCARD]
    assert r["buttons0"]["main"]["text"] == "Lưu khách" and "secondary" not in r["buttons0"]


@needs_node
def test_harness_v2_client_duplicate_resend_same_key(tmp_path):
    dup = {"__status": 409, "__body": {"error": "duplicate_client", "error_vi": "Có khách trùng số.",
                                        "candidates": [{"id": "c1", "name": "Chị Lan", "phone": "0905111222"}]}}
    rep = with_reply(R4, "POST /api/clients", [dup, {"id": "c9", "client": {"name": "Chị Lan"}}])
    r = v2(tmp_path, "/clients/new", replies=rep, steps=[{"type": ["name", "Chị Lan"]}, PRESS, {"click": "text:Vẫn tạo"}])
    first, second = writes_to(r, "POST", "/api/clients")
    assert "Có thể trùng khách" in text_of(r["afters"][1]["html"]) and go_nodes(r["afters"][1]["html"], "/clients/c1")
    assert second[2] == dict(first[2], duplicate_action="new") and second[3] == first[3] and first[3]


@needs_node
def test_harness_v2_client_edit_sends_changed_only(tmp_path):
    r = v2(tmp_path, "/clients/c1/edit", replies=R5, steps=[{"type": ["phone", "0905999888"]}, PRESS])
    assert r["buttons0"]["main"] == {"text": "Lưu thay đổi", "disabled": True}
    assert r["afters"][0]["buttons"]["main"]["disabled"] is False
    assert [w[2] for w in writes_to(r, "PUT", "/api/client/c1")] == [{"fields": {"phone": "0905999888"}}]
    assert "Đã cập nhật 1 mục" in text_of(last(r)) and r["buttons"]["main"]["text"] == "Xong"


@needs_node
def test_harness_v2_viewing_prefill_payload_and_done(tmp_path):
    day = vn_day(1)
    rep = with_reply(R6, "POST /api/viewings", {"id": "v1", "warning_vi": "Trùng giờ với lịch của Anh Minh."})
    r = v2(tmp_path, F6_PATH, replies=rep, steps=[{"type": ["date", day]}, {"type": ["time", "15:30"]},
                                                 {"type": ["notes", "Mang chìa khoá"]}, PRESS])
    assert gets(r, "/api/client/c1") and gets(r, "/api/listing/L1")
    assert writes_to(r, "POST", "/api/viewings")[0][2] == {"date": day, "time": "15:30", "client_id": "c1",
                                                          "listing_ids": ["L1"], "notes": "Mang chìa khoá"}
    assert n2.bottom(r["buttons"]) == ("Xem lịch xem", "Đặt lịch khác")
    assert "Đã đặt lịch xem" in text_of(last(r)) and "Trùng giờ với lịch của Anh Minh." in text_of(last(r))


@needs_node
def test_harness_v2_viewing_required_and_client_match(tmp_path):
    r = v2(tmp_path, "/viewings/new", replies=R6, steps=[PRESS])
    assert set(r["afters"][0]["errs"]) >= {"client_id", "date", "time"} and not writes(r)
    match = {"__status": 409, "__body": {"error": "client_match", "error_vi": "Có hồ sơ trùng tên.",
                                          "candidates": [{"id": "c1", "name": "Chị Lan", "phone": "0905111222"}]}}
    rep = with_reply(R6, "POST /api/viewings", [match, {"id": "v1"}])
    day = vn_day(2)
    m = v2(tmp_path, "/viewings/new", replies=rep, steps=[{"type": ["client_name", "Lan"]}, {"type": ["date", day]},
                                                         {"type": ["time", "09:00"]}, PRESS, {"click": '@[data-cm-pick="c1"]'}])
    first, second = [w[2] for w in writes_to(m, "POST", "/api/viewings")]
    assert first == {"date": day, "time": "09:00", "client_name": "Lan"}
    assert second == {"date": day, "time": "09:00", "client_id": "c1"}


@needs_node
def test_harness_v2_deal_money_today_and_future_date_reason(tmp_path):
    r = v2(tmp_path, F7_PATH, replies=R7, steps=[PRESS, {"type": ["commission_amount", "14tr"]}, PRESS])
    assert r["afters"][0]["errs"].get("commission_amount") == "Bắt buộc nhập"
    # v2 thật: tiền gửi dạng chuỗi số (F.moneyParse().value); load() điền sẵn khách ghi đè values nên ô Ngày chốt trống
    # và không gửi closed_date (máy chủ lấy giờ ghi nhận). v3 được gửi thêm closed_date = hôm nay (VN), xem test F7.
    assert writes_to(r, "POST", "/api/deals")[0][2] == {"commission_amount": "14000000", "client_id": "c1"}
    assert n2.bottom(r["buttons"]) == ("Xem hoa hồng", "Ghi khoản khác") and "Đã ghi hoa hồng" in text_of(last(r))
    far = {"__status": 400, "__body": {"error": "bad_field", "field": "closed_at", "reason": "too_far"}}
    f = v2(tmp_path, F7_PATH, replies=with_reply(R7, "POST /api/deals", far),
           steps=[{"type": ["commission_amount", "14tr"]}, PRESS])
    assert f["afters"][-1]["errs"].get("closed_date") == "Ngày chốt không được ở tương lai."


@needs_node
def test_harness_v2_profile_one_put_per_field_and_error_vi(tmp_path):
    bad = {"__status": 400, "__body": {"error": "bad_field", "field": "zalo", "reason": "bad_phone",
                                        "error_vi": "Số Zalo chưa đúng, anh xem lại giúp em."}}
    rep = with_reply(R8, "PUT /api/profile", [{"ok": True}, bad])
    r = v2(tmp_path, "/profile/edit", replies=rep, steps=[{"type": ["name", "Kevin Đỗ"]}, {"type": ["zalo", "12"]}, PRESS])
    assert r["buttons0"]["main"] == {"text": "Lưu hồ sơ", "disabled": True}
    assert [w[2] for w in writes_to(r, "PUT", "/api/profile")] == [{"fields": {"name": "Kevin Đỗ"}}, {"fields": {"zalo": "12"}}]
    assert r["afters"][-1]["errs"].get("zalo") == "Số Zalo chưa đúng, anh xem lại giúp em."


@needs_node
def test_harness_v2_template_insert_payload_and_errors(tmp_path):
    steps = [{"type": ["name", "Nhắc lịch"]}, {"type": ["content", "Chào "]}, {"click": '@[data-ins="{client_name}"]'}, PRESS]
    r = v2(tmp_path, "/tools/templates/new", replies=R9, steps=steps)
    assert writes_to(r, "POST", "/api/templates")[0][2] == {"name": "Nhắc lịch", "content": "Chào {client_name}"}
    assert "/tools/templates/t9" in r["pushes"] and "Đã lưu mẫu" in r["afters"][-1]["toasts"]
    lim = {"__status": 409, "__body": {"error": "limit_reached", "error_vi": "Đã đủ 20 mẫu riêng."}}
    x = v2(tmp_path, "/tools/templates/new", replies=with_reply(R9, "POST /api/templates", lim),
           steps=[{"type": ["name", "A"]}, {"type": ["content", "Chào {khach}"]}, PRESS])
    assert "Chỗ cần điền lạ: {khach}" in text_of(x["afters"][1]["html"]) and "Đã đủ số mẫu riêng" in text_of(last(x))
    e = v2(tmp_path, "/tools/templates/t5/edit", replies=R9, steps=[{"type": ["content", "Chào {client_name}!"]}, PRESS])
    assert [w[2] for w in writes_to(e, "PUT", "/api/template/t5")] == [{"content": "Chào {client_name}!"}]
    b = v2(tmp_path, "/tools/templates/b1/edit", replies=R9)
    # v2 thật: mẫu có sẵn (builtin) -> 404 -> khung notFound 'templates' thay câu "Mẫu này không còn nữa.".
    assert "Không tìm thấy mẫu này" in text_of(b["html"]) and b["buttons"] == {}


@needs_node
def test_harness_v2_keyboard_hides_bottom_bar_and_blur_shows_it(tmp_path):
    r = v2(tmp_path, "/clients/new", replies=R4, steps=[{"kbd": "open"}, {"kbd": "close"}])
    assert r["bar0"] == {"hidden": False}
    assert r["afters"][0]["bar"] == {"hidden": True} and r["afters"][1]["bar"] == {"hidden": False}


@needs_node
def test_harness_v2_network_on_save_keeps_values_and_resend_same_body(tmp_path):
    rep = with_reply(R4, "POST /api/clients", [{"__network": True}, {"id": "c9", "client": {"name": "Chị Lan"}}])
    r = v2(tmp_path, "/clients/new", replies=rep, steps=[{"type": ["name", "Chị Lan"]}, PRESS, PRESS])
    a = r["afters"][1]
    assert "Chưa lưu được" in text_of(a["html"]) and 'role="alert"' in a["html"] and a["buttons"]["main"]["disabled"] is False
    first, second = writes_to(r, "POST", "/api/clients")
    assert first[2] == second[2] and "Đã lưu khách" in text_of(last(r))


# ==========================================================================
# 1. Tệp, thứ tự nạp, cổng tĩnh, route (đỏ tới khi có tệp v3)
# ==========================================================================
def _src(name):
    return (V3 / name).read_text(encoding="utf-8")


def test_n4a_files_exist():
    n1._need(*N4A_FILES)


def test_index_loads_n4a_before_v2_pages_and_broker_only():
    index, srcs = n1._index_scripts()
    first_v2_page = min(i for i, s in enumerate(srcs) if re.match(r"/static/v2/pages-[\w-]+\.js$", s))
    for name in N4A_FILES:
        assert "/static/v3/" + name in srcs, "index.html v3 chưa nạp /static/v3/" + name
        at = srcs.index("/static/v3/" + name)
        assert srcs.index("/static/v2/forms.js") < at < first_v2_page, name + " phải nạp sau forms.js v2, TRƯỚC mọi pages-*.js v2"
    assert srcs.index("/static/v3/forms3.js") < min(srcs.index("/static/v3/" + n) for n in N4A_PAGES), "forms3.js nạp trước trang form"
    # V3CUT 27/11: v3 bỏ nạp v2/pages-tools.js (mọi route đã có bản v3, /tools chuyển /listings; tests/test_v3_cutover_step0.py kiểm)
    for keep in ("pages-forms.js", "pages-more.js", "pages-lists.js"):
        assert "/static/v2/" + keep in srcs, keep + " v2 phải vẫn nạp (F1-F3, F.noteSheet, màn N5)"
    only = re.search(r"BROKER_ONLY\s*=\s*\[([^\]]*)\]", index)
    assert only and all("'%s'" % n[:-3] in only.group(1) for n in N4A_FILES), "BROKER_ONLY thiếu tệp N4 lượt A"


def test_static_gate_on_n4a_sources():
    n1._need(*N4A_FILES)
    found = {}
    for name in N4A_FILES + ("v3.css", "ui3.js"):
        src = _src(name)
        bad = n1._v3_gate_violations(name, src)
        if name.endswith(".js"):
            if re.search(r"""href=\\?["']\s*/""", src):
                bad.append("href cứng (phải qua U3.href / PF.href)")
            if re.search(r"\bfetch\b|XMLHttpRequest|sendBeacon", src):
                bad.append("gọi mạng ngoài TrueNestAPI")
            if re.search(r"""["'`]/api/""", src):
                bad.append("đường dẫn /api/ tự viết (API chỉ qua api2.js)")
            if re.search(r"(?<![\w.-])location\b|\bhistory\.", src):
                bad.append("location/history (chỉ lớp bọc nền tảng)")
        found[name] = bad
    assert not {k: v for k, v in found.items() if v}, found


def test_n4a_sources_do_not_reassign_shared_v2_objects():
    n1._need(*N4A_FILES)
    shared_forms = r"(?:window\.)?TrueNestForms\s*(?:\.\s*\w+|\[[^\]]+\])?\s*=(?!=)"
    found = {n: n1._overrides(_src(n)) + re.findall(shared_forms, _src(n)) for n in N4A_FILES}
    assert not {k: v for k, v in found.items() if v}, found


def test_n4a_sources_have_no_draft_or_cancel_button_text():
    n1._need(*N4A_FILES)
    found = {n: re.findall(r"Lưu nháp|['\">]\s*Hu[ỷy]\s*['\"<]", _src(n)) for n in N4A_FILES}
    assert not {k: v for k, v in found.items() if v}, "Khanh 23/11: bỏ Lưu nháp, không thêm Huỷ: %s" % found


def test_n4a_money_rules_reuse_v2_forms():
    """Luật tiền không viết lại: dùng TrueNestForms.moneyParse / moneyCommit của v2."""
    n1._need(*N4A_FILES)
    src = "".join(_src(n) for n in N4A_FILES)
    assert re.search(r"moneyParse", src) and re.search(r"moneyCommit|moneyFormatInput", src)
    assert not re.search(r"function\s+money(?:Parse|Read|Number)\b", src), "không viết lại hàm đọc tiền"


@needs_node
def test_v3_registers_n4a_routes_only(tmp_path):
    r = run(tmp_path, v3_scripts(), None)
    by = {}
    for f, p in r["routes"]:
        by.setdefault(f, set()).add(p)
    for f, want in N4A_ROUTES.items():
        assert want <= by.get(f, set()), (f, sorted(by.get(f, set())))
    mine = set().union(*[by.get(f, set()) for f in N4A_ROUTES])
    assert not mine & NOT_N4A, "route ngoài N4 lượt A: %s" % sorted(mine & NOT_N4A)
    assert not by.get("forms3.js@v3"), "forms3.js là lớp chung, không đăng ký route"


ROUTE_PAGES = [(FORMS[k][0], FORMS[k][1]) for k in IDS]


@needs_node
@pytest.mark.parametrize("page,replies", ROUTE_PAGES, ids=IDS)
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
    assert all(str(V3 / n) in scripts for n in N4A_FILES), "index.html chưa nạp tệp N4 lượt A"
    r = run(tmp_path, scripts, page, replies=replies)
    assert "v3-page" in r["html"], page + " vẫn do v2 dựng (không thấy khung v3-page)"


# ==========================================================================
# 2. Luật chung mọi form, đối chiếu với v2 thật
# ==========================================================================
def field(html, name):
    ns = [n for n in tree(html).nodes if n.tag in ("input", "select", "textarea") and n.attrs.get("name") == name]
    return ns[0] if ns else None


def chip_group(html, name):
    gs = [n for n in tree(html).nodes if n.attrs.get("data-field") == name or n.attrs.get("data-chips") == name]
    return {b.attrs.get("data-v") for b in gs[0].walk() if b.tag == "button"} if gs else None


def banner_count(html):
    m = re.search(r"Còn (\d+) (?:chỗ cần điền|ô chưa điền)", text_of(html))
    return int(m.group(1)) if m else None


def bodies(r, f):
    method, path = FORMS[f][3]
    return [w[2] for w in writes_to(r, method, path)]


@pytest.fixture(scope="module")
def warm(tmp_path_factory):
    """Chạy song song mọi kịch bản của các test dạng bảng (v2 luôn; v3 khi đủ tệp)."""
    tmp = tmp_path_factory.mktemp("v3n4a_warm")
    have_v3 = all((V3 / n).is_file() for n in N4A_FILES)
    v3s, v2s = (v3_scripts() if have_v3 else None), v2_scripts()
    calls = []

    def both(path, **kw):
        calls.append((v2s, path, kw))
        if v3s:
            calls.append((v3s, path, kw))

    def only3(path, **kw):
        if v3s:
            calls.append((v3s, path, kw))

    for f in IDS:
        path, rep, fill, (method, api), _ = FORMS[f]
        only3(path, replies=rep, steps=fill + [BACK], confirm=False)
        both(path, replies=rep, steps=fill + [PRESS])
        both(path, replies=with_reply(rep, method + " " + api, {"__status": 400, "__body": BAD[f]}), steps=fill + [PRESS])
        rp, rr, rs = REQUIRED[f]
        both(rp, replies=rr, steps=rs)
    for f in ("F4", "F5"):
        only3(FORMS[f][0], replies=FORMS[f][1], steps=[BACK])
    for f in KBD_FORMS:
        only3(FORMS[f][0], replies=FORMS[f][1], steps=FORMS[f][2] + [{"kbd": "open"}, {"kbd": "close"}])
    for f in LOADING_FORMS:
        for mode in ("delay", "network", "401"):
            only3(FORMS[f][0], replies=FORMS[f][1], mode=mode)
    for f in SAVE_FORMS:
        path, rep, fill, (method, api), _ = FORMS[f]
        ok = rep.get(method + " " + api, {"ok": True})
        only3(path, replies=with_reply(rep, method + " " + api, [{"__network": True}, ok]), steps=fill + [PRESS, PRESS])
    for f in SESSION_FORMS:
        path, rep, fill, (method, api), _ = FORMS[f]
        only3(path, replies=with_reply(rep, method + " " + api, {"__status": 401, "__body": {"error": "unauthorized"}}),
              steps=fill + [PRESS])
    prefetch(tmp, calls)
    return True


def norm_deal(b):
    """F7: v2 không gửi closed_date khi khách điền sẵn (load() ghi đè values); v3 được gửi hôm nay (VN) theo đặc tả."""
    b = dict(b)
    if b.get("closed_date") == vn_day(0):
        b.pop("closed_date")
    return b


@needs_node
@pytest.mark.parametrize("f", IDS)
def test_bottom_button_text_one_main_no_draft_no_cancel(tmp_path, warm, f):
    path, rep, fill, _, edit = FORMS[f]
    r = v3(tmp_path, path, replies=rep, steps=fill + [BACK], confirm=False)
    b0 = r["buttons0"]
    assert b0.get("main", {}).get("text") == MAIN[f], "nút chính %s: %s" % (f, b0)
    assert "tertiary" not in b0, "tối đa 1 chính + 1 phụ"
    assert_no_draft_or_cancel(b0, r["html"], f)
    if edit or f == "F9n":
        assert b0["main"]["disabled"] is True, f + ": chưa đổi gì thì nút chính tắt (requireChange như v2)"
        assert r["afters"][-2]["buttons"]["main"]["disabled"] is False, f + ": đổi một ô thì nút chính bật"
    assert_v3_links(r["html"], f)
    assert not FAB.search(r["html"])


@needs_node
@pytest.mark.parametrize("f", IDS)
def test_valid_fill_sends_same_write_as_v2(tmp_path, warm, f):
    path, rep, fill, _, _ = FORMS[f]
    r3 = v3(tmp_path, path, replies=rep, steps=fill + [PRESS])
    r2 = v2(tmp_path, path, replies=rep, steps=fill + [PRESS])
    b2, b3 = bodies(r2, f), bodies(r3, f)
    assert b2, "bộ chạy: v2 phải gửi lệnh ghi"
    if f == "F7":
        b3 = [norm_deal(b) for b in b3]
    assert b3 == b2, "%s: lệnh ghi khác v2\nv3=%s\nv2=%s" % (f, b3, b2)
    keys = [w[3] for w in writes(r3) if w[0] == "POST"]
    assert all(keys), f + ": lệnh POST phải mang Idempotency-Key (API.newKey) như v2"


@needs_node
@pytest.mark.parametrize("f", IDS)
def test_dirty_sets_closing_confirm_and_back_asks(tmp_path, warm, f):
    path, rep, fill, _, edit = FORMS[f]
    r = v3(tmp_path, path, replies=rep, steps=fill + [BACK], confirm=False)
    typed, back = r["afters"][-2], r["afters"][-1]
    assert typed["closing"] and typed["closing"][-1] is True, f + ": đổi ô phải gọi PF.setClosingConfirm(true)"
    assert back["confirms"] == [DISCARD], f + ": Quay lại khi có thay đổi phải hỏi showConfirm: %s" % back["confirms"]
    assert "v3-page" in back["html"] and field(back["html"], fill[-1]["type"][0]) is not None, f + ": trả lời Không thì ở lại form"
    if f in ("F4", "F5"):
        clean = v3(tmp_path, path, replies=rep, steps=[BACK])
        assert clean["afters"][0]["confirms"] == [], f + ": chưa đổi gì thì Quay lại không hỏi"
    if edit:
        assert DIRTY_LINE not in text_of(r["html"]), f + ": dòng cảnh báo chỉ hiện khi có thay đổi"
        assert DIRTY_LINE in text_of(typed["html"]), f + ": form sửa thiếu dòng '%s' (mẫu 15)" % DIRTY_LINE


@needs_node
@pytest.mark.parametrize("f", IDS)
def test_save_turns_closing_confirm_off(tmp_path, warm, f):
    path, rep, fill, _, _ = FORMS[f]
    r = v3(tmp_path, path, replies=rep, steps=fill + [PRESS])
    assert r["afters"][-1]["closing"][-1] is False, f + ": lưu xong phải tắt xác nhận đóng app"
    assert "success" in r["afters"][-1]["haptics"]


KBD_FORMS = ["F4", "F5", "F6", "F8"]


@needs_node
@pytest.mark.parametrize("f", KBD_FORMS)
def test_keyboard_open_hides_bottom_bar_blur_shows(tmp_path, warm, f):
    path, rep, fill, _, _ = FORMS[f]
    r = v3(tmp_path, path, replies=rep, steps=fill + [{"kbd": "open"}, {"kbd": "close"}])
    opened, closed = r["afters"][-2], r["afters"][-1]
    assert opened["bar"] == {"hidden": True}, f + ": nút đáy phải ẩn khi ô nhập focus và bàn phím mở: %s" % opened["bar"]
    assert closed["bar"] == {"hidden": False}


LOADING_FORMS = ["F4", "F5", "F6", "F8", "F9e"]   # F7 tải qua cùng validateRoutePrefill với F6


@needs_node
@pytest.mark.parametrize("mode", ["delay", "network", "401"])
@pytest.mark.parametrize("f", LOADING_FORMS)
def test_load_states(tmp_path, warm, f, mode):
    path, rep, _, _, _ = FORMS[f]
    r = v3(tmp_path, path, replies=rep, mode=mode)
    html = r["html"]
    assert r["buttons"] == {}, f + " " + mode + ": không có nút đáy khi chưa có form: %s" % r["buttons"]
    if mode == "delay":
        assert is_loading(html) and not has_retry(html)
    elif mode == "network":
        assert "Thử lại" in text_of(html) and 'role="alert"' in html and not is_loading(html)
    else:
        assert not has_retry(html) and re.search(r"mở lại", text_of(html), re.I) and not is_loading(html)


SAVE_FORMS = ["F4", "F5", "F6", "F7", "F9n"]


@needs_node
@pytest.mark.parametrize("f", SAVE_FORMS)
def test_network_error_on_save_keeps_values_and_resends_same_body(tmp_path, warm, f):
    path, rep, fill, (method, api), _ = FORMS[f]
    ok = rep.get(method + " " + api, {"ok": True})
    r = v3(tmp_path, path, replies=with_reply(rep, method + " " + api, [{"__network": True}, ok]),
           steps=fill + [PRESS, PRESS])
    a = r["afters"][-2]
    assert "Chưa lưu được" in text_of(a["html"]) and 'role="alert"' in a["html"], f + ": thiếu banner Chưa lưu được"
    assert a["buttons"]["main"]["disabled"] is False and a["buttons"]["main"]["text"] == MAIN[f]
    first, second = writes_to(r, method, api)
    assert first[2] == second[2], f + ": gửi lại phải đúng thân cũ"


SESSION_FORMS = ["F4", "F5", "F7", "F8"]


@needs_node
@pytest.mark.parametrize("f", SESSION_FORMS)
def test_401_on_save_shows_session_screen_without_retry_or_buttons(tmp_path, warm, f):
    path, rep, fill, (method, api), _ = FORMS[f]
    r = v3(tmp_path, path, replies=with_reply(rep, method + " " + api, {"__status": 401, "__body": {"error": "unauthorized"}}),
           steps=fill + [PRESS])
    end = r["afters"][-1]
    assert "v3-page" in end["html"] and re.search(r"mở lại", text_of(end["html"]), re.I)
    assert end["buttons"] == {} and not has_retry(end["html"]) and end["closing"][-1] is False


BAD = {  # lỗi 400 bad_field của máy chủ cho từng form (trường v2 nhận, kể cả fieldMap)
    "F4": {"error": "bad_field", "field": "phone", "reason": "bad_phone", "error_vi": "Số điện thoại chưa đúng."},
    "F5": {"error": "bad_field", "field": "phone", "reason": "bad_phone", "error_vi": "Số điện thoại chưa đúng."},
    "F6": {"error": "bad_field", "field": "scheduled_at", "reason": "too_far", "error_vi": "Ngày xa quá."},
    "F7": {"error": "bad_field", "field": "commission_vnd", "reason": "out_of_range", "error_vi": "Số tiền chưa đúng."},
    "F8": {"error": "bad_field", "field": "facebook", "reason": "too_long", "error_vi": "Facebook dài quá."},
    "F9n": {"error": "bad_field", "field": "content", "reason": "unknown_placeholder", "values": ["{khach}"]},
    "F9e": {"error": "bad_field", "field": "content", "reason": "too_long"},
}


@needs_node
@pytest.mark.parametrize("f", IDS)
def test_server_field_error_same_text_as_v2_with_alert_banner(tmp_path, warm, f):
    path, rep, fill, (method, api), _ = FORMS[f]
    bad = with_reply(rep, method + " " + api, {"__status": 400, "__body": BAD[f]})
    r2 = v2(tmp_path, path, replies=bad, steps=fill + [PRESS])
    r3 = v3(tmp_path, path, replies=bad, steps=fill + [PRESS])
    e2, e3 = r2["afters"][-1]["errs"], r3["afters"][-1]["errs"]
    assert e2, "bộ chạy: v2 phải hiện lỗi ô"
    assert e3 == e2, "%s: lỗi ô khác v2\nv3=%s\nv2=%s" % (f, e3, e2)
    end = r3["afters"][-1]
    assert 'role="alert"' in end["html"] and "error" in end["haptics"] and end["buttons"]["main"]["text"] == MAIN[f]


REQUIRED = {  # bước làm form thiếu ô bắt buộc (máy khách chặn, không gọi API)
    "F4": ("/clients/new", R4, [PRESS]),
    "F5": ("/clients/c1/edit", R5, [{"type": ["name", ""]}, PRESS]),
    "F6": ("/viewings/new", R6, [PRESS]),
    "F7": ("/deals/new", R7, [PRESS]),
    "F8": ("/profile/edit", R8, [{"type": ["name", ""]}, {"type": ["phone", ""]}, PRESS]),
    "F9n": ("/tools/templates/new", R9, [{"type": ["name", "Nhắc"]}, PRESS]),
    "F9e": ("/tools/templates/t5/edit", R9, [{"type": ["content", ""]}, PRESS]),
}


@needs_node
@pytest.mark.parametrize("f", IDS)
def test_client_required_same_as_v2_banner_and_no_api(tmp_path, warm, f):
    path, rep, steps = REQUIRED[f]
    r2 = v2(tmp_path, path, replies=rep, steps=steps)
    r3 = v3(tmp_path, path, replies=rep, steps=steps)
    e2, e3 = r2["afters"][-1]["errs"], r3["afters"][-1]["errs"]
    assert e2 and not writes(r2), "bộ chạy: v2 phải chặn ở máy khách"
    assert e3 == e2, "%s: lỗi ô khác v2\nv3=%s\nv2=%s" % (f, e3, e2)
    assert not writes(r3), f + ": thiếu ô bắt buộc thì không gọi API"
    html = r3["afters"][-1]["html"]
    assert banner_count(html) == len(e3) and 'role="alert"' in html, f + ": banner 'Còn %d chỗ cần điền' (mẫu 14)" % len(e3)
    assert "error" in r3["afters"][-1]["haptics"]


@needs_node
@pytest.mark.parametrize("path,rep", [
    ("/clients/c9/edit", merged(R5, {"/api/client/c9": {"__status": 404, "__body": {"error": "not_found"}}})),
    ("/tools/templates/b1/edit", R9),
    ("/tools/templates/zz/edit", R9)], ids=["F5", "F9-builtin", "F9-missing"])
def test_not_found_state(tmp_path, path, rep):
    r = v3(tmp_path, path, replies=rep)
    assert re.search(r"Không tìm thấy|không còn", text_of(r["html"])) and r["buttons"] == {}
    assert not has_retry(r["html"]) and not writes(r)
    assert_v3_links(r["html"], path)


# ==========================================================================
# 3. F4 /clients/new
# ==========================================================================
@needs_node
def test_f4_fields_like_v2_phone_money_pets_text_date(tmp_path):
    html = v3(tmp_path, "/clients/new", replies=R4)["html"]
    name, phone = field(html, "name"), field(html, "phone")
    assert name is not None and name.attrs.get("maxlength") == "100"
    assert phone is not None and phone.attrs.get("inputmode") == "tel", "ô Số điện thoại như v2 (Khanh: không đổi sang Telegram)"
    for m in ("budget_min", "budget_max"):
        n = field(html, m)
        assert n is not None and "data-money" in n.attrs and n.attrs.get("inputmode") == "decimal", m
    pets = field(html, "pets")
    assert pets is not None and pets.tag == "input" and pets.attrs.get("type", "text") == "text" \
        and pets.attrs.get("maxlength") == "100", "thú cưng giữ ô chữ ≤100 ký tự (không công tắc)"
    mv = field(html, "move_in_date")
    assert mv is not None and mv.attrs.get("type") == "date"
    assert (chip_group(html, "accepted_bedrooms") or set()) >= {"studio", "1", "2", "3", "4+"}, "phòng ngủ chip nhiều chọn như v2"
    for nm in ("ward", "lease_months", "requirements_raw"):
        assert field(html, nm) is not None, "thiếu ô v2: " + nm
    for nm in ("gender", "property_type", "urgency", "needs_foreigner_ok", "needs_ev"):
        assert chip_group(html, nm), "thiếu nhóm chip v2: " + nm
    assert not re.search(r'name="(?:telegram|has_pets)"', html)


@needs_node
def test_f4_optional_budget_and_money_parse_like_v2(tmp_path):
    steps = [{"type": ["name", "Chị Lan"]}, {"type": ["budget_max", "14tr"]}, PRESS]
    r3, r2 = v3(tmp_path, "/clients/new", replies=R4, steps=steps), v2(tmp_path, "/clients/new", replies=R4, steps=steps)
    assert bodies(r3, "F4") == bodies(r2, "F4") and str(bodies(r3, "F4")[0]["budget_max"]) == "14000000"
    only_name = v3(tmp_path, "/clients/new", replies=R4, steps=[{"type": ["name", "Chị Lan"]}, PRESS])
    assert "budget_max" not in bodies(only_name, "F4")[0], "ngân sách tùy chọn như v2 (Khanh: không bắt buộc)"


@needs_node
def test_f4_paste_box_reads_and_fills_like_v2(tmp_path):
    parse = {"fields": {"name": "Chị Hoa", "phone": "0905777888",
                        "requirements": {"max_price": 12_000_000, "accepted_bedrooms": [2],
                                         "accepted_areas": ["Sơn Trà", "Hải Châu"]}}}
    rep = dict(R4, **{"POST /api/clients/parse": parse})
    steps = [{"type": ["@[data-paste-text]", "Chị Hoa 0905777888 cần 2PN 12tr"]}, {"click": "text:Đọc tin"},
             {"chip": ["accepted_bedrooms", "3"]}, PRESS]
    r3, r2 = v3(tmp_path, "/clients/new", replies=rep, steps=steps), v2(tmp_path, "/clients/new", replies=rep, steps=steps)
    ta = [n for n in tree(r3["html"]).nodes if "data-paste-text" in n.attrs]
    assert ta and ta[0].tag == "textarea", "thiếu ô Dán tin khách (Khanh: giữ như v2)"
    assert [w[2] for w in writes_to(r3, "POST", "/api/clients/parse")] == [{"kind": "client", "text": "Chị Hoa 0905777888 cần 2PN 12tr"}]
    assert "Khu đọc được: Sơn Trà, Hải Châu" in text_of(r3["afters"][1]["html"])
    assert bodies(r3, "F4") == bodies(r2, "F4"), "thân gửi sau khi đọc tin khác v2"
    assert bodies(r3, "F4")[0]["accepted_areas"] == ["Sơn Trà", "Hải Châu"]
    assert bodies(r3, "F4")[0]["accepted_bedrooms"] == [2, 3]


@needs_node
def test_f4_paste_empty_and_error_states(tmp_path):
    r = v3(tmp_path, "/clients/new", replies=R4, steps=[{"click": "text:Đọc tin"}])
    assert "Chưa có tin để đọc" in text_of(r["afters"][0]["html"]) and not writes(r)
    rep = dict(R4, **{"POST /api/clients/parse": {"__network": True}})
    e = v3(tmp_path, "/clients/new", replies=rep, steps=[{"type": ["@[data-paste-text]", "abc"]}, {"click": "text:Đọc tin"}])
    assert "Bấm Đọc tin để thử lại" in text_of(e["afters"][-1]["html"])


@needs_node
def test_f4_duplicate_client_resend_same_key_and_link(tmp_path):
    dup = {"__status": 409, "__body": {"error": "duplicate_client", "error_vi": "Có khách trùng số.",
                                        "candidates": [{"id": "c1", "name": "Chị Lan", "phone": "0905111222"}]}}
    rep = with_reply(R4, "POST /api/clients", [dup, {"id": "c9", "client": {"name": "Chị Lan"}}])
    r = v3(tmp_path, "/clients/new", replies=rep, steps=[{"type": ["name", "Chị Lan"]}, PRESS, {"click": "text:Vẫn tạo"}])
    mid = r["afters"][1]["html"]
    assert "Có thể trùng khách" in text_of(mid) and go_nodes(mid, "/clients/c1")
    assert_v3_links(mid, "trùng khách")
    first, second = writes_to(r, "POST", "/api/clients")
    assert second[2] == dict(first[2], duplicate_action="new") and second[3] == first[3]


@needs_node
def test_f4_done_screen_buttons_and_notice(tmp_path):
    rep = with_reply(R4, "POST /api/clients", {"id": "c9", "client": {"name": "Chị Lan"}, "notice_vi": "Khách chưa có số."})
    r = v3(tmp_path, "/clients/new", replies=rep, steps=[{"type": ["name", "Chị Lan"]}, PRESS])
    done = last(r)
    assert "v3-page" in done and "Đã lưu khách" in text_of(done) and "Khách chưa có số." in text_of(done)
    assert n2.bottom(r["buttons"]) == ("Xem khách", "Thêm khách khác")


# ==========================================================================
# 4. F5 /clients/:id/edit
# ==========================================================================
@needs_node
def test_f5_prefill_in_html_status_options_and_notes(tmp_path):
    html = v3(tmp_path, "/clients/c1/edit", replies=R5)["html"]
    assert field(html, "name").attrs.get("value") == "Chị Lan" and field(html, "phone").attrs.get("value") == "0905111222"
    st = field(html, "status")
    assert st is not None and st.tag == "select"
    opts = {n.attrs.get("value"): n.text for n in st.walk() if n.tag == "option"}
    assert opts.get("searching") == "Đang tìm" and opts.get("viewing") == "Đang đi xem"
    assert "Khách thích tầng cao" in text_of(html) and any("Thêm ghi chú" in b for b in html_buttons(html))


@needs_node
def test_f5_closed_client_status_hint_and_old_status(tmp_path):
    closed = v3(tmp_path, "/clients/c1/edit", replies=merged(R5, client_reply(closed=True, status="cancelled")))["html"]
    assert "Đã hủy. Dùng Mở lại khách ở trang khách" in closed
    old = v3(tmp_path, "/clients/c1/edit", replies=merged(R5, client_reply(status="old_x", status_vi="Cũ X")))["html"]
    assert "Cũ X (cũ)" in text_of(old)


@needs_node
def test_f5_changed_only_and_done_ask_commission(tmp_path):
    rep = with_reply(R5, "PUT /api/client/c1", {"updated": ["status"], "ask_commission": True,
                                               "client": {"name": "Chị Lan", "status_vi": "Đã thuê"}})
    r = v3(tmp_path, "/clients/c1/edit", replies=rep, steps=[{"type": ["status", "viewing"]}, PRESS])
    assert bodies(r, "F5") == [{"fields": {"status": "viewing"}}]
    done = r["afters"][-1]
    # Như v2 trong Telegram: lưu xong hỏi showConfirm "Ghi nhận giao dịch cho khách này?"; Có -> mở /deals/new kèm khách.
    assert "Ghi nhận giao dịch cho khách này?" in done["confirms"]
    assert "/deals/new" in done["pushes"], done["pushes"]
    later = v3(tmp_path, "/clients/c1/edit", replies=rep, steps=[{"type": ["status", "viewing"]}, PRESS], confirm=False)
    end = later["afters"][-1]
    assert "Đã cập nhật 1 mục" in text_of(end["html"]) and end["buttons"]["main"]["text"] == "Xong"
    assert "secondary" not in end["buttons"] and "/deals/new" not in end["pushes"]


# ==========================================================================
# 5. F6 /viewings/new (ô ngày + ô giờ như v2, không lưới giờ)
# ==========================================================================
@needs_node
def test_f6_prefill_date_time_inputs_like_v2_no_slot_grid(tmp_path):
    r = v3(tmp_path, F6_PATH, replies=R6)
    html = r["html"]
    assert gets(r, "/api/client/c1") and gets(r, "/api/listing/L1"), "kiểm khách/căn điền sẵn như v2 (validateRoutePrefill)"
    d, t = field(html, "date"), field(html, "time")
    assert d is not None and d.attrs.get("type") == "date" and d.attrs.get("min") == vn_day(0)
    assert t is not None and t.attrs.get("type") == "time" and t.attrs.get("step") == "60"
    assert field(html, "client_name") is not None and field(html, "notes") is not None
    slots = [b for b in html_buttons(html) if re.fullmatch(r"\s*\d{1,2}:\d{2}\s*", b)]
    assert not slots, "Khanh 23/11: không lưới khung giờ (cần API mới)"


@needs_node
def test_f6_client_match_then_resend_with_client_id_like_v2(tmp_path):
    match = {"__status": 409, "__body": {"error": "client_match", "error_vi": "Có hồ sơ trùng tên.",
                                          "candidates": [{"id": "c1", "name": "Chị Lan", "phone": "0905111222"}]}}
    rep = with_reply(R6, "POST /api/viewings", [match, {"id": "v1"}])
    day = vn_day(2)
    steps = [{"type": ["client_name", "Lan"]}, {"type": ["date", day]}, {"type": ["time", "09:00"]}, PRESS,
             {"click": '@[data-cm-pick="c1"]'}]
    r3 = v3(tmp_path, "/viewings/new", replies=rep, steps=steps)
    assert "Có hồ sơ trùng tên." in text_of(r3["afters"][3]["html"])
    assert bodies(r3, "F6") == [{"date": day, "time": "09:00", "client_name": "Lan"},
                                {"date": day, "time": "09:00", "client_id": "c1"}]


@needs_node
def test_f6_done_screen_warning_and_buttons(tmp_path):
    day = vn_day(1)
    rep = with_reply(R6, "POST /api/viewings", {"id": "v1", "warning_vi": "Trùng giờ với lịch của Anh Minh."})
    r = v3(tmp_path, F6_PATH, replies=rep, steps=[{"type": ["date", day]}, {"type": ["time", "15:30"]}, PRESS])
    t = text_of(last(r))
    assert "Đã đặt lịch xem" in t and "Trùng giờ với lịch của Anh Minh." in t and "15:30" in t
    assert n2.bottom(r["buttons"]) == ("Xem lịch xem", "Đặt lịch khác") and "v3-page" in last(r)


@needs_node
def test_f6_prefill_404_note_like_v2(tmp_path):
    rep = merged(R6, {"/api/client/c1": {"__status": 404, "__body": {"error": "not_found"}}})
    r = v3(tmp_path, F6_PATH, replies=rep)
    assert "Không tìm thấy khách hoặc khách không thuộc tài khoản này." in text_of(r["html"])
    assert r["buttons0"]["main"]["text"] == MAIN["F6"]


# ==========================================================================
# 6. F7 /deals/new (giữ hoa hồng + ngày chốt như v2)
# ==========================================================================
@needs_node
def test_f7_fields_commission_and_closed_date_like_v2(tmp_path):
    html = v3(tmp_path, F7_PATH, replies=R7)["html"]
    cm = field(html, "commission_amount")
    assert cm is not None and "data-money" in cm.attrs and cm.attrs.get("inputmode") == "decimal"
    cd = field(html, "closed_date")
    assert cd is not None and cd.attrs.get("type") == "date" and cd.attrs.get("max") == vn_day(0), "ngày chốt không ở tương lai"
    assert field(html, "client_name") is not None and field(html, "notes") is not None
    assert "Không gắn căn" in text_of(html), "căn tùy chọn như v2"
    # Khanh 27/11 "theo quyết định mới nhất": F7 theo QA3 Q15 (điều khoản chỉ để ghi), vẫn không tính phí "30%".
    t = text_of(html)
    assert "Điều khoản (chỉ để ghi)" in t and field(html, "lease_months") is not None, "QA3 Q15a"
    assert not re.search(r"30%", t), "QA3 Q15a: không có chữ 30% / phí tính từ giá chốt"


@needs_node
def test_f7_future_date_reason_and_duplicate_deal(tmp_path):
    far = {"__status": 400, "__body": {"error": "bad_field", "field": "closed_at", "reason": "too_far"}}
    f = v3(tmp_path, F7_PATH, replies=with_reply(R7, "POST /api/deals", far),
           steps=[{"type": ["commission_amount", "14tr"]}, PRESS])
    assert f["afters"][-1]["errs"].get("closed_date") == "Ngày chốt không được ở tương lai."
    dup = {"__status": 409, "__body": {"error": "duplicate_deal", "error_vi": "Trùng."}}
    d = v3(tmp_path, F7_PATH, replies=with_reply(R7, "POST /api/deals", dup),
           steps=[{"type": ["commission_amount", "14tr"]}, PRESS])
    html = d["afters"][-1]["html"]
    assert "Khoản này đã ghi trước đó" in text_of(html) and go_nodes(html, "/deals")
    assert_v3_links(html, "duplicate_deal")


@needs_node
def test_f7_done_with_fee_rows_and_buttons(tmp_path):
    res = {"id": "d1", "commission_vnd": 14_000_000, "client_status": "rented",
           "fee": {"platform_fee_vnd": 4_200_000, "bank": "VCB 0123", "momo": "0905", "transfer_note": "TN D1"}}
    r = v3(tmp_path, F7_PATH, replies=with_reply(R7, "POST /api/deals", res),
           steps=[{"type": ["commission_amount", "14tr"]}, PRESS])
    t = text_of(last(r))
    for want in ("Đã ghi giao dịch", "Chờ trả phí giới thiệu", "14.000.000", "4.200.000", "VCB 0123", "TN D1", "Đã thuê"):
        assert want in t, want
    assert n2.bottom(r["buttons"]) == ("Xem hoa hồng", "Ghi khoản khác")


# ==========================================================================
# 7. F8 /profile/edit (giữ xưng hô + Facebook như v2)
# ==========================================================================
@needs_node
def test_f8_fields_pronoun_facebook_zalo_like_v2(tmp_path):
    html = v3(tmp_path, "/profile/edit", replies=R8)["html"]
    assert field(html, "name").attrs.get("value") == "Kevin Do" and field(html, "name").attrs.get("maxlength") == "50"
    assert field(html, "phone").attrs.get("inputmode") == "tel" and field(html, "zalo") is not None
    fb = field(html, "facebook")
    assert fb is not None and fb.attrs.get("maxlength") == "200"
    assert chip_group(html, "pronoun") == {"anh", "chị"}
    assert 'Để trống ô này để bỏ số Zalo.' in text_of(html)  # 27/11: ô trống = bỏ số (giao diện gửi "xoa" thay người dùng)
    assert not re.search(r"Đổi ảnh|Khu vực hoạt động", text_of(html)), "Khanh 23/11: không thêm trường hồ sơ mới"


@needs_node
def test_f8_one_put_per_changed_field_and_error_vi_verbatim(tmp_path):
    bad = {"__status": 400, "__body": {"error": "bad_field", "field": "zalo", "reason": "bad_phone",
                                        "error_vi": "Số Zalo chưa đúng, anh xem lại giúp em."}}
    rep = with_reply(R8, "PUT /api/profile", [{"ok": True}, {"ok": True}, bad])
    steps = [{"type": ["name", "Kevin Đỗ"]}, {"chip": ["pronoun", "chị"]}, {"type": ["zalo", "12"]}, PRESS]
    r3, r2 = v3(tmp_path, "/profile/edit", replies=rep, steps=steps), v2(tmp_path, "/profile/edit", replies=rep, steps=steps)
    assert len(bodies(r2, "F8")) == 3, "bộ chạy: v2 gửi 3 lệnh PUT"
    assert bodies(r3, "F8") == bodies(r2, "F8"), "mỗi trường đổi một lệnh PUT như v2"
    assert r3["afters"][-1]["errs"].get("zalo") == "Số Zalo chưa đúng, anh xem lại giúp em."


@needs_node
def test_f8_done_counts_saved(tmp_path):
    r = v3(tmp_path, "/profile/edit", replies=R8, steps=[{"type": ["facebook", "facebook.com/k"]}, {"type": ["zalo", "0905"]}, PRESS])
    assert "Đã cập nhật 2 mục" in text_of(last(r)) and r["buttons"]["main"]["text"] == "Xong"


# ==========================================================================
# 8. F9 /tools/templates/new, /tools/templates/:id/edit (biến như v2)
# ==========================================================================
V2_VARS = ["{client_name}", "{broker_name}", "{bedrooms}", "{district}", "{price}", "{time}", "{date}"]


@needs_node
def test_f9_insert_chips_seven_v2_vars_and_insert_payload(tmp_path):
    steps = [{"type": ["name", "Nhắc lịch"]}, {"type": ["content", "Chào "]}, {"click": '@[data-ins="{client_name}"]'}, PRESS]
    r = v3(tmp_path, "/tools/templates/new", replies=R9, steps=steps)
    ins = [n.attrs["data-ins"] for n in tree(r["html"]).nodes if "data-ins" in n.attrs]
    assert ins == V2_VARS, "chip chèn biến phải đủ 7 biến v2 theo thứ tự: %s" % ins
    assert not re.search(r"\{tên khách\}|\{địa chỉ\}|\{giờ xem\}|Dùng cho", r["html"]), "Khanh 23/11: biến + không loại mẫu như v2"
    assert bodies(r, "F9n") == [{"name": "Nhắc lịch", "content": "Chào {client_name}"}]
    assert "/tools/templates/t9" in r["pushes"] and "Đã lưu mẫu" in r["afters"][-1]["toasts"]
    c = field(r["html"], "content")
    assert c is not None and c.tag == "textarea" and field(r["html"], "name").attrs.get("maxlength") == "60"


@needs_node
def test_f9_preview_marks_unknown_and_limit_reached(tmp_path):
    lim = {"__status": 409, "__body": {"error": "limit_reached", "error_vi": "Đã đủ 20 mẫu riêng."}}
    x = v3(tmp_path, "/tools/templates/new", replies=with_reply(R9, "POST /api/templates", lim),
           steps=[{"type": ["name", "A"]}, {"type": ["content", "Chào {khach} {client_name}"]}, PRESS])
    t = text_of(x["afters"][1]["html"])
    assert "Chỗ cần điền lạ: {khach}" in t and "Tên khách" in t, "xem trước chỉ tô biến như v2, biến lạ báo đỏ"
    assert "Đã đủ số mẫu riêng" in text_of(last(x)) and 'role="alert"' in last(x)


@needs_node
def test_f9_content_counter_and_too_long_blocked(tmp_path):
    r = v3(tmp_path, "/tools/templates/new", replies=R9, steps=[{"type": ["name", "A"]}, {"type": ["content", "x" * 2001]}, PRESS])
    assert "2.001/2.000" in text_of(r["afters"][1]["html"])
    assert r["afters"][-1]["errs"].get("content") == "Tối đa 2.000 ký tự" and not writes(r)


@needs_node
def test_f9_edit_changed_only_toast(tmp_path):
    r = v3(tmp_path, "/tools/templates/t5/edit", replies=R9, steps=[{"type": ["content", "Chào {client_name}!"]}, PRESS])
    assert field(r["html"], "name").attrs.get("value") == "Nhắc xem"
    assert bodies(r, "F9e") == [{"content": "Chào {client_name}!"}]
    assert "Đã lưu mẫu" in r["afters"][-1]["toasts"]


def test_f9_preview_uses_own_class_not_list_preview_card():
    """Xem trước mẫu F9 không dùng .v3-prev (thẻ bo 20px overflow:hidden của xem thử danh sách) nên không cắt chữ."""
    js = _src("pages-forms-tools.js")
    css = _src("v3.css")
    assert 'class="v3-prev"' not in js and 'class="v3-prevtxt"' in js
    rule = css[css.index(".v3-prevtxt{"):].split("}")[0]
    assert "overflow:hidden" not in rule and "padding:" in rule
    ph = css[css.index(".v3-ph{"):].split("}")[0]
    assert "line-height:inherit" in ph


def test_f8_dirty_strip_has_gap_below_error_banner():
    css = _src("v3.css")
    assert "[data-banner]:not(:empty)+[data-body]" in css
    assert "margin-top:12px" in css.split("[data-banner]:not(:empty)+[data-body]", 1)[1].split("}")[0]
