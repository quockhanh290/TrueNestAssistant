/* BROKER-KHO 03/12/2026: lớp dữ liệu duy nhất của trang /m/<tên> (như kho-data.js của /kho): đọc địa chỉ, đổi tiếng,
   gọi danh sách căn. m.js không đụng location, fetch hay localStorage. */
(function () {
  'use strict';
  /* trang /m/<tên> đặt data-slug ở body; trang chi tiết đặt ở khung .rt-app (M-MAUD 11/12) */
  var slugEl = document.querySelector('[data-slug]');
  var slug = (slugEl && slugEl.getAttribute('data-slug')) || '';
  function lang() { return /[?&]lang=en\b/.test(location.search) ? 'en' : 'vi'; }
  function listings(params) {
    var qs = Object.keys(params || {}).map(function (k) { return encodeURIComponent(k) + '=' + encodeURIComponent(params[k]); }).join('&');
    return fetch('/api/m/' + encodeURIComponent(slug) + '/listings' + (qs ? '?' + qs : ''), { credentials: 'omit' })
      .then(function (r) { return r.ok ? r.json() : Promise.reject(r.status); });
  }
  /* MMAP 10/12: xin may chu cho dung ban do keo-phong (tinh 1 luot vao ngan sach thang). Moi loi/het gio -> {mode:'static'}. */
  function mapMode(ms) {
    var ctl = typeof AbortController === 'function' ? new AbortController() : null;
    var timer = ctl ? setTimeout(function () { ctl.abort(); }, ms || 8000) : 0;
    return fetch('/api/m/' + encodeURIComponent(slug) + '/mapmode', { credentials: 'omit', cache: 'no-store', signal: ctl ? ctl.signal : undefined })
      .then(function (r) { clearTimeout(timer); return r.ok ? r.json() : { mode: 'static' }; })
      .catch(function () { clearTimeout(timer); return { mode: 'static' }; });
  }
  function tabFromHash() { return location.hash === '#map' ? 'map' : 'list'; }
  function setHash(tab) { try { history.replaceState(null, '', tab === 'map' ? '#map' : '#list'); } catch (e) { /* ignore */ } }
  /* BROKERKHO-COMPARE 04/12: căn khách chọn để so sánh, nhớ trên máy (localStorage, theo từng trang); không phải dữ liệu nghiệp vụ. */
  var CMP_KEY = 'tn_m_cmp_' + slug;
  function cmpLoad() {
    try {
      var v = JSON.parse(localStorage.getItem(CMP_KEY) || '[]');
      return Array.isArray(v) ? v.filter(function (x) { return typeof x === 'string'; }) : [];
    } catch (e) { return []; }
  }
  function cmpSave(ids) {
    try { if (ids.length) localStorage.setItem(CMP_KEY, JSON.stringify(ids)); else localStorage.removeItem(CMP_KEY); } catch (e) { /* ignore */ }
  }
  function compareUrl(ids) {
    return '/m/' + encodeURIComponent(slug) + '/so-sanh?ids=' + ids.map(encodeURIComponent).join(',') + (lang() === 'en' ? '&lang=en' : '') + (isOwn() ? '&own=1' : '');
  }
  /* M-MAUD 11/12: «Danh sách xem» của trang (tim trên dòng/lưới/nổi bật/chi tiết), nhớ trên máy theo từng trang
     (localStorage, khoá cũ tn_m_saved_ của nút «Lưu căn», dữ liệu cũ giữ hết). Khanh 11/12 «Tách lưu và đặt»: danh sách
     KHÔNG giới hạn số căn; trần 5 căn chỉ áp cho MỘT buổi xem (bước xác nhận). Thứ tự = thứ tự thêm (căn mới nhất ở cuối). */
  var SAVED_KEY = 'tn_m_saved_' + slug, VIEW_MAX = 5;
  function savedSave(ids) {
    try { if (ids.length) localStorage.setItem(SAVED_KEY, JSON.stringify(ids)); else localStorage.removeItem(SAVED_KEY); } catch (e) { /* ignore */ }
  }
  function savedLoad() {
    try {
      var v = JSON.parse(localStorage.getItem(SAVED_KEY) || '[]');
      return Array.isArray(v) ? v.filter(function (x) { return typeof x === 'string'; }) : [];
    } catch (e) { return []; }
  }
  /* MASKMANY 10/12 + M-MAUD 11/12: «Đặt lịch xem» xin máy chủ một trang /s/ gồm các căn trong danh sách xem, ghi sẵn tối đa 5
     căn vào danh sách xem của trang đó (cùng khoá tn_sel_<token> mà trang /s/ đọc, cùng tên miền), rồi mở thẳng bước xác nhận
     (#dat-lich) của BOOKALL. */
  /* Khanh 11/12 «/m/ nhớ lịch đã đặt»: mỗi trang /s/ do /m/ tạo được nhớ theo tên trang (tn_m_ask_<tên>, 30 trang mới nhất);
     lịch đã gửi ở đó nằm trong tn_bk_<token> (bookStore của trang /s/, cùng tên miền). /m/ đọc lại và hỏi /s/<token>/booking-status. */
  var ASK_KEY = 'tn_m_ask_' + slug;
  function askTokens() {
    try { var v = JSON.parse(localStorage.getItem(ASK_KEY) || '[]'); return Array.isArray(v) ? v.filter(function (x) { return typeof x === 'string'; }) : []; }
    catch (e) { return []; }
  }
  function askRemember(token) {
    try { var v = askTokens().filter(function (x) { return x !== token; }); v.push(token); localStorage.setItem(ASK_KEY, JSON.stringify(v.slice(-30))); } catch (e) { /* ignore */ }
  }
  function bookings() {
    var out = [];
    askTokens().forEach(function (t) {
      try {
        var a = JSON.parse(localStorage.getItem('tn_bk_' + t) || '[]');
        if (Array.isArray(a)) a.forEach(function (x) { if (x && x.l && x.c) out.push({ t: t, l: String(x.l), c: String(x.c), s: x.s || '', a: x.a || 0, v: x.v || '', n: x.n || '', h: x.h || '' }); });
      } catch (e) { /* ignore */ }
    });
    return out;
  }
  function bookingDrop(e) {
    try {
      var k = 'tn_bk_' + e.t, a = JSON.parse(localStorage.getItem(k) || '[]');
      a = Array.isArray(a) ? a.filter(function (x) { return !(x && x.c === e.c); }) : [];
      if (a.length) localStorage.setItem(k, JSON.stringify(a)); else localStorage.removeItem(k);
    } catch (err) { /* ignore */ }
  }
  function bookingCall(e, what) {   /* what: 'booking-status' | 'booking-cancel' -> {s: status, j: json} */
    return fetch('/s/' + encodeURIComponent(e.t) + '/' + what, {
      method: 'POST', credentials: 'omit', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ code: e.c, lang: lang() })
    }).then(function (r) { return r.json().then(function (j) { return { s: r.status, j: j }; }, function () { return { s: r.status, j: {} }; }); });
  }
  function askMany(ids) {
    return fetch('/m/' + encodeURIComponent(slug) + '/askmany', {
      method: 'POST', credentials: 'omit', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ ids: ids, lang: lang() })
    }).then(function (r) { return r.ok ? r.json() : Promise.reject(r.status); })
      .then(function (d) {
        if (!d || !d.url || !d.token) return Promise.reject(0);
        try { localStorage.setItem('tn_sel_' + d.token, JSON.stringify(d.pick || [])); } catch (e) { /* ignore */ }
        askRemember(d.token);
        location.href = d.url + '#dat-lich';
      });
  }
  /* MPROFILE 10/12: kiểu xem khách chọn trên /m/ ('grid' | 'rows'), nhớ trên máy (localStorage của trang web công khai, chung
     mọi trang /m/); tuỳ chọn giao diện, không phải dữ liệu nghiệp vụ. '' = chưa chọn (theo kiểu MG đặt). */
  var VIEW_KEY = 'tn_m_view';
  function viewLoad() {
    try { var v = localStorage.getItem(VIEW_KEY); return v === 'grid' || v === 'rows' ? v : ''; } catch (e) { return ''; }
  }
  function viewSave(v) { try { localStorage.setItem(VIEW_KEY, v === 'grid' ? 'grid' : 'rows'); } catch (e) { /* ignore */ } }
  /* LISTINGREPORT L2 11/12/2026: ghi hành vi khách (lớp bọc duy nhất được gọi fetch/sendBeacon/localStorage/sessionStorage ở /m/).
     - Cờ «môi giới tự mở» (?own=1 từ nút «Xem như khách»): nhớ trong sessionStorage cho cả lượt xem; mọi link /m/ trên trang tự
       gắn ?own=1 khi bấm nên chi tiết căn, so sánh cũng mang cờ; có cờ thì không gửi gì.
     - Mã khách (Khanh Q1, 11/12): chuỗi ngẫu nhiên lưu 30 ngày trên máy khách này (localStorage), không tên, không số điện thoại;
       chỉ gửi trong yêu cầu «visit» để máy chủ đếm khách khác nhau (đã băm có muối). */
  var OWN_KEY = 'tn_m_own', VID_KEY = 'tn_m_vid', VID_DAYS = 30;
  function ownInit() {
    try { if (/[?&]own=1(&|$)/.test(location.search)) sessionStorage.setItem(OWN_KEY, '1'); } catch (e) { /* ignore */ }
  }
  function isOwn() {
    try { return sessionStorage.getItem(OWN_KEY) === '1'; } catch (e) { return /[?&]own=1(&|$)/.test(location.search); }
  }
  ownInit();
  function withOwn(href) {
    if (!isOwn() || !href || /[?&]own=1(&|$)/.test(href)) return href;
    var hash = '', i = href.indexOf('#');
    if (i >= 0) { hash = href.slice(i); href = href.slice(0, i); }
    return href + (href.indexOf('?') >= 0 ? '&' : '?') + 'own=1' + hash;
  }
  document.addEventListener('click', function (ev) {
    if (!isOwn()) return;
    var a = ev.target && ev.target.closest && ev.target.closest('a[href]');
    if (!a) return;
    var h = a.getAttribute('href') || '';
    if (/^\/m\//.test(h)) a.setAttribute('href', withOwn(h));
  }, true);
  function vidLoad() {
    try {
      var o = JSON.parse(localStorage.getItem(VID_KEY) || 'null');
      if (o && typeof o.v === 'string' && /^[A-Za-z0-9]{16,40}$/.test(o.v) && Date.now() - Number(o.t || 0) < VID_DAYS * 86400000) return o.v;
      var b = new Uint8Array(16), hex = '';
      (window.crypto || window.msCrypto).getRandomValues(b);
      for (var k = 0; k < b.length; k++) hex += ('0' + b[k].toString(16)).slice(-2);
      localStorage.setItem(VID_KEY, JSON.stringify({ v: hex, t: Date.now() }));
      return hex;
    } catch (e) { return ''; }
  }
  function srcLabel() {
    var el = document.querySelector('[data-src]');
    return (el && el.getAttribute('data-src')) || '';
  }
  function beacon(path, obj) {
    if (!slug || isOwn()) return;
    var url = '/m/' + encodeURIComponent(slug) + '/' + path, raw = JSON.stringify(obj);
    try {
      if (!(navigator.sendBeacon && navigator.sendBeacon(url, new Blob([raw], { type: 'application/json' })))) {
        fetch(url, { method: 'POST', credentials: 'omit', headers: { 'Content-Type': 'application/json' }, body: raw, keepalive: true });
      }
    } catch (e) { /* ignore */ }
  }
  function ev(kind) { beacon('ev', { kind: kind }); }
  function contact(channel) { beacon('contact', { channel: channel, src: srcLabel() }); }
  function seen(ids) { if (ids && ids.length) beacon('seen', { ids: ids.slice(0, 50) }); }
  /* một lần mỗi lượt xem + ngày: báo máy chủ «khách có mã này đã mở trang» (xem Q1) */
  function visit() {
    if (!slug || isOwn()) return;
    var day = new Date().toISOString().slice(0, 10), mark = slug + '|' + day;
    try { if (sessionStorage.getItem('tn_m_vping') === mark) return; } catch (e) { /* ignore */ }
    var vid = vidLoad();
    if (!vid) return;
    try { sessionStorage.setItem('tn_m_vping', mark); } catch (e) { /* ignore */ }
    beacon('ev', { kind: 'visit', vid: vid });
  }
  visit();
  window.MData = { slug: slug, isOwn: isOwn, ev: ev, contact: contact, seen: seen, lang: lang, listings: listings, mapMode: mapMode, tabFromHash: tabFromHash, setHash: setHash,
                   cmpLoad: cmpLoad, cmpSave: cmpSave, compareUrl: compareUrl,
                   savedLoad: savedLoad, savedSave: savedSave, viewMax: VIEW_MAX, askMany: askMany,
                   bookings: bookings, bookingDrop: bookingDrop, bookingCall: bookingCall, viewLoad: viewLoad, viewSave: viewSave };
})();
