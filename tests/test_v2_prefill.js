/* Chạy platform, bộ dựng form và route thật trong VM; không dò chuỗi source. */
const assert = require('assert');
const fs = require('fs');
const vm = require('vm');
const path = require('path');

const dir = path.join(__dirname, '..', 'webapp', 'static', 'v2');
const routes = [];
const replaced = [];

function formElement() {
  const banner = { innerHTML: '', scrollIntoView() {} };
  const body = {
    innerHTML: '',
    querySelector() { return null; },
    querySelectorAll() { return []; },
    addEventListener() {}
  };
  const listeners = {};
  return {
    banner, body, listeners, innerHTML: '',
    querySelector(sel) {
      if (sel === '[data-banner]') return banner;
      if (sel === '[data-body]') return body;
      return null;
    },
    querySelectorAll() { return []; },
    addEventListener(type, fn) { (listeners[type] || (listeners[type] = [])).push(fn); }
  };
}

const location = {
  pathname: '/v2/source',
  search: '?demo=1&broker_id=1&client_id=cli%3Amissing&listing_id=tg%3Amissing',
  hash: '', href: 'http://x/v2/source'
};
const history = {
  state: null,
  pushState() {},
  replaceState(state, _title, url) {
    this.state = state;
    replaced.push(url);
    const parsed = new URL(url, 'http://x');
    location.pathname = parsed.pathname;
    location.search = parsed.search;
    location.href = parsed.href;
  },
  back() {}
};
const context = {
  console, URLSearchParams, URL, location, history,
  document: { documentElement: { style: { setProperty() {} } }, addEventListener() {} },
  addEventListener() {}, matchMedia: () => ({ matches: false, addEventListener() {} }),
  getComputedStyle: () => ({ getPropertyValue: () => '' }),
  navigator: {}, confirm: () => true, open() {}, setTimeout, clearTimeout,
  scrollTo() {}
};
context.window = context;

vm.runInNewContext(fs.readFileSync(path.join(dir, 'platform.js'), 'utf8'), context);
context.TrueNestPlatform.replace('/viewings/new', { i: 0 });
assert.ok(replaced[0].includes('client_id=cli%3Amissing'));
assert.ok(replaced[0].includes('listing_id=tg%3Amissing'));

const icon = new Proxy({}, { get: () => () => '' });
const esc = value => String(value == null ? '' : value)
  .replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
context.TrueNestUI = {
  ICON: icon, esc, address: () => 'bạn',
  dayKey: () => '2026-10-22',
  sec: title => '<h2>' + esc(title) + '</h2>',
  chip: text => '<span>' + esc(text) + '</span>',
  listingTitle: item => item.title || 'Căn hợp lệ',
  skWrap: html => html, skCard: () => '', skRows: () => '', sb: () => '',
  note: (_kind, text) => text, emptyState: (_icon, title) => title,
  errorState: () => 'error', rows: () => '', row: () => '', tile: () => '',
  fmtPrice: () => '', fmtDateTime: () => '', isTier: () => false,
  toast() {}, sheet() {},
  watch(_el, loader) {
    return {
      reload() { return loader(false); },
      reloadIfStale() { return Promise.resolve(); }
    };
  }
};
context.TrueNestAPI = {
  newKey: () => 'key', clients: () => Promise.resolve({ clients: [] }),
  client: () => Promise.reject({ status: 404 }),
  listing: () => Promise.reject({ status: 404 })
};
context.TrueNestApp = {
  route: (p, title, factory) => routes.push({ p, title, factory }),
  current: () => '/viewings/new', refreshChrome() {}, replace() {}, go() {}
};

vm.runInNewContext(fs.readFileSync(path.join(dir, 'forms.js'), 'utf8'), context);
vm.runInNewContext(fs.readFileSync(path.join(dir, 'pages-forms.js'), 'utf8'), context);

const el = formElement();
const route = routes.find(entry => entry.p === '/viewings/new');
assert.ok(route, 'missing real viewing form route');
route.factory({ el, path: '/viewings/new', query: {} });

setImmediate(() => setImmediate(() => {
  try {
    assert.ok(el.body.innerHTML.includes('Không tìm thấy khách'));
    assert.ok(el.body.innerHTML.includes('Không tìm thấy căn'));
    assert.ok(!el.body.innerHTML.includes('cli:missing'));
    assert.ok(!el.body.innerHTML.includes('tg:missing'));
    console.log('v2 prefill real platform/forms/router contract: passed');
  } catch (error) {
    console.error(error);
    process.exitCode = 1;
  }
}));
