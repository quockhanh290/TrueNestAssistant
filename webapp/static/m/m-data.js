/* BROKER-KHO 03/12/2026: lớp dữ liệu duy nhất của trang /m/<tên> (như kho-data.js của /kho): đọc địa chỉ, đổi tiếng,
   gọi danh sách căn. m.js không đụng location, fetch hay localStorage. */
(function () {
  'use strict';
  var slug = (document.body && document.body.getAttribute('data-slug')) || '';
  function lang() { return /[?&]lang=en\b/.test(location.search) ? 'en' : 'vi'; }
  function listings(params) {
    var qs = Object.keys(params || {}).map(function (k) { return encodeURIComponent(k) + '=' + encodeURIComponent(params[k]); }).join('&');
    return fetch('/api/m/' + encodeURIComponent(slug) + '/listings' + (qs ? '?' + qs : ''), { credentials: 'omit' })
      .then(function (r) { return r.ok ? r.json() : Promise.reject(r.status); });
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
  window.MData = { slug: slug, lang: lang, listings: listings, tabFromHash: tabFromHash, setHash: setHash,
                   cmpLoad: cmpLoad, cmpSave: cmpSave, compareUrl: compareUrl };
})();
