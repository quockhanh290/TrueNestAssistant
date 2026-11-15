"""BTN6-CLEAN: the client identity/date survive the bot and mini-app paths."""
import asyncio
import json
import subprocess
from pathlib import Path

import pytest

import bot
from core import config
import db
from db import vntime
from parity_helpers import web_call
from test_btn6_clean_xfail import _router_cb


ROOT = Path(__file__).resolve().parents[1]
V2 = ROOT / "webapp" / "static" / "v2"
BROKER = 76106
CLIENT_NAME = "Khách BTN6 distinctive"


@pytest.fixture(autouse=True)
def fresh_db(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "DB_PATH", str(tmp_path / "btn6-parity.db"))
    db.init_db()
    db.get_or_create_broker(BROKER, "btn6", "BTN6")
    db.update_broker(BROKER, tier="pro")


def _bot_text_and_day(monkeypatch):
    cid = db.create_client(BROKER, name=CLIENT_NAME)
    state = {}
    _router_cb(f"vw:c:{cid}", state, uid=BROKER)
    day = vntime.today() + __import__("datetime").timedelta(days=1)
    out = _router_cb(f"vw:date:{day:%Y%m%d}", state, uid=BROKER)
    return out[-1]["text"], day, cid


def _run_real_miniapp():
    script = r'''
const fs = require('fs'), vm = require('vm'), assert = require('assert');
const dir = process.argv[1];
const routes = [], opens = [];
function esc(s) { return String(s == null ? '' : s).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;'); }
function el() {
  const listeners = {}, body = { innerHTML: '', querySelector: () => null, querySelectorAll: () => [] }, banner = { innerHTML: '' };
  const root = { body, listeners, innerHTML: '',
    querySelector(s) { return s === '[data-body]' ? body : s === '[data-banner]' ? banner : null; },
    querySelectorAll() { return []; },
    addEventListener(k, f) { (listeners[k] || (listeners[k] = [])).push(f); } };
  return root;
}
const UI = { ICON: new Proxy({}, { get: () => () => '' }), esc, tnPage: (t,h) => h,
  bindCalls() {}, load(body, loader, render, opts) { Promise.resolve(loader()).then(x => { body.innerHTML = render(x); if (opts && opts.onData) opts.onData(); }); return { reload() {} }; },
  avatar: () => '', address: () => 'bạn', pill: () => '', statTile: () => '', sec: () => '', specGrid: () => '', skTiles: () => '',
  tile: () => '', numTile: () => '', dayKey: () => '2026-10-24',
  note: () => '', rows: () => '', row: o => o.btn ? '<button '+o.btn+'>'+o.label+'</button>' : '',
  splitDT: () => '', skWrap: x => x, skCard: () => '', skRows: () => '', sb: () => '',
  errorState: () => '', emptyState: () => '', fmtDateTime: () => '', watch: () => ({ reload() {}, reloadIfStale() {} }),
  errorText: e => e.message || 'error' };
const context = { console, setTimeout, clearTimeout, URLSearchParams, URL,
  document: { addEventListener() {} }, navigator: {}, location: { search: '' },
  TrueNestUI: UI, TrueNestPlatform: { haptic: { tap() {}, select() {}, error() {}, success() {} }, query: () => ({ client_id: 'c-76106', client_label: 'Khách BTN6 distinctive' }), inTelegram: () => false, setClosingConfirm() {}, setButtons() {} },
  TrueNestForms: { open: (path, args) => opens.push({ path, args }), take: () => ({}), clientPill: () => '',
    create: () => ({ buttons: () => ({}) }), doneCard: () => '', kv: rows => rows.map(x => x.join(':')).join('|') },
  TrueNestAPI: { newKey: () => 'key', client: () => Promise.resolve({ id: 'c-76106', name: 'Khách BTN6 distinctive', status: 'new', viewings: [] }),
    clients: () => Promise.resolve({ clients: [] }), listing: () => Promise.resolve({}),
    createViewing: () => Promise.resolve({ id: 'view-76106' }) },
  TrueNestApp: { route: (p,t,f) => routes.push({p,t,f}), current: () => '/viewings/new', refreshChrome() {}, go() {} }
};
context.window = context;
vm.runInNewContext(fs.readFileSync(dir + '/pages-lists.js', 'utf8'), context);
const route = routes.find(x => x.p === '/clients/:id'); assert.ok(route, 'client route missing');
const root = el(), page = route.f({ el: root, params: { id: 'c-76106' }, setTitle() {} });
setImmediate(() => setImmediate(() => {
  try {
    const target = { closest: sel => sel === '[data-act]' ? { getAttribute: () => 'viewing' } : null };
    root.listeners.click[0]({ target });
    page.buttons().secondary.onClick();
    assert.strictEqual(opens.length, 2);
    opens.forEach(x => { assert.strictEqual(x.path, '/viewings/new'); assert.strictEqual(x.args.client_id, 'c-76106'); assert.strictEqual(x.args.client_label, 'Khách BTN6 distinctive'); });
    vm.runInNewContext(fs.readFileSync(dir + '/forms.js', 'utf8'), context);
    context.TrueNestForms.take = () => ({ client_id: 'c-76106', client_label: 'Khách BTN6 distinctive' });
    vm.runInNewContext(fs.readFileSync(dir + '/pages-forms.js', 'utf8'), context);
    const formRoute = routes.find(x => x.p === '/viewings/new'), formEl = el();
    const formPage = formRoute.f({ el: formEl, path: '/viewings/new', query: {} });
    setImmediate(() => {
      try {
        const input = (name, value) => ({ name, value, getAttribute: k => k === 'name' ? name : null, matches: s => s === 'input,textarea' || s === 'input,select' });
        formEl.listeners.input[0]({ target: input('date', '2026-10-24') });
        formEl.listeners.input[0]({ target: input('time', '15:30') });
        formPage.buttons().main.onClick();
        setImmediate(() => {
          try { assert.ok(formEl.body.innerHTML.includes('Khách'), formEl.body.innerHTML); assert.ok(formEl.body.innerHTML.includes('Ngày'), formEl.body.innerHTML); assert.ok(formEl.body.innerHTML.includes('24/10/2026'), formEl.body.innerHTML); console.log(JSON.stringify({ opens, confirmation: formEl.body.innerHTML })); }
          catch (e) { console.error(e); process.exitCode = 1; }
        });
      } catch (e) { console.error(e); process.exitCode = 1; }
    });
  } catch (e) { console.error(e); process.exitCode = 1; }
}));
'''
    return subprocess.run(["node", "-e", script, str(V2)],
                          cwd=ROOT, capture_output=True, text=True, encoding="utf-8")


def test_btn6_bot_web_and_miniapp_keep_client_name_and_date(monkeypatch):
    text, day, cid = _bot_text_and_day(monkeypatch)
    # feat_viewings.py:738-741 is the bot time-picker contract.
    assert CLIENT_NAME in text
    assert f"{day.day}/{day.month} — chọn giờ:" in text

    status, body = web_call("GET", f"/api/client/{cid}", None, BROKER)
    assert status == 200
    # webapp/api_clients_deals.py:get_client_api returns the broker-owned client name.
    assert body["name"] == CLIENT_NAME
    assert body["name"] in text

    result = _run_real_miniapp()
    assert result.returncode == 0, result.stderr
    assert json.loads(result.stdout)["opens"] == [
        {"path": "/viewings/new", "args": {"client_id": "c-76106", "client_label": CLIENT_NAME}},
        {"path": "/viewings/new", "args": {"client_id": "c-76106", "client_label": CLIENT_NAME}},
    ]

