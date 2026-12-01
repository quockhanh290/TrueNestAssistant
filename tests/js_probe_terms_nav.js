// FEEBLOCK probe (used by tests/test_feeblock_01_12.py): runs the real platform.js and the real router.js
// onTermsRequired hook against fakes and prints what they did as JSON. Usage: node probe.js platform.js router.js
const fs = require('fs'), vm = require('vm');
const [, , platPath, routerPath] = process.argv;
const calls = [];
const loc = { href: 'https://app.test/v2/clients', origin: 'https://app.test', search: '', pathname: '/v2/clients', hash: '',
  assign: (u) => calls.push(['assign', u]) };
const doc = { documentElement: { classList: { toggle() {} }, style: { setProperty() {} } }, addEventListener() {},
  querySelector() { return null; }, getElementById() { return null; }, body: {} };
const win = { location: loc, document: doc, URL: URL, history: {}, addEventListener() {},
  Telegram: { WebApp: { openLink: (u) => calls.push(['openLink', u]), initData: 'x' } },
  open: () => calls.push(['open']), matchMedia: () => ({ matches: false, addEventListener() {} }) };
win.window = win;
const ctx = vm.createContext(win);
vm.runInContext(fs.readFileSync(platPath, 'utf8'), ctx);
const PF = win.TrueNestPlatform;
const out = {};
out.same = PF.navigateSameOrigin('/v3/terms');
out.other = PF.navigateSameOrigin('https://evil.test/x');
out.platform_calls = calls.slice();
const src = fs.readFileSync(routerPath, 'utf8');
const i = src.indexOf('onTermsRequired = function');
let body = src.slice(i);
body = body.slice(0, body.indexOf('};') + 2);
calls.length = 0;
const api = {};
new Function('root', 'PF', 'match', 'top', 'App', 'root.TrueNestAPI.' + body)({ TrueNestAPI: api }, PF, () => false, () => null,
  { go: (p) => calls.push(['go', p]) });
api.onTermsRequired();
out.hook_calls = calls.slice();
console.log(JSON.stringify(out));
