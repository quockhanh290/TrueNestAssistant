// RENTMAP 08/12: runs the pin block of webapp/static/v3/pages-r3-request.js in node with a minimal fake page.
// usage: node rentmap_near_harness.js <can_locate 0|1> <has_map_api 0|1> <map_ok 0|1> [value_json]
// prints one JSON line: {html, parse}
const fs = require('fs');
const path = require('path');
const [canLocate, hasApi, mapOk, valueJson] = process.argv.slice(2);
const listeners = [];
const win = {
  TrueNestApp: { route() {} }, TrueNestUI: {}, TrueNestForms: {},
  TrueNestR3: { esc: (s) => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/"/g, '&quot;'), ic() { return ''; }, fill() { return ''; } },
  TrueNestPlatform: { haptic: { success() {}, select() {} } },
  TrueNestAPI: {},
  document: { getElementById: () => null, createElement: () => ({ setAttribute() {} }), head: { appendChild() {} } },
  setTimeout, clearTimeout,
};
if (canLocate === '1') { win.TrueNestPlatform.canLocate = () => true; win.TrueNestPlatform.getLocation = (cb) => cb(null, { lat: 16.05, lon: 108.2 }); }
else { win.TrueNestPlatform.canLocate = () => false; }
if (hasApi === '1') {
  win.TrueNestAPI.renterNearMap = () => (mapOk === '1'
    ? Promise.resolve({ map: { url: 'https://maps.example/x', m_per_pct: 118 } }) : Promise.reject({ status: 500 }));
  win.TrueNestAPI.renterNearRead = () => Promise.reject({ status: 500 });
}
const code = fs.readFileSync(path.join(__dirname, '..', 'webapp', 'static', 'v3', 'pages-r3-request.js'), 'utf8');
new Function('window', 'return (' + code.trim().replace(/;\s*$/, '') + ')')(win);   // the file is (function (root) {...})(window);
const host = { innerHTML: '', addEventListener() {}, querySelector() { return null; } };
const t = (k) => '[' + k + ']';
win.TrueNestR3Near.create(host, { t, lang: 'vi', value: valueJson ? JSON.parse(valueJson) : null, onPick() {}, onClear() {} });
setTimeout(() => {
  const parse = ['0.5', '10', '10.5', '1.5 km', '1,5km', '0.3', '2.2', 'abc'].map((v) => win.TrueNestR3Near.parseKm(v));
  process.stdout.write(JSON.stringify({ html: host.innerHTML, parse }));
}, 30);
