/* REGEN / DESCFROMPOST acceptance: run the real mini app scripts in node.
 *
 * ACCEPTANCE FILE (rule R21): written by the gate; Codex must not edit it.
 *
 * Loads every v2 script that index.html loads (except the Telegram SDK,
 * platform.js and router.js, which are replaced by small stand-ins), against a
 * live webapp/server.py on 127.0.0.1. fetch goes to that server for real, so a
 * click in the page writes the real database.
 *
 * argv: base broker route paramsJson planJson v2dir
 *   plan = { steps: [ { click: "label text" } ... ], confirm: true|false }
 * prints one JSON line: { ok, error, snapshots: [ { html, buttons } ... ],
 *   requests: [ {method, url} ], confirms: [ text ], toasts: [ text ] }
 */
'use strict';
const fs = require('fs'), path = require('path'), vm = require('vm');
const [base, broker, routePattern, paramsJson, planJson, v2dir] = process.argv.slice(2);
const params = JSON.parse(paramsJson), plan = JSON.parse(planJson);
const out = { ok: false, error: '', snapshots: [], requests: [], confirms: [], toasts: [], loadErrors: [] };
function finish() { process.stdout.write('\n' + JSON.stringify(out) + '\n'); process.exit(0); }
process.on('uncaughtException', function (e) { out.error = 'uncaught: ' + (e && e.stack || e); finish(); });
process.on('unhandledRejection', function () { /* pages swallow their own load errors */ });

/* ---------- a tiny element model: enough for string-rendered pages ---------- */
const all = [];
function parseAttrs(src) {
  const attrs = {}; const re = /([\w:-]+)(?:\s*=\s*("([^"]*)"|'([^']*)'|([^\s>]+)))?/g; let m;
  while ((m = re.exec(src))) attrs[m[1]] = m[3] !== undefined ? m[3] : m[4] !== undefined ? m[4] : m[5] !== undefined ? m[5] : '';
  return attrs;
}
function matchesSimple(el, sel) {
  sel = sel.trim(); if (!sel) return false;
  const m = /^([a-zA-Z]*)((?:\[[^\]]+\]|\.[\w-]+|#[\w-]+)*)$/.exec(sel); if (!m) return false;
  if (m[1] && el.tagName !== m[1].toUpperCase()) return false;
  const parts = m[2].match(/\[[^\]]+\]|\.[\w-]+|#[\w-]+/g) || [];
  return parts.every(function (p) {
    if (p[0] === '.') return (' ' + (el.attrs['class'] || '') + ' ').indexOf(' ' + p.slice(1) + ' ') >= 0;
    if (p[0] === '#') return el.attrs.id === p.slice(1);
    const a = /^\[([\w:-]+)(?:([~^$*|]?=)["']?([^"'\]]*)["']?)?\]$/.exec(p); if (!a) return false;
    if (!(a[1] in el.attrs)) return false;
    if (!a[2]) return true;
    const v = el.attrs[a[1]];
    return a[2] === '=' ? v === a[3] : a[2] === '*=' ? v.indexOf(a[3]) >= 0 : a[2] === '^=' ? v.indexOf(a[3]) === 0 : v === a[3];
  });
}
class El {
  constructor(tag, attrs) {
    this.tagName = String(tag || 'div').toUpperCase(); this.attrs = attrs || {}; this._html = '';
    this.kids = {}; this.listeners = {}; this.parentNode = null; this.style = {}; this.hidden = false;
    this.textContent = ''; this.value = ''; this.disabled = false; this.dataset = {}; this.id = this.attrs.id || '';
    this.className = this.attrs['class'] || '';
    this.classList = { add() {}, remove() {}, toggle() {}, contains() { return false; } };
    all.push(this);
  }
  set innerHTML(v) { this._html = String(v); this.kids = {}; }
  get innerHTML() { return this._html; }
  querySelector(sel) { if (!this.kids[sel]) this.kids[sel] = new El('div'); return this.kids[sel]; }
  querySelectorAll() { return []; }
  addEventListener(t, fn) { (this.listeners[t] = this.listeners[t] || []).push(fn); }
  removeEventListener() {}
  setAttribute(k, v) { this.attrs[k] = String(v); }
  getAttribute(k) { return k in this.attrs ? this.attrs[k] : null; }
  hasAttribute(k) { return k in this.attrs; }
  removeAttribute(k) { delete this.attrs[k]; }
  appendChild(c) { return c; }
  removeChild(c) { return c; }
  insertAdjacentHTML(_p, html) { this._html += html; }
  closest(sel) { return String(sel).split(',').some((s) => matchesSimple(this, s)) ? this : null; }
  matches(sel) { return !!this.closest(sel); }
  focus() {} blur() {} scrollIntoView() {} select() {}
  getBoundingClientRect() { return { top: 0, left: 0, width: 0, height: 0, bottom: 0, right: 0 }; }
}
function treeHtml(el, seen) {
  seen = seen || new Set(); if (seen.has(el)) return ''; seen.add(el);
  return el._html + Object.keys(el.kids).map(function (k) { return treeHtml(el.kids[k], seen); }).join('');
}

const body = new El('body');
const documentStub = {
  body: body, documentElement: new El('html'), activeElement: null,
  createElement: (t) => new El(t), getElementById: () => null, querySelector: () => null,
  querySelectorAll: () => [], addEventListener() {}, removeEventListener() {},
};
const noop = () => undefined;
function lenient(obj) { return new Proxy(obj, { get: (t, k) => (k in t ? t[k] : (typeof k === 'string' ? noop : undefined)) }); }
const haptic = new Proxy({}, { get: () => noop });
const platform = lenient({
  haptic: haptic, authParams: () => ({ broker_id: broker }), initData: () => '', authMode: () => 'dev',
  inTelegram: () => false, isVersionAtLeast: () => false, openTel: () => true,
  confirm: function (msg, cb) { out.confirms.push(String(msg)); setTimeout(function () { cb(!!plan.confirm); }, 0); },
});
const routes = {};
const app = lenient({ route: function (pattern, title, factory) { routes[pattern] = typeof title === 'function' ? title : factory; }, refreshChrome: noop });

let pending = 0;
const realFetch = global.fetch;
global.window = global;
global.document = documentStub;
global.TrueNestPlatform = platform;
global.TrueNestApp = app;
Object.defineProperty(globalThis, 'navigator', { value: { clipboard: { writeText: (t) => { out.copied = t; return Promise.resolve(); } }, userAgent: 'node' }, configurable: true, writable: true }); // Node >=21: navigator is a getter-only global
global.location = { search: '', pathname: '/v2/', href: base + '/v2/', hash: '' };
global.pageYOffset = 0; global.scrollTo = noop; global.matchMedia = () => ({ matches: false, addEventListener: noop, addListener: noop });
global.addEventListener = noop; global.removeEventListener = noop; global.requestAnimationFrame = (f) => setTimeout(f, 0);
global.fetch = function (url, init) {
  out.requests.push({ method: (init && init.method) || 'GET', url: String(url) });
  pending++;
  return realFetch(base + url, init).finally(function () { pending--; });
};

/* ---------- load the real scripts in index.html order ---------- */
const index = fs.readFileSync(path.join(v2dir, 'index.html'), 'utf8');
const scripts = []; const sre = /<script[^>]*src="\/static\/v2\/([^"]+)"/g; let sm;
while ((sm = sre.exec(index))) scripts.push(sm[1]);
for (const name of scripts) {
  if (name === 'platform.js' || name === 'router.js') continue;
  try { vm.runInThisContext(fs.readFileSync(path.join(v2dir, name), 'utf8'), { filename: name }); }
  catch (e) { out.loadErrors.push(name + ': ' + e.message); }
}
if (global.TrueNestUI) global.TrueNestUI.toast = function (m) { out.toasts.push(String(m)); };

function settle() {
  return new Promise(function (resolve) {
    let idle = 0, ticks = 0;
    (function tick() {
      ticks++;
      if (pending === 0) idle++; else idle = 0;
      if (idle >= 8 || ticks > 600) return resolve();
      setTimeout(tick, 15);
    })();
  });
}
function describeButtons(page) {
  const b = page && typeof page.buttons === 'function' ? (page.buttons() || {}) : {};
  return ['main', 'secondary'].filter((k) => b[k]).map((k) => ({ slot: k, text: String(b[k].text || ''), disabled: !!b[k].disabled }));
}
function snapshot(ctx, page) { out.snapshots.push({ html: treeHtml(ctx.el), buttons: describeButtons(page) }); }
function stripTags(s) { return s.replace(/<[^>]*>/g, ''); }

async function click(ctx, page, label) {
  const b = page && typeof page.buttons === 'function' ? (page.buttons() || {}) : {};
  for (const k of ['main', 'secondary']) {
    if (b[k] && String(b[k].text || '').indexOf(label) >= 0 && typeof b[k].onClick === 'function') { b[k].onClick(); return 'bottom:' + k; }
  }
  const html = treeHtml(ctx.el);
  const re = /<(button|a)\b([^>]*)>([\s\S]*?)<\/\1>/g; let m;
  while ((m = re.exec(html))) {
    if (stripTags(m[3]).indexOf(label) < 0) continue;
    const target = new El(m[1], parseAttrs(m[2]));
    let stopped = false;
    const ev = { type: 'click', target: target, currentTarget: null, preventDefault: noop, stopPropagation: function () { stopped = true; } };
    for (const el of all.slice()) {
      if (el === target) continue;
      for (const fn of (el.listeners.click || [])) { if (stopped) break; ev.currentTarget = el; try { fn(ev); } catch (e) { out.error = 'click handler: ' + e.message; } }
    }
    return 'content';
  }
  return '';
}

(async function main() {
  const factory = routes[routePattern];
  if (!factory) { out.error = 'route not registered: ' + routePattern; return finish(); }
  const ctx = { el: new El('section', { 'class': 'view' }), params: params, query: {}, path: routePattern };
  let page;
  try { page = factory(ctx) || {}; } catch (e) { out.error = 'route threw: ' + e.message; return finish(); }
  await settle(); snapshot(ctx, page);
  for (const step of plan.steps || []) {
    if (step.click) {
      const where = await click(ctx, page, step.click);
      out.clicked = (out.clicked || []).concat([where]);
      await settle(); await settle();
    }
    snapshot(ctx, page);
  }
  out.ok = true; finish();
})();
