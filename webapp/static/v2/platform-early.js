/* TrueNest - LOP BOC NEN TANG (som): dat <html data-scheme> ngay khi trang bat dau ve (man cho), truoc khi CSS lon tai.
 * Nap dong bo ngay sau telegram-web-app.js. platform.js dung lai scheme() nay (mot nguon duy nhat).
 * Trong Telegram: theo colorScheme cua Telegram; ngoai Telegram: prefers-color-scheme. Bo mau mac dinh cl (khong can data-palette). */
(function (root) {
  'use strict';
  var doc = root.document;
  function scheme() {
    var t = root.Telegram && root.Telegram.WebApp;
    if (t && t.initData) return t.colorScheme === 'light' ? 'light' : 'dark';
    return (root.matchMedia && root.matchMedia('(prefers-color-scheme: light)').matches) ? 'light' : 'dark';
  }
  function apply() {
    try { doc.documentElement.setAttribute('data-scheme', scheme()); } catch (e) { /* khong chan viec nap trang */ }
  }
  root.TrueNestEarly = { scheme: scheme, apply: apply };
  apply();
})(window);
