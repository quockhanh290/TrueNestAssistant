/* MMAP 10/12/2026 (Khanh chon phuong an B): ban do Google Maps JS keo-phong cho tab Ban do cua trang /m/<ten>.
 * Chi duoc nap khi bam tab (m.js nap sau khi may chu cho phep va google.maps da san sang). Moi can mot vong tron ban kinh cap phuong
 * (D34: khong lo duong, toa, so nha). Vong gan nhau gop thanh MOT vong cung kieu + so can o giua (m-cluster.js seeds); cham vong (don hay
 * nhom) -> danh sach dong can ngay duoi ban do, cung kieu dong tab Danh sach (Khanh duyet 10/12/2026, thay the noi + phong vao).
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
    wrap.appendChild(el);
    box.appendChild(wrap);
    /* Khanh 10/12: cham vong -> danh sach can ngay DUOI ban do (dong can giong tab Danh sach), khong the noi de len ban do. */
    var below = make('div', 'kb-gm__picked'); below.hidden = true;
    box.appendChild(below);
    box.appendChild(make('p', 'v3-sub kh-note kb-gm__note', box.getAttribute('data-note') || ''));

    var map = new g.Map(el, {
      center: { lat: homes[0].lat, lng: homes[0].lng }, zoom: 12, gestureHandling: 'cooperative',
      disableDefaultUI: true, zoomControl: true, clickableIcons: false, styles: mapStyles(el)
    });
    var circles = homes.map(function (h) {
      var c = new g.Circle({ center: { lat: h.lat, lng: h.lng }, radius: h.r, clickable: true, zIndex: 1 });
      c.addListener('click', function () { pick([homes.indexOf(h)], c); });
      return c;
    });
    var markers = [], groupCircles = [], selected = null, listeners = [], dead = false;

    function paint() {
      var fill = tok(el, '--b-primary');
      circles.concat(groupCircles).forEach(function (c) {
        var on = c === selected;
        c.setOptions({ strokeColor: fill, strokeWeight: on ? 3 : 2, fillColor: fill, fillOpacity: on ? 0.3 : 0.14 });
      });
    }
    function closeCard() { below.hidden = true; below.textContent = ''; selected = null; paint(); }
    /* Dong can: chep dong .v3-lr cua tab Danh sach (cung du lieu, cung kieu); khong co thi dung dong toi gian. */
    function rowFor(h) {
      var src = doc.querySelector('[data-list-panel] .v3-lr[data-id="' + String(h.id).replace(/"/g, '') + '"]');
      if (src) { var r = src.cloneNode(true); r.hidden = false; r.classList.remove('is-picked'); return r; }
      var a = make('a', 'v3-lr'); a.href = h.href;
      a.appendChild(make('b', 'v3-num', h.price || h.title)); a.appendChild(make('span', '', h.title));
      return a;
    }
    function pick(members, c) {
      selected = c; paint();
      below.textContent = '';
      var n = members.length;
      var head = make('div', 'kb-gm__ph');
      head.appendChild(make('span', '', (n === 1 ? box.getAttribute('data-n1') : box.getAttribute('data-n') || '{n}').replace('{n}', String(n))));
      var x = make('button', 'kb-gm__x', '×');
      x.type = 'button'; x.setAttribute('aria-label', box.getAttribute('data-m10') || '');
      x.addEventListener('click', closeCard);
      head.appendChild(x);
      var lst = make('div', 'v3-lst kb-gm__lst');
      members.forEach(function (i) { lst.appendChild(rowFor(homes[i])); });
      below.appendChild(head); below.appendChild(lst);
      below.hidden = false;
      var r = below.getBoundingClientRect();
      if (r.bottom > (root.innerHeight || 0)) below.scrollIntoView({ block: 'nearest', behavior: 'smooth' });
    }
    /* Khanh 11/12: bo loc dung chung voi tab Danh sach. allow = null (tat ca) hoac {id: true}; can khong khop an ca vong. */
    var allow = null;
    function refresh() {
      if (dead) return;
      var idx = [];
      homes.forEach(function (h, i) { if (!allow || allow[h.id]) idx.push(i); else circles[i].setMap(null); });
      var parts = root.MMapCluster.seeds(idx.map(function (i) { return homes[i]; }), map.getZoom());
      parts.forEach(function (p) { p.members = p.members.map(function (k) { return idx[k]; }); });
      if (selected && groupCircles.indexOf(selected) >= 0) closeCard();
      markers.forEach(function (m) { m.setMap(null); });
      groupCircles.forEach(function (c) { c.setMap(null); });
      markers = []; groupCircles = [];
      var fill = tok(el, '--b-primary'), ink = tok(el, '--b-on-primary'), tpl = box.getAttribute('data-n') || '';
      parts.forEach(function (p) {
        /* Khanh 11/12: moi vong deu co so, ke ca vong 1 can («1 can thi hien 1») */
        var gc;
        if (p.members.length === 1) {
          gc = circles[p.members[0]]; gc.setMap(map);
        } else {
          p.members.forEach(function (i) { circles[i].setMap(null); if (circles[i] === selected) closeCard(); });
          gc = new g.Circle({ map: map, center: { lat: p.lat, lng: p.lng }, radius: p.r, clickable: true, zIndex: 1 });
          gc.addListener('click', function () { pick(p.members, gc); });
          groupCircles.push(gc);
        }
        var m = new g.Marker({
          map: map, position: { lat: p.lat, lng: p.lng }, title: (p.members.length === 1 ? (box.getAttribute('data-n1') || '') : tpl.replace('{n}', String(p.members.length))), zIndex: 2,
          label: { text: String(p.members.length), color: ink, fontWeight: '700', fontSize: '12px' },
          icon: { path: g.SymbolPath.CIRCLE, scale: 11, fillColor: fill, fillOpacity: 1, strokeColor: ink, strokeWeight: 2 }
        });
        m.addListener('click', function () { pick(p.members, gc); });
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
      if (below.parentNode) below.parentNode.removeChild(below);
      var note = box.querySelector('.kb-gm__note');
      if (note && note.parentNode) note.parentNode.removeChild(note);
    }
    function filter(ids) {
      if (ids) { allow = {}; ids.forEach(function (id) { allow[id] = true; }); } else allow = null;
      closeCard(); refresh();
      var b = new g.LatLngBounds(), n = 0;
      homes.forEach(function (h, i) { if (!allow || allow[h.id]) { b.union(circles[i].getBounds()); n++; } });
      if (n) map.fitBounds(b, 24);
    }
    return { destroy: destroy, map: map, filter: filter };
  }

  root.MMap = { render: render };
})(window);
