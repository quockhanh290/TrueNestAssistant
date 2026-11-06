/* REDESIGN R2b round 0 helper (Claude Opus, 05/11; rule R21: Codex must not edit this file).
 * Reads the real listing edit form of the v2 front (ui2.js + pages-forms.js) in Node, without a browser.
 * TrueNestForms.create(ctx, cfg) is stubbed to capture cfg; cfg.load() runs against input.api
 * (API.<name>() resolves to input.api[<name>] or {}), so the test sees the real field list and
 * the real values the form would show for a given GET /api/listing/<id> JSON.
 * Input (stdin JSON): {"route": "/listings/:id/edit", "params": {"id": "..."}, "api": {"listing": {...}}}
 * Output (stdout JSON): {"fields": [{"section", "name", "type", "label", "required"}], "values": {...}}
 */
'use strict';
const fs = require('fs');
const path = require('path');
const vm = require('vm');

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

const routes = {};
let captured = null;
const win = {
  setTimeout: (fn) => { try { fn(); } catch (e) { /* ignore */ } return 0; },
  clearTimeout() {}, addEventListener() {}, removeEventListener() {}, scrollTo() {}, pageYOffset: 0,
};
win.window = win;
win.TrueNestPlatform = anyStub();
win.TrueNestForms = new Proxy({}, {
  get(t, k) {
    if (k === 'create') return function (ctx, cfg) { captured = cfg; return {}; };
    return anyStub();
  },
});
win.TrueNestApp = { route(p, title, fn) { routes[p] = typeof fn === 'function' ? fn : title; }, go() {}, refreshChrome() {}, setTitle() {} };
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
run('pages-forms.js');
const fn = routes[input.route];
if (!fn) { process.stdout.write(JSON.stringify({ error: 'route not found: ' + input.route })); process.exit(0); }
fn({ el: { innerHTML: '', querySelector() { return null; }, addEventListener() {} }, params: input.params || {}, query: {}, setTitle() {} });
if (!captured) { process.stdout.write(JSON.stringify({ error: 'TrueNestForms.create was not called' })); process.exit(0); }

const fields = [];
(captured.sections || []).forEach(function (s) {
  (s.fields || []).forEach(function (f) {
    fields.push({ section: s.title || '', name: f.name, type: f.type || '', label: f.label || '', required: !!f.required });
  });
});
Promise.resolve(typeof captured.load === 'function' ? captured.load() : {}).then(function (loaded) {
  process.stdout.write(JSON.stringify({ fields: fields, values: (loaded && loaded.values) || {} }));
}, function (e) {
  process.stdout.write(JSON.stringify({ error: String(e && e.stack || e), fields: fields }));
});
