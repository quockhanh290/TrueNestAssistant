/* MENUFIX round 0 (10/11/2026): a copy of tests/acceptance/groupd/gd_page.js (read-only) with three changes:
 *   - a snapshot is also taken right after the route factory runs, before any reply arrives, so
 *     snapshots[0] is the loading state (skeleton) and snapshots[1] the settled page;
 *   - el.querySelector('[name=X]') returns the rendered form field X (value from its value attribute or
 *     textarea text, or what a "type" step typed), so pages that read fields this way
 *     (pages-lists.js /deals/:id values()) see real values instead of an empty stub;
 *   - a "type" step records the typed value for that lookup.
 * ACCEPTANCE FILE (rule R21): written by the gate; the coder must not edit it. */
/* GROUPD round 0 (25/10/2026): a copy of tests/acceptance/groupb/gb_page.js
 * (read-only) with two changes:
 *   - params.__query becomes ctx.query (the /send/review page reads
 *     ctx.query.ids and ctx.query.client, pages-more.js:119);
 *   - a "type" step whose name starts with "data-" finds the field by that
 *     attribute (the paste box textarea[data-paste-text] has no name).
 * ACCEPTANCE FILE (rule R21): written by the gate; Codex must not edit it. */
/* GROUPB round 0: a copy of tests/acceptance/dataloss/dl_page_r1.js (read-only)
 * with two changes the viewing feedback sheet (pages-lists.js:285-317) needs:
 *   - the sheet handle also has .box (with a parentNode), as the real UI.sheet
 *     returns, so sh.box.querySelector('.icon-btn') does not throw;
 *   - a listener attached to a stub returned by el.querySelector(sel) fires only
 *     when the clicked node matches sel (target.closest(sel)); before, every
 *     click fired every such listener, so "Bỏ qua" and "Lưu" both ran.
 * Container listeners (delegation on ctx.el) still fire for every click.
 * ACCEPTANCE FILE (rule R21): written by the gate; Codex must not edit it. */
/* DATALOSS gate round 1: a copy of clientbr_web/cbw_page.js (read-only, not
 * edited) with two additions the gate-r1 page tests need:
 *   - UI.sheet renders its body INTO the page element (the original stub
 *     appends to a no-op document.body, so a sheet could not be clicked);
 *     out.sheets counts opened sheets, out.sheetClosed counts sh.close();
 *   - TrueNestForms.open(route, params) is recorded in out.opened;
 *   - dispatch also calls el.onclick-style handlers (the photo picker of
 *     pages-forms.js sets host.onclick, which the original never fired).
 * Everything else is byte-for-byte the CLIENTBR-WEB runner.
 *
 * ACCEPTANCE FILE (rule R21): written by the gate; Codex must not edit it.
 */
/* CLIENTBR-WEB acceptance: run the real mini app scripts in node.
 *
 * ACCEPTANCE FILE (rule R21): written by the gate; Codex must not edit it.
 *
 * Same approach as tests/acceptance/regen/v2_page_harness.js (owner default
 * 23/10: no jsdom, no package.json): every v2 script that index.html loads,
 * except the Telegram SDK, platform.js and router.js (small stand-ins), runs
 * against a live webapp/server.py on 127.0.0.1, so fetch reaches the real
 * server and a save writes the real temporary database.
 *
 * Added here: the page HTML is parsed into a small element tree, so a click
 * on a chip gives the page a target whose closest(), parentNode and
 * querySelectorAll() work with descendant selectors (forms.js:454-458 reads
 * t.closest('[data-chips] button'), chip.parentNode and g.querySelectorAll),
 * a "type" step that sends input/change events to a named field
 * (forms.js:433-434), request bodies in the log, and ctx.setTitle
 * (router.js:45).
 *
 * argv: base broker route paramsJson planJson v2dir
 *   plan = { steps: [ { click: "label" } | { chip: "label", group: "aria-label" }
 *                     | { type: { name: "field", value: "text" } } ], confirm: bool }
 * prints one JSON line: { ok, error, snapshots: [ { html, buttons } ],
 *   requests: [ { method, url, body } ], toasts, clicked, loadErrors }
 */
'use strict';
const fs = require('fs'), path = require('path'), vm = require('vm');
const [base, broker, routePattern, paramsJson, planJson, v2dir] = process.argv.slice(2);
const params = JSON.parse(paramsJson), plan = JSON.parse(planJson);
const out = { ok: false, error: '', snapshots: [], requests: [], confirms: [], toasts: [], loadErrors: [], clicked: [] };
function finish() { process.stdout.write('\n' + JSON.stringify(out) + '\n'); process.exit(0); }
process.on('uncaughtException', function (e) { out.error = 'uncaught: ' + (e && e.stack || e); finish(); });
process.on('unhandledRejection', function () { /* pages swallow their own load errors */ });

/* ---------- selectors (compound + descendant + comma list) ---------- */
function parseAttrs(src) {
  const attrs = {}; const re = /([\w:-]+)(?:\s*=\s*("([^"]*)"|'([^']*)'|([^\s>]+)))?/g; let m;
  while ((m = re.exec(src))) attrs[m[1]] = m[3] !== undefined ? m[3] : m[4] !== undefined ? m[4] : m[5] !== undefined ? m[5] : '';
  return attrs;
}
function splitTop(sel, sepRe) {
  const parts = []; let depth = 0, cur = '', q = '';
  for (const ch of sel) {
    if (q) { cur += ch; if (ch === q) q = ''; continue; }
    if (ch === '"' || ch === "'") { q = ch; cur += ch; continue; }
    if (ch === '[') depth++; if (ch === ']') depth--;
    if (depth === 0 && sepRe.test(ch)) { if (cur.trim()) parts.push(cur.trim()); cur = ''; continue; }
    cur += ch;
  }
  if (cur.trim()) parts.push(cur.trim());
  return parts;
}
function matchCompound(attrs, tag, sel) {
  const m = /^([a-zA-Z*]*)((?:\[[^\]]+\]|\.[\w-]+|#[\w-]+|:[\w-]+(?:\([^)]*\))?)*)$/.exec(sel); if (!m) return false;
  if (m[1] && m[1] !== '*' && tag !== m[1].toUpperCase()) return false;
  const parts = m[2].match(/\[[^\]]+\]|\.[\w-]+|#[\w-]+|:[\w-]+(?:\([^)]*\))?/g) || [];
  return parts.every(function (p) {
    if (p[0] === ':') return true;
    if (p[0] === '.') return (' ' + (attrs['class'] || '') + ' ').indexOf(' ' + p.slice(1) + ' ') >= 0;
    if (p[0] === '#') return attrs.id === p.slice(1);
    const a = /^\[([\w:-]+)(?:([~^$*|]?=)\s*["']?([^"'\]]*)["']?)?\]$/.exec(p); if (!a) return false;
    if (!(a[1] in attrs)) return false;
    if (!a[2]) return true;
    const v = attrs[a[1]];
    return a[2] === '=' ? v === a[3] : a[2] === '*=' ? v.indexOf(a[3]) >= 0 : a[2] === '^=' ? v.indexOf(a[3]) === 0
      : a[2] === '$=' ? v.slice(-a[3].length) === a[3] : a[2] === '~=' ? (' ' + v + ' ').indexOf(' ' + a[3] + ' ') >= 0 : v === a[3];
  });
}
function matchesSel(node, sel) {
  return splitTop(sel, /,/).some(function (complex) {
    const chain = splitTop(complex.replace(/\s*>\s*/g, ' '), /\s/);
    if (!chain.length || !matchCompound(node.attrs, node.tagName, chain[chain.length - 1])) return false;
    let i = chain.length - 2, anc = node.parentNode;
    while (i >= 0 && anc) { if (anc.attrs && matchCompound(anc.attrs, anc.tagName, chain[i])) i--; anc = anc.parentNode; }
    return i < 0;
  });
}

/* ---------- harness elements (page containers) ---------- */
const all = [];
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
  querySelector(sel) { const nm = /^\[name=["']?([\w-]+)["']?\]$/.exec(sel); if (nm) { const f = fieldEl(this, nm[1]); if (f) return f; } if (!this.kids[sel]) { this.kids[sel] = new El('div'); this.kids[sel]._sel = sel; } return this.kids[sel]; }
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
  closest(sel) { return matchesSel(this, sel) ? this : null; }
  matches(sel) { return matchesSel(this, sel); }
  focus() {} blur() {} scrollIntoView() {} select() {}
  getBoundingClientRect() { return { top: 0, left: 0, width: 0, height: 0, bottom: 0, right: 0 }; }
}
const typed = {};
function unesc(s) { return String(s).replace(/&quot;/g, '"').replace(/&#39;/g, "'").replace(/&lt;/g, '<').replace(/&gt;/g, '>').replace(/&amp;/g, '&'); }
function fieldEl(root, name) {
  const node = parseTree(treeHtml(root)).descendants().find(function (n) {
    return n.attrs && n.attrs.name === name && (n.tagName === 'INPUT' || n.tagName === 'TEXTAREA' || n.tagName === 'SELECT'); });
  if (!node) return null;
  const initial = node.tagName === 'TEXTAREA' ? node.html.slice(node.start, node.end) : (node.attrs.value || '');
  return { tagName: node.tagName, name: name, attrs: node.attrs, dataset: {}, style: {},
    get value() { return name in typed ? typed[name] : unesc(initial); }, set value(v) { typed[name] = String(v); },
    addEventListener() {}, removeEventListener() {}, focus() {}, blur() {}, select() {}, setSelectionRange() {},
    getAttribute(k) { return node.getAttribute(k); }, hasAttribute(k) { return node.hasAttribute(k); },
    closest(sel) { return node.closest(sel); }, matches(sel) { return node.matches(sel); } };
}
function treeHtml(el, seen) {
  seen = seen || new Set(); if (seen.has(el)) return ''; seen.add(el);
  return el._html + Object.keys(el.kids).map(function (k) { return treeHtml(el.kids[k], seen); }).join('');
}

/* ---------- a parsed copy of the rendered HTML: event targets ---------- */
const VOID = new Set(['input', 'br', 'img', 'meta', 'hr', 'source', 'link', 'area', 'col', 'wbr']);
class Node {
  constructor(tag, attrs, parent) {
    this.tagName = tag.toUpperCase(); this.attrs = attrs; this.parentNode = parent; this.children = [];
    this.start = 0; this.end = 0; this.html = ''; this.value = attrs.value || ''; this.name = attrs.name || '';
    this.dataset = {}; this.style = {}; this.hidden = false; this.disabled = 'disabled' in attrs;
    const self = this;
    this.classList = { add(c) { self.attrs['class'] = ((self.attrs['class'] || '') + ' ' + c).trim(); }, remove() {}, toggle() {},
      contains(c) { return (' ' + (self.attrs['class'] || '') + ' ').indexOf(' ' + c + ' ') >= 0; } };
  }
  get textContent() { return this.html.slice(this.start, this.end).replace(/<[^>]*>/g, '').trim(); }
  getAttribute(k) { return k in this.attrs ? this.attrs[k] : null; }
  setAttribute(k, v) { this.attrs[k] = String(v); }
  hasAttribute(k) { return k in this.attrs; }
  removeAttribute(k) { delete this.attrs[k]; }
  closest(sel) { let n = this; while (n && n.attrs) { if (matchesSel(n, sel)) return n; n = n.parentNode; } return null; }
  matches(sel) { return matchesSel(this, sel); }
  descendants() { const acc = []; (function walk(n) { n.children.forEach(function (c) { acc.push(c); walk(c); }); })(this); return acc; }
  querySelectorAll(sel) { return this.descendants().filter(function (d) { return matchesSel(d, sel); }); }
  querySelector(sel) { return this.querySelectorAll(sel)[0] || null; }
  addEventListener() {} removeEventListener() {} focus() {} blur() {} scrollIntoView() {}
  getBoundingClientRect() { return { top: 0, left: 0, width: 0, height: 0, bottom: 0, right: 0 }; }
}
function parseTree(html) {
  const root = new Node('root', {}, null); root.html = html; root.start = 0; root.end = html.length;
  const stack = [root]; const re = /<(\/?)([a-zA-Z][\w-]*)([^>]*?)(\/?)>/g; let m;
  while ((m = re.exec(html))) {
    const tag = m[2].toLowerCase();
    if (m[1]) {
      for (let i = stack.length - 1; i > 0; i--) {
        if (stack[i].tagName === tag.toUpperCase()) { stack[i].end = m.index; stack.length = i; break; }
      }
      continue;
    }
    const parent = stack[stack.length - 1];
    const node = new Node(tag, parseAttrs(m[3]), parent); node.html = html; node.start = re.lastIndex; node.end = re.lastIndex;
    parent.children.push(node);
    if (!m[4] && !VOID.has(tag)) stack.push(node);
  }
  return root;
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
const app = lenient({ route: function (pattern, title, factory) { routes[pattern] = typeof title === 'function' ? factory || title : factory; }, refreshChrome: noop });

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
  let parsedBody = null;
  if (init && typeof init.body === 'string') { try { parsedBody = JSON.parse(init.body); } catch (e) { parsedBody = init.body; } }
  out.requests.push({ method: (init && init.method) || 'GET', url: String(url), body: parsedBody });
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
out.sheets = 0; out.sheetClosed = 0; out.opened = [];
if (global.TrueNestUI) global.TrueNestUI.sheet = function (title, build) {
  const n = ++out.sheets, host = global.__dlCtx.el;
  const box = new El('div', { 'data-dl-sheet': String(title) });
  host.kids['__dl_sheet_' + n] = box;
  box.parentNode = new El('div');
  const sh = { close: function () { out.sheetClosed++; delete host.kids['__dl_sheet_' + n]; }, el: box, box: box };
  build(box, sh);
  return sh;
};
if (global.TrueNestForms) global.TrueNestForms.open = function (route, p) { out.opened.push({ route: String(route), params: p || {} }); };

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

function dispatch(type, target) {
  let stopped = false;
  const ev = { type: type, target: target, currentTarget: null, preventDefault: noop, stopPropagation: function () { stopped = true; } };
  for (const el of all.slice()) {
    if (el._sel && !(target && target.closest && target.closest(el._sel))) continue;
    for (const fn of (el.listeners[type] || [])) { if (stopped) break; ev.currentTarget = el; try { fn(ev); } catch (e) { out.error = type + ' handler: ' + e.message; } }
    const prop = el['on' + type];   /* gate r1: handlers set as el.onclick (pages-forms.js photo picker) */
    if (!stopped && typeof prop === 'function') { ev.currentTarget = el; try { prop.call(el, ev); } catch (e) { out.error = type + ' handler: ' + e.message; } }
  }
}
function findNode(ctx, pred) {
  const root = parseTree(treeHtml(ctx.el));
  return root.descendants().find(pred) || null;
}
async function click(ctx, page, label) {
  const b = page && typeof page.buttons === 'function' ? (page.buttons() || {}) : {};
  for (const k of ['main', 'secondary']) {
    if (b[k] && String(b[k].text || '').indexOf(label) >= 0 && typeof b[k].onClick === 'function') { b[k].onClick(); return 'bottom:' + k; }
  }
  const node = findNode(ctx, function (n) { return (n.tagName === 'BUTTON' || n.tagName === 'A') && n.textContent.indexOf(label) >= 0; });
  if (!node) return '';
  dispatch('click', node); return 'content';
}
async function chip(ctx, label, group) {
  const node = findNode(ctx, function (n) {
    if (n.tagName !== 'BUTTON' || n.textContent !== label) return false;
    let a = n.parentNode; while (a && a.attrs) { if (a.attrs['aria-label'] === group) return true; a = a.parentNode; } return false;
  });
  if (!node) return '';
  dispatch('click', node); return 'chip';
}
async function type(ctx, name, value) {
  const node = findNode(ctx, function (n) { return (n.tagName === 'INPUT' || n.tagName === 'TEXTAREA' || n.tagName === 'SELECT') && (n.attrs.name === name || (name.indexOf('data-') === 0 && n.attrs[name] !== undefined)); });
  if (!node) return '';
  node.value = value; typed[node.attrs.name || name] = value;
  dispatch('input', node); dispatch('change', node); return 'typed';
}

(async function main() {
  const factory = routes[routePattern];
  if (!factory) { out.error = 'route not registered: ' + routePattern; return finish(); }
  const ctx = { el: new El('section', { 'class': 'view' }), params: params, query: (params && params.__query) || {}, path: routePattern, setTitle: noop };
  global.__dlCtx = ctx;
  let page;
  try { page = factory(ctx) || {}; } catch (e) { out.error = 'route threw: ' + e.message; return finish(); }
  snapshot(ctx, page);   /* MENUFIX: loading state before any reply */
  await settle(); snapshot(ctx, page);
  for (const step of plan.steps || []) {
    let where = '';
    if (step.click) where = await click(ctx, page, step.click);
    else if (step.chip) where = await chip(ctx, step.chip, step.group);
    else if (step.type) where = await type(ctx, step.type.name, step.type.value);
    out.clicked.push(where);
    await settle(); await settle();
    snapshot(ctx, page);
  }
  out.ok = true; finish();
})();
