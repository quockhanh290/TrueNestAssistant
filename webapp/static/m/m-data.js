/* BROKER-KHO 03/12/2026: lớp dữ liệu duy nhất của trang /m/<tên> (như kho-data.js của /kho): đọc địa chỉ, đổi tiếng,
   gọi danh sách căn. m.js không đụng location, fetch hay localStorage. */
(function () {
  'use strict';
  /* trang /m/<tên> đặt data-slug ở body; trang chi tiết đặt ở nút «Lưu căn» (BROKERKHO-SHORTLIST 04/12) */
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
    return '/m/' + encodeURIComponent(slug) + '/so-sanh?ids=' + ids.map(encodeURIComponent).join(',') + (lang() === 'en' ? '&lang=en' : '');
  }
  /* BROKERKHO-SHORTLIST 04/12: căn khách bấm «Lưu căn», nhớ trên máy theo từng trang (localStorage); «Mở trong Telegram» xin
     máy chủ một link t.me rồi chuyển trang. */
  var SAVED_KEY = 'tn_m_saved_' + slug;
  function savedLoad() {
    try {
      var v = JSON.parse(localStorage.getItem(SAVED_KEY) || '[]');
      return Array.isArray(v) ? v.filter(function (x) { return typeof x === 'string'; }) : [];
    } catch (e) { return []; }
  }
  function savedSave(ids) {
    try { if (ids.length) localStorage.setItem(SAVED_KEY, JSON.stringify(ids)); else localStorage.removeItem(SAVED_KEY); } catch (e) { /* ignore */ }
  }
  function handoff(ids) {
    return fetch('/m/' + encodeURIComponent(slug) + '/shortlist', {
      method: 'POST', credentials: 'omit', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ ids: ids })
    }).then(function (r) { return r.ok ? r.json() : Promise.reject(r.status); })
      .then(function (d) { if (d && d.url) location.href = d.url; else return Promise.reject(0); });
  }
  /* MASKMANY 10/12: «Đặt lịch xem» xin máy chủ một trang /s/ gồm các căn đã lưu, ghi sẵn tối đa 5 căn đầu vào danh sách xem
     của trang đó (cùng khoá tn_sel_<token> mà trang /s/ đọc, cùng tên miền), rồi chuyển trang. */
  function askMany(ids) {
    return fetch('/m/' + encodeURIComponent(slug) + '/askmany', {
      method: 'POST', credentials: 'omit', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ ids: ids, lang: lang() })
    }).then(function (r) { return r.ok ? r.json() : Promise.reject(r.status); })
      .then(function (d) {
        if (!d || !d.url || !d.token) return Promise.reject(0);
        try { localStorage.setItem('tn_sel_' + d.token, JSON.stringify(d.pick || [])); } catch (e) { /* ignore */ }
        location.href = d.url;
      });
  }
  /* MPROFILE 10/12: kiểu xem khách chọn trên /m/ ('grid' | 'rows'), nhớ trên máy (localStorage của trang web công khai, chung
     mọi trang /m/); tuỳ chọn giao diện, không phải dữ liệu nghiệp vụ. '' = chưa chọn (theo kiểu MG đặt). */
  var VIEW_KEY = 'tn_m_view';
  function viewLoad() {
    try { var v = localStorage.getItem(VIEW_KEY); return v === 'grid' || v === 'rows' ? v : ''; } catch (e) { return ''; }
  }
  function viewSave(v) { try { localStorage.setItem(VIEW_KEY, v === 'grid' ? 'grid' : 'rows'); } catch (e) { /* ignore */ } }
  window.MData = { slug: slug, lang: lang, listings: listings, mapMode: mapMode, tabFromHash: tabFromHash, setHash: setHash,
                   cmpLoad: cmpLoad, cmpSave: cmpSave, compareUrl: compareUrl,
                   savedLoad: savedLoad, savedSave: savedSave, handoff: handoff, askMany: askMany, viewLoad: viewLoad, viewSave: viewSave };
})();
