/* BROKER-KHO 03/12/2026: lớp dữ liệu duy nhất của trang /m/<tên> (như kho-data.js của /kho): đọc địa chỉ, đổi tiếng,
   gọi danh sách căn. m.js không đụng location hay fetch. */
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
  window.MData = { slug: slug, lang: lang, listings: listings, tabFromHash: tabFromHash, setHash: setHash };
})();
