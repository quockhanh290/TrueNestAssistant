// RENTMAP 08/12 (turn 2): the loader of webapp/static/v3/gmap-near.js with a fake page.
// usage: node rentmap_gmap_harness.js <scenario>   scenarios: ok | error | timeout | auth | twice
// prints one JSON line {results:[...], scripts:n, src, authCalls}
const fs = require('fs');
const path = require('path');
const scenario = process.argv[2];
const scripts = [];
const win = {
  setTimeout, clearTimeout,
  document: { createElement: () => ({}), head: { appendChild: (s) => scripts.push(s) } },
};
const code = fs.readFileSync(path.join(__dirname, '..', 'webapp', 'static', 'v3', 'gmap-near.js'), 'utf8');
new Function('window', 'return (' + code.trim().replace(/;\s*$/, '') + ')')(win);
const G = win.TrueNestGmapNear;
const results = [];
let authCalls = 0;
G.onAuthFailure(() => { authCalls += 1; });
G.load('KEY', (ok) => results.push(ok), 150);
if (scenario === 'twice') G.load('KEY', (ok) => results.push(ok), 150);
setTimeout(() => {
  if (scenario === 'ok' || scenario === 'twice' || scenario === 'auth') {
    win.google = { maps: { Map: function () {} } };
    win.__tnGmapReady();
  }
  if (scenario === 'error') scripts[0].onerror();
  setTimeout(() => {
    if (scenario === 'auth') win.gm_authFailure();
    // after a failure the loader must keep answering false (the page stays on the static image)
    let later = null;
    G.load('KEY', (ok) => { later = ok; }, 150);
    process.stdout.write(JSON.stringify({ results, scripts: scripts.length, src: scripts[0] && scripts[0].src, authCalls, later }));
  }, scenario === 'timeout' ? 300 : 20);
}, 10);
