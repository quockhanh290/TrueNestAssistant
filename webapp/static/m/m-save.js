/* M-MAUD 11/12/2026 (Khanh duyệt mẫu D, ui/mock-m-save-book-2026-12-11/D-*): danh sách xem của trang /m/<tên>.
   Dùng lại tim kính + thanh đáy BOOKALL của /s/ (markup share._detail_heart / share._book_bar, CSS share.bookall_bar_css,
   câu bk_* trong data-bk-t). Tệp này chỉ: bật/tắt tim, vẽ thanh đáy, và «Đặt lịch xem» -> MData.askMany (trang /s/ mở thẳng
   bước xác nhận + màn gửi xong của BOOKALL; không có bản thứ hai của bước đó ở đây). Dữ liệu đọc/ghi qua MData (m-data.js). */
(function () {
  'use strict';
  var D = window.MData, host = document.querySelector('[data-bk-t][data-slug]'), bar = document.querySelector('[data-bk-bar]');
  if (!D || !host || !bar) return;
  var BT = {};
  try { BT = JSON.parse(host.getAttribute('data-bk-t') || '{}'); } catch (e) { BT = {}; }
  var two = !!bar.querySelector('.p2bar');          /* trang chi tiết: 2 nút (D-5a/D-5c) */
  function T(k, v) {
    var s = BT['bk_' + k]; if (s === undefined) s = BT[k] || '';
    if (v) Object.keys(v).forEach(function (n) { s = s.split('{' + n + '}').join(String(v[n])); });
    return s;
  }
  function $$(s) { return [].slice.call(document.querySelectorAll(s)); }
  var hearts = $$('.bk2-bm[data-bm]');
  var here = two && hearts.length ? hearts[0].getAttribute('data-bm') : '';   /* căn của trang chi tiết */
  var onPage = {};
  hearts.forEach(function (e) { onPage[e.getAttribute('data-bm')] = 1; });
  var booked = {};   /* căn đã có lịch (trang /s/ do /m/ tạo): rời danh sách xem (Khanh 11/12) */
  D.bookings().forEach(function (e) { booked[e.l] = 1; });
  function load() {
    var ids = D.savedLoad();
    var kept = ids.filter(function (id) { return !booked[id] && (two || onPage[id]); });   /* danh sách: căn không còn trên trang thì bỏ */
    if (kept.length !== ids.length) D.savedSave(kept);
    return kept;
  }
  var toastEl = document.querySelector('[data-bk-toast]'), toastTimer = null;
  function toast(text) {
    if (!toastEl) return;
    toastEl.textContent = text; toastEl.hidden = false;
    if (toastTimer) clearTimeout(toastTimer);
    toastTimer = setTimeout(function () { toastEl.hidden = true; }, 2600);
  }
  var pill = bar.querySelector('[data-bar-pill]'), book = bar.querySelector('[data-bar-book]');
  var line = bar.querySelector('[data-bar-line]'), nn = bar.querySelector('[data-bar-n]');
  function count(n) { return T(n === 1 ? 'bar_n1' : 'bar_n', { n: n }); }
  function paint() {
    var ids = load(), n = ids.length;
    hearts.forEach(function (e) {
      var on = ids.indexOf(e.getAttribute('data-bm')) >= 0;
      e.classList.toggle('on', on); e.setAttribute('aria-pressed', on ? 'true' : 'false');
      e.setAttribute('aria-label', on ? T('added') : T('add'));
    });
    if (two) {
      var on = ids.indexOf(here) >= 0;
      bar.hidden = !here || !!booked[here];   /* căn đã có lịch: chỉ thẻ trạng thái */
      line.hidden = n < 1;
      line.textContent = n < 1 ? '' : T('bar_l') + ' · ' + count(n);
      pill.textContent = on ? T('bar_done') : T('bar_add');
      pill.classList.toggle('done', on); pill.setAttribute('aria-pressed', on ? 'true' : 'false');
    } else {
      bar.hidden = n < 1 || document.body.classList.contains('m-picking');
      nn.textContent = count(n);
      pill.textContent = T('bar_book');
    }
    document.body.classList.toggle('m-bk-on', !bar.hidden);
  }
  function toggle(id) {
    var ids = load(), i = ids.indexOf(id);
    if (i >= 0) ids.splice(i, 1);
    else { ids.push(id); if (D.ev) D.ev('save'); }   /* LISTINGREPORT L2: thêm tim mới = một lượt «Lưu căn» */
    D.savedSave(ids); paint();
  }
  var busy = false;
  /* Thứ tự gửi máy chủ: căn mới thêm gần nhất trước (5 căn đầu = tích sẵn ở bước xác nhận, «pick»), rồi các căn còn lại;
     first = căn của trang chi tiết luôn đứng đầu. Căn không tích vẫn ở danh sách để đặt buổi sau. */
  function order(ids, first) {
    var out = ids.slice().reverse();
    if (first) { out = out.filter(function (x) { return x !== first; }); out.unshift(first); }
    return out;
  }
  function go(ids, first) {
    if (!ids.length) { toast(T('pick_one')); return; }
    if (busy) return;
    busy = true; pill.disabled = true; if (book) book.disabled = true;
    D.askMany(order(ids, first)).catch(function () {
      busy = false; pill.disabled = false; if (book) book.disabled = false;
      toast(T('r_bk_net'));
    });
  }
  document.addEventListener('click', function (e) {
    var t = e.target; if (!t || !t.closest) return;
    var bm = t.closest('.bk2-bm[data-bm]');
    if (bm) { e.preventDefault(); e.stopImmediatePropagation(); toggle(bm.getAttribute('data-bm')); return; }
    if (t.closest('[data-bar-book]')) {          /* chi tiết: «Đặt lịch xem» = thêm căn này + mở bước xác nhận (1 chạm) */
      e.preventDefault();
      var ids = load();
      if (ids.indexOf(here) < 0) { ids.push(here); D.savedSave(ids); paint(); }
      go(ids, here); return;
    }
    if (t.closest('[data-bar-pill]')) {
      e.preventDefault();
      if (two) toggle(here); else go(load());
      return;
    }
    if (t.closest('[data-cmp-toggle]')) setTimeout(paint, 0);   /* chế độ so sánh có thanh đáy riêng: ẩn thanh này */
  }, true);
  document.addEventListener('keydown', function (e) {
    if (e.key !== 'Enter' && e.key !== ' ') return;
    var bm = e.target && e.target.closest && e.target.closest('.bk2-bm[data-bm]');
    if (bm) { e.preventDefault(); e.stopImmediatePropagation(); toggle(bm.getAttribute('data-bm')); }
  }, true);
  document.addEventListener('focusin', function (e) { if (/^(INPUT|TEXTAREA|SELECT)$/.test(e.target.tagName)) bar.setAttribute('data-kb', '1'); });
  document.addEventListener('focusout', function () { bar.removeAttribute('data-kb'); });
  /* ---- Lịch đã đặt (Khanh 11/12 «/m/ nhớ lịch đã đặt» + «một lần đặt = một thẻ»): ĐÚNG thẻ buổi xem của /s/
     (tnBk.drawGroup trong share.BKGROUP_JS, câu bk_* / r_bk_*): mỗi lần đặt một thẻ, một nút hủy cả buổi; nhiều buổi xếp theo
     thời gian; buổi đã hủy / hết hạn không hiện (quên mã). Bốn trạng thái: đang tải, không có lịch (không vẽ), lỗi mạng
     (Thử lại), mã không còn (404/401: quên). Dữ liệu qua MData (bookings, bookingCall, bookingDrop). ---- */
  var G = window.tnBk, res = {}, ask = {}, gmsg = {};
  var MSG = { 'loading': 'r_bk_loading', 'net-title': 'r_bk_net', 'retry': 'r_retry', 'cancel': 'r_bk_cancel',
              'cancel-confirm': 'r_bk_cancel_confirm', 'keep': 'r_bk_keep' };
  function msg(k) { return T(MSG[k] || k); }
  function el(tag, cls) { var e = document.createElement(tag); if (cls) e.className = cls; return e; }
  var bkHost = document.querySelector('[data-m-bk]');
  if (!bkHost && two) {
    var anchor = document.querySelector('[data-pick-block]') || document.querySelector('.s2-d');
    if (anchor) { bkHost = el('div', 'm-bk'); bkHost.setAttribute('data-m-bk', ''); anchor.parentNode.insertBefore(bkHost, anchor.nextSibling); }
  }
  function callHref() {
    var a = document.querySelector('a[data-action="call"][href^="tel:"]') || document.querySelector('a[href^="tel:"]');
    return a ? a.getAttribute('href') : '';
  }
  var ctx = { res: res, ask: ask, gmsg: gmsg, T: T, msg: msg, wd: BT.wd, callHref: callHref, lateTpl: null,
              brokerName: host.getAttribute('data-broker') || '',
              row: function (x) { return { title: x.n || '', thumb: x.h || '' }; } };
  function groups() {
    var map = {}, out = [];
    D.bookings().forEach(function (e) {
      var k = e.t + '|' + (e.v || 'c' + e.c);
      if (!map[k]) { map[k] = { k: k, items: [], s: e.s || '', a: e.a || 0 }; out.push(map[k]); }
      map[k].items.push(e);
    });
    if (two) out = out.filter(function (g) { return g.items.some(function (e) { return e.l === here; }); });
    function when(g) {
      var t = 0;
      g.items.forEach(function (e) { var r = res[e.c]; if (r && r !== 'err' && r.scheduled_at) t = t || r.scheduled_at; });
      return t || (g.a / 1000);
    }
    return out.sort(function (x, y) { return when(x) - when(y); });
  }
  function live() {   /* căn còn lịch (đang chờ / đã xác nhận / chưa biết): rời danh sách xem */
    var o = {};
    D.bookings().forEach(function (e) {
      var r = res[e.c];
      if (r === undefined || r === 'err' || r.state === 'pending' || r.state === 'confirmed') o[e.l] = 1;
    });
    return o;
  }
  function drop(g) { g.items.forEach(function (e) { D.bookingDrop(e); delete res[e.c]; }); delete ask[g.k]; delete gmsg[g.k]; }
  function render() {
    booked = live(); paint();
    if (!bkHost || !G) return;
    bkHost.textContent = '';
    groups().forEach(function (g) {
      var c = G.drawGroup(g, ctx);
      if (!c || c.getAttribute('data-bk-card') === 'expired') { if (g.items.every(function (e) { return res[e.c] !== undefined && res[e.c] !== 'err'; })) drop(g); return; }
      c.setAttribute('data-m-group', g.k); bkHost.appendChild(c);
    });
  }
  function loadOne(e) {
    return D.bookingCall(e, 'booking-status').then(function (r) {
      if (r.s === 200) res[e.c] = r.j;
      else if (r.s === 404 || r.s === 401) { D.bookingDrop(e); delete res[e.c]; }
      else res[e.c] = 'err';
    }, function () { res[e.c] = 'err'; });
  }
  function loadAll(list) { list.forEach(function (e) { delete res[e.c]; }); render(); Promise.all(list.map(loadOne)).then(render); }
  function groupOf(k) { return groups().filter(function (g) { return g.k === k; })[0]; }
  if (bkHost) {
    bkHost.addEventListener('click', function (ev) {
      var t = ev.target.closest('[data-g-cancel],[data-g-cancel-yes],[data-g-cancel-no],[data-g-close],[data-g-retry]');
      if (!t) return;
      var card = t.closest('[data-m-group]'), g = card && groupOf(card.getAttribute('data-m-group'));
      if (!g) return;
      ev.preventDefault();
      if (t.hasAttribute('data-g-cancel')) { ask[g.k] = true; render(); }
      else if (t.hasAttribute('data-g-cancel-no')) { ask[g.k] = false; render(); }
      else if (t.hasAttribute('data-g-close')) { drop(g); render(); }
      else if (t.hasAttribute('data-g-retry')) { loadAll(g.items); }
      else {
        t.disabled = true; ask[g.k] = false;
        var items = g.items.filter(function (e) { var r = res[e.c]; return r && (r.state === 'pending' || r.state === 'confirmed'); });
        Promise.all(items.map(function (e) {
          return D.bookingCall(e, 'booking-cancel').then(function (r) { if (r.s === 409) gmsg[g.k] = T('r_bk_cancel_too_late'); }, function () {});
        })).then(function () { loadAll(g.items); });
      }
    });
  }
  /* chi tiết: chỉ hỏi các buổi chứa căn này; danh sách: mọi buổi */
  var mine = [];
  groups().forEach(function (g) { mine = mine.concat(g.items); });
  if (mine.length) loadAll(mine);
  window.addEventListener('pageshow', function () { busy = false; pill.disabled = false; if (book) book.disabled = false; paint(); });
  paint();
})();
