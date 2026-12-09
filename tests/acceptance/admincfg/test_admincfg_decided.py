"""ADMINCFG: the four decisions the owner settled on 07/11 (spec .coord/admincfg/spec.md section 11).

Idea checks (G10), not sentence checks:
 1. the admin area is several pages: a home with 4 group rows + the log row and no setting keys; one page per group.
 2. TRUENEST_FEE_WINDOW_DAYS is an int, default 90, 1..365, in the money group; outside the range -> 400.
 3. a new Premium price applies to purchases made after the change; what was already built keeps the old price;
    the price is read when the function is called, never frozen at import.
 4. pilot mode / test tier live on the admin pages, Settings has one admin-only row, non-admins get 403, and the bot
    commands /pilotmode and /testtier still work and write the same log.
Node renders the real pages-admin.js / pages-more.js with fakes for the DOM-free parts (same style as test_miniapp_u1e).
"""
import asyncio
import json
import subprocess
from types import SimpleNamespace

import pytest

from admincfg_harness import ADMIN, OTHER, ROOT, app, audit_rows, settings_mod, world  # noqa: F401

URL = "/api/admin/settings"
V2 = ROOT / "webapp" / "static" / "v2"
GROUP_IDS = ["broker", "renter", "money", "system"]

NODE = r"""
const fs = require('fs'), vm = require('vm');
const cfg = JSON.parse(fs.readFileSync(process.argv[1], 'utf8'));  // a file: the settings JSON no longer fits the Windows command line (KHOINVITE 09/12)
let routes = {}, out = null;
const el = { innerHTML: '', querySelector: () => ({ addEventListener(){}, innerHTML: '' }) };
const UI = { ICON: new Proxy({}, {get: () => () => ''}), esc: s => String(s), tnPage: () => '', sec: t => '', rows: a => a.join('|'),
  row: o => '[ROW to=' + o.to + ' label=' + o.label + ']',
  load: (_e, get, done) => { get().then(d => { out = done(d); }); return {reload(){}, reloadQuietly(){ return Promise.resolve(); }}; },
  skWrap: () => '', skRows: () => '', blockError: '', address: () => '', fmtDate: () => '', fmtDateTime: () => '',
  sheet(){}, toast(){}, errorText: () => '' };
const API = { profile: () => Promise.resolve(cfg.profile), adminSettings: () => Promise.resolve(cfg.data),
  adminKhoReview: () => new Promise(() => {}), adminKhoStock: () => new Promise(() => {}), adminKhoAge: () => new Promise(() => {}), adminKhoMetrics: () => new Promise(() => {}) };  // KHOREVIEW2: kho block loads on its own, never settles here
const PF = {haptic:{tap(){},success(){},error(){},select(){}}, confirm(){}};
global.window = {TrueNestUI:UI, TrueNestAPI:API, TrueNestPlatform:PF, navigator:{},
  TrueNestApp:{route: (p,_t,fn) => { routes[p] = fn; }}};
vm.runInThisContext(fs.readFileSync(process.argv[2], 'utf8'));
routes[cfg.route]({el, params: cfg.params || {}, setTitle(){}});
setTimeout(() => console.log(JSON.stringify({html: out})), 20);
"""


def render(js_file, route, data=None, profile=None, params=None):
    cfg = {"route": route, "data": data, "profile": profile, "params": params or {}}
    import os
    import tempfile
    fd, tmp = tempfile.mkstemp(suffix=".json")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            json.dump(cfg, handle)
        res = subprocess.run(["node", "-e", NODE, tmp, str(V2 / js_file)],
                             check=True, capture_output=True, text=True, encoding="utf-8")
    finally:
        os.unlink(tmp)
    return json.loads(res.stdout.strip().splitlines()[-1])["html"] or ""


def dashboard(app):
    status, data, _ = app.call("GET", URL, uid=ADMIN)
    assert status == 200, data
    return data


# ---------------------------------------------------------------- (1) several pages
def test_admin_home_shows_four_group_rows_and_the_log_but_no_setting_keys(app):
    data = dashboard(app)
    assert [g["id"] for g in data["groups"]] == GROUP_IDS
    html = render("pages-admin.js", "/admin", data=data)
    for gid in GROUP_IDS:
        assert "to=/admin/" + gid in html
    assert "to=/admin/log" in html
    assert html.count("[ROW") == 5
    for g in data["groups"]:
        for it in g["items"]:
            assert it["label_vi"] not in html and it["key"] not in html


@pytest.mark.parametrize("gid", GROUP_IDS)
def test_each_group_page_lists_exactly_the_keys_of_that_group(app, gid):
    data = dashboard(app)
    html = render("pages-admin.js", "/admin/:group", data=data, profile={"is_admin": True, "tier": "free"},
                  params={"group": gid})
    mine = {i["key"] for g in data["groups"] if g["id"] == gid for i in g["items"]}
    others = {i["key"] for g in data["groups"] if g["id"] != gid for i in g["items"]}
    assert mine, gid
    for key in mine:
        assert 'data-akey="%s"' % key in html, key
    for key in others:
        assert 'data-akey="%s"' % key not in html, key


# ---------------------------------------------------------------- (2) fee window
def test_fee_window_days_is_an_int_default_90_range_1_365_in_money_group(app):
    found = {i["key"]: (g["id"], i) for g in dashboard(app)["groups"] for i in g["items"]}["TRUENEST_FEE_WINDOW_DAYS"]
    gid, it = found
    assert gid == "money" and it["type"] == "int" and it["default"] == 90 and it["value"] == 90
    assert (it["min"], it["max"]) == (1, 365)
    assert settings_mod().get("TRUENEST_FEE_WINDOW_DAYS", path=app.world.path) == 90


@pytest.mark.parametrize("bad", [0, 366, -5, "abc", 12.5])
def test_fee_window_days_outside_the_range_is_400_and_unchanged(app, bad):
    status, data, _ = app.call("PUT", URL, uid=ADMIN, body={"key": "TRUENEST_FEE_WINDOW_DAYS", "value": bad})
    assert status == 400, (bad, status, data)
    assert settings_mod().get("TRUENEST_FEE_WINDOW_DAYS", path=app.world.path) == 90


@pytest.mark.parametrize("good", [1, 365, 30])
def test_fee_window_days_in_range_is_saved(app, good):
    status, data, _ = app.call("PUT", URL, uid=ADMIN, body={"key": "TRUENEST_FEE_WINDOW_DAYS", "value": good})
    assert status == 200, data
    # TERMSYNC 08/12 (Khanh): the number waits 7 days as a pending fee-terms version; the setting changes then
    from db import terms_sync
    assert settings_mod().get("TRUENEST_FEE_WINDOW_DAYS", path=app.world.path) == 90
    assert terms_sync.pending(app.world.path)["values"]["TRUENEST_FEE_WINDOW_DAYS"] == good


# ---------------------------------------------------------------- (3) premium price only for new purchases
def test_premium_price_change_applies_to_later_purchases_only(world):
    import db
    from account import feat_premium
    path = world.path
    s = settings_mod()
    before_card = [c for c in db.brokers.plan_cards() if c["tier"] == "premium"][0]   # already built before the change
    assert before_card["price_vnd"] == 149_000 and feat_premium.tier_price_k()["premium"] == "149k"
    s.set("PREMIUM_PRICE_VND", 199_000, ADMIN, path=path)
    assert before_card["price_vnd"] == 149_000            # what exists keeps the old price
    assert db.brokers.tier_price_vnd("premium", path) == 199_000   # every later reader sees the new one at once
    assert [c for c in db.brokers.plan_cards() if c["tier"] == "premium"][0]["price_vnd"] == 199_000
    assert feat_premium.tier_price_k()["premium"] == "199k"
    assert feat_premium.tier_price()["premium"] == "199k/tháng"
    s.set("PREMIUM_PRICE_VND", 149_000, ADMIN, path=path)   # a live read, not a one-way cache
    assert feat_premium.tier_price_k()["premium"] == "149k"


def test_premium_price_is_not_frozen_into_module_constants():
    from account import feat_premium
    for name in ("TIER_PRICE_K", "TIER_PRICE"):
        assert not isinstance(getattr(feat_premium, name, None), (dict, str, int)), name
    assert callable(feat_premium.tier_price_k) and callable(feat_premium.tier_price)


# ---------------------------------------------------------------- (4) pilot / test tier on the admin pages
def test_settings_page_has_one_admin_row_only_for_an_admin():
    admin_html = render("pages-more.js", "/settings", profile={"is_admin": True, "tier": "free"})
    other_html = render("pages-more.js", "/settings", profile={"is_admin": False, "tier": "free"})
    assert "to=/admin" in admin_html and admin_html.count("[ROW") == 1
    assert "[ROW" not in other_html and "/admin" not in other_html
    source = (V2 / "pages-more.js").read_text(encoding="utf-8")
    assert "data-test-tier" not in source and "data-pilot-mode" not in source


def test_money_page_carries_pilot_mode_and_test_tier_switches(app):
    data = dashboard(app)
    html = render("pages-admin.js", "/admin/:group", data=data, profile={"is_admin": True, "tier": "free"},
                  params={"group": "money"})
    assert 'data-akey="PILOT_MODE"' in html and "data-test-tier" in html
    other = render("pages-admin.js", "/admin/:group", data=data, profile={"is_admin": True, "tier": "free"},
                   params={"group": "renter"})
    assert "data-test-tier" not in other and 'data-akey="PILOT_MODE"' not in other


def test_profile_flags_only_the_admin(app):
    assert app.call("GET", "/api/profile", uid=ADMIN)[1]["is_admin"] is True
    assert app.call("GET", "/api/profile", uid=OTHER)[1]["is_admin"] is False


@pytest.mark.parametrize("method,path,body", [
    ("GET", "/api/admin/settings", None),
    ("PUT", "/api/admin/settings", {"key": "PILOT_MODE", "value": True}),
    ("PUT", "/api/admin/test-tier", {"tier": "premium"}),
])
def test_a_non_admin_gets_403_on_every_admin_route_and_nothing_changes(app, method, path, body):
    import db
    status, _, _ = app.call(method, path, uid=OTHER, body=body)
    assert status == 403
    assert db.gate.pilot_mode_status(app.world.path)["enabled"] is False
    assert db.get_broker(OTHER, path=app.world.path)["tier"] == "free"
    assert audit_rows(app.world.path) == []


def _update(uid, args):
    sent = []

    async def reply_text(text, **kw):
        sent.append(text)
    upd = SimpleNamespace(effective_user=SimpleNamespace(id=uid, is_bot=False), message=SimpleNamespace(reply_text=reply_text),
                          effective_chat=SimpleNamespace(type="private"))
    return upd, SimpleNamespace(args=args, bot=None, user_data={}, chat_data={}), sent


def test_bot_pilotmode_command_still_works_and_writes_the_same_audit_log(world):
    import db
    from account import feat_premium
    upd, ctx, sent = _update(ADMIN, ["on"])
    asyncio.run(feat_premium.cmd_pilot_mode(upd, ctx))
    assert db.gate.pilot_mode_status(world.path)["enabled"] is True and sent
    rows = [r for r in audit_rows(world.path) if r[0] == "PILOT_MODE"]
    assert len(rows) == 1 and rows[0][2] == "true" and rows[0][3] == ADMIN and rows[0][4] == "bot"
    upd, ctx, sent = _update(OTHER, ["off"])                  # a non-admin typing it changes nothing
    asyncio.run(feat_premium.cmd_pilot_mode(upd, ctx))
    assert db.gate.pilot_mode_status(world.path)["enabled"] is True
    assert len([r for r in audit_rows(world.path) if r[0] == "PILOT_MODE"]) == 1


def test_bot_testtier_command_still_works_for_admin_and_refuses_others(world):
    import db
    from account import feat_premium
    upd, ctx, sent = _update(ADMIN, ["premium"])
    asyncio.run(feat_premium.cmd_test_tier(upd, ctx))
    assert db.get_broker(ADMIN, path=world.path)["tier"] == "premium" and sent
    upd, ctx, sent = _update(OTHER, ["premium"])
    asyncio.run(feat_premium.cmd_test_tier(upd, ctx))
    assert db.get_broker(OTHER, path=world.path)["tier"] == "free"
