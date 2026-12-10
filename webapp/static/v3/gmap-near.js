/* TrueNest v3 - RENTMAP 08/12 (chu du an quyet 08/12/2026): ban do keo-phong Google (Maps JavaScript API) cho o ghim cua khach thue.
 * Chi nap khi trang xin va may chu cho phep (GET /api/renter/near/mapmode dem luot, qua 9.000/thang thi tra static).
 * Khong cham lop nen tang Telegram, khong goi API cua app; mau chi qua token (doc tu CSS var cua phan tu). Moi loi (script khong nap,
 * qua ~4 giay, gm_authFailure) bao ve cho trang de trang ve lai anh tinh. Chua nap thi khong co mang nao toi Google. */
(function (root) {
  'use strict';
  var LOAD_MS = 4000;
  var BASE = 'https://maps.googleapis.com/maps/api/js';
  var state = 'idle';            /* idle | loading | ready | failed */
  var waiting = [];              /* ham cho ket qua nap */
  var authListeners = [];

  function settle(ok) {
    state = ok ? 'ready' : 'failed';
    var list = waiting; waiting = [];
    list.forEach(function (fn) { try { fn(ok); } catch (e) { /* mot nguoi nghe loi khong duoc chan nguoi khac */ } });
  }
  /* Google goi ham nay khi khoa bi tu choi (sai ten mien, het han muc...): ban do chet, trang phai ve lai anh tinh. */
  root.gm_authFailure = function () {
    state = 'failed';
    authListeners.slice().forEach(function (fn) { try { fn(); } catch (e) { /* bo qua */ } });
  };
  function onAuthFailure(fn) { authListeners.push(fn); }

  /** load(key, done, ms): done(true) khi google.maps san sang, done(false) khi loi/qua gio. Goi lai khong nap them lan nua. */
  function load(key, done, ms) {
    if (state === 'ready' && root.google && root.google.maps) { done(true); return; }
    if (state === 'failed') { done(false); return; }
    waiting.push(done);
    if (state === 'loading') return;
    state = 'loading';
    var timer = root.setTimeout(function () { if (state === 'loading') settle(false); }, ms || LOAD_MS);
    root.__tnGmapReady = function () { root.clearTimeout(timer); if (state === 'loading') settle(true); };
    var script = root.document.createElement('script');
    script.async = true;
    script.src = BASE + '?key=' + encodeURIComponent(key) + '&v=weekly&callback=__tnGmapReady';
    script.onerror = function () { root.clearTimeout(timer); if (state === 'loading') settle(false); };
    root.document.head.appendChild(script);
  }

  /* GMAPPIN 10/12: --b-btn / --b-btn-ink khong ton tai o tokens.css (v3 chi co --b-primary / --b-on-primary) nen ghim va vong ra mau den.
   * token(el, ten1, ten2...) thu lan luot cac bien, lay bien dau co gia tri; het bien moi roi ve den. */
  function token(el) {
    var cs = null, i, value;
    try { cs = root.getComputedStyle(el); } catch (e) { cs = null; }
    for (i = 1; cs && i < arguments.length; i++) {
      value = '';
      try { value = String(cs.getPropertyValue(arguments[i]) || '').trim(); } catch (e) { value = ''; }
      if (value) return value;
    }
    return 'rgb(0,0,0)';
  }

  /** create(el, o): o = { center:[lat,lon], zoom, onPick(lat, lon) }. Cham ban do hoac keo ghim -> onPick; setPin ve ghim + Circle. */
  function create(el, o) {
    var g = root.google.maps, marker = null, circle = null, listeners = [];
    var map = new g.Map(el, {
      center: { lat: o.center[0], lng: o.center[1] }, zoom: o.zoom || 13, gestureHandling: 'cooperative',
      disableDefaultUI: true, zoomControl: true, clickableIcons: false,
      styles: [{ featureType: 'poi', stylers: [{ visibility: 'off' }] }, { featureType: 'transit', stylers: [{ visibility: 'off' }] }]
    });
    listeners.push(map.addListener('click', function (e) { o.onPick(e.latLng.lat(), e.latLng.lng()); }));
    function setPin(lat, lon, radiusM, fit) {
      var at = { lat: lat, lng: lon }, fill = token(el, '--b-btn', '--b-primary');
      if (!marker) {
        marker = new g.Marker({
          map: map, position: at, draggable: true, clickable: true,
          icon: { path: g.SymbolPath.CIRCLE, scale: 8, fillColor: fill, fillOpacity: 1, strokeColor: token(el, '--b-btn-ink', '--b-on-primary'), strokeWeight: 2 }
        });
        listeners.push(marker.addListener('dragend', function (e) { o.onPick(e.latLng.lat(), e.latLng.lng()); }));
      } else marker.setPosition(at);
      if (!circle) circle = new g.Circle({ map: map, center: at, radius: radiusM, strokeColor: fill, strokeWeight: 2, fillColor: fill, fillOpacity: 0.14, clickable: false });
      else { circle.setCenter(at); circle.setRadius(radiusM); }
      if (fit !== false) map.fitBounds(circle.getBounds(), 24);      /* khung tu lui theo ban kinh */
    }
    function clear() {
      if (marker) { marker.setMap(null); marker = null; }
      if (circle) { circle.setMap(null); circle = null; }
    }
    function destroy() {
      clear();
      listeners.forEach(function (l) { try { l.remove(); } catch (e) { /* bo qua */ } });
      listeners = [];
    }
    return { setPin: setPin, clear: clear, destroy: destroy, map: map };
  }

  root.TrueNestGmapNear = { load: load, create: create, onAuthFailure: onAuthFailure, LOAD_MS: LOAD_MS,
    _reset: function () { state = 'idle'; waiting = []; authListeners = []; } };
})(window);
