// RENTERFIX 12/12 (lỗi 3): runs the pin block of webapp/static/v3/pages-r3-request.js in node with the dynamic Google map
// whose create() throws. usage: node gmap_create_fail_harness.js <create_throws 0|1>
// prints one JSON line: {html, created}
const fs = require('fs');
const path = require('path');
const [throws] = process.argv.slice(2);
let created = 0;
const win = {
  TrueNestApp: { route() {} }, TrueNestUI: {}, TrueNestForms: {},
  TrueNestR3: { esc: (s) => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/"/g, '&quot;'), ic() { return ''; }, fill() { return ''; } },
  TrueNestPlatform: { haptic: { success() {}, select() {} }, canLocate: () => false },
  TrueNestAPI: {
    renterNearMap: () => Promise.resolve({ map: { url: 'https://maps.example/static', m_per_pct: 118 } }),
    renterNearRead: () => Promise.reject({ status: 500 }),
    renterNearMapMode: () => Promise.resolve({ mode: 'dynamic', key: 'k', center: [16.04, 108.2] }),
  },
  TrueNestGmapNear: {
    load(key, cb) { cb(true); },
    onAuthFailure() {},
    create() {
      created += 1;
      if (throws === '1') throw new Error('google.maps.Map failed');
      return { setPin() {}, clear() {}, destroy() {} };
    },
  },
  document: { getElementById: () => null, querySelector: () => null,
    createElement: () => ({ setAttribute() {}, appendChild() {} }), head: { appendChild() {} } },
  setTimeout, clearTimeout,
};
process.on('unhandledRejection', () => {});
const code = fs.readFileSync(path.join(__dirname, '..', 'webapp', 'static', 'v3', 'pages-r3-request.js'), 'utf8');
new Function('window', 'return (' + code.trim().replace(/;\s*$/, '') + ')')(win);
const host = { innerHTML: '', addEventListener() {}, querySelector() { return null; } };
const t = (k) => '[' + k + ']';
win.TrueNestR3Near.create(host, { t, lang: 'vi', value: null, onPick() {}, onClear() {} });
setTimeout(() => { process.stdout.write(JSON.stringify({ html: host.innerHTML, created })); }, 60);
