/* MMAP 10/12/2026 (Khanh chon phuong an B): ban do Google Maps JS keo-phong cho tab Ban do cua trang /m/<ten>.
 * Chi duoc nap khi bam tab (m.js nap sau khi may chu cho phep va google.maps da san sang). Moi can mot vong tron ban kinh cap phuong
 * (D34: khong lo duong, toa, so nha); thu nho thi gom cum (m-cluster.js); cham vong -> the nho, cham the -> chi tiet can; cham cum -> phong vao.
 * gestureHandling 'cooperative': tren dien thoai mot ngon van cuon trang, hai ngon moi keo/phong ban do; may tinh can Ctrl + cuon.
 * Mau chi lay tu bien token cua trang (--b-primary, --b-on-primary...), khong ma mau nao viet o day. Khong cham mang: du lieu nam trong HTML. */
(function (root) {
  'use strict';
  var doc = root.document;

  function tok(el, name) {
    var v = '';
    try { v = String(root.getComputedStyle(el).getPropertyValue(name) || '').trim(); } catch (e) { v = ''; }
    return v || 'rgb(0,0,0)';
  }
  function make(tag, cls, text) {
    var n = doc.createElement(tag);
    if (cls) n.className = cls;
    if (text !== undefined) n.textContent = text;
    return n;
  }
  function isDark() { return doc.documentElement.getAttribute('data-scheme') === 'dark'; }

  /* Kieu ban do: tat diem quan tam; che do toi dung mau cua token (khong ma mau rieng). */
  function mapStyles(el) {
    var s = [{ featureType: 'poi', stylers: [{ visibility: 'off' }] }, { featureType: 'transit', stylers: [{ visibility: 'off' }] }];
    if (!isDark()) return s;
    return s.concat([
      { elementType: 'geometry', stylers: [{ color: tok(el, '--b-surface-2') }] },
      { elementType: 'labels.text.fill', stylers: [{ color: tok(el, '--b-ink-2') }] },
      { elementType: 'labels.text.stroke', stylers: [{ color: tok(el, '--b-bg') }] },
      { featureType: 'water', elementType: 'geometry', stylers: [{ color: tok(el, '--b-line') }] },
      { featureType: 'road', elementType: 'geometry', stylers: [{ color: tok(el, '--b-line') }] }
    ]);
  }

  /** render(box, o): box = .kb-gm co <script data-gmap-data>; o.onFail() khi khoa bi tu choi sau khi da ve. Tra ve { destroy }. */
  function render(box, o) {
    var g = root.google.maps;
    var homes = JSON.parse(box.querySelector('[data-gmap-data]').textContent || '[]');
    if (!homes.length) throw new Error('no homes');
    var wrap = make('div', 'kb-gm__live');
    var el = make('div', 'kb-gm__map');
    var card = make('div', 'kb-card'); card.hidden = true;
    wrap.appendChild(el); wrap.appendChild(card);
    box.appendChild(wrap);
    box.appendChild(make('p', 'v3-sub kh-note kb-gm__note', box.getAttribute('data-note') || ''));

    var map = new g.Map(el, {
      center: { lat: homes[0].lat, lng: homes[0].lng }, zoom: 12, gestureHandling: 'cooperative',
      disableDefaultUI: true, zoomControl: true, clickableIcons: false, styles: mapStyles(el)
    });
    var circles = homes.map(function (h) {
      var c = new g.Circle({ center: { lat: h.lat, lng: h.lng }, radius: h.r, clickable: true, zIndex: 1 });
      c.addListener('click', function () { openCard(h, c); });
      return c;
    });
    var markers = [], selected = null, listeners = [], dead = false;

    function paint() {
      var fill = tok(el, '--b-primary');
      circles.forEach(function (c) {
        var on = c === selected;
        c.setOptions({ strokeColor: fill, strokeWeight: on ? 3 : 2, fillColor: fill, fillOpacity: on ? 0.3 : 0.14 });
      });
    }
    function closeCard() { card.hidden = true; selected = null; paint(); }
    function openCard(h, c) {
      selected = c; paint();
      card.textContent = '';
      var a = make('a', 'kb-card__a');
      a.href = h.href;
      var ph = make('span', 'kb-card__ph');
      if (h.photo) { var im = make('img'); im.alt = ''; im.src = h.photo; ph.appendChild(im); }
      var t = make('span', 'kb-card__t');
      t.appendChild(make('b', 'v3-num', h.price || h.title));
      t.appendChild(make('span', '', h.price ? h.title : ''));
      t.appendChild(make('small', '', h.area));
      a.appendChild(ph); a.appendChild(t);
      a.appendChild(make('span', 'kb-card__go', box.getAttribute('data-m9') || ''));
      var x = make('button', 'kb-card__x', '×');
      x.type = 'button'; x.setAttribute('aria-label', box.getAttribute('data-m10') || '');
      x.addEventListener('click', closeCard);
      card.appendChild(a); card.appendChild(x);
      card.hidden = false;
    }

    function refresh() {
      if (dead) return;
      var parts = root.MMapCluster.cluster(homes, map.getZoom());
      markers.forEach(function (m) { m.setMap(null); });
      markers = [];
      var fill = tok(el, '--b-primary'), ink = tok(el, '--b-on-primary'), tpl = box.getAttribute('data-m7') || '';
      parts.forEach(function (p) {
        if (p.members.length === 1) { circles[p.members[0]].setMap(map); return; }
        p.members.forEach(function (i) { circles[i].setMap(null); if (circles[i] === selected) closeCard(); });
        var m = new g.Marker({
          map: map, position: { lat: p.lat, lng: p.lng }, title: tpl.replace('{n}', String(p.members.length)),
          label: { text: String(p.members.length), color: ink, fontWeight: '700', fontSize: '13px' },
          icon: { path: g.SymbolPath.CIRCLE, scale: 17, fillColor: fill, fillOpacity: 1, strokeColor: ink, strokeWeight: 2 }
        });
        m.addListener('click', function () {
          var b = new g.LatLngBounds();
          p.members.forEach(function (i) { b.extend({ lat: homes[i].lat, lng: homes[i].lng }); });
          var z = map.getZoom();
          map.fitBounds(b, 48);
          g.event.addListenerOnce(map, 'idle', function () { if (map.getZoom() <= z) map.setZoom(z + 2); });
        });
        markers.push(m);
      });
      paint();
    }

    var bounds = new g.LatLngBounds();
    circles.forEach(function (c) { c.setMap(map); });
    circles.forEach(function (c) { bounds.union(c.getBounds()); });
    map.fitBounds(bounds, 24);
    listeners.push(map.addListener('zoom_changed', refresh));
    listeners.push(map.addListener('click', closeCard));
    g.event.addListenerOnce(map, 'idle', refresh);

    var watcher = null;
    if (root.MutationObserver) {
      watcher = new root.MutationObserver(function () { map.setOptions({ styles: mapStyles(el) }); refresh(); });
      watcher.observe(doc.documentElement, { attributes: true, attributeFilter: ['data-scheme', 'data-palette'] });
    }
    if (root.TrueNestGmapNear && root.TrueNestGmapNear.onAuthFailure) root.TrueNestGmapNear.onAuthFailure(function () { if (!dead && o && o.onFail) o.onFail(); });

    function destroy() {
      dead = true;
      if (watcher) watcher.disconnect();
      markers.forEach(function (m) { m.setMap(null); });
      circles.forEach(function (c) { c.setMap(null); });
      listeners.forEach(function (l) { try { l.remove(); } catch (e) { /* bo qua */ } });
      if (wrap.parentNode) wrap.parentNode.removeChild(wrap);
      var note = box.querySelector('.kb-gm__note');
      if (note && note.parentNode) note.parentNode.removeChild(note);
    }
    return { destroy: destroy, map: map };
  }

  root.MMap = { render: render };
})(window);
