"""Runs the real mini app JS files in node with a small hand-written DOM.

Used by tests/test_err1_clean_sites.py (ERR1-CLEAN spec 3.1). Nothing in the
product is replaced: api2.js, ui2.js, forms.js and every page file load as the
browser loads them (index.html order). Only these are fakes:
  * global fetch: answers from the case's reply table ("METHOD /path");
    status 0 means the request rejects like a dropped connection;
  * the DOM (DOM_JS below): elements, innerHTML parsing, querySelector,
    events that bubble to the document; no jsdom, no npm;
  * TrueNestPlatform (platform.js, which only talks to Telegram) and the
    TrueNestApp route table of router.js: a page is mounted by calling the
    factory that the page file registered with App.route, with the same ctx
    fields router.js:56-58 passes.

Each case runs in a fresh vm context. A case script drives user actions with
h.mount / h.click / h.type / h.main and returns the text of the place the
error is shown. The result also carries the whole page text and the toast.
"""
import json
import os
import shutil
import subprocess
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

V2 = Path(__file__).resolve().parents[1] / "webapp" / "static" / "v2"

# index.html script order; platform.js and router.js are replaced by the stubs
# in DRIVER_JS (they only talk to Telegram and to location/history).
PAGE_FILES = ["api2.js", "ui2.js", "forms.js", "pages-static.js", "pages-forms.js",
              "pages-hub.js", "pages-listings.js", "pages-lists.js", "pages-more.js",
              "pages-admin.js", "pages-tools.js"]

DOM_JS = r''''use strict';
/* Small hand-written DOM for running the real mini app files in node. */
const VOID = new Set(['area', 'base', 'br', 'col', 'embed', 'hr', 'img', 'input', 'link', 'meta', 'source', 'track', 'wbr']);
const ENT = { amp: '&', lt: '<', gt: '>', quot: '"', apos: "'", nbsp: ' ', '#39': "'" };
function decode(s) {
  return s.replace(/&(#x[0-9a-f]+|#\d+|[a-z]+\d*);/gi, (m, k) => {
    if (k[0] === '#') return String.fromCodePoint(k[1] === 'x' || k[1] === 'X' ? parseInt(k.slice(2), 16) : parseInt(k.slice(1), 10));
    return ENT[k.toLowerCase()] !== undefined ? ENT[k.toLowerCase()] : m;
  });
}
function escText(s) { return String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;'); }
function escAttr(s) { return String(s).replace(/&/g, '&amp;').replace(/"/g, '&quot;'); }

class Text {
  constructor(data, doc) { this.nodeType = 3; this.data = data; this.parentNode = null; this.ownerDocument = doc; }
  get textContent() { return this.data; }
  set textContent(v) { this.data = String(v); }
  get nodeValue() { return this.data; }
  closest() { return this.parentNode ? this.parentNode.closest.apply(this.parentNode, arguments) : null; }
  remove() { if (this.parentNode) this.parentNode.removeChild(this); }
}

class Event {
  constructor(type, init) { this.type = type; Object.assign(this, init || {}); this.defaultPrevented = false; this._stop = false; this.bubbles = !init || init.bubbles !== false; }
  preventDefault() { this.defaultPrevented = true; }
  stopPropagation() { this._stop = true; }
  stopImmediatePropagation() { this._stop = true; }
}

class Element {
  constructor(tag, doc) {
    this.nodeType = 1; this.tagName = String(tag).toUpperCase(); this.nodeName = this.tagName;
    this._attrs = new Map(); this.childNodes = []; this.parentNode = null; this.ownerDocument = doc;
    this._ls = {}; this.style = {}; this.files = [];
    const self = this;
    this.classList = {
      _get() { return (self.getAttribute('class') || '').split(/\s+/).filter(Boolean); },
      add(...c) { const s = this._get(); c.forEach(x => { if (!s.includes(x)) s.push(x); }); self.setAttribute('class', s.join(' ')); },
      remove(...c) { self.setAttribute('class', this._get().filter(x => !c.includes(x)).join(' ')); },
      contains(c) { return this._get().includes(c); },
      toggle(c, force) { const has = this.contains(c), on = force === undefined ? !has : !!force; if (on) this.add(c); else this.remove(c); return on; },
    };
    this.dataset = new Proxy({}, {
      get: (t, k) => typeof k === 'string' ? (self.getAttribute('data-' + k.replace(/[A-Z]/g, m => '-' + m.toLowerCase())) ?? undefined) : undefined,
      set: (t, k, v) => { self.setAttribute('data-' + String(k).replace(/[A-Z]/g, m => '-' + m.toLowerCase()), v); return true; },
    });
  }
  /* attributes */
  getAttribute(n) { n = n.toLowerCase(); return this._attrs.has(n) ? this._attrs.get(n) : null; }
  setAttribute(n, v) { this._attrs.set(n.toLowerCase(), String(v)); }
  hasAttribute(n) { return this._attrs.has(n.toLowerCase()); }
  removeAttribute(n) { this._attrs.delete(n.toLowerCase()); }
  toggleAttribute(n, f) { const on = f === undefined ? !this.hasAttribute(n) : !!f; if (on) this.setAttribute(n, ''); else this.removeAttribute(n); return on; }
  get id() { return this.getAttribute('id') || ''; }
  set id(v) { this.setAttribute('id', v); }
  get className() { return this.getAttribute('class') || ''; }
  set className(v) { this.setAttribute('class', v); }
  get hidden() { return this.hasAttribute('hidden'); }
  set hidden(v) { if (v) this.setAttribute('hidden', ''); else this.removeAttribute('hidden'); }
  get disabled() { return this.hasAttribute('disabled'); }
  set disabled(v) { if (v) this.setAttribute('disabled', ''); else this.removeAttribute('disabled'); }
  get checked() { return this._checked !== undefined ? this._checked : this.hasAttribute('checked'); }
  set checked(v) { this._checked = !!v; }
  get name() { return this.getAttribute('name') || ''; }
  get type() { return (this.getAttribute('type') || (this.tagName === 'INPUT' ? 'text' : '')).toLowerCase(); }
  get href() { return this.getAttribute('href') || ''; }
  get value() {
    if (this._value !== undefined) return this._value;
    if (this.tagName === 'TEXTAREA') return this.textContent;
    if (this.tagName === 'SELECT') {
      const opts = this.querySelectorAll('option');
      const sel = opts.find(o => o.hasAttribute('selected')) || opts[0];
      return sel ? sel.value : '';
    }
    if (this.tagName === 'OPTION') return this.hasAttribute('value') ? this.getAttribute('value') : this.textContent;
    return this.getAttribute('value') || '';
  }
  set value(v) { this._value = v == null ? '' : String(v); }
  get options() { return this.querySelectorAll('option'); }
  get selectedIndex() { return this.options.findIndex(o => o.value === this.value); }
  /* tree */
  get children() { return this.childNodes.filter(n => n.nodeType === 1); }
  get firstChild() { return this.childNodes[0] || null; }
  get lastChild() { return this.childNodes[this.childNodes.length - 1] || null; }
  get firstElementChild() { return this.children[0] || null; }
  get lastElementChild() { const c = this.children; return c[c.length - 1] || null; }
  get parentElement() { return this.parentNode && this.parentNode.nodeType === 1 ? this.parentNode : null; }
  _sib(d) { if (!this.parentNode) return null; const c = this.parentNode.children; return c[c.indexOf(this) + d] || null; }
  get nextElementSibling() { return this._sib(1); }
  get previousElementSibling() { return this._sib(-1); }
  get nextSibling() { if (!this.parentNode) return null; const c = this.parentNode.childNodes; return c[c.indexOf(this) + 1] || null; }
  appendChild(n) { if (n.parentNode) n.parentNode.removeChild(n); n.parentNode = this; this.childNodes.push(n); return n; }
  append(...ns) { ns.forEach(n => this.appendChild(typeof n === 'string' ? new Text(n, this.ownerDocument) : n)); }
  insertBefore(n, ref) {
    if (!ref) return this.appendChild(n);
    if (n.parentNode) n.parentNode.removeChild(n);
    n.parentNode = this; this.childNodes.splice(this.childNodes.indexOf(ref), 0, n); return n;
  }
  removeChild(n) { const i = this.childNodes.indexOf(n); if (i >= 0) this.childNodes.splice(i, 1); n.parentNode = null; return n; }
  remove() { if (this.parentNode) this.parentNode.removeChild(this); }
  replaceWith(n) { if (this.parentNode) { this.parentNode.insertBefore(n, this); this.remove(); } }
  contains(n) { while (n) { if (n === this) return true; n = n.parentNode; } return false; }
  get isConnected() { let n = this; while (n.parentNode) n = n.parentNode; return n === this.ownerDocument.documentElement; }
  /* text and html */
  get textContent() { return this.childNodes.map(n => n.textContent).join(''); }
  set textContent(v) { this.childNodes.forEach(n => { n.parentNode = null; }); this.childNodes = []; if (v !== '' && v != null) this.appendChild(new Text(String(v), this.ownerDocument)); }
  get innerText() { return this.textContent; }
  set innerText(v) { this.textContent = v; }
  get innerHTML() { return this.childNodes.map(serialize).join(''); }
  set innerHTML(html) {
    this.childNodes.forEach(n => { n.parentNode = null; }); this.childNodes = [];
    parseInto(this, String(html == null ? '' : html));
  }
  get outerHTML() { return serialize(this); }
  insertAdjacentHTML(pos, html) {
    const tmp = new Element('div', this.ownerDocument); tmp.innerHTML = html; const nodes = tmp.childNodes.slice();
    pos = pos.toLowerCase();
    if (pos === 'beforeend') nodes.forEach(n => this.appendChild(n));
    else if (pos === 'afterbegin') { const f = this.firstChild; nodes.forEach(n => this.insertBefore(n, f)); }
    else if (pos === 'beforebegin') nodes.forEach(n => this.parentNode.insertBefore(n, this));
    else if (pos === 'afterend') { const nx = this.nextSibling; nodes.forEach(n => this.parentNode.insertBefore(n, nx)); }
  }
  /* selectors */
  querySelectorAll(sel) { const groups = parseSelector(sel), out = []; walk(this, el => { if (groups.some(g => matchChain(el, g, g.length - 1))) out.push(el); }); return out; }
  querySelector(sel) { return this.querySelectorAll(sel)[0] || null; }
  getElementsByTagName(t) { return this.querySelectorAll(t); }
  matches(sel) { return parseSelector(sel).some(g => matchChain(this, g, g.length - 1)); }
  closest(sel) { const groups = parseSelector(sel); let n = this; while (n && n.nodeType === 1) { if (groups.some(g => matchChain(n, g, g.length - 1))) return n; n = n.parentNode; } return null; }
  /* events */
  addEventListener(t, f) { (this._ls[t] = this._ls[t] || []).push(f); }
  removeEventListener(t, f) { if (this._ls[t]) this._ls[t] = this._ls[t].filter(x => x !== f); }
  dispatchEvent(ev) {
    ev.target = ev.target || this;
    let n = this;
    while (n) {
      ev.currentTarget = n;
      (n._ls && n._ls[ev.type] ? n._ls[ev.type].slice() : []).forEach(f => f.call(n, ev));
      if (typeof n['on' + ev.type] === 'function') n['on' + ev.type](ev);
      if (ev._stop || !ev.bubbles) break;
      n = n.parentNode;
    }
    if (!ev._stop && ev.bubbles && this.isConnected) { ev.currentTarget = this.ownerDocument; (this.ownerDocument._ls[ev.type] || []).slice().forEach(f => f(ev)); }
    return !ev.defaultPrevented;
  }
  click() { if (this.disabled) return; this.dispatchEvent(new Event('click')); }
  focus() { this.ownerDocument.activeElement = this; }
  blur() {}
  select() {}
  scrollIntoView() {}
  setSelectionRange() {}
  getBoundingClientRect() { return { top: 0, bottom: 0, left: 0, right: 0, width: 0, height: 0 }; }
  get offsetHeight() { return 0; }
  get offsetTop() { return 0; }
  get clientHeight() { return 0; }
  get scrollHeight() { return 0; }
}

function walk(root, fn) { root.childNodes.forEach(n => { if (n.nodeType === 1) { fn(n); walk(n, fn); } }); }

function serialize(n) {
  if (n.nodeType === 3) return escText(n.data);
  const tag = n.tagName.toLowerCase();
  let s = '<' + tag;
  n._attrs.forEach((v, k) => { s += v === '' ? ' ' + k : ' ' + k + '="' + escAttr(v) + '"'; });
  s += '>';
  if (VOID.has(tag)) return s;
  return s + n.childNodes.map(serialize).join('') + '</' + tag + '>';
}

const TOKEN = /<!--[\s\S]*?-->|<\/([a-zA-Z][\w-]*)\s*>|<([a-zA-Z][\w-]*)((?:\s+[^\s"'>\/=]+(?:\s*=\s*(?:"[^"]*"|'[^']*'|[^\s"'=<>`]+))?)*)\s*(\/?)>|[^<]+|</g;
const ATTR = /([^\s"'>\/=]+)(?:\s*=\s*(?:"([^"]*)"|'([^']*)'|([^\s"'=<>`]+)))?/g;
function parseInto(root, html) {
  const doc = root.ownerDocument, stack = [root];
  let m; TOKEN.lastIndex = 0;
  while ((m = TOKEN.exec(html))) {
    const top = stack[stack.length - 1];
    if (m[0].startsWith('<!--')) continue;
    if (m[1]) {
      const t = m[1].toUpperCase();
      for (let i = stack.length - 1; i > 0; i--) if (stack[i].tagName === t) { stack.length = i; break; }
      continue;
    }
    if (m[2]) {
      const el = new Element(m[2], doc);
      let a; ATTR.lastIndex = 0;
      const raw = m[3] || '';
      while ((a = ATTR.exec(raw))) {
        if (!a[1]) continue;
        const v = a[2] !== undefined ? a[2] : a[3] !== undefined ? a[3] : a[4] !== undefined ? a[4] : '';
        el._attrs.set(a[1].toLowerCase(), decode(v));
      }
      top.appendChild(el);
      if (!VOID.has(m[2].toLowerCase()) && !m[4]) stack.push(el);
      continue;
    }
    top.appendChild(new Text(decode(m[0]), doc));
  }
}

/* selector: groups -> chain of {comb, compound} */
const selCache = new Map();
function parseSelector(sel) {
  if (selCache.has(sel)) return selCache.get(sel);
  const groups = [];
  let cur = [], i = 0, comb = ' ';
  const s = sel.trim();
  function compound() {
    const c = { tag: null, id: null, cls: [], attrs: [], not: [] };
    let any = false;
    while (i < s.length) {
      const ch = s[i];
      if (/[\w-]/.test(ch) && !any) { const m = /^[\w-]+/.exec(s.slice(i)); c.tag = m[0].toUpperCase(); i += m[0].length; any = true; continue; }
      if (ch === '*') { i++; any = true; continue; }
      if (ch === '#') { const m = /^#([\w-]+)/.exec(s.slice(i)); if (!m) throw new Error('bad selector ' + sel); c.id = m[1]; i += m[0].length; any = true; continue; }
      if (ch === '.') { const m = /^\.([\w-]+)/.exec(s.slice(i)); c.cls.push(m[1]); i += m[0].length; any = true; continue; }
      if (ch === '[') {
        const m = /^\[\s*([\w-]+)\s*(?:([~^$*|]?=)\s*(?:"([^"]*)"|'([^']*)'|([^\]\s]+)))?\s*\]/.exec(s.slice(i));
        if (!m) throw new Error('bad selector ' + sel);
        c.attrs.push({ n: m[1].toLowerCase(), op: m[2], v: m[3] !== undefined ? m[3] : m[4] !== undefined ? m[4] : m[5] });
        i += m[0].length; any = true; continue;
      }
      if (ch === ':') {
        const m = /^:not\(([^)]*)\)/.exec(s.slice(i));
        if (!m) throw new Error('unsupported selector ' + sel);
        c.not.push(parseSelector(m[1])); i += m[0].length; any = true; continue;
      }
      break;
    }
    if (!any) throw new Error('bad selector ' + sel);
    return c;
  }
  while (i < s.length) {
    cur.push({ comb, c: compound() });
    let ws = false;
    while (s[i] === ' ' || s[i] === '\n' || s[i] === '\t') { i++; ws = true; }
    if (s[i] === ',') { groups.push(cur); cur = []; comb = ' '; i++; while (s[i] === ' ') i++; continue; }
    if (s[i] === '>') { comb = '>'; i++; while (s[i] === ' ') i++; continue; }
    if (s[i] === '+' || s[i] === '~') throw new Error('unsupported selector ' + sel);
    comb = ' ';
    if (!ws && i < s.length) throw new Error('bad selector ' + sel);
  }
  if (cur.length) groups.push(cur);
  selCache.set(sel, groups);
  return groups;
}
function matchCompound(el, c) {
  if (c.tag && el.tagName !== c.tag) return false;
  if (c.id && el.getAttribute('id') !== c.id) return false;
  if (c.cls.length) { const cl = (el.getAttribute('class') || '').split(/\s+/); if (!c.cls.every(x => cl.includes(x))) return false; }
  for (const a of c.attrs) {
    const v = el.getAttribute(a.n);
    if (v === null) return false;
    if (!a.op) continue;
    if (a.op === '=' && v !== a.v) return false;
    if (a.op === '^=' && !v.startsWith(a.v)) return false;
    if (a.op === '$=' && !v.endsWith(a.v)) return false;
    if (a.op === '*=' && !v.includes(a.v)) return false;
    if (a.op === '~=' && !v.split(/\s+/).includes(a.v)) return false;
    if (a.op === '|=' && !(v === a.v || v.startsWith(a.v + '-'))) return false;
  }
  for (const g of c.not) if (g.some(ch => matchChain(el, ch, ch.length - 1))) return false;
  return true;
}
function matchChain(el, chain, k) {
  if (!matchCompound(el, chain[k].c)) return false;
  if (k === 0) return true;
  const comb = chain[k].comb;
  let p = el.parentNode;
  if (comb === '>') return !!p && p.nodeType === 1 && matchChain(p, chain, k - 1);
  while (p && p.nodeType === 1) { if (matchChain(p, chain, k - 1)) return true; p = p.parentNode; }
  return false;
}

function makeDocument() {
  const doc = { _ls: {}, activeElement: null };
  const html = new Element('html', doc), body = new Element('body', doc), head = new Element('head', doc);
  html.appendChild(head); html.appendChild(body);
  Object.assign(doc, {
    nodeType: 9, documentElement: html, body, head,
    createElement: t => new Element(t, doc),
    createTextNode: t => new Text(String(t), doc),
    createDocumentFragment: () => new Element('fragment', doc),
    getElementById: id => html.querySelector('#' + id),
    querySelector: s => html.querySelector(s),
    querySelectorAll: s => html.querySelectorAll(s),
    addEventListener: (t, f) => { (doc._ls[t] = doc._ls[t] || []).push(f); },
    removeEventListener: (t, f) => { if (doc._ls[t]) doc._ls[t] = doc._ls[t].filter(x => x !== f); },
    dispatchEvent: ev => { (doc._ls[ev.type] || []).slice().forEach(f => f(ev)); return true; },
  });
  html.parentNode = null;
  return doc;
}

module.exports = { Element, Text, Event, makeDocument, parseSelector };
'''

DRIVER_JS = r''''use strict';
const fs = require('fs'), vm = require('vm'), path = require('path');
const D = require('./dom.js');
const spec = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));
const scripts = {};
function script(f) {
  if (!scripts[f]) scripts[f] = new vm.Script(fs.readFileSync(path.join(spec.v2, f), 'utf8'), { filename: f });
  return scripts[f];
}
const noop = () => {};
const norm = s => String(s || '').replace(/\s+/g, ' ').trim();

function routeMatch(pattern, p) {
  const a = pattern.split('/'), b = p.split('/');
  if (a.length !== b.length) return null;
  const params = {};
  for (let i = 0; i < a.length; i++) {
    if (a[i].startsWith(':')) params[a[i].slice(1)] = decodeURIComponent(b[i]);
    else if (a[i] !== b[i]) return null;
  }
  return params;
}

async function runCase(c) {
  const doc = D.makeDocument();
  const calls = [], navs = [], confirms = [];
  const routes = [];
  let current = '';
  const replies = Object.assign({}, c.replies || {});
  const used = {};
  function answer(method, url) {
    const p = String(url).split('?')[0], k = method + ' ' + p;
    let r = replies[k];
    if (r === undefined) for (const key of Object.keys(replies)) {
      const [m, pat] = key.split(' ');
      if (m === method && pat.includes(':') && routeMatch(pat, p)) { r = replies[key]; break; }
    }
    if (r === undefined) r = c.fallback || [200, '{}'];
    if (Array.isArray(r[0])) { const n = used[k] || 0; used[k] = n + 1; r = r[Math.min(n, r.length - 1)]; }
    return r;
  }
  const ctx = {
    console, setTimeout, clearTimeout, setInterval, clearInterval, URL, URLSearchParams, Blob,
    crypto: globalThis.crypto, Intl, TextEncoder, TextDecoder, queueMicrotask,
    navigator: {}, pageYOffset: 0, innerHeight: 800, innerWidth: 390,
    scrollTo: noop, scrollBy: noop, requestAnimationFrame: f => setTimeout(f, 0),
    addEventListener: noop, removeEventListener: noop, Event: D.Event,
    document: doc,
  };
  ctx.window = ctx;
  ctx.fetch = (url, init) => {
    const method = (init && init.method) || 'GET';
    calls.push({ key: method + ' ' + String(url).split('?')[0], url: String(url), body: init && typeof init.body === 'string' ? init.body : null });
    const r = answer(method, url);
    if (r[0] === 0) return Promise.reject(new TypeError('Failed to fetch'));
    const txt = typeof r[1] === 'string' ? r[1] : JSON.stringify(r[1]);
    return Promise.resolve({ ok: r[0] >= 200 && r[0] < 300, status: r[0], text: () => Promise.resolve(txt), json: () => Promise.resolve(JSON.parse(txt)) });
  };
  const haptic = { tap: noop, select: noop, success: noop, error: noop, impact: noop };
  ctx.TrueNestPlatform = {
    authParams: () => ({ broker_id: 7 }), initData: () => '', authMode: () => 'demo', haptic,
    confirm: (m, cb) => { confirms.push(m); cb(c.confirm !== false); }, setClosingConfirm: noop, lockSwipe: noop,
    openTel: () => true, openBotLink: noop, openLink: noop, openTelegramShare: () => true, copyText: () => Promise.resolve(true), close: noop,
    canShareText: () => false, absUrl: u => 'https://app.example' + u, clearQuery: noop, query: () => ({}),
    inTelegram: () => false, setBack: noop, setButtons: noop,
  };
  ctx.TrueNestApp = {
    route: (p, t, f) => routes.push({ p, t, f }), notFound: noop,
    go: p => navs.push(p), replace: p => navs.push(p), back: () => navs.push('back'),
    current: () => current, refreshChrome: noop,
  };
  vm.createContext(ctx);
  const out = { id: c.id }; CURRENT = out;
  const imm = () => new Promise(r => setImmediate(r));
  const settle = async (n) => { for (let i = 0; i < (n || 12); i++) await imm(); await new Promise(r => setTimeout(r, 0)); for (let i = 0; i < (n || 12); i++) await imm(); };
  const h = {
    doc, calls, navs, confirms, settle,
    wait: ms => new Promise(r => setTimeout(r, ms)),
    mount(p, query) {
      const q = p.split('?'); const pathOnly = q[0];
      for (const r of routes) {
        const params = routeMatch(r.p, pathOnly);
        if (!params) continue;
        const el = doc.createElement('section'); el.className = 'view';
        doc.body.appendChild(el);
        current = pathOnly;
        const page = r.f({ el, path: pathOnly, params, query: query || {}, App: ctx.TrueNestApp, setTitle: noop });
        h.page = page; h.el = el;
        return page;
      }
      throw new Error('no route ' + p);
    },
    $(sel, root) { return (root || doc).querySelector(sel); },
    $$(sel, root) { return (root || doc).querySelectorAll(sel); },
    click(sel, root) {
      const el = typeof sel === 'string' ? h.$(sel, root) : sel;
      if (!el) throw new Error('click: nothing matches ' + sel);
      el.dispatchEvent(new D.Event('click'));
      return el;
    },
    type(sel, value, root) {
      const el = typeof sel === 'string' ? h.$(sel, root) : sel;
      if (!el) throw new Error('type: nothing matches ' + sel);
      el.value = value;
      el.dispatchEvent(new D.Event('input')); el.dispatchEvent(new D.Event('change'));
      return el;
    },
    main() { const b = h.page && h.page.buttons && h.page.buttons(); if (!b || !b.main) throw new Error('no main button'); b.main.onClick(); },
    secondary() { const b = h.page.buttons(); if (!b || !b.secondary) throw new Error('no secondary button'); b.secondary.onClick(); },
    text(sel) { if (!sel) return norm(doc.body.textContent); const e = h.$(sel); return e ? norm(e.textContent) : null; },
    toast() { const t = doc.getElementById('toast'); return t ? norm(t.textContent) : null; },
    reply(k, r) { replies[k] = r; },
    log(k, v) { (out.log = out.log || {})[k] = v; },
  };
  const T0 = Date.now();
  try {
    for (const f of (c.files || spec.files)) script(f).runInContext(ctx);
    out.tLoad = Date.now() - T0;
    const fn = vm.runInContext('(async function (h, UI, API) {\n' + c.script + '\n})', ctx);
    const ret = await fn(h, ctx.TrueNestUI, ctx.TrueNestAPI);
    out.where = ret === undefined ? null : (typeof ret === 'string' ? norm(ret) : ret);
  } catch (err) { out.error = String(err && err.stack || err); }
  out.tAll = Date.now() - T0;
  out.text = norm(doc.body.textContent);
  out.toast = h.toast();
  out.calls = calls.map(x => x.key);
  out.navs = navs;
  return out;
}

let CURRENT = null;
process.on('unhandledRejection', (r) => { if (CURRENT) (CURRENT.rejections = CURRENT.rejections || []).push(String(r && r.stack || r).slice(0, 400)); });
process.on('uncaughtException', (r) => { if (CURRENT) (CURRENT.rejections = CURRENT.rejections || []).push('uncaught ' + String(r && r.stack || r).slice(0, 400)); });
(async () => {
  const res = [];
  for (const c of spec.cases) res.push(await runCase(c));
  fs.writeFileSync(spec.out, JSON.stringify(res), 'utf8');
  process.exit(0);
})();
'''


def _node():
    exe = shutil.which("node")
    if not exe:
        raise RuntimeError("node is not on PATH; the ERR1-CLEAN site guard needs it")
    return exe


def _run_chunk(node, work, idx, cases):
    spec_path = work / ("spec%d.json" % idx)
    out_path = work / ("out%d.json" % idx)
    spec = {"v2": str(V2), "files": PAGE_FILES, "cases": cases, "out": str(out_path)}
    spec_path.write_text(json.dumps(spec, ensure_ascii=False), encoding="utf-8")
    proc = subprocess.run([node, str(work / "driver.js"), str(spec_path)], capture_output=True,
                          text=True, encoding="utf-8", errors="replace", timeout=120)
    if proc.returncode != 0 or not out_path.exists():
        raise RuntimeError("node driver failed (rc %s): %s" % (proc.returncode, proc.stderr[-3000:]))
    return json.loads(out_path.read_text(encoding="utf-8"))


def run_cases(cases, chunks=2):
    """Run every case; returns {case id: result}. Cases are split over a few node processes."""
    node = _node()
    work = Path(tempfile.mkdtemp(prefix="e1c_sites_"))
    try:
        (work / "dom.js").write_text(DOM_JS, encoding="utf-8")
        (work / "driver.js").write_text(DRIVER_JS, encoding="utf-8")
        parts = [cases[i::chunks] for i in range(chunks)]
        parts = [p for p in parts if p]
        with ThreadPoolExecutor(len(parts)) as pool:
            done = list(pool.map(lambda a: _run_chunk(node, work, a[0], a[1]), enumerate(parts)))
        out = {}
        for res in done:
            for r in res:
                out[r["id"]] = r
        return out
    finally:
        shutil.rmtree(work, ignore_errors=True)
