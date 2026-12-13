"""Shared helpers for the ERR1-CLEAN pronoun and 429 acceptance tests (owner answers Q1, Q2, 23/10).

ACCEPTANCE FILE (rule R21): Codex must not edit, rename, skip or xfail these
helpers or the tests that use them.

The add-listing page is rendered for real: ui2.js, api2.js, forms.js and
pages-forms.js run in node on a hand-written fake DOM (owner default Q3: no
jsdom, no package.json). fetch is the only thing replaced. Every reply it
gives is an answer the real server produced through tests/parity_helpers.web_call
for the same broker, so the page shows exactly what the server said.
"""
from contextlib import closing
import json
import os
import re
from pathlib import Path

from core import config
import db
import e1c_harness as H
from parity_helpers import web_call

# Owner Q7 + Q1 re-decision (23/10): the line no longer says "không bị phạt".
# It says the data is kept and gives the real strike level from the spam
# strike counter (db/spam.py record_spam_violation), e.g.
# "Những gì bạn đã nhập vẫn còn. Đây là cảnh báo 1/3, ...".
KEPT_TEMPLATE = "những gì {p} đã nhập vẫn còn"
NOT_PENALISED = "không bị phạt"
# Level wording derived from db/spam.py:77-133 (record_spam_violation) and
# :210-265 (spam_violation_message, rate_limit): strike 1 = warning 1/3, the
# next one locks 1 hour; strike 2 = locked 1 hour (2/3); strike 3 = locked
# 24 hours (3/3, last warning); strike 4+ = permanent lock.
LEVEL_MUST = {1: ("1/3", "1 giờ"), 2: ("2/3", "1 giờ"), 3: ("3/3", "24 giờ"), 4: ("vĩnh viễn",)}
# Only the other levels' counters are ruled out; how the next step is worded
# is not pinned beyond the markers above.
LEVEL_MUST_NOT = {1: ("2/3", "3/3"), 2: ("1/3", "3/3"), 3: ("1/3", "2/3"), 4: ("1/3", "2/3", "3/3")}
# A bare "anh" (not part of "anh/chị", not inside another word).
BARE_ANH = re.compile(r"(?<![\w/])[Aa]nh(?![\w/])")
BARE_CHI = re.compile(r"(?<![\w/])[Cc]hị(?![\w/])")
BARE_BAN = re.compile(r"(?<![\w/])[Bb]ạn(?![\w/])")


def assert_pronoun(text, pronoun):
    """The sentence addresses the broker the owner's way (Q2, 23/10):
    chị -> chị only, anh -> anh only, never chosen -> bạn (owner rule 23/10,
    replacing the earlier anh/chị default)."""
    low = text.lower()
    if pronoun == "chị":
        assert BARE_CHI.search(text) and not BARE_ANH.search(text) and "anh/chị" not in low, text
    elif pronoun == "anh":
        assert BARE_ANH.search(text) and not BARE_CHI.search(text) and "anh/chị" not in low, text
    else:
        assert (BARE_BAN.search(text) and not BARE_ANH.search(text) and not BARE_CHI.search(text)
                and "anh/chị" not in low), text


def kept_line(pronoun_word):
    return KEPT_TEMPLATE.format(p=pronoun_word)


def assert_strike_line(text, pronoun_word, level):
    """Exactly one "những gì <p> đã nhập vẫn còn", the markers of this strike
    level and none of the other levels, and never "không bị phạt"."""
    low = (text or "").lower()
    assert NOT_PENALISED not in low, text
    assert NOT_SAVED not in low, text                # the kept form, not the typed-path form
    assert low.count(kept_line(pronoun_word)) == 1, (text, kept_line(pronoun_word))
    for m in LEVEL_MUST[level]:
        assert m in low, (level, m, text)
    for m in LEVEL_MUST_NOT[level]:
        assert m not in low, (level, m, text)


# Owner Q9 + Q10 (23/10): a typed or forwarded listing refused at the limit is
# NOT saved, so its line states the strike level and asks to resend later,
# e.g. "Đây là cảnh báo 1/3. Tin này chưa được lưu, bạn gửi lại sau 1 giờ nhé."
# Never "vẫn còn" there. The wait comes from the real lock state: strike 2 is
# muted 1 hour, strike 3 muted 24 hours (db/spam.py:108-121); strike 4 is a
# permanent lock, so there is no "gửi lại sau". At strike 1 there is no mute,
# the wait is the hourly allowance, so no length is pinned there.
NOT_SAVED = "chưa được lưu"
KEPT = "vẫn còn"
UNSAVED_MUST = {1: ("1/3", "gửi lại sau"), 2: ("2/3", "1 giờ", "gửi lại sau"),
                3: ("3/3", "24 giờ", "gửi lại sau"), 4: ("vĩnh viễn",)}
UNSAVED_MUST_NOT = {1: ("2/3", "3/3", "vĩnh viễn"), 2: ("1/3", "3/3", "vĩnh viễn"),
                    3: ("1/3", "2/3", "vĩnh viễn"), 4: ("1/3", "2/3", "3/3", "gửi lại sau")}


def unsaved_line(text):
    """The one line (newline separated) that holds "chưa được lưu"."""
    rows = [r for r in (text or "").split("\n") if NOT_SAVED in r.lower()]
    assert len(rows) == 1 and (text or "").lower().count(NOT_SAVED) == 1, text
    return rows[0].strip()


def assert_unsaved_line(text, pronoun, level, uid=None):
    """Typed / forwarded path: one line with "chưa được lưu" and this level's
    markers; no "vẫn còn", no "không bị phạt" anywhere in the reply; levels 1-3
    ask the broker by the pronoun rule (chị, anh, bạn) to resend later."""
    low = (text or "").lower()
    assert NOT_PENALISED not in low and KEPT not in low, text
    line = unsaved_line(text)
    ll = line.lower()
    for m in UNSAVED_MUST[level]:
        assert m in ll, (level, m, line)
    for m in UNSAVED_MUST_NOT[level]:
        assert m not in ll, (level, m, line)
    if level < 4:
        assert_pronoun(line, pronoun)
    if uid is not None and level in (2, 3):
        # the wait after "gửi lại sau" comes from the real lock: the lock length
        # (1 giờ / 24 giờ) or the Vietnam clock time the mute ends
        from db import vntime
        until = int(db.get_spam_status(uid)["muted_until"] or 0)
        assert until, db.get_spam_status(uid)
        tail = ll.split("gửi lại sau", 1)[1]
        dur = "1 giờ" if level == 2 else "24 giờ"
        other = "24 giờ" if level == 2 else None
        ok = (dur in tail and (other is None or other not in tail)) or vntime.fmt(until, "%H:%M") in tail
        if level == 3:
            ok = ok and not re.search(r"(?<!2)1 giờ", tail)
        assert ok, (level, tail, vntime.fmt(until, "%H:%M %d/%m"))
    return line


def strikes(uid):
    return int(db.get_spam_status(uid)["strikes"] or 0)


def seed_strikes(uid, n):
    """Give the broker n earlier strikes (another violation type, the counter
    is shared, db/spam.py:77), then lift the mute so the next listing attempt
    reaches the hourly limit instead of the mute refusal."""
    for _ in range(n):
        db.record_spam_violation(uid, "spam_content")
    import sqlite3
    with closing(sqlite3.connect(config.DB_PATH)) as conn, conn:
        conn.execute("UPDATE spam_strikes SET muted_until = 0 WHERE broker_id = ?", (uid,))
    st = db.get_spam_status(uid)
    assert int(st["strikes"] or 0) == n and not st["banned"] and not st["muted_until"], st
    assert db.is_muted_or_banned(uid)[0] is False


def norm_text(text):
    import html as _html
    return " ".join(_html.unescape(text or "").split())


def fresh_db(monkeypatch, tmp_path, name):
    path = os.path.join(str(tmp_path), name)
    monkeypatch.setattr(config, "DB_PATH", path)
    monkeypatch.setenv("BOT_DB_PATH", path)
    db.init_db()
    return path


def make_broker(uid, pronoun):
    """pronoun: 'anh', 'chị' or None (never chosen)."""
    db.get_or_create_broker(uid, f"u{uid}", f"User {uid}")
    if pronoun is not None:
        db.update_broker(uid, pronoun=pronoun)
    got = (db.get_broker(uid) or {}).get("pronoun")
    assert (got or None) == pronoun, (uid, got, pronoun)
    return uid


def fill_hour_limit(uid):
    """Create as many listings in the last hour as this broker's tier allows."""
    tier = db.gate.effective_tier(uid)
    limit = config.RATE_LIMITS_PER_HOUR.get(tier, config.RATE_LIMITS_PER_HOUR["free"])
    for i in range(limit):
        db.create_listing(uid, parsed={"price_vnd": 8_000_000 + i, "district": "Sơn Trà",
                                       "bedrooms": 2}, photo_file_ids=[f"p{i}"])
    assert db.count_recent_listings(uid, hours=1) >= limit
    return limit


def form_values(codes):
    """A complete add-listing form, using the codes the real server publishes."""
    def first(field):
        opts = codes.get(field) or {}
        keys = list(opts.keys()) if isinstance(opts, dict) else [o.get("code") if isinstance(o, dict) else o for o in opts]
        assert keys, (field, codes.get(field))
        return keys[0]
    return {"price_vnd": "12000000", "primary_phone": "0905123456", "district": "Sơn Trà",
            "bedrooms": "2", "bathrooms": "1", "property_type": first("property_type"),
            "furnishing": "full", "available_from": "2031-10-21", "min_lease_months": "6",
            "deposit_months": "1", "pet_policy": first("pet_policy")}


ADD_FORM_DRIVER = r'''
const fs = require('fs'), vm = require('vm'), path = require('path');
const a = JSON.parse(fs.readFileSync(process.argv[1], 'utf8'));
const noop = () => {};
function el(extra) {
  const h = {}, kids = {};
  const e = Object.assign({ innerHTML: '', textContent: '', hidden: false, disabled: false, value: '', files: [],
    classList: { toggle: noop, add: noop, remove: noop, contains: () => false },
    addEventListener: (t, f) => { (h[t] = h[t] || []).push(f); }, removeEventListener: noop,
    fire: (t, ev) => (h[t] || []).forEach(f => f(ev || {})),
    querySelector: s => (kids[s] = kids[s] || el()), querySelectorAll: () => [],
    setAttribute: noop, getAttribute: () => null, removeAttribute: noop, closest: () => null,
    appendChild: noop, removeChild: noop, focus: noop, scrollIntoView: noop, style: {}, dataset: {} }, extra || {});
  e.kids = kids; return e;
}
global.window = global;
global.document = { createElement: () => el(), getElementById: () => null, body: el(), addEventListener: noop,
  querySelector: () => null, querySelectorAll: () => [], activeElement: null };
global.scrollTo = noop; global.scrollBy = noop;
global.TrueNestPlatform = { authParams: () => ({ broker_id: a.broker }), initData: () => '', authMode: () => 'demo',
  haptic: { tap: noop, select: noop, success: noop, error: noop }, confirm: (m, cb) => cb(true),
  setClosingConfirm: noop, openBotLink: noop };
const routes = {};
global.TrueNestApp = { route: (p, t, f) => { routes[p] = f; }, refreshChrome: noop, go: noop, replace: noop, current: () => '' };
const calls = [];
global.fetch = (url, init) => {
  const method = (init && init.method) || 'GET', p = String(url).split('?')[0], k = method + ' ' + p;
  calls.push({ key: k, body: init && typeof init.body === 'string' ? init.body : null });
  const r = a.replies[k] || [599, JSON.stringify({ error: 'driver_no_reply', path: k })];
  return Promise.resolve({ ok: r[0] >= 200 && r[0] < 300, status: r[0], text: () => Promise.resolve(r[1]) });
};
const out = {};
const tick = n => new Promise(res => setTimeout(res, n || 30));
(async () => {
  try {
    for (const f of ['ui2.js', 'api2.js', 'forms.js', 'pages-forms.js'])
      vm.runInThisContext(fs.readFileSync(path.join(a.v2, f), 'utf8'), { filename: f });
    const F = window.TrueNestForms;
    const realCreate = F.create;
    F.create = (ctx, cfg) => { out.rateLimitText = cfg.rateLimitText === undefined ? null : cfg.rateLimitText;
      return realCreate(ctx, cfg); };
    F.open('/listings/new', { values: a.values });
    const host = el();
    const page = routes['/listings/new']({ el: host, path: '/listings/new', query: {} });
    await tick(60);
    const body = host.kids['[data-body]'];
    const picker = body.kids['[data-photo-picker="photos"]'];
    const input = picker.kids['input'];
    input.files = [new Blob(['x'], { type: 'image/jpeg' })];
    input.onchange();
    await tick(60);
    page.buttons().main.onClick();
    await tick(80);
    const banner = host.kids['[data-banner]'].innerHTML;
    out.banner = banner;
    out.bannerText = banner.replace(/<[^>]*>/g, '');
    out.calls = calls;
  } catch (err) { out.error = String(err && err.stack || err); }
  console.log(JSON.stringify(out));
})();
'''


def _codes(uid):
    status, body = web_call("GET", "/api/listing-codes", None, uid)
    assert status == 200, (status, body)
    return body, (body.get("fields") or {})


_LOADED = {}   # uid -> (profile, codes_body, codes) the page loaded in phase one


def add_form_submit(tmp_path, uid, post_reply=None):
    """Render /listings/new, add one photo, press Lưu căn.

    post_reply None: phase one, the POST gets no reply (599) and the posted body
    is returned. Otherwise (status, body) is replayed as the POST answer.

    REDFIX4 13/12: the replay reuses the profile + codes the page loaded in phase one. The real page loaded them
    BEFORE its POST; re-reading them after the POST failed for strike 4, because the permanent lock now refuses
    every GET with 403 account_blocked (BANNEDREAD d2d5fb87, 06/12, on purpose)."""
    if post_reply is not None and uid in _LOADED:
        profile, codes_body, codes = _LOADED[uid]
    else:
        s_prof, profile = web_call("GET", "/api/profile", None, uid)
        assert s_prof == 200, (s_prof, profile)
        codes_body, codes = _codes(uid)
        _LOADED[uid] = (profile, codes_body, codes)
    replies = {
        "GET /api/profile": [200, json.dumps(profile, ensure_ascii=False)],
        "GET /api/listing-codes": [200, json.dumps(codes_body, ensure_ascii=False)],
        "POST /api/photos": [200, json.dumps({"url": "https://img.example/p1.jpg",
                                              "thumbnail_url": "https://img.example/p1_t.jpg"})],
    }
    if post_reply is not None:
        replies["POST /api/listings"] = [post_reply[0], json.dumps(post_reply[1], ensure_ascii=False)]
    spec = {"v2": str(H.V2), "broker": uid, "values": form_values(codes), "replies": replies}
    arg = Path(tmp_path) / f"add_form_{uid}.json"
    arg.write_text(json.dumps(spec, ensure_ascii=False), encoding="utf-8")
    return H.run_node(ADD_FORM_DRIVER, arg)


def posted_listing_body(page):
    posts = [c for c in page.get("calls") or [] if c["key"] == "POST /api/listings"]
    assert len(posts) == 1, page
    return json.loads(posts[0]["body"])


def real_429(tmp_path, uid):
    """The add-listing page's own POST body, answered by the real server for a
    broker who already used this hour's allowance."""
    page = add_form_submit(tmp_path, uid)
    assert not page.get("error"), page.get("error")
    body = posted_listing_body(page)
    fill_hour_limit(uid)
    status, answer = web_call("POST", "/api/listings", body, uid)
    assert status == 429 and answer.get("error") == "rate_limited", (status, answer)
    return status, answer


# --------------------------------------------------------------------------
# /profile/edit page (owner answer Q6, 23/10)
# --------------------------------------------------------------------------
PROFILE_DRIVER = ADD_FORM_DRIVER.split("(async () => {")[0] + r'''
(async () => {
  try {
    for (const f of ['ui2.js', 'api2.js', 'forms.js', 'pages-forms.js'])
      vm.runInThisContext(fs.readFileSync(path.join(a.v2, f), 'utf8'), { filename: f });
    const host = el();
    const page = routes['/profile/edit']({ el: host, path: '/profile/edit', query: {} });
    await tick(60);
    out.html = host.kids['[data-body]'].innerHTML;
    if (a.newName) {
      host.fire('input', { target: { name: 'name', value: a.newName, matches: () => true,
        classList: { contains: () => false, toggle: () => {} } } });
      page.buttons().main.onClick();
      await tick(80);
    }
    out.banner = host.kids['[data-banner]'].innerHTML;
    out.calls = calls;
  } catch (err) { out.error = String(err && err.stack || err); }
  console.log(JSON.stringify(out));
})();
'''


def profile_page(tmp_path, uid, new_name=None):
    """Render /profile/edit with the real GET /api/profile answer; optionally
    type a new name and press Lưu hồ sơ. PUTs get {ok: true}; the caller
    replays the recorded PUT bodies to the real server."""
    s_prof, profile = web_call("GET", "/api/profile", None, uid)
    assert s_prof == 200, (s_prof, profile)
    replies = {"GET /api/profile": [200, json.dumps(profile, ensure_ascii=False)],
               "PUT /api/profile": [200, json.dumps({"ok": True})]}
    spec = {"v2": str(H.V2), "broker": uid, "replies": replies, "newName": new_name}
    arg = Path(tmp_path) / f"profile_{uid}.json"
    arg.write_text(json.dumps(spec, ensure_ascii=False), encoding="utf-8")
    page = H.run_node(PROFILE_DRIVER, arg)
    page["profile"] = profile
    return page


def pronoun_chips(html):
    """{'anh': 'true'|'false', 'chị': ...} from the rendered pronoun chip group."""
    m = re.search(r'data-chips="pronoun">(.*?)</div>', html or "", re.S)
    assert m, (html or "")[:2000]
    return dict(re.findall(r'data-v="([^"]+)" aria-pressed="([^"]+)"', m.group(1)))