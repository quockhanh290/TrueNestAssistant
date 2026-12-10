/* ban do minh hoa cho anh landing: thay Google Maps JS (khong co khoa), ve o ban do + ghim + vong ban kinh bang DOM */
(function () {
  var BASE = { lat: 16.0544, lng: 108.2022 }, IMG = 'https://tile.local/map.png', S0 = 1000;
  function mpp(lat, z) { return 156543.03 * Math.cos(lat * Math.PI / 180) / Math.pow(2, z); }
  function fix(el, c) { if (!c || /^rgb\(0, ?0, ?0\)$/.test(c)) { var v = getComputedStyle(el).getPropertyValue('--b-primary'); return (v && v.trim()) || '#b4502d'; } return c; }
  function Map(el, o) {
    var self = this; this.el = el; this.z = o.zoom || 13; this.c = { lat: o.center.lat, lng: o.center.lng }; this.items = []; this.ls = {};
    el.style.overflow = 'hidden'; el.style.backgroundColor = '#ece6da';
    el.style.backgroundImage = 'url(' + IMG + ')'; el.style.backgroundRepeat = 'no-repeat';
    el.addEventListener('click', function (e) {
      if (e.target !== el && !e.target.hasAttribute('data-gm-layer')) return;
      var r = el.getBoundingClientRect(), p = self.unproject(e.clientX - r.left, e.clientY - r.top);
      (self.ls.click || []).forEach(function (f) { f({ latLng: { lat: function () { return p.lat; }, lng: function () { return p.lng; } } }); });
    });
    this.draw();
  }
  Map.prototype.size = function () { return [this.el.clientWidth || 340, this.el.clientHeight || 220]; };
  Map.prototype.project = function (lat, lng) {
    var s = this.size(), m = mpp(this.c.lat, this.z), k = Math.cos(this.c.lat * Math.PI / 180);
    return { x: s[0] / 2 + (lng - this.c.lng) * 111320 * k / m, y: s[1] / 2 - (lat - this.c.lat) * 110540 / m };
  };
  Map.prototype.unproject = function (x, y) {
    var s = this.size(), m = mpp(this.c.lat, this.z), k = Math.cos(this.c.lat * Math.PI / 180);
    return { lat: this.c.lat - (y - s[1] / 2) * m / 110540, lng: this.c.lng + (x - s[0] / 2) * m / (111320 * k) };
  };
  Map.prototype.draw = function () {
    var p = this.project(BASE.lat, BASE.lng), S = S0 * Math.pow(2, this.z - 13);
    this.el.style.backgroundSize = S + 'px ' + S + 'px';
    this.el.style.backgroundPosition = (p.x - S / 2) + 'px ' + (p.y - S / 2) + 'px';
    this.items.forEach(function (it) { it.draw(); });
  };
  Map.prototype.addListener = function (n, f) { var self = this; (this.ls[n] = this.ls[n] || []).push(f); return { remove: function () { self.ls[n] = (self.ls[n] || []).filter(function (x) { return x !== f; }); } }; };
  Map.prototype.fitBounds = function (b) {
    var s = this.size(), want = Math.min(s[0], s[1]) * 0.62;
    this.c = { lat: b.c.lat, lng: b.c.lng };
    var k = Math.cos(b.c.lat * Math.PI / 180);
    this.z = Math.log2(156543.03 * k * want / (2 * b.r)); this.draw();
  };
  function layer(map, cls) { var d = document.createElement('div'); d.setAttribute('data-gm-layer', cls); d.style.position = 'absolute'; d.style.pointerEvents = 'none'; map.el.appendChild(d); return d; }
  function Marker(o) {
    this.map = o.map; this.pos = o.position; this.icon = o.icon || {}; this.ls = {}; this.map.items.push(this);
    this.d = layer(this.map, 'pin'); this.d.style.zIndex = 3; this.draw();
  }
  Marker.prototype.draw = function () {
    if (!this.map) { this.d.style.display = 'none'; return; }
    var p = this.map.project(this.pos.lat, this.pos.lng), r = (this.icon.scale || 8) + 4;
    var st = this.d.style; st.display = 'block'; st.width = st.height = (2 * r) + 'px'; st.left = (p.x - r) + 'px'; st.top = (p.y - r) + 'px'; st.borderRadius = '50%';
    st.background = fix(this.map.el, this.icon.fillColor); st.border = '3px solid ' + '#fff'; st.boxSizing = 'border-box';
    st.boxShadow = '0 2px 6px rgba(0,0,0,.35)';
  };
  Marker.prototype.setPosition = function (p) { this.pos = p; this.draw(); };
  Marker.prototype.setMap = function (m) { this.map = m; if (!m) this.d.style.display = 'none'; };
  Marker.prototype.addListener = function () { return { remove: function () {} }; };
  function Circle(o) {
    this.map = o.map; this.c = o.center; this.r = o.radius; this.o = o; this.map.items.push(this);
    this.d = layer(this.map, 'circle'); this.d.style.zIndex = 2; this.draw();
  }
  Circle.prototype.draw = function () {
    if (!this.map) { this.d.style.display = 'none'; return; }
    var p = this.map.project(this.c.lat, this.c.lng), m = mpp(this.map.c.lat, this.map.z), rp = this.r / m, st = this.d.style;
    st.display = 'block'; st.width = st.height = (2 * rp) + 'px'; st.left = (p.x - rp) + 'px'; st.top = (p.y - rp) + 'px'; st.borderRadius = '50%';
    var fc = fix(this.map.el, this.o.fillColor); st.border = '2px solid ' + fc; st.opacity = 1; st.boxSizing = 'border-box';
    st.backgroundColor = 'transparent';
    st.boxShadow = 'inset 0 0 0 999px color-mix(in srgb, ' + fc + ' 16%, transparent)';
  };
  Circle.prototype.setCenter = function (c) { this.c = c; this.draw(); };
  Circle.prototype.setRadius = function (r) { this.r = r; this.draw(); };
  Circle.prototype.setMap = function (m) { this.map = m; if (!m) this.d.style.display = 'none'; };
  Circle.prototype.getBounds = function () { return { c: this.c, r: this.r }; };
  window.google = { maps: { Map: Map, Marker: Marker, Circle: Circle, SymbolPath: { CIRCLE: 0 } } };
  setTimeout(function () { if (window.__tnGmapReady) window.__tnGmapReady(); }, 30);
})();
