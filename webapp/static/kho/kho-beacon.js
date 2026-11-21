/* /kho contact beacon (KHOREVIEW2 L3): when a visitor presses the Telegram link of a home on /kho/<id>, tell the server
 * once through KhoData.contactBeacon (no cookie, nothing but the home id). It draws nothing and never blocks the link. */
(function (root) {
  'use strict';
  if (!root.document || !root.KhoData) { return; }
  root.document.addEventListener('click', function (ev) {
    var a = ev.target && ev.target.closest ? ev.target.closest('a[href*="t.me/"]') : null;
    var host = root.document.getElementById('kho');
    var id = host && host.getAttribute('data-id');
    if (a && id) { root.KhoData.contactBeacon(id); }
  }, true);
})(typeof window !== 'undefined' ? window : globalThis);
