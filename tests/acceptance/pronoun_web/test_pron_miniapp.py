"""PRONOUN-2 acceptance, mini app (spec section B).

Interface pinned by the spec:
- GET /api/profile carries "address": the word from db.brokers.broker_pronoun
  ("anh", "chị" or "bạn") (built in lane PRONOUN-1).
- ui2.js exports TrueNestUI.setAddress(word) and TrueNestUI.address(); the
  word is "bạn" until set. Every fixed error sentence (ERROR_TEXT, the 401
  line, the unknown-error line) addresses the broker with that word.
- At app start the mini app reads GET /api/profile once and sets the word.
- The last word is kept on the device as a UI preference (CLAUDE.md A6)
  through the platform layer: TrueNestPlatform.prefGet(key) and
  TrueNestPlatform.prefSet(key, value), key "address", synchronous. The first
  paint uses the kept word; nothing kept means "bạn". Only the platform layer
  touches the browser storage: in this driver there is no localStorage at all,
  the only store is the one behind the platform stub.

The real v2 files run in node on a hand-written fake DOM (no jsdom); fetch
replays answers the real server gave through tests/parity_helpers.web_call.
"""
import json
import re
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "pronoun"))
from parity_helpers import web_call  # noqa: E402
from pron_harness import (Harness, KINDS, V2, address_problems, run_node, word_for)  # noqa: E402

pytestmark = pytest.mark.xfail(strict=True, raises=AssertionError,
                               reason="PRONOUN-2 not built yet (gate round 0)")


# fixed lines that address the broker at 2d7f582 and must keep doing so
MUST_ADDRESS = {"__401", "__network", "__unknown", "network", "timeout", "not_found"}


def error_codes():
    """Every key of the ERROR_TEXT table in ui2.js, read from the file."""
    src = (V2 / "ui2.js").read_text(encoding="utf-8")
    m = re.search(r"var ERROR_TEXT = \{(.*?)\n\s*\};", src, re.S)
    assert m, "ERROR_TEXT table not found in ui2.js"
    codes = re.findall(r"(?:^|[\s,{])([a-z][a-z0-9_]*)\s*:\s*['\"`]", m.group(1), re.M)
    assert len(codes) >= 50, len(codes)
    return sorted(set(codes))


BOOT = r'''
const fs = require('fs'), vm = require('vm'), path = require('path');
const a = JSON.parse(fs.readFileSync(process.argv[1], 'utf8'));
const noop = () => {};
function el() {
  const base = { innerHTML: '', textContent: '', hidden: false, value: '', style: {}, dataset: {},
    className: '', children: [], childNodes: [],
    classList: { toggle: noop, add: noop, remove: noop, contains: () => false },
    addEventListener: noop, removeEventListener: noop, setAttribute: noop, getAttribute: () => null,
    removeAttribute: noop, closest: () => null, appendChild: x => x, removeChild: noop, remove: noop,
    insertAdjacentHTML: noop, querySelector: () => el(), querySelectorAll: () => [], focus: noop,
    scrollIntoView: noop, getBoundingClientRect: () => ({ top: 0, height: 0, width: 390 }) };
  return new Proxy(base, { get: (t, k) => (k in t ? t[k] : (typeof k === 'string' && k[0] !== '_' ? noop : undefined)) });
}
global.window = global;
global.document = new Proxy({ createElement: () => el(), getElementById: () => el(), body: el(),
  documentElement: el(), addEventListener: noop, querySelector: () => el(), querySelectorAll: () => [] },
  { get: (t, k) => (k in t ? t[k] : noop) });
global.requestAnimationFrame = f => setTimeout(f, 0);
global.scrollTo = noop; global.scrollBy = noop; global.matchMedia = () => ({ matches: false, addListener: noop });
const store = Object.assign({}, a.store || {});
const PFbase = { authParams: () => ({ broker_id: a.broker }), initData: () => '', authMode: () => 'demo',
  haptic: { tap: noop, select: noop, success: noop, error: noop }, confirm: (m, cb) => cb(true),
  path: () => '/', query: () => ({}), startParam: () => '', inTelegram: () => false,
  isVersionAtLeast: () => false, colorScheme: () => 'light',
  prefGet: k => (Object.prototype.hasOwnProperty.call(store, k) ? store[k] : null),
  prefSet: (k, v) => { store[k] = v; } };
global.TrueNestPlatform = new Proxy(PFbase, { get: (t, k) => (k in t ? t[k] : noop) });
const calls = [];
let hold = null;
global.fetch = (url, init) => {
  const method = (init && init.method) || 'GET', p = String(url).split('?')[0], k = method + ' ' + p;
  calls.push(k);
  const r = a.replies[k] || [599, JSON.stringify({ error: 'driver_no_reply', path: k })];
  const answer = () => ({ ok: r[0] >= 200 && r[0] < 300, status: r[0], text: () => Promise.resolve(r[1]) });
  if (a.holdProfile && k === 'GET /api/profile') return new Promise(res => { hold = () => res(answer()); });
  return Promise.resolve(answer());
};
const tick = n => new Promise(res => setTimeout(res, n || 30));
const out = {};
(async () => {
  try {
    for (const f of a.files) vm.runInThisContext(fs.readFileSync(path.join(a.v2, f), 'utf8'), { filename: f });
    const UI = window.TrueNestUI;
    out.hasApi = typeof UI.setAddress === 'function' && typeof UI.address === 'function';
    out.before = out.hasApi ? UI.address() : null;
    out.beforeNetwork = UI.errorText({ status: 0, code: 'network' });
    if (a.boot) {
      window.TrueNestApp.start(el()); await tick(120);
      out.firstPaint = out.hasApi ? UI.address() : null;
      out.firstPaintNetwork = UI.errorText({ status: 0, code: 'network' });
      if (hold) { hold(); await tick(120); }
    }
    if (a.set && out.hasApi) UI.setAddress(a.set);
    out.after = out.hasApi ? UI.address() : null;
    out.texts = {};
    for (const c of a.codes) out.texts[c] = UI.errorText({ status: 400, data: { error: c } });
    out.texts['__401'] = UI.errorText({ status: 401 });
    out.texts['__unknown'] = UI.errorText({ status: 400, data: { error: 'zz_never_a_code' } });
    out.texts['__network'] = UI.errorText({ status: 0, code: 'network' });
    out.calls = calls;
    out.store = store;
  } catch (err) { out.error = String(err && err.stack || err); }
  console.log(JSON.stringify(out));
})();
'''
ALL_FILES = ["api2.js", "ui2.js", "router.js", "forms.js", "pages-static.js",
             "pages-forms.js", "pages-hub.js", "pages-listings.js", "pages-lists.js",
             "pages-more.js", "pages-tools.js"]


def _run(tmp_path, name, **spec):
    spec.setdefault("v2", str(V2))
    spec.setdefault("broker", 0)
    spec.setdefault("replies", {})
    spec.setdefault("codes", error_codes())
    spec.setdefault("files", ["api2.js", "ui2.js"])
    arg = Path(tmp_path) / f"{name}.json"
    arg.write_text(json.dumps(spec, ensure_ascii=False), encoding="utf-8")
    out = run_node(BOOT, arg)
    assert not out.get("error"), out.get("error")
    return out


def _profiles(monkeypatch, tmp_path, base):
    """{pronoun: (uid, real GET /api/profile body)} for the three brokers."""
    h = Harness(monkeypatch, tmp_path)
    out = {}
    for p, uid in h.three(base).items():
        st, profile = web_call("GET", "/api/profile", None, uid)
        assert st == 200, (st, profile)
        out[p] = (uid, profile)
    h.close()
    return out


def test_every_fixed_error_sentence_uses_the_set_word(tmp_path):
    bad = []
    for p in KINDS:
        out = _run(tmp_path, f"err_{word_for(p)}", set=word_for(p))
        assert out["hasApi"], "TrueNestUI.setAddress / TrueNestUI.address missing"
        assert out["after"] == word_for(p), out["after"]
        for code, text in out["texts"].items():
            probs = address_problems(text, p)
            if code not in MUST_ADDRESS:
                # a sentence that addresses nobody may stay so; it may not
                # address the broker with another word
                probs = [x for x in probs if not x.startswith("never says")]
            if probs:
                bad.append((word_for(p), code, probs, text[:100]))
    assert not bad, (len(bad), bad[:12])


def test_word_is_ban_before_the_profile_answers(tmp_path):
    out = _run(tmp_path, "before")
    assert out["hasApi"], "TrueNestUI.setAddress / TrueNestUI.address missing"
    assert out["before"] == "bạn", out["before"]
    assert not address_problems(out["beforeNetwork"], None), out["beforeNetwork"]


def test_app_start_learns_the_word_from_the_profile(monkeypatch, tmp_path):
    bad = []
    for p, (uid, profile) in _profiles(monkeypatch, tmp_path, 8700).items():
        out = _run(tmp_path, f"boot_{uid}", broker=uid, boot=True, files=ALL_FILES,
                   replies={"GET /api/profile": [200, json.dumps(profile, ensure_ascii=False)]})
        if not out["hasApi"]:
            bad.append((word_for(p), "no TrueNestUI.address"))
            continue
        if out["calls"].count("GET /api/profile") < 1:
            bad.append((word_for(p), "app start never read /api/profile", out["calls"]))
        if out["after"] != word_for(p):
            bad.append((word_for(p), "address after start", out["after"]))
        probs = address_problems(out["texts"]["__network"], p)
        if probs:
            bad.append((word_for(p), "network line after start", probs))
    assert not bad, bad


def test_first_paint_uses_the_kept_word(tmp_path):
    """The profile answer is held back: the word on the first paint is the one
    kept on the device, or "bạn" when nothing is kept."""
    bad = []
    for kept in ("anh", "chị", None):
        store = {"address": kept} if kept else {}
        out = _run(tmp_path, f"paint_{kept}", broker=1, boot=True, files=ALL_FILES,
                   store=store, holdProfile=True,
                   replies={"GET /api/profile": [599, "{}"]})
        if not out["hasApi"]:
            bad.append((kept, "no TrueNestUI.address"))
            continue
        if out["firstPaint"] != word_for(kept):
            bad.append((kept, "first paint word", out["firstPaint"]))
        probs = address_problems(out["firstPaintNetwork"], kept)
        if probs:
            bad.append((kept, "network line on first paint", probs))
    assert not bad, bad


def test_profile_answer_replaces_and_keeps_the_word(monkeypatch, tmp_path):
    """A kept word that is no longer right (the broker changed it on the bot)
    is replaced by the profile answer, and the new word is kept."""
    bad = []
    for p, (uid, profile) in _profiles(monkeypatch, tmp_path, 8750).items():
        stale = "chị" if p != "chị" else "anh"
        out = _run(tmp_path, f"keep_{uid}", broker=uid, boot=True, files=ALL_FILES,
                   store={"address": stale},
                   replies={"GET /api/profile": [200, json.dumps(profile, ensure_ascii=False)]})
        if not out["hasApi"]:
            bad.append((word_for(p), "no TrueNestUI.address"))
            continue
        if out["after"] != word_for(p):
            bad.append((word_for(p), "word after the profile answer", out["after"]))
        if out["store"].get("address") != word_for(p):
            bad.append((word_for(p), "kept word", out["store"]))
    assert not bad, bad


def test_failed_profile_keeps_the_kept_word(tmp_path):
    """Offline or a server error at start: the kept word stays, it is not
    reset to "bạn" and nothing else is written."""
    out = _run(tmp_path, "offline", broker=1, boot=True, files=ALL_FILES,
               store={"address": "chị"}, replies={"GET /api/profile": [503, "{}"]})
    assert out["hasApi"], "TrueNestUI.setAddress / TrueNestUI.address missing"
    assert out["after"] == "chị", out["after"]
    assert out["store"] == {"address": "chị"}, out["store"]
