/* TrueNest v3 LISTPICK (Khanh 07/12): bộ chọn căn dùng ĐÚNG dòng căn của Quản lý căn (ảnh, 3 hàng chữ, giá, trạng thái, theo kiểu danh sách
 * môi giới chọn ở Cài đặt) thay cho chip chỉ có tên. Dùng chung cho mọi chỗ môi giới tìm/chọn căn của chính mình.
 *   LP.open({ title, multi, ids, clientId, rankClientId, onDone(ids, objs) })  mở màn chọn (lớp phủ toàn khung, ô tìm, nút đáy «Xong (n)»)
 *   LP.chosenHtml(listing, field)  dòng căn đã chọn (có ảnh) cho form; chạm = bỏ chọn qua data-unpick của bộ form
 *   LP.paintChosen(box, o)  hook của bộ form v2 (cfg.listingPicker) vẽ danh sách đã chọn và tự nạp căn còn thiếu
 *   LP.attach(cfg)          gắn hook vào cfg của form (forms3.create gọi)
 * Dữ liệu qua TrueNestAPI; dòng vẽ bằng TrueNestV3Rows (pages-listings.js), không chép code; màu chỉ qua token (v3.css). */
(function () {
  'use strict';
  var UI = window.TrueNestUI, API = window.TrueNestAPI, PF = window.TrueNestPlatform, I = UI.ICON, esc = UI.esc;
  var T = UI.T || function (x) { return x; };   /* BROKER-EN nhóm 5 */
  var seqGlobal = 0;

  function rows() { return window.TrueNestV3Rows; }
  function unwrap(it) { return (it && it.listing) || it; }

  /* Dòng có dấu chọn, như pickRow của Quản lý căn. */
  function pickRow(l, on) { return rows().pick(l, on, false); }
  function skeleton(n) { return rows().skeleton(n); }

  /* Danh sách đã chọn trong form: dòng căn có ảnh; chạm dòng = bỏ chọn (data-unpick xử lý ở forms.js). */
  function chosenHtml(l, field) {
    var html = rows().pick(l, true, false);
    html = html.replace(/<i class="v3-ck" aria-hidden="true">[\s\S]*?<\/i>/, '<i class="v3-ck" aria-hidden="true">' + I.close(14) + '</i>');   // dấu × = chạm để bỏ chọn
    return html.replace(' data-pick="', ' data-unpick="').replace('<div class="v3-lr v3-lr--pick', '<div data-field="' + esc(field) + '" class="v3-lr v3-lr--pick v3-lr--chosen')
      .replace(/aria-label="Chọn /, 'aria-label="Bỏ ');
  }
  function fallbackRow(id, label, field) {
    return '<div class="v3-lr v3-lr--pick v3-lr--chosen is-on" role="checkbox" tabindex="0" aria-checked="true" data-unpick="' + esc(id) + '" data-field="' + esc(field) + '" aria-label="' + esc(T('Bỏ {label}', { label: label || T('căn') })) + '">' +
      '<i class="v3-ck" aria-hidden="true">' + I.check(14) + '</i><span class="v3-lr__b"><span class="v3-lr__l1"><span class="v3-lr__t">' + esc(label || T('Căn đã chọn')) + '</span></span></span></div>';
  }

  /* Hook của bộ form: vẽ các căn đã chọn; căn chưa có dữ liệu thì nạp từ API.listing rồi vẽ lại. */
  function paintChosen(box, o) {
    var ids = o.ids || [];
    if (!ids.length) { box.innerHTML = '<span class="tn-hint">' + esc(o.field.emptyText || T('Chưa chọn căn nào')) + '</span>'; return; }
    box.innerHTML = '<div class="v3-lst v3-lst--chosen">' + ids.map(function (id) {
      return o.objs[id] ? chosenHtml(o.objs[id], o.name) : fallbackRow(id, o.labels[id], o.name);
    }).join('') + '</div>';
    ids.forEach(function (id) {
      if (o.objs[id] || o.objs['~' + id]) return;
      o.objs['~' + id] = true;   // đã hỏi, không hỏi lại
      API.listing(id).then(function (l) {
        if (!l || !l.id) return;
        o.objs[id] = l; o.labels[id] = UI.listingTitle(l); o.repaint();
      }, function () { /* giữ dòng chữ */ });
    });
  }

  /* ---------- màn chọn ---------- */
  function open(o) {
    var doc = document, draft = (o.ids || []).map(String), objs = o.objs || {}, items = [], q = '', timer = null, seq = 0, closed = false;
    var title = T(o.title || (o.multi ? 'Chọn căn xem' : 'Chọn căn'));
    var host = doc.createElement('div');
    host.className = 'v3-lp'; host.setAttribute('role', 'dialog'); host.setAttribute('aria-modal', 'true'); host.setAttribute('aria-label', title);
    host.innerHTML = '<div class="v3-lp__head"><button type="button" class="v3-sq" data-lp-close aria-label="' + esc(T('Đóng')) + '">' + I.close(20) + '</button><h2 class="v3-lp__t">' + esc(title) + '</h2></div>' +
      '<div class="v3-lp__search"><label class="v3-search">' + I.search(18) + '<input type="search" aria-label="' + esc(T('Tìm căn')) + '" placeholder="' + esc(T('Tìm theo tên, khu vực…')) + '" autocomplete="off" enterkeyhint="search" data-lp-q></label></div>' +
      '<div class="v3-lp__list" data-lp-list aria-live="polite"></div>' +
      '<div class="actionbar v3-lp__bar" data-lp-bar hidden><button type="button" class="actionbar__btn actionbar__btn--main" data-lp-done></button></div>';
    doc.body.appendChild(host);
    var list = host.querySelector('[data-lp-list]'), input = host.querySelector('[data-lp-q]'), bar = host.querySelector('[data-lp-bar]'), done = host.querySelector('[data-lp-done]');
    function chrome() {
      var show = o.multi && draft.length > 0;
      bar.hidden = !show; done.textContent = T('Xong') + ' (' + draft.length + ')';
      host.classList.toggle('has-bar', show);
    }
    function close() {
      if (closed) return; closed = true;
      clearTimeout(timer);
      if (host.parentNode) host.parentNode.removeChild(host);
      if (window.TrueNestApp && window.TrueNestApp.refreshChrome) window.TrueNestApp.refreshChrome();   // trả BackButton cho router
    }
    function finish() {
      var got = {}; draft.forEach(function (id) { if (objs[id]) got[id] = objs[id]; });
      close(); o.onDone(draft.slice(), got);
    }
    function paint() {
      var seen = {}; items.forEach(function (l) { seen[String(l.id)] = true; });
      /* căn đã chọn nhưng không nằm trong kết quả đang xem vẫn hiện ở đầu để biết đã chọn gì (khi không đang tìm) */
      var extra = q ? [] : draft.filter(function (id) { return !seen[id] && objs[id]; }).map(function (id) { return objs[id]; });
      var all = extra.concat(items);
      if (!all.length) {
        list.innerHTML = UI.emptyState('building', q ? T('Không có căn nào khớp') : T('Chưa có căn nào'), q ? T('Thử đổi từ khoá.') : T('Thêm căn trước, rồi quay lại chọn.'));
        return;
      }
      list.innerHTML = '<div class="v3-lst">' + all.map(function (l) { return pickRow(l, draft.indexOf(String(l.id)) >= 0); }).join('') + '</div>';
    }
    function load() {
      var my = ++seq; list.innerHTML = skeleton(4);
      var request;
      if (o.clientId && !q) request = API.clientViewingListings(o.clientId);
      else if (o.rankClientId) request = API.listings({ q: q, limit: 30, client_id: o.rankClientId });
      else request = API.listings({ q: q, limit: 30 });
      request.then(function (r) {
        if (my !== seq || closed) return;
        items = ((r && (r.items || r.listings)) || []).map(unwrap).filter(function (l) { return l && l.status !== 'deleted'; });
        items.forEach(function (l) { objs[String(l.id)] = l; });
        paint();
      }, function (e) {
        if (my !== seq || closed) return;
        list.innerHTML = UI.errorState(e, 'danh sách căn');   // gồm hết phiên 401 và lỗi mạng (nút thử lại [data-retry])
      });
    }
    input.addEventListener('input', function () { clearTimeout(timer); timer = setTimeout(function () { q = input.value.trim(); load(); }, 300); });
    host.addEventListener('click', function (ev) {
      if (ev.target.closest('[data-lp-close]')) { PF.haptic.tap(); close(); return; }
      if (ev.target.closest('[data-lp-done]')) { PF.haptic.tap(); finish(); return; }
      if (ev.target.closest('[data-retry]')) { PF.haptic.tap(); load(); return; }
      var row = ev.target.closest('[data-pick]'); if (!row) return;
      var id = row.getAttribute('data-pick'); PF.haptic.select();
      if (!o.multi) { draft = [id]; finish(); return; }
      var i = draft.indexOf(id); if (i >= 0) draft.splice(i, 1); else draft.push(id);
      paint(); chrome();
    });
    host.addEventListener('keydown', function (ev) {
      if (ev.key === 'Escape') { close(); return; }
      if ((ev.key === 'Enter' || ev.key === ' ') && ev.target.closest && ev.target.closest('[data-pick]')) { ev.preventDefault(); ev.target.closest('[data-pick]').click(); }
    });
    PF.setBack(close);   // BackButton của Telegram đóng màn chọn; đóng xong refreshChrome trả lại cho router
    chrome(); load();
    try { input.focus(); } catch (e) { /* bỏ qua */ }
    return { close: close };
  }

  /* Gắn vào cfg của form v2: bộ form gọi open/paintChosen thay cho chip + sheet cũ. */
  function attach(cfg) {
    return Object.assign({}, cfg, { listingPicker: { paintChosen: paintChosen, open: open } });
  }

  window.TrueNestV3ListPick = { open: open, chosenHtml: chosenHtml, paintChosen: paintChosen, attach: attach };
})();
