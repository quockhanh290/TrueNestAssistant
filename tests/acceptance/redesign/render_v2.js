/* REDESIGN R2 round 0 helper (Claude Opus, 05/11; rule R21: Codex must not edit this file).
 * Renders one route of the real v2 front (ui2.js + one pages-*.js) in Node, without a browser,
 * from API data given by the Python test. Only the data loading and the DOM are stubbed:
 *   - UI.load(el, loader, render, opts) runs loader() and writes render(data) into el.innerHTML;
 *   - API.<anything>() resolves to input.api[<name>] (or {} when absent);
 *   - el.querySelector(sel) returns one stub element per selector, so the test reads
 *     the HTML written into e.g. [data-clients] or #d-body.
 * Input (stdin JSON): {"page": "pages-hub.js", "route": "/", "params": {}, "api": {"today": {...}, "profile": {...}}}
 * Output (stdout JSON): {"html": {selector: innerHTML}, "root": el.innerHTML}
 */
'use strict';
const fs = require('fs');
const path = require('path');
const vm = require('vm');

// R2A_V2_DIR: only for the round-0 self-check of these tests against a reference front copy; tests never set it.
const V2 = process.env.R2A_V2_DIR || path.resolve(__dirname, '..', '..', '..', 'webapp', 'static', 'v2');
const input = JSON.parse(fs.readFileSync(0, 'utf8'));

function anyStub() {
  const f = function () { return anyStub(); };
  return new Proxy(f, {
    get(t, k) {
      if (k === Symbol.toPrimitive) return () => '';
      if (k === 'then') return undefined;
      if (k === 'length') return 0;
      return anyStub();
    },
    apply() { return anyStub(); },
  });
}

function makeEl(sel) {
  const kids = {};
  const el = {
    _sel: sel, innerHTML: '', textContent: '', hidden: false, children: [], style: {},
    querySelector(s) { if (!kids[s]) kids[s] = makeEl(s); return kids[s]; },
    querySelectorAll() { return []; },
    addEventListener() {}, removeEventListener() {}, setAttribute() {}, getAttribute() { return null; },
    appendChild() {}, remove() {}, closest() { return null; },
    _kids: kids,
  };
  return el;
}

const routes = {};
const win = {
  setTimeout: (fn) => { try { fn(); } catch (e) { /* ignore */ } return 0; },
  clearTimeout() {}, addEventListener() {}, removeEventListener() {}, scrollTo() {}, pageYOffset: 0,
};
win.window = win;
win.TrueNestPlatform = anyStub();
win.TrueNestForms = anyStub();
win.TrueNestApp = {
  route(p, title, fn) { routes[p] = typeof fn === 'function' ? fn : title; },
  go() {}, refreshChrome() {}, setTitle() {},
};
const apiData = input.api || {};
win.TrueNestAPI = new Proxy({}, {
  get(t, k) {
    if (typeof k !== 'string') return undefined;
    return function () { return Promise.resolve(Object.prototype.hasOwnProperty.call(apiData, k) ? apiData[k] : {}); };
  },
});
const ctxObj = vm.createContext(Object.assign(win, { console, Promise, JSON, Math, Number, String, Object, Array, Date, RegExp, isFinite, encodeURIComponent, decodeURIComponent }));
win.globalThis = win;
function run(file) { vm.runInContext(fs.readFileSync(path.join(V2, file), 'utf8'), ctxObj, { filename: file }); }

run('ui2.js');
const UI = win.TrueNestUI;
UI.bindCalls = function () {};
UI.load = function (el, loader, render, opts) {
  let p;
  try { p = Promise.resolve(loader()); } catch (e) { p = Promise.reject(e); }
  const done = p.then(function (data) {
    el.innerHTML = render(data);
    if (opts && typeof opts.onData === 'function') { try { opts.onData(data); } catch (e) { /* DOM stub only */ } }
  });
  pending.push(done);
  return { reload() {} };
};
const pending = [];
run(input.page);

const fn = routes[input.route];
if (!fn) { process.stdout.write(JSON.stringify({ error: 'route not found: ' + input.route, routes: Object.keys(routes) })); process.exit(0); }
const root = makeEl('root');
fn({ el: root, params: input.params || {}, query: input.query || {}, setTitle() {} });

function collect(el, out) {
  Object.keys(el._kids).forEach(function (s) { out[s] = el._kids[s].innerHTML; collect(el._kids[s], out); });
  return out;
}
setTimeout(async function () {
  try { await Promise.all(pending); } catch (e) { process.stdout.write(JSON.stringify({ error: String(e && e.stack || e) })); return; }
  await new Promise((r) => setImmediate(r));
  process.stdout.write(JSON.stringify({ html: collect(root, {}), root: root.innerHTML }));
}, 0);
