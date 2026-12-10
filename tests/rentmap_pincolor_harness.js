// GMAPPIN 10/12: pin/circle colours of gmap-near.js with a fake page. usage: node rentmap_pincolor_harness.js '<json of css vars>'
const fs = require('fs');
const path = require('path');
const vars = JSON.parse(process.argv[2]);
const out = {};
function Marker(o) { out.icon = o.icon; this.addListener = () => ({ remove() {} }); this.setPosition = () => {}; this.setMap = () => {}; }
function Circle(o) { out.circle = { strokeColor: o.strokeColor, fillColor: o.fillColor }; this.getBounds = () => ({}); this.setCenter = () => {}; this.setRadius = () => {}; this.setMap = () => {}; }
function GMap() { this.addListener = () => ({ remove() {} }); this.fitBounds = () => {}; }
const win = {
  setTimeout, clearTimeout,
  getComputedStyle: () => ({ getPropertyValue: (n) => (n in vars ? ' ' + vars[n] + ' ' : '') }),
  document: {},
  google: { maps: { Map: GMap, Marker, Circle, SymbolPath: { CIRCLE: 0 } } },
};
const code = fs.readFileSync(path.join(__dirname, '..', 'webapp', 'static', 'v3', 'gmap-near.js'), 'utf8');
new Function('window', 'return (' + code.trim().replace(/;\s*$/, '') + ')')(win);
const m = win.TrueNestGmapNear.create({}, { center: [16, 108], onPick() {} });
m.setPin(16, 108, 500, false);
process.stdout.write(JSON.stringify({ fill: out.icon.fillColor, stroke: out.icon.strokeColor, circleStroke: out.circle.strokeColor, circleFill: out.circle.fillColor }));
